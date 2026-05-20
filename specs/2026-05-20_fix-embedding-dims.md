# Spec: Fix embedding dimension mismatch in `search_plugins`

## Problem

`search_plugins` fails on the deployed fly.io instance (`nt-mcp.fly.dev`) with:

```
Collection expecting embedding with dimension of 384, got 1536
```

The query embedder now emits 1536-dim vectors (`text-embedding-3-small`,
commits `a22fabf` and `c95d2bc`), but the persistent ChromaDB collection
`nt_plugins` on the production volume was first populated with 384-dim
vectors and ChromaDB locks the collection's dimension on first upsert.

Verified facts:

- Local `data/chromadb/chroma.sqlite3` reports `collections.dimension =
  1536` for `nt_plugins` — local dev is healthy.
- Local `index-bundle.json.gz` contains 5105 chunks, each with a 1536-dim
  embedding (decoded and measured 2026-05-20).
- The 384-dim production state is **inferred** from the error message;
  it has not been read directly from the fly.io volume. The remediation
  works either way (we recreate the collection), but we should also log
  the production dimension before/after for posterity.

Likely origin of the 384-dim collection: an early build used a
sentence-transformer (e.g. `all-MiniLM-L6-v2`, 384-dim) before the
project switched to nomic-embed-text-v1.5 (768) and then to OpenAI
`text-embedding-3-small` (1536). The fly.io volume was never recreated
through those transitions.

## Goal

1. Restore `search_plugins` on production by replacing the on-volume
   collection with a 1536-dim collection populated from the local bundle.
2. Prevent silent reoccurrence by making `nt-mcp serve` fail fast at
   startup (with a clear, actionable message) when query and collection
   dimensions diverge.
3. Confirm that the other MCP tools (`get_implementation`,
   `list_patterns`) are unaffected.

## Non-goals

- Changing the embedding model or its dimensionality.
- Rebuilding the local index from scratch (the bundle is already
  1536-dim and current as of 2026-05-08).
- Cross-dimension migration (PCA, padding, re-embedding documents on the
  production host). Re-import from the local bundle is cheaper and exact.
- Multi-collection or dimension-aware routing.
- Generalising the fix to other deployments — `nt-mcp.fly.dev` is the
  only long-lived deployment.
- Hardening against partial imports, concurrent fly.io machines, or
  in-flight queries during the import window (see "Known limitations").

## Out of scope (explicit non-changes)

- `gallery.py`, `cloner.py`, `chunker.py`, `pipeline.py` — the indexing
  flow.
- `list_patterns` and `get_implementation` query paths.
- Tests for the chunker, gallery, or pipeline.
- Developer-workstation `data/chromadb` (already 1536-dim and healthy).

## Affected surfaces

| File                                      | Change                                                          |
|-------------------------------------------|-----------------------------------------------------------------|
| `src/nt_mcp/storage/vectordb.py`          | Add `collection_dimension()`. Validate bundle dim in `import_index`. |
| `src/nt_mcp/cli.py` (`serve` command)     | After `VectorDB()` construction, assert dim; raise `RuntimeError` if mismatch. |
| `.env.example`                            | One-line note: changing `EMBEDDING_DIMENSIONS` requires re-import. |
| `tests/test_vectordb.py` (new)            | Three focused tests: dim probe (empty + populated), bundle-dim validation. |

`VectorDB.__init__` itself is **unchanged** — no constructor flag, no
exception from the constructor. The startup guard is performed by `serve`
only; `import_index` gets its own bundle-dim validation (see Design §3).
Every other CLI path (`rebuild-index`, `index-status`, `export-index`,
`deploy-index`) stays functional in the mismatch state.

`server.py` is **also unchanged**. We deliberately do not hoist
`_get_db()` into `server.py` module load: `mcp.settings.host/port` are
mutated in `serve()` *after* import, and triggering DB construction at
import time would race against test imports and `--help`. Keeping the
guard in `serve()` (post-`mcp` import, pre-`mcp.run`) is the narrowest
correct location.

## Design

### 1. Read the on-disk dimension

Add a public method on `VectorDB`:

```python
def collection_dimension(self) -> int | None:
    """Return the embedding dimension recorded for the collection,
    or None if the collection is empty (no dimension yet locked in).

    Implementation: fetch a single embedding via the public ChromaDB
    API and measure its length. We deliberately avoid reading
    chroma.sqlite3 directly because the schema is not part of
    ChromaDB's public contract and has changed across versions.
    """
    res = self._collection.get(limit=1, include=["embeddings"])
    embeddings = res.get("embeddings")
    if embeddings is None or len(embeddings) == 0:
        return None
    first = embeddings[0]
    # numpy 1-D arrays expose .shape == (N,); lists expose len().
    if hasattr(first, "shape") and getattr(first, "shape", ()):
        return int(first.shape[0])
    return len(first)
```

The branching accommodates ChromaDB returning numpy arrays in newer
versions and plain lists in older ones (both observed in this repo's
`export_index`). The `getattr(first, "shape", ())` guards against
0-d / scalar edge cases (would return `len()` fallback which would
itself error — caller would see a `TypeError`, not a wrong dimension,
which is acceptable as a fail-loud behaviour).

Note: we will verify during implementation that `include=["embeddings"]`
actually returns the embeddings (some ChromaDB versions require
`"embeddings"` not just default columns). If it doesn't, fall back to
opening `<chromadb_path>/chroma.sqlite3` and reading
`SELECT dimension FROM collections WHERE name = 'nt_plugins'`. The
sqlite path is already used by the dev workflow (we read it manually
during this spec) so it's a known-reliable fallback.

### 2. Detect mismatch in `serve` startup

In `cli.py serve()`, after binding host/port and before `mcp.run`:

```python
from nt_mcp.config import settings
from nt_mcp.server import mcp, _get_db

def serve(...):
    mcp.settings.host = h
    mcp.settings.port = p

    db = _get_db()  # constructs (and warms) the server.py singleton
    actual = db.collection_dimension()
    if actual is not None and actual != settings.embedding_dimensions:
        raise RuntimeError(
            f"Collection 'nt_plugins' has dimension {actual}, but "
            f"EMBEDDING_DIMENSIONS={settings.embedding_dimensions}. "
            "Recover with: nt-mcp import-index <bundle>"
        )

    mcp.run(transport=transport)
```

Plain `RuntimeError`, not a new exception class. Click renders uncaught
exceptions with a non-zero exit status and the full message, which is
what we want; a dedicated subclass adds API surface for no current
caller. If a future caller needs to catch this specifically, lift it
then.

No env-var escape hatch. Setting `EMBEDDING_DIMENSIONS=0` would just
trigger the check anyway (collection dim != 0). An operator who wants
to bypass the guard can either (a) run a different command —
`import-index` is unguarded — or (b) export `EMBEDDING_DIMENSIONS` to
match the on-disk dim and re-deploy. Both are explicit; neither
silently disables safety.

Env-var mapping: pydantic-settings (see `config.py`, `Settings.model_config`
with `env_prefix=""`) maps `EMBEDDING_DIMENSIONS` (env / `.env`) →
`settings.embedding_dimensions` (Python attribute). Default is `1536`
(`config.py:17`); if the env var is missing the default applies. The
error message uses the env-var spelling because that is the lever an
operator turns.

Why call `_get_db()` in `serve()` rather than at `server.py` import:

- `_get_db()` is a lazy module-level singleton in `server.py`. The first
  call happens on the first MCP request — too late; the user sees a
  500 instead of a startup failure.
- Calling `_get_db()` once from `serve()` (after `mcp.settings.host/port`
  are bound, before `mcp.run`) warms the singleton and performs the
  check before MCP accepts requests.
- Other CLI commands never trigger this code path, so they're untouched.

### 3. Validate bundle dimension on `import_index`

`import_index` is the *other* code path that creates dimension state on
disk. If an operator hands it a stale bundle (e.g. an old 384-dim
`index-bundle.json.gz` still on the workstation), the bug is silently
re-introduced. Add a pre-flight check inside `VectorDB.import_index`:

```python
# After loading bundle and before clear()
if embeddings and len(embeddings[0]) != settings.embedding_dimensions:
    raise ValueError(
        f"Bundle dimension {len(embeddings[0])} does not match "
        f"EMBEDDING_DIMENSIONS={settings.embedding_dimensions}. "
        "Rebuild the bundle with the current embedder, or set "
        "EMBEDDING_DIMENSIONS to match the bundle."
    )
```

`cli.py import-index` already catches `ValueError` and exits non-zero
with the message (`cli.py:170-172`), so no CLI change is needed. This
plugs the closest path back to the bug.

### 4. What happens in the mismatch state

- `nt-mcp serve` exits non-zero with the remediation message.
- `nt-mcp import-index <bundle>` works — `VectorDB.__init__` doesn't
  raise; the new bundle-dim check (§3) lets matching bundles through;
  `clear()` drops the old collection; upserts populate the new one with
  the bundle's dimension. Mismatched bundles are rejected before
  `clear()`, leaving the collection untouched.
- `nt-mcp index-status`, `export-index` work — they only read metadata
  or already-stored embeddings. ChromaDB's dimension lock applies to
  *query* vectors (and new upserts of different dim), not to `get()`.
- `nt-mcp rebuild-index` works — it calls `db.clear()` early in the
  pipeline.

### 5. Production remediation

Operational, not committed:

```sh
# From local workstation
nt-mcp deploy-index --app nt-mcp
```

This uploads the existing 1536-dim bundle and runs `import-index` on the
remote, which drops the 384-dim collection and reuploads at 1536-dim.
After this, the next `nt-mcp serve` start passes the dimension check.

If `fly ssh` is unavailable, the manual escape hatch is
`rm -rf /data/chromadb` on the volume followed by a fresh deploy. This
loses data, but the bundle is reproducible. Do not do this while
`nt-mcp serve` is running (the open file handles will produce undefined
behavior); stop the machine first via `fly scale count 0 -a nt-mcp`.

### 6. Verification

- After implementation, run the new tests: `pytest tests/test_vectordb.py`.
- Locally with the current 1536-dim DB: `nt-mcp serve` starts cleanly.
- Construct a deliberate 384-dim collection in a temp dir, point
  `CHROMADB_PATH` at it, run `nt-mcp serve` — expect exit code != 0 and
  the remediation message on stderr.
- Construct a deliberate 384-dim bundle (or hand-craft a small one),
  run `nt-mcp import-index <bundle>` against a 1536-configured env —
  expect `ValueError` and exit code != 0, with the existing collection
  untouched (verify via `nt-mcp index-status`).
- Production: after `nt-mcp deploy-index --app nt-mcp`, call
  `search_plugins({"query": "biquad filter", "top_k": 3})` via the
  deployed MCP endpoint. Expect non-empty results, no dimension error.

## Audit of other tools

| Tool                 | Embeds query? | Affected? | Why                                                                                |
|----------------------|---------------|-----------|------------------------------------------------------------------------------------|
| `search_plugins`     | yes           | yes       | Calls `db.query(embedding, ...)`; the embedding's dim must match the collection.   |
| `get_implementation` | no            | no        | `db.get_by_id(chunk_id)` + `db.get_full_file(plugin_id, file_path)` — metadata-only. |
| `list_patterns`      | no            | no        | `db._collection.get(where={...})` — boolean metadata filter only.                  |

ChromaDB enforces dim equality at query time (i.e. when a query vector
is supplied) and at upsert time. Metadata-only `get()` calls don't
involve query embeddings, so `get_implementation` and `list_patterns`
return correct results even on a dim-mismatched collection. (This was
the observed behaviour during this spec: the dev workstation's
chroma.sqlite3 shows the collection healthy at 1536-dim and metadata
reads continue regardless.)

## Tests

New file `tests/test_vectordb.py`. Three focused tests; we are not
re-testing ChromaDB itself.

1. `test_collection_dimension_empty_returns_none` — fresh `VectorDB`
   at a temp path; `collection_dimension()` is `None`.
2. `test_collection_dimension_matches_upsert` — upsert one chunk with a
   1536-dim embedding; `collection_dimension()` is `1536`.
3. `test_import_index_rejects_wrong_dim_bundle` — build a tiny gzipped
   bundle whose embeddings are 384-dim while `settings.embedding_dimensions
   == 1536`; assert `import_index` raises `ValueError` and that the
   existing collection is unchanged (still empty / still original dim).

The `serve` startup check is exercised manually (see "Verification");
adding a CLI integration test would require booting `mcp.run`, which is
out of proportion to the value.

## Docs

Append to `.env.example` immediately after `EMBEDDING_DIMENSIONS=1536`:

```
# Changing EMBEDDING_DIMENSIONS requires re-importing the index bundle.
# The ChromaDB collection's dimension is locked on first upsert.
```

No README change.

## Known limitations (intentionally not fixed in this PR)

These were raised in gap analysis. They're real but out of scope —
either pre-existing or rare enough that addressing them is overkill
for a one-shot data-state fix. Documented so a future reader knows the
edges:

- **Empty-but-recreated collection.** After `clear()` and before the
  next upsert, the collection has dimension `None`. The startup check
  passes (skipped on `None`), but `search_plugins` returns empty
  results until the upsert completes. `index-status` makes this
  visible.
- **Partial import.** If `import_index` fails mid-stream, the
  collection has some 1536-dim rows but fewer than `count`. Startup
  check passes; result quality silently degrades. The operator should
  re-run `import-index`. Not addressed here; tracked informally.
- **Concurrent fly.io machines.** `fly.toml` sets
  `min_machines_running = 0` and `auto_start_machines = true`, so the
  steady state is one machine. If `fly scale count > 1` is ever set,
  multiple `nt-mcp serve` processes would race on `_get_db()` /
  `clear()`. Not in scope.
- **`EMBEDDING_DIMENSIONS` misconfigured in production env.** A wrong
  value would cause the startup check to refuse to serve. Recovery is
  to fix the env and redeploy. The error message names the env var.
- **`rm -rf /data/chromadb` while serving.** Open file handles on a
  unix volume — undefined behaviour. Documented above; not enforced.
- **`_collection` property auto-refresh** (`vectordb.py:34-48`) does
  not re-run the dimension check after a stale-reference refresh.
  Intentional: the only state in which the auto-refresh runs is right
  after `clear()`, where the new collection is empty and the check
  would short-circuit anyway.
- **Stale bundle on operator workstation, pre-upload.** `deploy-index`
  uploads whatever bundle is on disk. The new `import_index` bundle-dim
  check (§3) catches this on the remote side — the import aborts with
  `ValueError` and the existing collection is preserved. The upload
  itself still happens (wasted bandwidth) but the bug is not
  re-introduced. Adding a client-side dim check before upload would
  require decompressing the bundle locally; deferred.
- **Unset env var.** If `EMBEDDING_DIMENSIONS` is unset entirely,
  `settings.embedding_dimensions` falls back to the `1536` default
  (`config.py:17`). That matches the current model, so the check
  remains correct. A future model change requires updating the
  default in `config.py` *and* setting the env var on production.

## Acceptance criteria

1. With a 384-dim leftover collection on disk, `nt-mcp serve` exits
   non-zero on startup with a message naming `EMBEDDING_DIMENSIONS` and
   the `nt-mcp import-index` remediation command.
2. With a 1536-dim collection (current local state), `nt-mcp serve`
   starts cleanly and `search_plugins` returns results.
3. `nt-mcp import-index <matching-bundle>` succeeds against a 384-dim
   collection without raising at construction (the bundle is 1536-dim;
   `clear()` drops the old collection, upserts at 1536-dim).
4. `nt-mcp import-index <wrong-dim-bundle>` exits non-zero with a
   `ValueError` and does not call `clear()` (existing data preserved).
5. After `nt-mcp deploy-index --app nt-mcp` against the current bundle,
   the deployed `search_plugins` returns non-empty results for the
   sample query "biquad filter".
6. All three new tests in `tests/test_vectordb.py` pass; no existing
   test regresses.

## Commit plan

One commit:

```
fix: detect embedding dim mismatch at serve startup and import time

- Add VectorDB.collection_dimension() for on-disk dimension probe.
- In cli.serve(), verify the on-disk dim matches EMBEDDING_DIMENSIONS
  and raise RuntimeError with a remediation message if not.
- In VectorDB.import_index(), reject bundles whose dim differs from
  EMBEDDING_DIMENSIONS before calling clear(), preserving existing data.
- Doc note in .env.example.
- Three tests in tests/test_vectordb.py.

Production recovery (operational, not in this commit):
  nt-mcp deploy-index --app nt-mcp
```
