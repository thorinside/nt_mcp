"""LM Studio model management — ensure embedding model is available."""

from __future__ import annotations

import logging
import time

import httpx

from nt_mcp.config import settings

logger = logging.getLogger(__name__)

# Known embedding models in LM Studio's catalog
DEFAULT_EMBEDDING_MODEL = "text-embedding-nomic-embed-text-v1.5"


def _lmstudio_base() -> str:
    """Return the LM Studio base URL (without /v1 suffix)."""
    base = settings.openai_base_url.rstrip("/")
    if base.endswith("/v1"):
        base = base[:-3]
    return base


def is_lmstudio() -> bool:
    """Check if we're configured to use a local LM Studio server."""
    return bool(settings.openai_base_url)


def ensure_embedding_model() -> str:
    """Ensure the embedding model is downloaded and loaded in LM Studio.

    Returns the model identifier to use for embeddings.
    """
    if not is_lmstudio():
        return settings.embedding_model

    base = _lmstudio_base()
    model_key = settings.embedding_model

    with httpx.Client(timeout=30) as client:
        # Check if model is already available
        if _model_exists(client, base, model_key):
            logger.info("Embedding model '%s' is available", model_key)
            return model_key

        # Try to download it
        logger.info("Embedding model '%s' not found, requesting download...", model_key)
        _download_model(client, base, model_key)

    return model_key


def _model_exists(client: httpx.Client, base: str, model_key: str) -> bool:
    """Check if a model is downloaded in LM Studio."""
    try:
        resp = client.get(f"{base}/api/v1/models")
        resp.raise_for_status()
        data = resp.json()
        models = data.get("models", [])
        for m in models:
            if m.get("key", "") == model_key:
                return True
            # Also check by display name or partial match
            if model_key in m.get("key", ""):
                return True
        return False
    except Exception as e:
        logger.warning("Could not check LM Studio models: %s", e)
        return False


def _download_model(client: httpx.Client, base: str, model_key: str) -> None:
    """Download a model via LM Studio's API and wait for completion."""
    try:
        resp = client.post(
            f"{base}/api/v1/models/download",
            json={"model": model_key},
            headers={"Content-Type": "application/json"},
        )
        resp.raise_for_status()
        result = resp.json()
    except Exception as e:
        raise RuntimeError(
            f"Failed to request model download from LM Studio: {e}\n"
            f"Make sure LM Studio is running at {base}"
        ) from e

    status = result.get("status", "")
    if status == "already_downloaded":
        logger.info("Model '%s' is already downloaded", model_key)
        return

    job_id = result.get("job_id")
    if not job_id:
        logger.warning("No job_id in download response: %s", result)
        return

    logger.info("Download started (job_id=%s), waiting for completion...", job_id)
    _wait_for_download(client, base, job_id)


def _wait_for_download(
    client: httpx.Client,
    base: str,
    job_id: str,
    timeout: float = 600,
    poll_interval: float = 3,
) -> None:
    """Poll download status until complete or timeout."""
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        try:
            resp = client.get(f"{base}/api/v1/models/download-status")
            resp.raise_for_status()
            data = resp.json()

            # Look for our job in the response
            status = data.get("status", "")
            current_job = data.get("job_id", "")

            if current_job == job_id:
                if status == "completed":
                    logger.info("Download complete")
                    return
                elif status == "failed":
                    raise RuntimeError(f"Model download failed (job_id={job_id})")
                else:
                    logger.debug("Download status: %s", status)
        except httpx.HTTPError as e:
            logger.debug("Status check error: %s", e)

        time.sleep(poll_interval)

    raise RuntimeError(f"Model download timed out after {timeout}s (job_id={job_id})")
