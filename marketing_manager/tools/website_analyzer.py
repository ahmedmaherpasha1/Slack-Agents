"""Website analysis tool for extracting product context from a URL.

Allows users to provide a URL instead of manually describing their product.
The tool scrapes the page with crawl4ai, returns clean Markdown content for
the root orchestrator LLM to extract product_description and target_market,
and saves the scraped content as an artifact alongside all other agent outputs.
"""

import asyncio
import logging
import time

from google.adk.tools.tool_context import ToolContext

from ..usage import get_tracker
from ..callbacks import _current_agent_var, save_tool_artifact
from ..settings import SCRAPE_TIMEOUT, SCRAPE_MAX_CHARS
from .scraping import _get_crawler, _RUN_CONFIG, _rate_limited_wait

logger = logging.getLogger(__name__)

# Characters to return to the root LLM for product extraction.
# Enough to capture the full homepage content without blowing the context window.
_ANALYSIS_MAX_CHARS = min(SCRAPE_MAX_CHARS, 12_000)


async def analyze_website(url: str, tool_context: ToolContext) -> dict:
    """Scrapes a product website and extracts its content for product context analysis.

    Use this tool when the user provides a URL instead of (or in addition to)
    a product description. The returned content contains the website's text in
    clean Markdown format — read it to identify the product's purpose, value
    proposition, and target audience, then present a summary to the user for
    confirmation before starting the pipeline.

    The scraped content is automatically saved as an artifact file
    (00_website_analysis.md) alongside all other pipeline artifacts.

    Args:
        url: The full URL of the product or company website
             (must start with http:// or https://).

    Returns:
        dict: On success — 'status', 'url', 'title', 'content' (Markdown),
              and 'content_length'.
              On failure — 'status' and 'error_message'.
    """
    if not url.startswith(("http://", "https://")):
        return {
            "status": "error",
            "error_message": (
                f"Invalid URL: {url!r}. Must start with http:// or https://. "
                "Please provide the full URL including the protocol."
            ),
        }

    agent = _current_agent_var.get("")
    if agent:
        get_tracker().record_tool_call(agent)

    _rate_limited_wait()
    t0 = time.monotonic()

    try:
        crawler = await _get_crawler()
        result = await asyncio.wait_for(
            crawler.arun(url=url, config=_RUN_CONFIG),
            timeout=SCRAPE_TIMEOUT,
        )

        if not result.success:
            latency = time.monotonic() - t0
            get_tracker().record_scrape_call(success=False, latency_s=latency)
            logger.warning("analyze_website failed for %s: %s", url, result.error_message)
            return {
                "status": "error",
                "error_message": (
                    f"Could not fetch {url}: {result.error_message}. "
                    "Please check the URL is correct and publicly accessible."
                ),
            }

        content = ""
        if result.markdown:
            content = result.markdown.fit_markdown or result.markdown.raw_markdown or ""

        if len(content) > _ANALYSIS_MAX_CHARS:
            content = content[:_ANALYSIS_MAX_CHARS] + "\n\n[... content truncated for analysis ...]"

        title = result.metadata.get("title", "") if result.metadata else ""
        latency = time.monotonic() - t0
        get_tracker().record_scrape_call(success=True, bytes_fetched=len(content), latency_s=latency)
        logger.info("analyze_website OK: %s — %d chars in %.1fs", url, len(content), latency)

        # Build a structured artifact with metadata header + scraped content
        artifact_md = (
            f"## Source\n\n"
            f"- **URL:** {url}\n"
            f"- **Page Title:** {title or '(not found)'}\n"
            f"- **Content Length:** {len(content):,} characters\n"
            f"- **Scrape Duration:** {latency:.1f}s\n\n"
            f"---\n\n"
            f"## Scraped Content\n\n"
            f"{content}"
        )

        # Persist to session state and save artifact file
        session_id = tool_context.session.id if tool_context.session else "default"
        tool_context.state["website_analysis"] = artifact_md
        save_tool_artifact(
            output_key="website_analysis",
            content=artifact_md,
            session_id=session_id,
            tool_name="Website Analysis",
        )

        return {
            "status": "success",
            "url": url,
            "title": title,
            "content": content,
            "content_length": len(content),
        }

    except asyncio.TimeoutError:
        latency = time.monotonic() - t0
        get_tracker().record_scrape_call(success=False, latency_s=latency)
        return {
            "status": "error",
            "error_message": (
                f"The website {url} took too long to load. "
                "Please try again or describe your product manually."
            ),
        }
    except Exception as e:
        latency = time.monotonic() - t0
        get_tracker().record_scrape_call(success=False, latency_s=latency)
        logger.error("analyze_website error for %s: %s", url, e)
        return {
            "status": "error",
            "error_message": f"Failed to analyze {url}: {e}",
        }

    """Scrapes a product website and extracts its content for product context analysis.

    Use this tool when the user provides a URL instead of (or in addition to)
    a product description. The returned content contains the website's text in
    clean Markdown format — read it to identify the product's purpose, value
    proposition, and target audience, then present a summary to the user for
    confirmation before starting the pipeline.

    Args:
        url: The full URL of the product or company website
             (must start with http:// or https://).

    Returns:
        dict: On success — 'status', 'url', 'title', 'content' (Markdown),
              and 'content_length'.
              On failure — 'status' and 'error_message'.
    """
    if not url.startswith(("http://", "https://")):
        return {
            "status": "error",
            "error_message": (
                f"Invalid URL: {url!r}. Must start with http:// or https://. "
                "Please provide the full URL including the protocol."
            ),
        }

    agent = _current_agent_var.get("")
    if agent:
        get_tracker().record_tool_call(agent)

    _rate_limited_wait()
    t0 = time.monotonic()

    try:
        crawler = await _get_crawler()
        result = await asyncio.wait_for(
            crawler.arun(url=url, config=_RUN_CONFIG),
            timeout=SCRAPE_TIMEOUT,
        )

        if not result.success:
            latency = time.monotonic() - t0
            get_tracker().record_scrape_call(success=False, latency_s=latency)
            logger.warning("analyze_website failed for %s: %s", url, result.error_message)
            return {
                "status": "error",
                "error_message": (
                    f"Could not fetch {url}: {result.error_message}. "
                    "Please check the URL is correct and publicly accessible."
                ),
            }

        content = ""
        if result.markdown:
            content = result.markdown.fit_markdown or result.markdown.raw_markdown or ""

        if len(content) > _ANALYSIS_MAX_CHARS:
            content = content[:_ANALYSIS_MAX_CHARS] + "\n\n[... content truncated for analysis ...]"

        title = result.metadata.get("title", "") if result.metadata else ""
        latency = time.monotonic() - t0
        get_tracker().record_scrape_call(success=True, bytes_fetched=len(content), latency_s=latency)
        logger.info("analyze_website OK: %s — %d chars in %.1fs", url, len(content), latency)

        return {
            "status": "success",
            "url": url,
            "title": title,
            "content": content,
            "content_length": len(content),
        }

    except asyncio.TimeoutError:
        latency = time.monotonic() - t0
        get_tracker().record_scrape_call(success=False, latency_s=latency)
        return {
            "status": "error",
            "error_message": (
                f"The website {url} took too long to load. "
                "Please try again or describe your product manually."
            ),
        }
    except Exception as e:
        latency = time.monotonic() - t0
        get_tracker().record_scrape_call(success=False, latency_s=latency)
        logger.error("analyze_website error for %s: %s", url, e)
        return {
            "status": "error",
            "error_message": f"Failed to analyze {url}: {e}",
        }
