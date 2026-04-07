"""Shared settings and constants for the Marketing Manager agent framework.

All settings can be overridden via environment variables. This keeps the
codebase configurable without code changes for different deployments.
"""

import os


def _env_int(name: str, default: int) -> int:
    """Parse an integer env var with a clear error message on invalid input."""
    val = os.getenv(name)
    if val is None:
        return default
    try:
        return int(val)
    except ValueError:
        raise ValueError(
            f"Environment variable {name}={val!r} is not a valid integer. "
            f"Expected a whole number (e.g. {default})."
        )


def _env_float(name: str, default: float) -> float:
    """Parse a float env var with a clear error message on invalid input."""
    val = os.getenv(name)
    if val is None:
        return default
    try:
        return float(val)
    except ValueError:
        raise ValueError(
            f"Environment variable {name}={val!r} is not a valid number. "
            f"Expected a decimal number (e.g. {default})."
        )


# Model configuration — override with env vars for A/B testing or fallback
ORCHESTRATOR_MODEL = os.getenv("MM_ORCHESTRATOR_MODEL", "gemini-2.5-pro")
SUB_AGENT_MODEL = os.getenv("MM_SUB_AGENT_MODEL", "gemini-2.5-flash")

# Application metadata
APP_NAME = "marketing_manager"

# Output configuration
OUTPUT_DIR = os.getenv(
    "MM_OUTPUT_DIR",
    os.path.join(os.path.dirname(__file__), "output"),
)

# Tavily API settings
TAVILY_MAX_RETRIES = _env_int("MM_TAVILY_MAX_RETRIES", 3)
TAVILY_RETRY_MIN_WAIT = _env_float("MM_TAVILY_RETRY_MIN_WAIT", 2.0)
TAVILY_RETRY_MAX_WAIT = _env_float("MM_TAVILY_RETRY_MAX_WAIT", 10.0)
TAVILY_RATE_LIMIT_DELAY = _env_float("MM_TAVILY_RATE_LIMIT_DELAY", 0.3)

# Scraping settings
SCRAPE_TIMEOUT = _env_int("MM_SCRAPE_TIMEOUT", 30)
SCRAPE_MAX_CHARS = _env_int("MM_SCRAPE_MAX_CHARS", 8000)
SCRAPE_MAX_RETRIES = _env_int("MM_SCRAPE_MAX_RETRIES", 2)
SCRAPE_RATE_LIMIT_DELAY = _env_float("MM_SCRAPE_RATE_LIMIT_DELAY", 0.5)
SCRAPE_CONTENT_THRESHOLD = _env_float("MM_SCRAPE_CONTENT_THRESHOLD", 0.4)

# Cache settings — set REDIS_URL to enable Redis caching, otherwise falls back to in-memory
REDIS_URL = os.getenv("REDIS_URL", "")  # e.g. "redis://localhost:6379/0"
CACHE_TTL_SECONDS = _env_int("MM_CACHE_TTL_SECONDS", 3600)

# Tool call budget per agent — caps the number of searches/scrapes each agent
# makes to control latency and token usage. Raise for richer output, lower for speed.
# Applied as: total budget for Phase 0 discovery, and per-competitor for Phase 1 agents.
AGENT_MAX_SEARCHES = _env_int("MM_AGENT_MAX_SEARCHES", 8)
AGENT_MAX_SCRAPES = _env_int("MM_AGENT_MAX_SCRAPES", 3)

# Content pipeline settings
CONTENT_POST_COUNT = _env_int("MM_CONTENT_POST_COUNT", 21)
CONTENT_CALENDAR_WEEKS = _env_int("MM_CONTENT_CALENDAR_WEEKS", 3)

