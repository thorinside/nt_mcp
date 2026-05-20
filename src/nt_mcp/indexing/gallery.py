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

    # gallery.json is a dict with a "plugins" array
    if isinstance(data, dict):
        items = data.get("plugins", [])
    elif isinstance(data, list):
        items = data
    else:
        raise ValueError(f"Unexpected gallery.json shape: {type(data).__name__}")

    plugins: list[PluginEntry] = []
    seen_ids: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            continue

        # Repository info is nested under "repository"
        repo = item.get("repository") or {}
        repo_url = repo.get("url", "") if isinstance(repo, dict) else ""
        # Fallback for flat format
        if not repo_url:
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

        language = item.get("type", "") or ""
        if not language:
            language = _detect_language(item)

        repo_branch = ""
        if isinstance(repo, dict):
            repo_branch = repo.get("branch", "") or ""
        if not repo_branch:
            repo_branch = item.get("repoBranch") or item.get("repo_branch") or "main"

        subfolder = ""
        if isinstance(repo, dict):
            subfolder = repo.get("subfolder", "") or ""
        if not subfolder:
            subfolder = item.get("subfolder", "") or ""

        num_alg = 0
        metrics = item.get("metrics")
        if isinstance(metrics, dict):
            num_alg = metrics.get("algorithmCount", 0) or 0
        if not isinstance(num_alg, int):
            num_alg = 0

        plugin = PluginEntry(
            id=plugin_id,
            name=item.get("name", "") or "",
            author=item.get("author", "") or "",
            guid=item.get("guid", "") or "",
            description=item.get("description", "") or "",
            category=item.get("category", "") or "",
            language=language.lower(),
            repo_url=repo_url,
            repo_branch=repo_branch,
            subfolder=subfolder,
            num_algorithms=num_alg,
            tags=item.get("tags") or [],
        )
        plugins.append(plugin)

    logger.info("Parsed %d plugins from gallery", len(plugins))
    return plugins


def _detect_language(item: dict) -> str:
    """Detect plugin language from gallery metadata."""
    tags = item.get("tags") or []
    name = item.get("name") or ""
    if "lua" in tags or "lua" in name.lower():
        return "lua"
    return "cpp"
