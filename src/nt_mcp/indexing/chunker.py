"""AST-aware C++ and pattern-based Lua chunking."""

from __future__ import annotations

import hashlib
import logging
import re
from pathlib import Path

from nt_mcp.indexing.metadata import extract_callbacks_implemented, extract_api_calls, extract_dsp_techniques, extract_pattern_tags
from nt_mcp.storage.models import CodeChunk, PluginEntry

logger = logging.getLogger(__name__)

# Lazy-loaded tree-sitter
_ts_parser = None
_ts_cpp_language = None


def _get_ts_parser():
    """Lazy-init tree-sitter C++ parser."""
    global _ts_parser, _ts_cpp_language
    if _ts_parser is None:
        import tree_sitter_cpp as tscpp
        from tree_sitter import Language, Parser

        _ts_cpp_language = Language(tscpp.language())
        _ts_parser = Parser(_ts_cpp_language)
    return _ts_parser, _ts_cpp_language


def _make_chunk_id(plugin_id: str, file_path: str, chunk_type: str, start_line: int) -> str:
    """Deterministic chunk ID."""
    key = f"{plugin_id}:{file_path}:{chunk_type}:{start_line}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def chunk_plugin(plugin: PluginEntry, repo_path: Path) -> list[CodeChunk]:
    """Chunk all source files in a plugin repo."""
    chunks: list[CodeChunk] = []
    source_dir = repo_path / plugin.subfolder if plugin.subfolder else repo_path

    if plugin.language == "lua":
        for lua_file in _find_files(source_dir, "*.lua"):
            rel_path = str(lua_file.relative_to(repo_path))
            chunks.extend(_chunk_lua(plugin, lua_file, rel_path))
    else:
        for cpp_file in _find_files(source_dir, "*.cpp"):
            rel_path = str(cpp_file.relative_to(repo_path))
            chunks.extend(_chunk_cpp(plugin, cpp_file, rel_path))
        for h_file in _find_files(source_dir, "*.h"):
            rel_path = str(h_file.relative_to(repo_path))
            chunks.extend(_chunk_cpp(plugin, h_file, rel_path))

    # README chunks
    for md_file in _find_files(repo_path, "*.md"):
        rel_path = str(md_file.relative_to(repo_path))
        chunks.extend(_chunk_readme(plugin, md_file, rel_path))

    return chunks


def _find_files(directory: Path, pattern: str) -> list[Path]:
    """Find files matching glob pattern, excluding hidden/build dirs."""
    results = []
    for f in directory.rglob(pattern):
        parts = f.parts
        if any(p.startswith(".") or p in ("build", "node_modules", "__pycache__") for p in parts):
            continue
        if f.is_file():
            results.append(f)
    return sorted(results)


def _make_chunk(
    plugin: PluginEntry,
    file_path: str,
    chunk_type: str,
    content: str,
    start_line: int,
    end_line: int,
) -> CodeChunk:
    """Create a CodeChunk with metadata extraction."""
    return CodeChunk(
        chunk_id=_make_chunk_id(plugin.id, file_path, chunk_type, start_line),
        plugin_id=plugin.id,
        plugin_name=plugin.name,
        author=plugin.author,
        guid=plugin.guid,
        category=plugin.category,
        language=plugin.language,
        repo_url=plugin.repo_url,
        file_path=file_path,
        chunk_type=chunk_type,
        content=content,
        start_line=start_line,
        end_line=end_line,
        callbacks_implemented=extract_callbacks_implemented(content),
        api_calls=extract_api_calls(content),
        content_hash=hashlib.sha256(f"{chunk_type}:{content}".encode()).hexdigest()[:16],
        dsp_techniques=extract_dsp_techniques(content),
        pattern_tags=extract_pattern_tags(content),
    )


# ---------- C++ chunking ----------

# Key NT lifecycle/callback function names
_CPP_LIFECYCLE_FUNCS = {
    "calculateStaticRequirements", "initialise",
    "calculateRequirements", "construct",
    "parameterChanged", "step", "draw",
    "midiRealtime", "midiMessage",
    "hasCustomUi", "customUi", "setupUi",
    "serialise", "deserialise", "midiSysEx",
    "parameterUiPrefix", "parameterString",
}

# Regex fallbacks for macro-heavy code
_PARAM_ARRAY_RE = re.compile(
    r'(_NT_parameter\s+\w+\s*\[\s*\]\s*=\s*\{.*?\};)',
    re.DOTALL,
)
_FACTORY_RE = re.compile(
    r'(_NT_factory\s+\w+\s*=\s*\{.*?\};)',
    re.DOTALL,
)


def _chunk_cpp(plugin: PluginEntry, file_path: Path, rel_path: str) -> list[CodeChunk]:
    """Chunk a C++ file using tree-sitter with regex fallback."""
    try:
        source = file_path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        logger.warning("Could not read %s: %s", file_path, e)
        return []

    if not source.strip():
        return []

    lines = source.split("\n")
    chunks: list[CodeChunk] = []

    # Always add full file chunk
    chunks.append(_make_chunk(plugin, rel_path, "full_file", source, 1, len(lines)))

    try:
        chunks.extend(_chunk_cpp_treesitter(plugin, source, lines, rel_path))
    except Exception as e:
        logger.debug("Tree-sitter failed for %s, falling back to regex: %s", rel_path, e)
        chunks.extend(_chunk_cpp_regex(plugin, source, lines, rel_path))

    return chunks


def _chunk_cpp_treesitter(
    plugin: PluginEntry, source: str, lines: list[str], rel_path: str,
) -> list[CodeChunk]:
    """Parse C++ with tree-sitter and extract semantic chunks."""
    parser, lang = _get_ts_parser()
    source_bytes = source.encode("utf-8")
    tree = parser.parse(source_bytes)
    root = tree.root_node
    chunks: list[CodeChunk] = []

    for node in root.children:
        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1
        text = _node_text(source_bytes, node)

        if node.type == "function_definition":
            chunk_type = _classify_cpp_function(text, node=node)
            if len(text.split("\n")) > 5 or chunk_type != "dsp_helper":
                chunks.append(_make_chunk(plugin, rel_path, chunk_type, text, start_line, end_line))

        elif node.type == "declaration":
            if "_NT_parameter" in text and "[" in text:
                chunks.append(_make_chunk(plugin, rel_path, "parameter_def", text, start_line, end_line))
            elif "_NT_factory" in text:
                chunks.append(_make_chunk(plugin, rel_path, "factory", text, start_line, end_line))

        elif node.type == "struct_specifier":
            if "_NT_algorithm" in text or "algorithm" in text.lower():
                chunks.append(_make_chunk(plugin, rel_path, "algorithm", text, start_line, end_line))

    return chunks


def _node_text(source_bytes: bytes, node) -> str:
    """Decode source text for a tree-sitter node.

    Tree-sitter offsets are byte offsets, not Python string indices. Slicing
    the decoded source directly corrupts chunks whenever non-ASCII text appears
    earlier in the file (for example comments containing “—”), producing
    snippets like "c void" or "at process...". Slice bytes first, then decode.
    """
    return source_bytes[node.start_byte:node.end_byte].decode("utf-8", errors="replace")


def _classify_cpp_function(text: str, node=None) -> str:
    """Classify a C++ function into chunk_type.

    When a tree-sitter node is provided, extract the actual function name
    from the AST declarator instead of matching against the full body text.
    """
    if node is not None:
        # Extract function name from the tree-sitter AST declarator
        func_name = _extract_function_name(node)
        if func_name and func_name in _CPP_LIFECYCLE_FUNCS:
            return "lifecycle"
    else:
        # Regex fallback — func_name already extracted by caller
        for name in _CPP_LIFECYCLE_FUNCS:
            if name in text:
                return "lifecycle"
    return "dsp_helper"


def _extract_function_name(node) -> str | None:
    """Extract the function name from a tree-sitter function_definition node."""
    declarator = node.child_by_field_name("declarator")
    while declarator is not None:
        if declarator.type == "identifier":
            return declarator.text.decode("utf-8") if isinstance(declarator.text, bytes) else declarator.text
        if declarator.type == "field_identifier":
            return declarator.text.decode("utf-8") if isinstance(declarator.text, bytes) else declarator.text
        # Drill into qualified_identifier, function_declarator, etc.
        declarator = declarator.child_by_field_name("declarator") or declarator.child_by_field_name("name")
    return None


def _chunk_cpp_regex(
    plugin: PluginEntry, source: str, lines: list[str], rel_path: str,
) -> list[CodeChunk]:
    """Fallback regex chunking for macro-heavy C++."""
    chunks: list[CodeChunk] = []

    for m in _PARAM_ARRAY_RE.finditer(source):
        start_line = source[:m.start()].count("\n") + 1
        end_line = start_line + m.group().count("\n")
        chunks.append(_make_chunk(plugin, rel_path, "parameter_def", m.group(), start_line, end_line))

    for m in _FACTORY_RE.finditer(source):
        start_line = source[:m.start()].count("\n") + 1
        end_line = start_line + m.group().count("\n")
        chunks.append(_make_chunk(plugin, rel_path, "factory", m.group(), start_line, end_line))

    # Simple function extraction via brace matching
    func_re = re.compile(r'^(\w[\w\s*&:<>]+)\s+(\w+)\s*\([^)]*\)\s*\{', re.MULTILINE)
    for m in func_re.finditer(source):
        func_name = m.group(2)
        start = m.start()
        start_line = source[:start].count("\n") + 1
        # Find matching closing brace
        brace_count = 0
        end = m.end() - 1  # position of opening brace
        for i in range(end, len(source)):
            if source[i] == "{":
                brace_count += 1
            elif source[i] == "}":
                brace_count -= 1
                if brace_count == 0:
                    end = i + 1
                    break
        func_text = source[start:end]
        end_line = start_line + func_text.count("\n")
        if func_text.count("\n") > 5:
            chunk_type = "lifecycle" if func_name in _CPP_LIFECYCLE_FUNCS else "dsp_helper"  # regex path: func_name from capture group
            chunks.append(_make_chunk(plugin, rel_path, chunk_type, func_text, start_line, end_line))

    return chunks


# ---------- Lua chunking ----------

_LUA_FUNC_RE = re.compile(
    r'^((?:local\s+)?function\s+[\w.:]+\s*\(.*?\).*?^end)',
    re.MULTILINE | re.DOTALL,
)


def _chunk_lua(plugin: PluginEntry, file_path: Path, rel_path: str) -> list[CodeChunk]:
    """Chunk a Lua file using pattern matching."""
    try:
        source = file_path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        logger.warning("Could not read %s: %s", file_path, e)
        return []

    if not source.strip():
        return []

    lines = source.split("\n")
    chunks: list[CodeChunk] = []

    # Full file
    chunks.append(_make_chunk(plugin, rel_path, "full_file", source, 1, len(lines)))

    # Extract functions
    for m in _LUA_FUNC_RE.finditer(source):
        func_text = m.group(1)
        start_line = source[:m.start()].count("\n") + 1
        end_line = start_line + func_text.count("\n")
        chunk_type = _classify_lua_function(func_text)
        chunks.append(_make_chunk(plugin, rel_path, chunk_type, func_text, start_line, end_line))

    return chunks


def _classify_lua_function(text: str) -> str:
    """Classify a Lua function into chunk_type."""
    text_lower = text.lower()
    if "function init" in text_lower or "function setup" in text_lower:
        return "init"
    if "function gate" in text_lower or "function trigger" in text_lower:
        return "gate_handler"
    if "function draw" in text_lower:
        return "draw"
    return "helper"


# ---------- README chunking ----------

def _chunk_readme(plugin: PluginEntry, file_path: Path, rel_path: str) -> list[CodeChunk]:
    """Create a single chunk from a markdown/readme file."""
    try:
        source = file_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []
    if not source.strip():
        return []
    lines = source.split("\n")
    return [_make_chunk(plugin, rel_path, "readme", source, 1, len(lines))]
