import hashlib
import json
import logging

from django.core.cache import cache

logger = logging.getLogger(__name__)

DEFAULT_TTL = 3600  # 1 hour


def _build_cache_key(*, messages: list[dict], model: str, temperature: float) -> str:
    """Generate a deterministic cache key from LLM request parameters."""
    payload = json.dumps({"messages": messages, "model": model, "temperature": temperature}, sort_keys=True)
    digest = hashlib.sha256(payload.encode()).hexdigest()
    return f"llm:response:{digest}"


def get_cached_response(*, messages: list[dict], model: str, temperature: float) -> dict | None:
    """Retrieve a cached LLM response if available.

    Returns:
        The cached response dict, or None on cache miss.
    """
    key = _build_cache_key(messages=messages, model=model, temperature=temperature)
    result = cache.get(key)
    if result is not None:
        logger.debug("Cache hit for key %s", key)
    else:
        logger.debug("Cache miss for key %s", key)
    return result


def set_cached_response(
    *,
    messages: list[dict],
    model: str,
    temperature: float,
    response: dict,
    ttl: int = DEFAULT_TTL,
) -> None:
    """Store an LLM response in the cache.

    Args:
        messages: The messages sent to the LLM.
        model: The model identifier.
        temperature: The temperature used.
        response: The response data to cache.
        ttl: Time-to-live in seconds.
    """
    key = _build_cache_key(messages=messages, model=model, temperature=temperature)
    cache.set(key, response, timeout=ttl)
    logger.debug("Cached response for key %s (ttl=%ds)", key, ttl)
