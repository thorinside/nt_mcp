"""Embedding via OpenAI-compatible API (works with OpenAI, LM Studio, etc.)."""

from __future__ import annotations

import logging
import time

import openai
import tiktoken

from nt_mcp.config import settings

logger = logging.getLogger(__name__)

_MAX_TOKENS_PER_INPUT = 8000
_ENCODING = None


def _get_encoding():
    """Lazily initialize the tokenizer."""
    global _ENCODING
    if _ENCODING is None:
        _ENCODING = tiktoken.get_encoding("cl100k_base")
    return _ENCODING


def _count_tokens(text: str) -> int:
    """Count tokens in a text using the cl100k_base encoding."""
    encoding = _get_encoding()
    return len(encoding.encode(text))


def _truncate_to_token_limit(text: str, max_tokens: int = _MAX_TOKENS_PER_INPUT) -> str:
    """Truncate text to fit within token limit."""
    if not text.strip():
        return " "

    tokens = _count_tokens(text)
    if tokens <= max_tokens:
        return text

    encoding = _get_encoding()
    token_list = encoding.encode(text)
    truncated_tokens = token_list[:max_tokens]
    return encoding.decode(truncated_tokens)


def _make_client() -> openai.OpenAI:
    """Create an OpenAI client, pointing at the configured base URL."""
    kwargs: dict = {}
    if settings.openai_base_url:
        kwargs["base_url"] = settings.openai_base_url
        # Local servers don't need a real key, but the SDK requires one
        kwargs["api_key"] = settings.openai_api_key or "local"
    else:
        if not settings.openai_api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set and no OPENAI_BASE_URL configured. "
                "Set OPENAI_API_KEY for OpenAI, or set OPENAI_BASE_URL for a local server."
            )
        kwargs["api_key"] = settings.openai_api_key
    return openai.OpenAI(**kwargs)


def get_embeddings(texts: list[str]) -> list[list[float]]:
    """Embed a list of texts. Handles batching and retries, respecting token limits."""
    if not texts:
        return []
    client = _make_client()
    all_embeddings: list[list[float]] = []

    # Truncate each text to individual token limit
    truncated_texts = [_truncate_to_token_limit(t) for t in texts]

    # Group into smart batches that respect 250k token limit per batch (conservative margin)
    batch_max_tokens = 250000
    current_batch: list[str] = []
    current_batch_tokens = 0
    embedding_index = 0

    for text in truncated_texts:
        text_tokens = _count_tokens(text)
        # If batch is non-empty and adding this text would exceed limit, flush current batch
        if current_batch and current_batch_tokens + text_tokens > batch_max_tokens:
            embeddings = _embed_with_retry(client, current_batch)
            all_embeddings.extend(embeddings)
            embedding_index += len(current_batch)
            logger.info("Embedded %d / %d texts", embedding_index, len(texts))
            current_batch = []
            current_batch_tokens = 0

        # If single text is too large, truncate more aggressively
        if text_tokens > batch_max_tokens:
            text = _truncate_to_token_limit(text, max_tokens=batch_max_tokens - 100)
            text_tokens = _count_tokens(text)

        current_batch.append(text)
        current_batch_tokens += text_tokens

    # Flush remaining batch
    if current_batch:
        embeddings = _embed_with_retry(client, current_batch)
        all_embeddings.extend(embeddings)
        embedding_index += len(current_batch)
        logger.info("Embedded %d / %d texts", embedding_index, len(texts))

    return all_embeddings


def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    client = _make_client()
    truncated = _truncate_to_token_limit(text)
    result = _embed_with_retry(client, [truncated])
    return result[0]


def _embed_with_retry(
    client: openai.OpenAI,
    texts: list[str],
    max_retries: int = 3,
) -> list[list[float]]:
    """Call embeddings API with exponential backoff."""
    for attempt in range(max_retries):
        try:
            kwargs: dict = {
                "model": settings.embedding_model,
                "input": texts,
            }
            # Only pass dimensions if explicitly configured (local models may not support it)
            if settings.embedding_dimensions > 0:
                kwargs["dimensions"] = settings.embedding_dimensions
            response = client.embeddings.create(**kwargs)
            # API may return embeddings out of order; sort by index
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
