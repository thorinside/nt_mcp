"""Pydantic models for data flowing through the system."""

from __future__ import annotations

from pydantic import BaseModel


class PluginEntry(BaseModel):
    """A plugin from gallery.json."""

    id: str
    name: str
    author: str
    guid: str
    description: str = ""
    category: str = ""
    language: str = ""  # cpp or lua
    repo_url: str = ""
    repo_branch: str = "main"
    subfolder: str = ""
    num_algorithms: int = 0
    tags: list[str] = []


class CodeChunk(BaseModel):
    """A structured chunk of code ready for indexing."""

    chunk_id: str
    plugin_id: str
    plugin_name: str
    author: str
    guid: str
    category: str
    language: str  # cpp or lua
    repo_url: str
    file_path: str  # relative to repo root
    chunk_type: str  # full_file, parameter_def, factory, lifecycle, algorithm, dsp_helper, init, gate_handler, draw, helper, readme
    content: str
    start_line: int
    end_line: int
    callbacks_implemented: list[str] = []  # factory callbacks this chunk implements
    api_calls: list[str] = []  # NT_* extern functions called
    content_hash: str = ""  # SHA256 of chunk_type:content for dedup
    dsp_techniques: list[str] = []
    pattern_tags: list[str] = []


class SearchResult(BaseModel):
    """A result from ranked full-text search."""

    chunk_id: str
    plugin_id: str
    plugin_name: str
    author: str
    guid: str
    category: str
    language: str
    repo_url: str
    file_path: str
    chunk_type: str
    content: str
    start_line: int
    end_line: int
    callbacks_implemented: list[str]
    api_calls: list[str]
    content_hash: str
    dsp_techniques: list[str]
    pattern_tags: list[str]
    similarity_score: float
    github_link: str

    @staticmethod
    def make_github_link(
        repo_url: str, file_path: str, start_line: int, end_line: int
    ) -> str:
        """Build a GitHub permalink."""
        # repo_url like https://github.com/user/repo
        base = repo_url.rstrip("/")
        return f"{base}/blob/main/{file_path}#L{start_line}-L{end_line}"
