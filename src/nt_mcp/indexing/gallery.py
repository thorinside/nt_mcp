"""Fetch and parse the gallery.json plugin registry."""

from __future__ import annotations

import logging

import httpx

from nt_mcp.config import settings
from nt_mcp.storage.models import PluginEntry

logger = logging.getLogger(__name__)


async def fetch_gallery(url: str | None = None) -> list[PluginEntry]:
    """Fetch gallery.json and return parsed plugin entries."""
    url = url or settings.gallery_url
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        data = resp.json()

    if not isinstance(data, list):
        raise ValueError(f"Expected gallery.json to be a JSON array, got {type(data).__name__}")

    plugins: list[PluginEntry] = []
    seen_ids: set[str] = set()
    for item in data:
        if not isinstance(item, dict):
            continue

        repo_url = item.get("repoUrl", "") or item.get("repo_url", "")
        if not repo_url:
            continue

        plugin_id = item.get("id", "") or ""
        if not plugin_id:
            continue
        if plugin_id in seen_ids:
            logger.debug("Skipping duplicate plugin id: %s", plugin_id)
            continue
        seen_ids.add(plugin_id)

        language = _detect_language(item)

        num_alg = item.get("numAlgorithms")
        if num_alg is None:
            num_alg = item.get("num_algorithms", 0)
        if not isinstance(num_alg, int):
            num_alg = 0

        plugin = PluginEntry(
            id=plugin_id,
            name=item.get("name", "") or "",
            author=item.get("author", "") or "",
            guid=item.get("guid", "") or "",
            description=item.get("description", "") or "",
            category=item.get("category", "") or "",
            language=language,
            repo_url=repo_url,
            repo_branch=item.get("repoBranch") or item.get("repo_branch") or "main",
            subfolder=item.get("subfolder", "") or "",
            num_algorithms=num_alg,
            tags=item.get("tags") or [],
        )
        plugins.append(plugin)
    return plugins


def _detect_language(item: dict) -> str:
    """Detect plugin language from gallery metadata."""
    lang = item.get("language", "") or item.get("type", "") or ""
    if lang:
        return lang.lower()
    # Heuristic: check tags or name
    tags = item.get("tags") or []
    name = item.get("name") or ""
    if "lua" in tags or "lua" in name.lower():
        return "lua"
    return "cpp"
