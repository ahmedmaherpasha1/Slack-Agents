"""Web scraping tool using crawl4ai for LLM-ready Markdown extraction.

Uses a persistent AsyncWebCrawler browser pool shared across all scrape_page
calls within a process, avoiding the cost of launching a new browser per call.
Includes retry logic with exponential backoff and a rate limiter to prevent
parallel agents from overwhelming the browser pool.
"""

import asyncio
import logging
import threading
import time

from crawl4ai import AsyncWebCrawler, CacheMode
from crawl4ai.async_configs import BrowserConfig, CrawlerRunConfig
from crawl4ai.content_filter_strategy import PruningContentFilter
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

from ..settings import (
    SCRAPE_CONTENT_THRESHOLD,
    SCRAPE_MAX_CHARS,
    SCRAPE_MAX_RETRIES,
    SCRAPE_RATE_LIMIT_DELAY,
    SCRAPE_TIMEOUT,
)
from ..usage import get_tracker
from ..callbacks import _current_agent_var

logger = logging.getLogger(__name__)

# Rate limiting — serialise scrape calls to prevent concurrent browser overload
_scrape_lock = threading.Lock()
_last_scrape_time = 0.0

# Persistent crawler — created once and reused across all scrape_page calls.
# Lazily initialised on first use inside the running asyncio event loop.
_crawler: AsyncWebCrawler | None = None
_crawler_lock = asyncio.Lock()

_BROWSER_CONFIG = BrowserConfig(headless=True, verbose=False)


def _build_run_config() -> CrawlerRunConfig:
    """Build run config from current settings (called at startup and on settings reload)."""
    return CrawlerRunConfig(
        cache_mode=CacheMode.ENABLED,
        word_count_threshold=10,
        remove_overlay_elements=True,
        process_iframes=False,
        markdown_generator=DefaultMarkdownGenerator(
            content_filter=PruningContentFilter(threshold=SCRAPE_CONTENT_THRESHOLD),
            options={"ignore_links": False},
        ),
    )


_RUN_CONFIG = _build_run_config()


def _rate_limited_wait() -> None:
    """Enforce minimum delay between scrape calls (thread-safe)."""
    global _last_scrape_time
    with _scrape_lock:
        elapsed = time.monotonic() - _last_scrape_time
        if elapsed < SCRAPE_RATE_LIMIT_DELAY:
            time.sleep(SCRAPE_RATE_LIMIT_DELAY - elapsed)
        _last_scrape_time = time.monotonic()


def _track_tool_call() -> None:
    agent = _current_agent_var.get("")
    if agent:
        get_tracker().record_tool_call(agent)


async def _get_crawler() -> AsyncWebCrawler:
    """Return the shared crawler, creating and starting it on first use."""
    global _crawler
    async with _crawler_lock:
        if _crawler is None:
            _crawler = AsyncWebCrawler(config=_BROWSER_CONFIG)
            await _crawler.start()
            logger.info("crawl4ai: persistent browser started")
    return _crawler


async def scrape_page(url: str) -> dict:
    """Fetches a web page and returns its content as clean LLM-ready Markdown.

    Uses a persistent headless Chromium browser shared across all agents.
    Handles JavaScript-rendered pages, anti-bot measures, and caches results
    to avoid redundant fetches. Retries transient failures automatically.

    Args:
        url: The full URL of the page to scrape (must start with http:// or https://).

    Returns:
        dict: Contains 'status', 'url', 'title', and 'content' (Markdown text),
              or 'status' and 'error_message' on failure.
    """
    if not url.startswith(("http://", "https://")):
        return {
            "status": "error",
            "error_message": f"Invalid URL: {url}. Must start with http:// or https://",
        }

    _track_tool_call()
    _rate_limited_wait()
    t0 = time.monotonic()
    last_error: str = ""

    for attempt in range(1, SCRAPE_MAX_RETRIES + 1):
        try:
            crawler = await _get_crawler()
            result = await asyncio.wait_for(
                crawler.arun(url=url, config=_RUN_CONFIG),
                timeout=SCRAPE_TIMEOUT,
            )

            if not result.success:
                last_error = f"crawl4ai failed: {result.error_message}"
                if attempt < SCRAPE_MAX_RETRIES:
                    wait = 2 ** (attempt - 1)
                    logger.warning("scrape_page attempt %d failed (%s) — retry in %ds", attempt, last_error, wait)
                    await asyncio.sleep(wait)
                continue

            # Prefer fit_markdown; fall back to raw_markdown if pruning removed everything
            content = ""
            if result.markdown:
                content = result.markdown.fit_markdown or result.markdown.raw_markdown or ""

            if len(content) > SCRAPE_MAX_CHARS:
                content = content[:SCRAPE_MAX_CHARS] + "\n\n[... content truncated ...]"

            title = result.metadata.get("title", "") if result.metadata else ""
            latency = time.monotonic() - t0
            get_tracker().record_scrape_call(success=True, bytes_fetched=len(content), latency_s=latency)
            logger.info("scrape_page OK: %s (%d chars, %.1fs, attempt %d)", url, len(content), latency, attempt)
            return {"status": "success", "url": url, "title": title, "content": content}

        except asyncio.TimeoutError:
            last_error = f"Request timed out for {url}"
            if attempt < SCRAPE_MAX_RETRIES:
                logger.warning("scrape_page timeout on attempt %d — retrying", attempt)
                await asyncio.sleep(2 ** (attempt - 1))
        except Exception as e:
            last_error = f"Failed to scrape {url}: {e}"
            if attempt < SCRAPE_MAX_RETRIES:
                logger.warning("scrape_page error on attempt %d: %s — retrying", attempt, e)
                await asyncio.sleep(2 ** (attempt - 1))

    latency = time.monotonic() - t0
    get_tracker().record_scrape_call(success=False, latency_s=latency)
    logger.error("scrape_page FAILED after %d attempts: %s", SCRAPE_MAX_RETRIES, last_error)
    return {"status": "error", "error_message": last_error}

