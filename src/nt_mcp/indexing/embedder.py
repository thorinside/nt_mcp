"""OpenAI batch embedding with retry."""

from __future__ import annotations

import logging
import time

import openai

from nt_mcp.config import settings

logger = logging.getLogger(__name__)


def get_embeddings(texts: list[str]) -> list[list[float]]:
    """Embed a list of texts using OpenAI. Handles batching and retries."""
    if not texts:
        return []
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. Set it in the environment or .env file.")
    client = openai.OpenAI(api_key=settings.openai_api_key)
    all_embeddings: list[list[float]] = []
    batch_size = settings.embedding_batch_size

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        # Truncate very long texts (OpenAI limit is ~8191 tokens)
        # Replace empty strings with a space (OpenAI rejects empty input)
        batch = [t[:30000] if t.strip() else " " for t in batch]
        embeddings = _embed_with_retry(client, batch)
        all_embeddings.extend(embeddings)
        if i + batch_size < len(texts):
            logger.info("Embedded %d / %d texts", i + batch_size, len(texts))

    return all_embeddings


def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. Set it in the environment or .env file.")
    client = openai.OpenAI(api_key=settings.openai_api_key)
    result = _embed_with_retry(client, [text[:30000]])
    return result[0]


def _embed_with_retry(
    client: openai.OpenAI,
    texts: list[str],
    max_retries: int = 3,
) -> list[list[float]]:
    """Call OpenAI embeddings with exponential backoff."""
    for attempt in range(max_retries):
        try:
            response = client.embeddings.create(
                model=settings.embedding_model,
                input=texts,
                dimensions=settings.embedding_dimensions,
            )
            # OpenAI may return embeddings out of order; sort by index
            sorted_data = sorted(response.data, key=lambda x: x.index)
            return [item.embedding for item in sorted_data]
        except openai.RateLimitError:
            wait = 2 ** attempt
            logger.warning("Rate limited, waiting %ds (attempt %d)", wait, attempt + 1)
            time.sleep(wait)
        except openai.APIError as e:
            if attempt < max_retries - 1:
                wait = 2 ** attempt
                logger.warning("API error: %s, retrying in %ds", e, wait)
                time.sleep(wait)
            else:
                raise
    raise RuntimeError("Failed to get embeddings after retries")
