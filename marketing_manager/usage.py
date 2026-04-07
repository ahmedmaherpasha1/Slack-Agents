"""API usage tracking and token counting for the Marketing Manager pipeline.

Tracks all API interactions across a pipeline run:
- Gemini LLM calls: token counts (input/output) via tiktoken estimation
- Tavily API calls: count, cache hits/misses, latency
- Scrape requests: count, success/failure, bytes fetched
- Per-agent breakdown of token usage

Usage data is saved to output/<session_id>/usage_report.json at the end
of each run and logged to pipeline.log throughout execution.
"""

import json
import logging
import os
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime

import tiktoken

from .settings import OUTPUT_DIR

logger = logging.getLogger(__name__)

# Use cl100k_base encoding (GPT-4/Gemini-compatible token estimation)
try:
    _encoding = tiktoken.get_encoding("cl100k_base")
except Exception:
    _encoding = None
    logger.warning("tiktoken encoding unavailable — token counts will be character-based estimates")


def count_tokens(text: str) -> int:
    """Count tokens in a string using tiktoken (cl100k_base)."""
    if not text:
        return 0
    if _encoding:
        return len(_encoding.encode(text))
    # Fallback: ~4 chars per token
    return len(text) // 4


@dataclass
class _AgentUsage:
    """Token and timing stats for a single agent."""
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    duration_s: float = 0.0
    tool_calls: int = 0


@dataclass
class _TavilyUsage:
    """Tavily API call stats."""
    total_calls: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    errors: int = 0
    total_latency_s: float = 0.0


@dataclass
class _ScrapeUsage:
    """Scrape tool stats."""
    total_calls: int = 0
    successes: int = 0
    errors: int = 0
    bytes_fetched: int = 0
    total_latency_s: float = 0.0


class UsageTracker:
    """Thread-safe usage tracker for a pipeline run."""

    def __init__(self):
        self._lock = threading.Lock()
        self._start_time = time.monotonic()
        self._agents: dict[str, _AgentUsage] = {}
        self._tavily = _TavilyUsage()
        self._scrape = _ScrapeUsage()
        self._gemini_calls = 0

    # -- Gemini / Agent tracking --

    def record_agent_output(self, agent_name: str, input_text: str, output_text: str, duration_s: float = 0.0):
        """Record token usage for an agent's LLM call."""
        input_tokens = count_tokens(input_text)
        output_tokens = count_tokens(output_text)
        with self._lock:
            if agent_name not in self._agents:
                self._agents[agent_name] = _AgentUsage()
            agent = self._agents[agent_name]
            agent.input_tokens += input_tokens
            agent.output_tokens += output_tokens
            agent.total_tokens += input_tokens + output_tokens
            agent.duration_s += duration_s
            self._gemini_calls += 1
        logger.info(
            "📊 Agent tokens — %s: input=%d, output=%d, total=%d",
            agent_name, input_tokens, output_tokens, input_tokens + output_tokens,
        )

    def record_tool_call(self, agent_name: str):
        """Increment tool call count for an agent."""
        with self._lock:
            if agent_name not in self._agents:
                self._agents[agent_name] = _AgentUsage()
            self._agents[agent_name].tool_calls += 1

    # -- Tavily tracking --

    def record_tavily_call(self, cache_hit: bool = False, error: bool = False, latency_s: float = 0.0):
        """Record a Tavily API call."""
        with self._lock:
            self._tavily.total_calls += 1
            if cache_hit:
                self._tavily.cache_hits += 1
            else:
                self._tavily.cache_misses += 1
            if error:
                self._tavily.errors += 1
            self._tavily.total_latency_s += latency_s

    # -- Scrape tracking --

    def record_scrape_call(self, success: bool = True, bytes_fetched: int = 0, latency_s: float = 0.0):
        """Record a scrape_page call."""
        with self._lock:
            self._scrape.total_calls += 1
            if success:
                self._scrape.successes += 1
                self._scrape.bytes_fetched += bytes_fetched
            else:
                self._scrape.errors += 1
            self._scrape.total_latency_s += latency_s

    # -- Reporting --

    def get_summary(self) -> dict:
        """Return full usage summary as a dict."""
        elapsed = round(time.monotonic() - self._start_time, 1)
        with self._lock:
            total_input = sum(a.input_tokens for a in self._agents.values())
            total_output = sum(a.output_tokens for a in self._agents.values())
            total_tool_calls = sum(a.tool_calls for a in self._agents.values())

            return {
                "pipeline": {
                    "elapsed_seconds": elapsed,
                    "timestamp": datetime.now().isoformat(),
                },
                "gemini": {
                    "total_calls": self._gemini_calls,
                    "total_input_tokens": total_input,
                    "total_output_tokens": total_output,
                    "total_tokens": total_input + total_output,
                    "total_tool_calls": total_tool_calls,
                },
                "agents": {
                    name: {
                        "input_tokens": a.input_tokens,
                        "output_tokens": a.output_tokens,
                        "total_tokens": a.total_tokens,
                        "duration_s": round(a.duration_s, 1),
                        "tool_calls": a.tool_calls,
                    }
                    for name, a in self._agents.items()
                },
                "tavily": {
                    "total_calls": self._tavily.total_calls,
                    "cache_hits": self._tavily.cache_hits,
                    "cache_misses": self._tavily.cache_misses,
                    "hit_rate": (
                        round(self._tavily.cache_hits / self._tavily.total_calls * 100, 1)
                        if self._tavily.total_calls > 0 else 0
                    ),
                    "errors": self._tavily.errors,
                    "total_latency_s": round(self._tavily.total_latency_s, 1),
                },
                "scrape": {
                    "total_calls": self._scrape.total_calls,
                    "successes": self._scrape.successes,
                    "errors": self._scrape.errors,
                    "bytes_fetched": self._scrape.bytes_fetched,
                    "total_latency_s": round(self._scrape.total_latency_s, 1),
                },
            }

    def save_report(self, session_id: str) -> str:
        """Save usage report to output/<session_id>/usage_report.json."""
        session_dir = os.path.join(OUTPUT_DIR, session_id)
        os.makedirs(session_dir, exist_ok=True)
        path = os.path.join(session_dir, "usage_report.json")

        summary = self.get_summary()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

        logger.info(
            "📊 Usage report saved: %s — Gemini: %d tokens (%d calls), "
            "Tavily: %d calls (%d cached), Scrape: %d calls",
            path,
            summary["gemini"]["total_tokens"],
            summary["gemini"]["total_calls"],
            summary["tavily"]["total_calls"],
            summary["tavily"]["cache_hits"],
            summary["scrape"]["total_calls"],
        )
        return path

    def log_summary(self):
        """Log a human-readable usage summary."""
        s = self.get_summary()
        logger.info(
            "\n"
            "╔══════════════════════════════════════════════╗\n"
            "║           PIPELINE USAGE REPORT             ║\n"
            "╠══════════════════════════════════════════════╣\n"
            "║ Duration:     %6.1fs                        ║\n"
            "║ Gemini calls: %6d                          ║\n"
            "║ Input tokens: %6d                          ║\n"
            "║ Output tokens:%6d                          ║\n"
            "║ Total tokens: %6d                          ║\n"
            "║ Tool calls:   %6d                          ║\n"
            "║ Tavily calls: %6d (cached: %d)             ║\n"
            "║ Scrape calls: %6d                          ║\n"
            "╚══════════════════════════════════════════════╝",
            s["pipeline"]["elapsed_seconds"],
            s["gemini"]["total_calls"],
            s["gemini"]["total_input_tokens"],
            s["gemini"]["total_output_tokens"],
            s["gemini"]["total_tokens"],
            s["gemini"]["total_tool_calls"],
            s["tavily"]["total_calls"], s["tavily"]["cache_hits"],
            s["scrape"]["total_calls"],
        )


# Singleton tracker — reset per session via reset_tracker()
_tracker: UsageTracker | None = None
_tracker_lock = threading.Lock()


def get_tracker() -> UsageTracker:
    """Get or create the global usage tracker."""
    global _tracker
    with _tracker_lock:
        if _tracker is None:
            _tracker = UsageTracker()
        return _tracker


def reset_tracker() -> UsageTracker:
    """Reset the global tracker (call at start of each pipeline run)."""
    global _tracker
    with _tracker_lock:
        _tracker = UsageTracker()
        return _tracker
