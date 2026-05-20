"""Shallow-clone git repositories for indexing."""

from __future__ import annotations

import asyncio
import logging
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from nt_mcp.config import settings
from nt_mcp.storage.models import PluginEntry

logger = logging.getLogger(__name__)


def _clone_one(plugin: PluginEntry, base_dir: Path) -> Path | None:
    """Clone a single repo (runs in thread). Returns clone path or None."""
    dest = base_dir / plugin.id
    if dest.exists():
        shutil.rmtree(dest)
    try:
        import subprocess

        cmd = [
            "git", "clone",
            "--depth", "1",
            "--branch", plugin.repo_branch,
            "--single-branch",
            plugin.repo_url,
            str(dest),
        ]
        subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=120)
        logger.info("Cloned %s → %s", plugin.id, dest)
        return dest
    except Exception as e:
        logger.warning("Failed to clone %s: %s", plugin.id, e)
        # Clean up partial clone before retry
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        # Try without --branch (some repos use default branch)
        try:
            import subprocess

            cmd = [
                "git", "clone",
                "--depth", "1",
                "--single-branch",
                plugin.repo_url,
                str(dest),
            ]
            subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=120)
            logger.info("Cloned %s (default branch) → %s", plugin.id, dest)
            return dest
        except Exception as e2:
            logger.warning("Failed to clone %s (retry): %s", plugin.id, e2)
            return None


async def clone_repos(
    plugins: list[PluginEntry],
    base_dir: str | None = None,
) -> dict[str, Path]:
    """Clone all repos in parallel. Returns {plugin_id: clone_path}."""
    clone_base = Path(base_dir or settings.clone_dir)
    clone_base.mkdir(parents=True, exist_ok=True)

    loop = asyncio.get_running_loop()
    results: dict[str, Path] = {}

    with ThreadPoolExecutor(max_workers=settings.clone_workers) as pool:
        futures = {
            plugin.id: loop.run_in_executor(pool, _clone_one, plugin, clone_base)
            for plugin in plugins
        }
        for plugin_id, future in futures.items():
            path = await future
            if path is not None:
                results[plugin_id] = path

    logger.info("Cloned %d / %d repos", len(results), len(plugins))
    return results
