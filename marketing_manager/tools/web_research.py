"""Web research tools using Tavily AI search with retry logic and rate limiting."""

import logging
import os
import threading
import time

from tavily import TavilyClient

from ..settings import (
    TAVILY_MAX_RETRIES,
    TAVILY_RETRY_MAX_WAIT,
    TAVILY_RETRY_MIN_WAIT,
    TAVILY_RATE_LIMIT_DELAY,
)
from .cache import _cache_key, search_cache
from ..usage import get_tracker
from ..callbacks import _current_agent_var

logger = logging.getLogger(__name__)

# Rate limiting: serialize Tavily calls across parallel agents
_tavily_lock = threading.Lock()
_last_call_time = 0.0


def _track_tool_call() -> None:
    """Record a tool call for the currently executing agent."""
    agent = _current_agent_var.get("")
    if agent:
        get_tracker().record_tool_call(agent)


def _rate_limited_wait() -> None:
    """Enforce minimum delay between Tavily API calls."""
    global _last_call_time
    with _tavily_lock:
        elapsed = time.monotonic() - _last_call_time
        if elapsed < TAVILY_RATE_LIMIT_DELAY:
            time.sleep(TAVILY_RATE_LIMIT_DELAY - elapsed)
        _last_call_time = time.monotonic()


def _retry_with_backoff(func, *args, **kwargs):
    """Execute func with exponential backoff retries."""
    last_error = None
    for attempt in range(1, TAVILY_MAX_RETRIES + 1):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            last_error = e
            if attempt < TAVILY_MAX_RETRIES:
                wait = min(TAVILY_RETRY_MIN_WAIT * (2 ** (attempt - 1)), TAVILY_RETRY_MAX_WAIT)
                logger.warning(
                    "Tavily call failed (attempt %d/%d): %s — retrying in %.1fs",
                    attempt, TAVILY_MAX_RETRIES, e, wait,
                )
                time.sleep(wait)
            else:
                logger.error(
                    "Tavily call failed after %d attempts: %s", TAVILY_MAX_RETRIES, e,
                )
    raise last_error


def tavily_search(query: str, max_results: int = 5) -> dict:
    """Performs an AI-optimized web search using Tavily API.

    Includes automatic retries with exponential backoff, rate limiting to
    prevent quota exhaustion, and in-memory caching of duplicate queries.

    Args:
        query: The search query string. Be specific for best results.
        max_results: Maximum number of results to return (1-10, default 5).

    Returns:
        dict: Search results containing 'status' and 'results' (list of
              dicts with 'title', 'url', 'content', and 'score' fields),
              or 'status' and 'error_message' on failure.
    """
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key or api_key == "your_tavily_api_key_here":
        return {
            "status": "error",
            "error_message": "TAVILY_API_KEY not configured. Set it in your .env file.",
        }

    _track_tool_call()
    max_results = min(max_results, 10)
    ck = _cache_key(query, max_results, "search")
    cached = search_cache.get(ck)
    if cached is not None:
        logger.info("Cache hit (%s) for tavily_search: %s", search_cache.backend, query[:80])
        get_tracker().record_tavily_call(cache_hit=True)
        return cached

    t0 = time.monotonic()
    try:
        _rate_limited_wait()
        client = TavilyClient(api_key=api_key)
        response = _retry_with_backoff(
            client.search,
            query=query,
            max_results=max_results,
            search_depth="advanced",
            include_raw_content=False,
        )
        latency = time.monotonic() - t0
        results = [
            {
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", ""),
                "score": r.get("score", 0),
            }
            for r in response.get("results", [])
        ]
        result = {"status": "success", "results": results}
        search_cache.set(ck, result)
        get_tracker().record_tavily_call(cache_hit=False, latency_s=latency)
        logger.info("tavily_search OK: %s → %d results (%.1fs)", query[:80], len(results), latency)
        return result
    except Exception as e:
        latency = time.monotonic() - t0
        get_tracker().record_tavily_call(cache_hit=False, error=True, latency_s=latency)
        logger.error("tavily_search FAILED: %s — %s", query[:80], e)
        return {"status": "error", "error_message": f"Tavily search failed: {str(e)}"}


def tavily_search_with_context(query: str, max_results: int = 5) -> dict:
    """Performs a Tavily search and returns an AI-generated context summary.

    Includes automatic retries with exponential backoff, rate limiting, and caching.

    Args:
        query: The search query string.
        max_results: Maximum number of sources to consider (1-10, default 5).

    Returns:
        dict: Contains 'status' and 'context' (synthesized answer string),
              or 'status' and 'error_message' on failure.
    """
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key or api_key == "your_tavily_api_key_here":
        return {
            "status": "error",
            "error_message": "TAVILY_API_KEY not configured. Set it in your .env file.",
        }

    _track_tool_call()
    max_results = min(max_results, 10)
    ck = _cache_key(query, max_results, "context")
    cached = search_cache.get(ck)
    if cached is not None:
        logger.info("Cache hit (%s) for tavily_search_with_context: %s", search_cache.backend, query[:80])
        get_tracker().record_tavily_call(cache_hit=True)
        return cached

    t0 = time.monotonic()
    try:
        _rate_limited_wait()
        client = TavilyClient(api_key=api_key)
        context = _retry_with_backoff(
            client.get_search_context,
            query=query,
            max_results=max_results,
            search_depth="advanced",
        )
        latency = time.monotonic() - t0
        result = {"status": "success", "context": context}
        search_cache.set(ck, result)
        get_tracker().record_tavily_call(cache_hit=False, latency_s=latency)
        logger.info("tavily_search_with_context OK: %s (%.1fs)", query[:80], latency)
        return result
    except Exception as e:
        latency = time.monotonic() - t0
        get_tracker().record_tavily_call(cache_hit=False, error=True, latency_s=latency)
        logger.error("tavily_search_with_context FAILED: %s — %s", query[:80], e)
        return {
            "status": "error",
            "error_message": f"Tavily context search failed: {str(e)}",
        }
