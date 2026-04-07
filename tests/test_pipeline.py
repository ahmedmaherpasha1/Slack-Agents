"""Unit tests for the Marketing Manager pipeline tools, callbacks, and utilities."""

import asyncio
import csv
import json
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers: mock objects that mimic ADK's ToolContext and CallbackContext
# ---------------------------------------------------------------------------

def _make_tool_context(state: dict | None = None, session_id: str = "test-session"):
    """Creates a mock ToolContext with a state dict and session."""
    ctx = MagicMock()
    ctx.state = state if state is not None else {}
    ctx.session = SimpleNamespace(id=session_id)
    return ctx


def _make_callback_context(
    agent_name: str = "TestAgent",
    state: dict | None = None,
    session_id: str = "test-session",
):
    """Creates a mock CallbackContext."""
    ctx = MagicMock()
    ctx.agent_name = agent_name
    ctx.state = state if state is not None else {}
    ctx.session = SimpleNamespace(id=session_id)
    return ctx


# ===========================================================================
# Tests: Input Validation (context_tools.py)
# ===========================================================================

class TestPrepareAnalysis:
    """Tests for the prepare_analysis tool's input validation."""

    def test_valid_input_stores_state(self):
        from marketing_manager.tools.context_tools import prepare_analysis

        ctx = _make_tool_context()
        result = prepare_analysis(
            product_description="An AI-powered scheduling tool for agencies",
            competitors="Calendly, Chili Piper",
            target_market="Marketing agencies",
            launch_timeline="Next month",
            tool_context=ctx,
        )
        assert result["status"] == "success"
        assert ctx.state["product_description"] == "An AI-powered scheduling tool for agencies"
        assert ctx.state["competitors"] == "Calendly, Chili Piper"

    def test_empty_product_description_rejected(self):
        from marketing_manager.tools.context_tools import prepare_analysis

        ctx = _make_tool_context()
        result = prepare_analysis(
            product_description="",
            competitors="Calendly",
            target_market="Agencies",
            launch_timeline="Q2",
            tool_context=ctx,
        )
        assert result["status"] == "validation_error"
        assert any("Product description" in e for e in result["errors"])

    def test_short_product_description_rejected(self):
        from marketing_manager.tools.context_tools import prepare_analysis

        ctx = _make_tool_context()
        result = prepare_analysis(
            product_description="AI tool",
            competitors="Calendly",
            target_market="Agencies",
            launch_timeline="Q2",
            tool_context=ctx,
        )
        assert result["status"] == "validation_error"

    def test_empty_competitors_allowed_for_autodiscovery(self):
        """Empty competitors is now valid — the discovery agent will find them automatically."""
        from marketing_manager.tools.context_tools import prepare_analysis

        ctx = _make_tool_context()
        result = prepare_analysis(
            product_description="A long enough product description here",
            competitors="",
            target_market="Agencies",
            launch_timeline="Q2",
            tool_context=ctx,
        )
        assert result["status"] == "success"
        # competitors key must NOT be pre-set; the discovery agent will populate it
        assert "competitors" not in ctx.state

    def test_duplicate_competitors_deduplicated(self):
        from marketing_manager.tools.context_tools import prepare_analysis

        ctx = _make_tool_context()
        result = prepare_analysis(
            product_description="An AI-powered scheduling tool for agencies",
            competitors="Calendly, Calendly, Chili Piper",
            target_market="Marketing agencies",
            launch_timeline="Next month",
            tool_context=ctx,
        )
        assert result["status"] == "success"
        assert ctx.state["competitors"] == "Calendly, Chili Piper"

    def test_empty_target_market_rejected(self):
        from marketing_manager.tools.context_tools import prepare_analysis

        ctx = _make_tool_context()
        result = prepare_analysis(
            product_description="A long enough product description here",
            competitors="Calendly",
            target_market="",
            launch_timeline="Q2",
            tool_context=ctx,
        )
        assert result["status"] == "validation_error"
        assert any("target market" in e.lower() for e in result["errors"])

    def test_empty_timeline_rejected(self):
        from marketing_manager.tools.context_tools import prepare_analysis

        ctx = _make_tool_context()
        result = prepare_analysis(
            product_description="A long enough product description here",
            competitors="Calendly",
            target_market="Agencies",
            launch_timeline="",
            tool_context=ctx,
        )
        assert result["status"] == "validation_error"
        assert any("timeline" in e.lower() for e in result["errors"])

    def test_multiple_errors_collected(self):
        from marketing_manager.tools.context_tools import prepare_analysis

        ctx = _make_tool_context()
        result = prepare_analysis(
            product_description="",
            competitors="",
            target_market="",
            launch_timeline="",
            tool_context=ctx,
        )
        assert result["status"] == "validation_error"
        # product_description, target_market, launch_timeline — competitors is optional
        assert len(result["errors"]) == 3

    def test_whitespace_only_input_rejected(self):
        from marketing_manager.tools.context_tools import prepare_analysis

        ctx = _make_tool_context()
        result = prepare_analysis(
            product_description="   ",
            competitors="  , ,  ",
            target_market="   ",
            launch_timeline="   ",
            tool_context=ctx,
        )
        assert result["status"] == "validation_error"



# ===========================================================================
# Tests: store_competitors tool (context_tools.py)
# ===========================================================================

class TestStoreCompetitors:
    """Tests for the store_competitors tool."""

    def test_happy_path_stores_list(self):
        from marketing_manager.tools.context_tools import store_competitors

        ctx = _make_tool_context()
        result = store_competitors(
            competitor_names="Calendly, Chili Piper, HubSpot",
            tool_context=ctx,
        )
        assert result["status"] == "success"
        assert ctx.state["competitors"] == "Calendly, Chili Piper, HubSpot"
        assert "3" in result["message"]

    def test_empty_string_returns_error(self):
        from marketing_manager.tools.context_tools import store_competitors

        ctx = _make_tool_context()
        result = store_competitors(competitor_names="", tool_context=ctx)
        assert result["status"] == "error"
        assert "competitors" not in ctx.state

    def test_deduplication(self):
        from marketing_manager.tools.context_tools import store_competitors

        ctx = _make_tool_context()
        result = store_competitors(
            competitor_names="Calendly, Calendly, Chili Piper",
            tool_context=ctx,
        )
        assert result["status"] == "success"
        stored = ctx.state["competitors"]
        # Calendly should appear only once
        assert stored.count("Calendly") == 1
        assert "Chili Piper" in stored

    def test_overwrites_existing_competitors(self):
        from marketing_manager.tools.context_tools import store_competitors

        ctx = _make_tool_context(state={"competitors": "OldCompetitor"})
        result = store_competitors(
            competitor_names="NewCompetitor A, NewCompetitor B",
            tool_context=ctx,
        )
        assert result["status"] == "success"
        assert "OldCompetitor" not in ctx.state["competitors"]
        assert "NewCompetitor A" in ctx.state["competitors"]

    def test_whitespace_entries_stripped(self):
        from marketing_manager.tools.context_tools import store_competitors

        ctx = _make_tool_context()
        result = store_competitors(
            competitor_names="  Calendly  ,  , Chili Piper",
            tool_context=ctx,
        )
        assert result["status"] == "success"
        assert ctx.state["competitors"] == "Calendly, Chili Piper"


# ===========================================================================
# Tests: Retry Logic & Caching (web_research.py)
# ===========================================================================

class TestTavilyRetryAndCache:
    """Tests for retry, rate limiting, and caching in web_research."""

    @patch.dict(os.environ, {"TAVILY_API_KEY": ""})
    def test_missing_api_key_returns_error(self):
        from marketing_manager.tools.web_research import tavily_search

        result = tavily_search("test query")
        assert result["status"] == "error"
        assert "TAVILY_API_KEY" in result["error_message"]

    @patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"})
    @patch("marketing_manager.tools.web_research.TavilyClient")
    def test_successful_search_returns_results(self, mock_client_cls):
        from marketing_manager.tools.web_research import tavily_search, search_cache

        mock_client = MagicMock()
        mock_client.search.return_value = {
            "results": [
                {"title": "Result 1", "url": "https://example.com", "content": "Content", "score": 0.9}
            ]
        }
        mock_client_cls.return_value = mock_client

        search_cache.clear()

        result = tavily_search("test successful query unique789")
        assert result["status"] == "success"
        assert len(result["results"]) == 1
        assert result["results"][0]["title"] == "Result 1"

    @patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"})
    @patch("marketing_manager.tools.web_research.TavilyClient")
    def test_retry_on_failure_then_success(self, mock_client_cls):
        from marketing_manager.tools.web_research import tavily_search, search_cache

        mock_client = MagicMock()
        mock_client.search.side_effect = [
            Exception("Rate limited"),
            Exception("Timeout"),
            {"results": [{"title": "OK", "url": "u", "content": "c", "score": 1}]},
        ]
        mock_client_cls.return_value = mock_client

        search_cache.clear()

        with patch("marketing_manager.tools.web_research.TAVILY_MAX_RETRIES", 3), \
             patch("marketing_manager.tools.web_research.TAVILY_RETRY_MIN_WAIT", 0.01), \
             patch("marketing_manager.tools.web_research.TAVILY_RATE_LIMIT_DELAY", 0):
            result = tavily_search("retry test query unique123")

        assert result["status"] == "success"
        assert mock_client.search.call_count == 3

    @patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"})
    @patch("marketing_manager.tools.web_research.TavilyClient")
    def test_all_retries_exhausted_returns_error(self, mock_client_cls):
        from marketing_manager.tools.web_research import tavily_search, search_cache

        mock_client = MagicMock()
        mock_client.search.side_effect = Exception("Permanent failure")
        mock_client_cls.return_value = mock_client

        search_cache.clear()

        with patch("marketing_manager.tools.web_research.TAVILY_MAX_RETRIES", 2), \
             patch("marketing_manager.tools.web_research.TAVILY_RETRY_MIN_WAIT", 0.01), \
             patch("marketing_manager.tools.web_research.TAVILY_RATE_LIMIT_DELAY", 0):
            result = tavily_search("exhausted retries query unique456")

        assert result["status"] == "error"
        assert "Permanent failure" in result["error_message"]
        assert mock_client.search.call_count == 2

    @patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"})
    @patch("marketing_manager.tools.web_research.TavilyClient")
    def test_cache_hit_skips_api_call(self, mock_client_cls):
        from marketing_manager.tools.web_research import tavily_search, search_cache
        from marketing_manager.tools.cache import _cache_key

        search_cache.clear()

        ck = _cache_key("cached query", 5, "search")
        search_cache.set(ck, {"status": "success", "results": [{"title": "Cached"}]})

        result = tavily_search("cached query", max_results=5)
        assert result["status"] == "success"
        assert result["results"][0]["title"] == "Cached"
        mock_client_cls.assert_not_called()


# ===========================================================================
# Tests: Callbacks (callbacks.py)
# ===========================================================================

class TestCallbacks:
    """Tests for ensure_state_defaults and save_agent_artifact."""

    def test_ensure_state_defaults_fills_missing_keys(self):
        from marketing_manager.callbacks import ensure_state_defaults, STATE_DEFAULTS

        ctx = _make_callback_context(state={})
        result = ensure_state_defaults(ctx)
        assert result is None
        for key in STATE_DEFAULTS:
            assert key in ctx.state

    def test_ensure_state_defaults_preserves_existing(self):
        from marketing_manager.callbacks import ensure_state_defaults

        ctx = _make_callback_context(state={"product_description": "My Product"})
        ensure_state_defaults(ctx)
        assert ctx.state["product_description"] == "My Product"

    def test_save_artifact_writes_file(self):
        from marketing_manager.callbacks import save_agent_artifact, _agent_start_times
        import time

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("marketing_manager.callbacks.OUTPUT_DIR", tmpdir):
                ctx = _make_callback_context(
                    agent_name="CompetitorResearchAgent",
                    state={"competitor_research": "## Competitor A\nDetailed analysis..."},
                    session_id="test-artifact",
                )
                _agent_start_times["CompetitorResearchAgent"] = time.monotonic() - 5.0
                save_agent_artifact(ctx)

                artifact_path = os.path.join(tmpdir, "test-artifact", "artifacts", "02_competitor_research.md")
                assert os.path.exists(artifact_path)
                content = open(artifact_path).read()
                assert "Competitor A" in content
                assert "Phase 1" in content
                assert "Execution Time:" in content

    def test_save_artifact_skips_default_content(self):
        from marketing_manager.callbacks import save_agent_artifact

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("marketing_manager.callbacks.OUTPUT_DIR", tmpdir):
                ctx = _make_callback_context(
                    agent_name="CompetitorResearchAgent",
                    state={"competitor_research": "No competitor research data was gathered."},
                    session_id="test-skip",
                )
                save_agent_artifact(ctx)
                artifacts_dir = os.path.join(tmpdir, "test-skip", "artifacts")
                assert not os.path.exists(artifacts_dir) or not os.listdir(artifacts_dir)

    def test_save_artifact_handles_write_failure_gracefully(self):
        from marketing_manager.callbacks import save_agent_artifact, _agent_start_times
        import time

        with patch("marketing_manager.callbacks.OUTPUT_DIR", "/nonexistent/path/that/fails"):
            ctx = _make_callback_context(
                agent_name="CompetitorResearchAgent",
                state={"competitor_research": "Real analysis content here"},
                session_id="test-fail",
            )
            _agent_start_times["CompetitorResearchAgent"] = time.monotonic()
            result = save_agent_artifact(ctx)
            assert result is None


# ===========================================================================
# Tests: Output Formatter (output_formatter.py)
# ===========================================================================

class TestOutputFormatter:
    """Tests for compile_and_save_reports and _parse_sections."""

    def test_parse_sections_splits_headings(self):
        from marketing_manager.tools.output_formatter import _parse_sections

        md = "## Section 1\nContent 1\n\n## Section 2\nContent 2"
        sections = _parse_sections(md)
        assert "Section 1" in sections
        assert "Section 2" in sections
        assert "Content 1" in sections["Section 1"]

    def test_parse_sections_empty_input(self):
        from marketing_manager.tools.output_formatter import _parse_sections

        sections = _parse_sections("")
        assert isinstance(sections, dict)

    def test_compile_reports_creates_structured_json(self):
        from marketing_manager.tools.output_formatter import compile_and_save_reports

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("marketing_manager.tools.output_formatter.OUTPUT_DIR", tmpdir):
                ctx = _make_tool_context(
                    state={
                        "product_description": "AI Scheduling Tool",
                        "competitors": "Calendly, Chili Piper",
                        "target_market": "Marketing agencies",
                        "launch_timeline": "Next month",
                        "competitive_analysis": "## Market Map\nData here\n## SWOT\nStrengths...",
                        "gtm_strategy": "## ICP\nAgency owners\n## Positioning\nStatement...",
                        "campaign_plan": "## SMART Objectives\nGenerate 500 leads",
                    },
                    session_id="test-compile",
                )
                result = compile_and_save_reports(
                    executive_summary="This is the executive summary.",
                    tool_context=ctx,
                )

                assert result["status"] == "success"
                assert os.path.exists(result["markdown_path"])
                assert os.path.exists(result["json_path"])

                with open(result["json_path"]) as f:
                    data = json.load(f)
                assert isinstance(data["competitive_analysis"], dict)
                assert "sections" in data["competitive_analysis"]
                assert "Market Map" in data["competitive_analysis"]["sections"]

                session_dir = os.path.dirname(result["markdown_path"])
                assert os.path.exists(os.path.join(session_dir, "run_history.log"))


# ===========================================================================
# Tests: Settings (settings.py)
# ===========================================================================

class TestSettings:
    """Tests for configuration via environment variables."""

    @patch.dict(os.environ, {"MM_ORCHESTRATOR_MODEL": "gemini-2.0-flash"})
    def test_model_override_via_env(self):
        import importlib
        import marketing_manager.settings as settings_mod
        importlib.reload(settings_mod)
        assert settings_mod.ORCHESTRATOR_MODEL == "gemini-2.0-flash"
        os.environ.pop("MM_ORCHESTRATOR_MODEL", None)
        importlib.reload(settings_mod)

    @patch.dict(os.environ, {"MM_TAVILY_MAX_RETRIES": "5"})
    def test_retry_config_override(self):
        import importlib
        import marketing_manager.settings as settings_mod
        importlib.reload(settings_mod)
        assert settings_mod.TAVILY_MAX_RETRIES == 5
        os.environ.pop("MM_TAVILY_MAX_RETRIES", None)
        importlib.reload(settings_mod)


# ===========================================================================
# Tests: Cache (cache.py)
# ===========================================================================

class TestCache:
    """Tests for the cache abstraction layer."""

    def test_in_memory_cache_get_set(self):
        from marketing_manager.tools.cache import _InMemoryCache

        cache = _InMemoryCache()
        assert cache.get("missing") is None
        cache.set("key1", {"data": "value"})
        assert cache.get("key1") == {"data": "value"}
        assert cache.backend == "in-memory"

    def test_in_memory_cache_clear(self):
        from marketing_manager.tools.cache import _InMemoryCache

        cache = _InMemoryCache()
        cache.set("a", {"x": 1})
        cache.set("b", {"x": 2})
        cache.clear()
        assert cache.get("a") is None
        assert cache.get("b") is None

    def test_cache_key_deterministic(self):
        from marketing_manager.tools.cache import _cache_key

        k1 = _cache_key("test query", 5, "search")
        k2 = _cache_key("test query", 5, "search")
        k3 = _cache_key("test query", 5, "context")
        assert k1 == k2
        assert k1 != k3

    def test_cache_key_case_insensitive(self):
        from marketing_manager.tools.cache import _cache_key

        k1 = _cache_key("Test Query", 5, "search")
        k2 = _cache_key("test query", 5, "search")
        assert k1 == k2

    def test_fallback_to_memory_without_redis(self):
        from marketing_manager.tools.cache import search_cache
        assert search_cache.backend == "in-memory"


# ===========================================================================
# Tests: Scraping (scraping.py)
# ===========================================================================

class TestScraping:
    """Tests for the scrape_page tool."""

    def test_invalid_url_rejected(self):
        from marketing_manager.tools.scraping import scrape_page

        result = asyncio.run(scrape_page("not-a-url"))
        assert result["status"] == "error"
        assert "Invalid URL" in result["error_message"]

    @patch("marketing_manager.tools.scraping.AsyncWebCrawler")
    def test_timeout_returns_error(self, mock_crawler_cls):
        from marketing_manager.tools.scraping import scrape_page

        async def fake_arun(*args, **kwargs):
            raise asyncio.TimeoutError()

        mock_instance = AsyncMock()
        mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_instance.__aexit__ = AsyncMock(return_value=False)
        mock_instance.arun = fake_arun
        mock_crawler_cls.return_value = mock_instance

        result = asyncio.run(scrape_page("https://example.com/timeout"))
        assert result["status"] == "error"
        assert "timed out" in result["error_message"]


# ===========================================================================
# Tests: Website Analyzer (website_analyzer.py)
# ===========================================================================

class TestAnalyzeWebsite:
    """Tests for the analyze_website tool."""

    def _make_tool_ctx(self, session_id="test-session"):
        return _make_tool_context(session_id=session_id)

    def test_invalid_url_rejected(self):
        from marketing_manager.tools.website_analyzer import analyze_website

        ctx = self._make_tool_ctx()
        result = asyncio.run(analyze_website("not-a-url", ctx))
        assert result["status"] == "error"
        assert "Invalid URL" in result["error_message"]

    def test_missing_protocol_rejected(self):
        from marketing_manager.tools.website_analyzer import analyze_website

        ctx = self._make_tool_ctx()
        result = asyncio.run(analyze_website("www.example.com", ctx))
        assert result["status"] == "error"
        assert "Invalid URL" in result["error_message"]

    def test_successful_scrape_returns_content_and_saves_artifact(self):
        from marketing_manager.tools.website_analyzer import analyze_website
        from unittest.mock import patch, AsyncMock, MagicMock

        mock_result = MagicMock()
        mock_result.success = True
        mock_result.markdown = MagicMock()
        mock_result.markdown.fit_markdown = "# My Product\n\nWe help teams automate scheduling."
        mock_result.markdown.raw_markdown = "# My Product"
        mock_result.metadata = {"title": "My Product — Home"}

        async def fake_get_crawler():
            crawler = AsyncMock()
            crawler.arun = AsyncMock(return_value=mock_result)
            return crawler

        ctx = self._make_tool_ctx()
        with patch("marketing_manager.tools.website_analyzer._get_crawler", fake_get_crawler):
            with patch("marketing_manager.tools.website_analyzer.save_tool_artifact") as mock_save:
                result = asyncio.run(analyze_website("https://example.com", ctx))

        assert result["status"] == "success"
        assert result["title"] == "My Product — Home"
        assert "automate scheduling" in result["content"]
        assert result["content_length"] > 0
        # Artifact should be saved and state populated
        mock_save.assert_called_once()
        call_kwargs = mock_save.call_args
        assert call_kwargs.kwargs.get("output_key") == "website_analysis" or call_kwargs.args[0] == "website_analysis"
        assert "website_analysis" in ctx.state

    def test_crawl_failure_returns_error(self):
        from marketing_manager.tools.website_analyzer import analyze_website
        from unittest.mock import patch, AsyncMock, MagicMock

        mock_result = MagicMock()
        mock_result.success = False
        mock_result.error_message = "403 Forbidden"

        async def fake_get_crawler():
            crawler = AsyncMock()
            crawler.arun = AsyncMock(return_value=mock_result)
            return crawler

        ctx = self._make_tool_ctx()
        with patch("marketing_manager.tools.website_analyzer._get_crawler", fake_get_crawler):
            result = asyncio.run(analyze_website("https://blocked.example.com", ctx))

        assert result["status"] == "error"
        assert "403" in result["error_message"]

    def test_timeout_returns_helpful_error(self):
        from marketing_manager.tools.website_analyzer import analyze_website
        from unittest.mock import patch, AsyncMock

        async def fake_get_crawler():
            crawler = AsyncMock()
            crawler.arun = AsyncMock(side_effect=asyncio.TimeoutError())
            return crawler

        ctx = self._make_tool_ctx()
        with patch("marketing_manager.tools.website_analyzer._get_crawler", fake_get_crawler):
            result = asyncio.run(analyze_website("https://slow.example.com", ctx))

        assert result["status"] == "error"
        assert "too long" in result["error_message"]

    def test_content_truncated_to_max_chars(self):
        from marketing_manager.tools.website_analyzer import analyze_website, _ANALYSIS_MAX_CHARS
        from unittest.mock import patch, AsyncMock, MagicMock

        long_content = "x" * (_ANALYSIS_MAX_CHARS + 5_000)
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.markdown = MagicMock()
        mock_result.markdown.fit_markdown = long_content
        mock_result.metadata = {}

        async def fake_get_crawler():
            crawler = AsyncMock()
            crawler.arun = AsyncMock(return_value=mock_result)
            return crawler

        ctx = self._make_tool_ctx()
        with patch("marketing_manager.tools.website_analyzer._get_crawler", fake_get_crawler):
            with patch("marketing_manager.tools.website_analyzer.save_tool_artifact"):
                result = asyncio.run(analyze_website("https://example.com", ctx))

        assert result["status"] == "success"
        assert result["content_length"] <= _ANALYSIS_MAX_CHARS + 100  # small truncation suffix

    def test_save_tool_artifact_writes_file(self):
        """save_tool_artifact correctly creates an MD file with header."""
        from marketing_manager.callbacks import save_tool_artifact

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("marketing_manager.callbacks.OUTPUT_DIR", tmpdir):
                path = save_tool_artifact(
                    output_key="website_analysis",
                    content="## Source\n\nTest content here.",
                    session_id="test-artifact-session",
                    tool_name="Website Analysis",
                )

            assert path is not None
            assert os.path.exists(path)
            body = open(path).read()
            assert "Website Analysis" in body
            assert "Test content here" in body
            assert "Generated:" in body

    def test_save_tool_artifact_skips_empty_content(self):
        from marketing_manager.callbacks import save_tool_artifact

        result = save_tool_artifact(
            output_key="website_analysis",
            content="",
            session_id="test-session",
        )
        assert result is None

    def test_save_tool_artifact_unknown_key_returns_none(self):
        from marketing_manager.callbacks import save_tool_artifact

        result = save_tool_artifact(
            output_key="nonexistent_key",
            content="Some content",
            session_id="test-session",
        )
        assert result is None


# ===========================================================================
# Tests: Usage Tracker (usage.py)
# ===========================================================================

class TestUsageTracker:
    """Tests for the API usage tracking module."""

    def test_count_tokens(self):
        from marketing_manager.usage import count_tokens

        tokens = count_tokens("Hello, world! This is a test.")
        assert tokens > 0
        assert count_tokens("") == 0

    def test_tracker_records_tavily_calls(self):
        from marketing_manager.usage import UsageTracker

        t = UsageTracker()
        t.record_tavily_call(cache_hit=False, latency_s=0.5)
        t.record_tavily_call(cache_hit=True)
        t.record_tavily_call(cache_hit=False, error=True, latency_s=1.0)

        s = t.get_summary()
        assert s["tavily"]["total_calls"] == 3
        assert s["tavily"]["cache_hits"] == 1
        assert s["tavily"]["cache_misses"] == 2
        assert s["tavily"]["errors"] == 1

    def test_tracker_records_agent_output(self):
        from marketing_manager.usage import UsageTracker

        t = UsageTracker()
        t.record_agent_output("TestAgent", "input text", "output text here", duration_s=2.0)

        s = t.get_summary()
        assert "TestAgent" in s["agents"]
        assert s["agents"]["TestAgent"]["input_tokens"] > 0
        assert s["agents"]["TestAgent"]["output_tokens"] > 0
        assert s["gemini"]["total_calls"] == 1

    def test_tracker_records_scrape_calls(self):
        from marketing_manager.usage import UsageTracker

        t = UsageTracker()
        t.record_scrape_call(success=True, bytes_fetched=5000, latency_s=1.2)
        t.record_scrape_call(success=False, latency_s=0.3)

        s = t.get_summary()
        assert s["scrape"]["total_calls"] == 2
        assert s["scrape"]["successes"] == 1
        assert s["scrape"]["errors"] == 1
        assert s["scrape"]["bytes_fetched"] == 5000

    def test_tracker_save_report(self):
        from marketing_manager.usage import UsageTracker

        t = UsageTracker()
        t.record_tavily_call(cache_hit=False, latency_s=0.1)
        t.record_agent_output("Agent1", "in", "out", duration_s=1.0)

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("marketing_manager.usage.OUTPUT_DIR", tmpdir):
                path = t.save_report("test-usage")
                assert os.path.exists(path)

                with open(path) as f:
                    data = json.load(f)
                assert data["gemini"]["total_calls"] == 1
                assert data["tavily"]["total_calls"] == 1

    def test_tracker_hit_rate(self):
        from marketing_manager.usage import UsageTracker

        t = UsageTracker()
        for _ in range(3):
            t.record_tavily_call(cache_hit=True)
        t.record_tavily_call(cache_hit=False)

        s = t.get_summary()
        assert s["tavily"]["hit_rate"] == 75.0


# ===========================================================================
# Tests: Audit Tool (output_formatter.py — save_audit_report)
# ===========================================================================

class TestAuditTool:
    """Tests for the audit report saving tool."""

    def test_save_valid_audit_report(self):
        from marketing_manager.tools.output_formatter import save_audit_report

        audit_data = json.dumps({
            "overall_trust_score": 75,
            "sections": {
                "competitive_analysis": {
                    "trust_score": 85,
                    "total_claims": 10,
                    "verified_claims": 7,
                    "partially_verified_claims": 2,
                    "unverified_claims": 1,
                    "key_verified": [{"claim": "Free plan exists", "source": "https://example.com"}],
                    "key_unverified": [{"claim": "35% market share", "reason": "No source"}],
                },
                "gtm_strategy": {"trust_score": 70, "total_claims": 8, "verified_claims": 4,
                                 "partially_verified_claims": 3, "unverified_claims": 1,
                                 "key_verified": [], "key_unverified": []},
                "campaign_plan": {"trust_score": 65, "total_claims": 12, "verified_claims": 5,
                                  "partially_verified_claims": 4, "unverified_claims": 3,
                                  "key_verified": [], "key_unverified": []},
            },
            "sources_summary": {"total_unique_sources": 15, "sources_used_in_analysis": 10,
                                "sources_list": ["https://example.com"]},
            "recommendations": ["Add source citations for market share estimates"],
        })

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("marketing_manager.tools.output_formatter.OUTPUT_DIR", tmpdir):
                ctx = _make_tool_context(
                    state={"product_description": "Test Product", "competitors": "A, B"},
                    session_id="audit-test",
                )
                result = save_audit_report(audit_json=audit_data, tool_context=ctx)

                assert result["status"] == "success"
                assert result["overall_trust_score"] == 75
                assert os.path.exists(result["audit_path"])

                with open(result["audit_path"]) as f:
                    saved = json.load(f)
                assert saved["overall_trust_score"] == 75
                assert saved["audit_metadata"]["session_id"] == "audit-test"
                assert saved["sections"]["competitive_analysis"]["trust_score"] == 85

    def test_save_audit_report_invalid_json(self):
        from marketing_manager.tools.output_formatter import save_audit_report

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("marketing_manager.tools.output_formatter.OUTPUT_DIR", tmpdir):
                ctx = _make_tool_context(session_id="audit-bad")
                result = save_audit_report(audit_json="not valid json{", tool_context=ctx)
                assert result["status"] == "error"
                assert "Invalid JSON" in result["error_message"]

    def test_audit_agent_is_in_pipeline(self):
        """Verify the audit agent is wired into the sequential pipeline."""
        from marketing_manager.agent import marketing_pipeline
        agent_names = [a.name for a in marketing_pipeline.sub_agents]
        assert "AuditAgent" in agent_names
        assert agent_names.index("AuditAgent") > agent_names.index("ReportCompilerAgent")

    def test_audit_state_defaults_exist(self):
        """Verify audit_report is in STATE_DEFAULTS and ARTIFACT_MAP."""
        from marketing_manager.callbacks import STATE_DEFAULTS, ARTIFACT_MAP
        assert "audit_report" in STATE_DEFAULTS
        assert "audit_report" in ARTIFACT_MAP
        assert ARTIFACT_MAP["audit_report"][1] == "08_audit_report.md"


# ===========================================================================
# Tests: Content Pipeline — State & Configuration (T020-T025)
# ===========================================================================

class TestContentPipelineStateDefaults:
    """T020: Verify all 4 new state defaults exist with correct values."""

    def test_brand_identity_default(self):
        from marketing_manager.callbacks import STATE_DEFAULTS
        assert "brand_identity" in STATE_DEFAULTS
        assert STATE_DEFAULTS["brand_identity"] == "No brand identity was produced."

    def test_content_strategy_default(self):
        from marketing_manager.callbacks import STATE_DEFAULTS
        assert "content_strategy" in STATE_DEFAULTS
        assert STATE_DEFAULTS["content_strategy"] == "No content strategy was produced."

    def test_generated_posts_default(self):
        from marketing_manager.callbacks import STATE_DEFAULTS
        assert "generated_posts" in STATE_DEFAULTS
        assert STATE_DEFAULTS["generated_posts"] == "No posts were generated."

    def test_content_calendar_default(self):
        from marketing_manager.callbacks import STATE_DEFAULTS
        assert "content_calendar" in STATE_DEFAULTS
        assert STATE_DEFAULTS["content_calendar"] == "No content calendar was produced."


class TestContentPipelineArtifactMap:
    """T021: Verify all 4 new artifact map entries exist."""

    def test_brand_identity_artifact(self):
        from marketing_manager.callbacks import ARTIFACT_MAP
        assert "brand_identity" in ARTIFACT_MAP
        assert ARTIFACT_MAP["brand_identity"] == ("Phase 5", "09_brand_identity.md")

    def test_content_strategy_artifact(self):
        from marketing_manager.callbacks import ARTIFACT_MAP
        assert "content_strategy" in ARTIFACT_MAP
        assert ARTIFACT_MAP["content_strategy"] == ("Phase 6", "10_content_strategy.md")

    def test_generated_posts_artifact(self):
        from marketing_manager.callbacks import ARTIFACT_MAP
        assert "generated_posts" in ARTIFACT_MAP
        assert ARTIFACT_MAP["generated_posts"] == ("Phase 7", "11_generated_posts.md")

    def test_content_calendar_artifact(self):
        from marketing_manager.callbacks import ARTIFACT_MAP
        assert "content_calendar" in ARTIFACT_MAP
        assert ARTIFACT_MAP["content_calendar"] == ("Phase 8", "12_content_calendar.md")


class TestContentPipelineAgentOutputKeyMap:
    """T022: Verify all 4 new agent output key mappings exist."""

    def test_brand_voice_agent_mapping(self):
        from marketing_manager.callbacks import AGENT_OUTPUT_KEY_MAP
        assert AGENT_OUTPUT_KEY_MAP["BrandVoiceAgent"] == "brand_identity"

    def test_content_strategy_agent_mapping(self):
        from marketing_manager.callbacks import AGENT_OUTPUT_KEY_MAP
        assert AGENT_OUTPUT_KEY_MAP["ContentStrategyAgent"] == "content_strategy"

    def test_post_generation_agent_mapping(self):
        from marketing_manager.callbacks import AGENT_OUTPUT_KEY_MAP
        assert AGENT_OUTPUT_KEY_MAP["PostGenerationAgent"] == "generated_posts"

    def test_calendar_assembly_agent_mapping(self):
        from marketing_manager.callbacks import AGENT_OUTPUT_KEY_MAP
        assert AGENT_OUTPUT_KEY_MAP["CalendarAssemblyAgent"] == "content_calendar"


class TestCalendarExport:
    """T023-T024: Tests for export_calendar_csv tool."""

    def test_valid_posts_exports_csv(self):
        from marketing_manager.tools.calendar_export import export_calendar_csv

        posts_json = json.dumps([
            {
                "post_number": 1,
                "platform": "Instagram",
                "post_type": "Carousel",
                "content_pillar": "Education",
                "caption": "Learn the top 5 tips for coffee brewing",
                "hashtags": ["#coffee", "#brewing", "#tips"],
                "visual_direction": "Overhead shot of coffee beans",
                "posting_day": "Monday",
                "posting_time": "9:00 AM",
                "cta_type": "question",
            },
            {
                "post_number": 2,
                "platform": "TikTok",
                "post_type": "Short Video",
                "content_pillar": "Entertainment",
                "caption": "POV: Your morning coffee routine",
                "hashtags": ["#coffee", "#morning"],
                "visual_direction": "First-person video of making coffee",
                "posting_day": "Tuesday",
                "posting_time": "12:00 PM",
                "cta_type": "share",
            },
        ])

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("marketing_manager.tools.calendar_export.OUTPUT_DIR", tmpdir):
                ctx = _make_tool_context(
                    state={"generated_posts": posts_json},
                    session_id="test-csv-export",
                )
                result = export_calendar_csv(ctx)

                assert result["status"] == "success"
                assert result["post_count"] == 2
                assert os.path.exists(result["path"])

                with open(result["path"], "r") as f:
                    reader = csv.DictReader(f)
                    rows = list(reader)
                    assert len(rows) == 2
                    assert rows[0]["platform"] == "Instagram"
                    assert rows[1]["platform"] == "TikTok"
                    assert "#coffee" in rows[0]["hashtags"]

    def test_empty_posts_returns_error(self):
        from marketing_manager.tools.calendar_export import export_calendar_csv

        ctx = _make_tool_context(
            state={"generated_posts": ""},
            session_id="test-csv-empty",
        )
        result = export_calendar_csv(ctx)
        assert result["status"] == "error"

    def test_default_posts_returns_error(self):
        from marketing_manager.tools.calendar_export import export_calendar_csv

        ctx = _make_tool_context(
            state={"generated_posts": "No posts were generated."},
            session_id="test-csv-default",
        )
        result = export_calendar_csv(ctx)
        assert result["status"] == "error"

    def test_malformed_json_returns_error(self):
        from marketing_manager.tools.calendar_export import export_calendar_csv

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("marketing_manager.tools.calendar_export.OUTPUT_DIR", tmpdir):
                ctx = _make_tool_context(
                    state={"generated_posts": "not valid json {{{"},
                    session_id="test-csv-bad-json",
                )
                result = export_calendar_csv(ctx)
                assert result["status"] == "error"
                assert "JSON" in result["error_message"]

    def test_json_wrapped_in_markdown_code_block(self):
        from marketing_manager.tools.calendar_export import export_calendar_csv

        posts_json = '```json\n[{"post_number": 1, "platform": "Instagram", "post_type": "Reel", "content_pillar": "Fun", "caption": "Test", "hashtags": ["#test"], "visual_direction": "Test visual", "posting_day": "Monday", "posting_time": "9:00 AM", "cta_type": "question"}]\n```'

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("marketing_manager.tools.calendar_export.OUTPUT_DIR", tmpdir):
                ctx = _make_tool_context(
                    state={"generated_posts": posts_json},
                    session_id="test-csv-markdown",
                )
                result = export_calendar_csv(ctx)
                assert result["status"] == "success"
                assert result["post_count"] == 1


class TestContentPipelineSettings:
    """T025: Verify content pipeline settings have correct defaults."""

    def test_content_post_count_default(self):
        from marketing_manager.settings import CONTENT_POST_COUNT
        assert CONTENT_POST_COUNT == 21

    def test_content_calendar_weeks_default(self):
        from marketing_manager.settings import CONTENT_CALENDAR_WEEKS
        assert CONTENT_CALENDAR_WEEKS == 3


class TestContentPipelineAgentsInPipeline:
    """Verify all content pipeline agents are wired into the sequential pipeline."""

    def test_brand_voice_agent_in_pipeline(self):
        from marketing_manager.agent import marketing_pipeline
        agent_names = [a.name for a in marketing_pipeline.sub_agents]
        assert "BrandVoiceAgent" in agent_names

    def test_content_strategy_agent_in_pipeline(self):
        from marketing_manager.agent import marketing_pipeline
        agent_names = [a.name for a in marketing_pipeline.sub_agents]
        assert "ContentStrategyAgent" in agent_names

    def test_post_generation_agent_in_pipeline(self):
        from marketing_manager.agent import marketing_pipeline
        agent_names = [a.name for a in marketing_pipeline.sub_agents]
        assert "PostGenerationAgent" in agent_names

    def test_calendar_assembly_agent_in_pipeline(self):
        from marketing_manager.agent import marketing_pipeline
        agent_names = [a.name for a in marketing_pipeline.sub_agents]
        assert "CalendarAssemblyAgent" in agent_names

    def test_content_agents_before_report_compiler(self):
        from marketing_manager.agent import marketing_pipeline
        agent_names = [a.name for a in marketing_pipeline.sub_agents]
        report_idx = agent_names.index("ReportCompilerAgent")
        assert agent_names.index("BrandVoiceAgent") < report_idx
        assert agent_names.index("ContentStrategyAgent") < report_idx
        assert agent_names.index("PostGenerationAgent") < report_idx
        assert agent_names.index("CalendarAssemblyAgent") < report_idx

    def test_content_agents_after_campaign_planning(self):
        from marketing_manager.agent import marketing_pipeline
        agent_names = [a.name for a in marketing_pipeline.sub_agents]
        campaign_idx = agent_names.index("CampaignPlanningAgent")
        assert agent_names.index("BrandVoiceAgent") > campaign_idx
        assert agent_names.index("ContentStrategyAgent") > campaign_idx
