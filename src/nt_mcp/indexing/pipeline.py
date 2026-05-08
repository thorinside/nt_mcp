"""Indexing pipeline orchestrator: fetch → clone → chunk → embed → store."""

from __future__ import annotations

import asyncio
import logging
import shutil
import threading
from pathlib import Path

from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from nt_mcp.config import settings
from nt_mcp.indexing.chunker import chunk_plugin
from nt_mcp.indexing.cloner import clone_repos
from nt_mcp.indexing.embedder import get_embeddings
from nt_mcp.indexing.gallery import fetch_gallery
from nt_mcp.indexing.lmstudio import ensure_embedding_model, is_lmstudio
from nt_mcp.storage.models import CodeChunk, PluginEntry
from nt_mcp.storage.vectordb import VectorDB

logger = logging.getLogger(__name__)

_rebuild_lock: asyncio.Lock | None = None
_rebuild_lock_loop: asyncio.AbstractEventLoop | None = None
_rebuild_lock_guard = threading.Lock()


def _get_rebuild_lock() -> asyncio.Lock:
    """Return an asyncio.Lock scoped to the running event loop (created lazily).

    If the event loop has changed (e.g. a new ``asyncio.run()`` call),
    the old lock is discarded and a fresh one is created so that stale
    lock state from a previous event loop cannot block the new one.
    Thread-safe via ``_rebuild_lock_guard``.
    """
    global _rebuild_lock, _rebuild_lock_loop
    loop = asyncio.get_running_loop()
    with _rebuild_lock_guard:
        if _rebuild_lock is None or _rebuild_lock_loop is not loop:
            _rebuild_lock = asyncio.Lock()
            _rebuild_lock_loop = loop
        return _rebuild_lock


async def rebuild_index(
    db: VectorDB | None = None,
    gallery_url: str | None = None,
    cleanup: bool = True,
) -> dict:
    """Full rebuild: fetch gallery → clone → chunk → embed → store.

    Returns stats dict.
    """
    lock = _get_rebuild_lock()
    if lock.locked():
        raise RuntimeError("A rebuild is already in progress")

    async with lock:
        return await _rebuild_index_inner(db, gallery_url, cleanup)


async def _rebuild_index_inner(
    db: VectorDB | None = None,
    gallery_url: str | None = None,
    cleanup: bool = True,
) -> dict:
    db = db or VectorDB()

    # Ensure embedding model is available (downloads if needed for LM Studio)
    if is_lmstudio():
        ensure_embedding_model()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
    ) as progress:
        # 0. Clear old data
        task = progress.add_task("Clearing old index...", total=1)
        db.clear()
        progress.update(task, completed=1, description="Index cleared")

        # 1. Fetch gallery
        task = progress.add_task("Fetching gallery...", total=None)
        plugins = await fetch_gallery(gallery_url)
        progress.update(task, completed=1, total=1, description=f"Gallery: {len(plugins)} plugins")

        # 2. Clone repos
        task = progress.add_task("Cloning repos...", total=len(plugins))
        clone_paths = await clone_repos(plugins, settings.clone_dir)
        progress.update(task, completed=len(clone_paths), description=f"Cloned: {len(clone_paths)} repos")

        # Build lookup
        plugin_map = {p.id: p for p in plugins}

        # 3. Chunk all community plugins
        all_chunks: list[CodeChunk] = []
        task = progress.add_task("Chunking code...", total=len(clone_paths))
        for plugin_id, repo_path in clone_paths.items():
            plugin = plugin_map[plugin_id]
            chunks = chunk_plugin(plugin, repo_path)
            all_chunks.extend(chunks)
            progress.advance(task)
        progress.update(task, description=f"Chunked: {len(all_chunks)} community chunks")

        # 3b. Index official API examples (indexed BEFORE dedup so they win)
        official_chunks = _chunk_official_examples()
        if official_chunks:
            all_chunks = official_chunks + all_chunks  # official first so dedup prefers them
            progress.update(task, description=f"Chunked: {len(all_chunks)} total ({len(official_chunks)} official)")

        # 3c. Dedup by content hash BEFORE embedding
        pre_dedup = len(all_chunks)
        all_chunks = _dedup_chunks(all_chunks)
        deduped = pre_dedup - len(all_chunks)
        if deduped:
            progress.update(task, description=f"Chunked: {len(all_chunks)} after dedup (-{deduped})")

        # 4. Embed
        total_stored = 0
        if all_chunks:
            task = progress.add_task("Embedding chunks...", total=len(all_chunks))
            texts = [c.content for c in all_chunks]
            embeddings = get_embeddings(texts)
            progress.update(task, completed=len(all_chunks), description=f"Embedded: {len(embeddings)}")

            # 5. Store in batches
            task = progress.add_task("Storing in ChromaDB...", total=len(all_chunks))
            batch_size = 500
            for i in range(0, len(all_chunks), batch_size):
                batch_chunks = all_chunks[i : i + batch_size]
                batch_embeds = embeddings[i : i + batch_size]
                stored = db.upsert(batch_chunks, batch_embeds)
                total_stored += stored
                progress.update(task, completed=min(i + batch_size, len(all_chunks)))
            progress.update(task, description=f"Stored: {total_stored} chunks")
        else:
            logger.warning("No chunks produced — nothing to embed or store")

    # 6. Cleanup cloned repos
    if cleanup:
        clone_dir = Path(settings.clone_dir)
        if clone_dir.exists():
            shutil.rmtree(clone_dir, ignore_errors=True)
            logger.info("Cleaned up clone directory: %s", clone_dir)

    stats = db.stats()
    logger.info("Rebuild complete: %s", stats)
    return stats


def _find_api_examples_dir() -> Path | None:
    """Auto-detect the official distingNT_API examples directory."""
    if settings.api_examples_dir:
        p = Path(settings.api_examples_dir)
        return p if p.is_dir() else None

    # Try relative to this project's root
    candidates = [
        Path(__file__).resolve().parents[3] / ".." / "nt_emu" / "external" / "distingNT_API" / "examples",
        Path.cwd().parent / "nt_emu" / "external" / "distingNT_API" / "examples",
    ]
    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved.is_dir():
            return resolved
    return None


def _chunk_official_examples() -> list[CodeChunk]:
    """Index official API examples from distingNT_API/examples/."""
    examples_dir = _find_api_examples_dir()
    if examples_dir is None:
        logger.info("Official API examples directory not found, skipping")
        return []

    official_plugin = PluginEntry(
        id="__official_examples__",
        name="Official API Examples",
        author="Expert Sleepers",
        guid="OFCL",
        language="cpp",
        repo_url="https://github.com/expertsleepersltd/distingNT_API",
        description="Official Disting NT API examples from the API repository",
    )

    cpp_files = sorted(examples_dir.glob("*.cpp"))
    if not cpp_files:
        logger.warning("No .cpp files found in %s", examples_dir)
        return []

    chunks: list[CodeChunk] = []
    for cpp_file in cpp_files:
        rel_path = f"examples/{cpp_file.name}"
        chunks.extend(chunk_plugin.__wrapped__(official_plugin, cpp_file, rel_path)
                       if hasattr(chunk_plugin, '__wrapped__')
                       else _chunk_official_file(official_plugin, cpp_file, rel_path))

    logger.info("Indexed %d chunks from %d official examples", len(chunks), len(cpp_files))
    return chunks


def _chunk_official_file(plugin: PluginEntry, file_path: Path, rel_path: str) -> list[CodeChunk]:
    """Chunk a single official example file. Reuses chunk_plugin logic via the file path."""
    # Create a temporary directory structure that chunk_plugin expects
    # Instead, directly call the cpp chunking path
    from nt_mcp.indexing.chunker import _chunk_cpp
    return _chunk_cpp(plugin, file_path, rel_path)


def _dedup_chunks(chunks: list[CodeChunk]) -> list[CodeChunk]:
    """Remove duplicate chunks by content hash.

    Prefers __official_examples__ plugin, then alphabetically by plugin_id.
    """
    # Sort so official examples come first, then alphabetically
    sorted_chunks = sorted(chunks, key=lambda c: (c.plugin_id != "__official_examples__", c.plugin_id))
    seen: dict[str, CodeChunk] = {}
    for chunk in sorted_chunks:
        if not chunk.content_hash:
            # No hash — keep it (shouldn't happen, but be safe)
            seen[chunk.chunk_id] = chunk
        elif chunk.content_hash not in seen:
            seen[chunk.content_hash] = chunk
    return list(seen.values())
