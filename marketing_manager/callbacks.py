"""Callbacks for ensuring state resilience and saving per-agent artifacts.

The ParallelAgent in Phase 1 runs 3 agents concurrently. If any agent fails
to produce output (due to API errors, timeouts, or empty responses), its
output_key won't be set in state. Downstream agents that reference these
keys via {key} templating would crash with KeyError.

These callbacks ensure all expected state keys have defaults before an
agent's instruction template is resolved, and save each agent's output
as an individual artifact file under output/<session_id>/artifacts/.
"""

import contextvars
import logging
import os
import re
import threading
import time
from datetime import datetime

from google.adk.agents.callback_context import CallbackContext

from .settings import OUTPUT_DIR
from .usage import count_tokens, get_tracker, reset_tracker

# Async-safe context var for the currently executing agent name.
# Each asyncio task (parallel agent) gets its own copy of this value.
_current_agent_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "current_agent", default=""
)

logger = logging.getLogger(__name__)

# Root logger for the marketing_manager package — file handler added once per session
_package_logger = logging.getLogger("marketing_manager")
_session_log_initialized: set[str] = set()

# Only allow alphanumeric characters, hyphens, and underscores in session IDs
# to prevent path traversal (e.g. "../../etc") when building output paths.
_SAFE_SESSION_ID_RE = re.compile(r"^[a-zA-Z0-9_\-]{1,128}$")


def _safe_session_id(session_id: str) -> str:
    """Return session_id unchanged if safe, or a sanitised fallback."""
    if _SAFE_SESSION_ID_RE.match(session_id):
        return session_id
    safe = re.sub(r"[^a-zA-Z0-9_\-]", "_", session_id)[:128]
    logger.warning("Unsafe session_id %r sanitised to %r", session_id, safe)
    return safe


def _ensure_session_file_logging(session_id: str) -> None:
    """Attach a FileHandler to the package logger for this session (once only)."""
    session_id = _safe_session_id(session_id)
    if session_id in _session_log_initialized:
        return

    session_dir = os.path.join(OUTPUT_DIR, session_id)
    os.makedirs(session_dir, exist_ok=True)
    log_path = os.path.join(session_dir, "pipeline.log")

    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setLevel(logging.DEBUG)
    handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s — %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    _package_logger.addHandler(handler)
    _package_logger.setLevel(logging.DEBUG)

    _session_log_initialized.add(session_id)
    logger.info("Session log started: %s", log_path)

STATE_DEFAULTS = {
    # Input parameters (set by root agent via prepare_analysis tool)
    "product_description": "Not specified",
    "competitors": "Not specified",
    "target_market": "Not specified",
    "geographical_region": "Not specified",
    "competitor_scope": "regional",
    # Pre-pipeline input (website analysis by root agent tool)
    "website_analysis": "",
    # Phase 0 output (competitor discovery)
    "competitor_discovery_report": "No competitor discovery report was produced.",
    # Phase 1 outputs
    "competitor_research": "No competitor research data was gathered. Proceed with analysis based on general market knowledge.",
    "audience_sentiment": "No audience sentiment data was gathered. Proceed with analysis based on general market knowledge.",
    "ad_intelligence": "No advertising intelligence data was gathered. Proceed with analysis based on general market knowledge.",
    # Phase 2 output
    "competitive_analysis": "No competitive analysis was produced. Create the strategy based on the available information above.",
    # Phase 3 output
    "gtm_strategy": "No GTM strategy was produced. Create the campaign plan based on the available information above.",
    # Phase 4 output
    "campaign_plan": "No campaign plan was produced.",
    # Phase 5 output (content pipeline)
    "brand_identity": "No brand identity was produced.",
    # Phase 6 output (content pipeline)
    "content_strategy": "No content strategy was produced.",
    # Phase 7 output (content pipeline)
    "generated_posts": "No posts were generated.",
    # Phase 8 output (content pipeline)
    "content_calendar": "No content calendar was produced.",
    # Phase 10 output
    "audit_report": "No audit report was produced.",
}

# Maps output_key → (phase label, filename)
ARTIFACT_MAP = {
    "website_analysis": ("Website Analysis", "00_website_analysis.md"),
    "competitor_discovery_report": ("Phase 0", "01_competitor_discovery.md"),
    "competitor_research": ("Phase 1", "02_competitor_research.md"),
    "audience_sentiment": ("Phase 1", "03_audience_sentiment.md"),
    "ad_intelligence": ("Phase 1", "04_ad_intelligence.md"),
    "competitive_analysis": ("Phase 2", "05_competitive_analysis.md"),
    "gtm_strategy": ("Phase 3", "06_gtm_strategy.md"),
    "campaign_plan": ("Phase 4", "07_campaign_plan.md"),
    "brand_identity": ("Phase 5", "09_brand_identity.md"),
    "content_strategy": ("Phase 6", "10_content_strategy.md"),
    "generated_posts": ("Phase 7", "11_generated_posts.md"),
    "content_calendar": ("Phase 8", "12_content_calendar.md"),
    "audit_report": ("Phase 10", "08_audit_report.md"),
}

# Explicit mapping from agent name → its output_key.
# This prevents false matches when two agents share common words (e.g. both
# CompetitorDiscoveryAgent and CompetitorResearchAgent contain "competitor").
AGENT_OUTPUT_KEY_MAP = {
    "CompetitorDiscoveryAgent": "competitor_discovery_report",
    "CompetitorResearchAgent": "competitor_research",
    "AudienceSentimentAgent": "audience_sentiment",
    "AdIntelligenceAgent": "ad_intelligence",
    "CompetitiveAnalysisAgent": "competitive_analysis",
    "GTMStrategyAgent": "gtm_strategy",
    "CampaignPlanningAgent": "campaign_plan",
    "BrandVoiceAgent": "brand_identity",
    "ContentStrategyAgent": "content_strategy",
    "PostGenerationAgent": "generated_posts",
    "CalendarAssemblyAgent": "content_calendar",
    "AuditAgent": "audit_report",
}

# Track per-agent start times for execution metrics
_agent_start_times: dict[str, float] = {}
# Track which sessions have already initialised the tracker (avoid mid-pipeline resets)
_tracker_initialized_sessions: set[str] = set()


def ensure_state_defaults(callback_context: CallbackContext):
    """Before-agent callback that sets default values for missing state keys.

    Also sets up per-session file logging, resets usage tracker, and records agent start time.
    """
    agent_name = callback_context.agent_name
    session_id = callback_context.session.id if callback_context.session else "default"

    _ensure_session_file_logging(session_id)

    # Reset tracker once per session (not per agent) to avoid wiping data mid-pipeline
    if session_id not in _tracker_initialized_sessions:
        _tracker_initialized_sessions.add(session_id)
        reset_tracker()

    _agent_start_times[agent_name] = time.monotonic()
    _current_agent_var.set(agent_name)

    defaults_set = []
    for key, default_value in STATE_DEFAULTS.items():
        if key not in callback_context.state:
            callback_context.state[key] = default_value
            defaults_set.append(key)

    if defaults_set:
        logger.debug("Set %d state defaults for %s: %s", len(defaults_set), agent_name, defaults_set)

    logger.info("▶ Starting agent: %s", agent_name)
    return None


def _get_session_artifacts_dir(callback_context: CallbackContext) -> str:
    """Returns the artifacts directory for the current session, creating it if needed."""
    raw_id = callback_context.session.id if callback_context.session else "default"
    session_id = _safe_session_id(raw_id)
    artifacts_dir = os.path.join(OUTPUT_DIR, session_id, "artifacts")
    os.makedirs(artifacts_dir, exist_ok=True)
    return artifacts_dir


def save_agent_artifact(callback_context: CallbackContext):
    """After-agent callback that saves the agent's output as an artifact file.

    Logs execution duration and writes the agent's output from session state
    to output/<session_id>/artifacts/<filename>.
    """
    agent_name = callback_context.agent_name
    state = callback_context.state

    # Calculate execution duration
    start = _agent_start_times.pop(agent_name, None)
    duration_s = round(time.monotonic() - start, 1) if start else None
    duration_str = f" ({duration_s}s)" if duration_s is not None else ""

    tracker = get_tracker()

    # Resolve the single output_key owned by this agent using the explicit map.
    # Fallback: scan ARTIFACT_MAP by word-matching for any unlisted agents.
    output_key = AGENT_OUTPUT_KEY_MAP.get(agent_name)
    if output_key:
        candidate_keys = [output_key]
    else:
        candidate_keys = [
            k for k in ARTIFACT_MAP
            if any(w in agent_name.lower() for w in k.split("_"))
        ]

    for output_key in candidate_keys:
        if output_key not in ARTIFACT_MAP:
            continue
        phase, filename = ARTIFACT_MAP[output_key]

        content = state.get(output_key)
        if not content or content.startswith("No "):
            continue

        # Record agent output tokens (instruction = input, output_key content = output)
        instruction_text = state.get("product_description", "") + state.get("competitors", "")
        tracker.record_agent_output(
            agent_name=agent_name,
            input_text=instruction_text,
            output_text=content,
            duration_s=duration_s or 0.0,
        )

        try:
            artifacts_dir = _get_session_artifacts_dir(callback_context)
            filepath = os.path.join(artifacts_dir, filename)

            header = (
                f"# {phase}: {agent_name}\n"
                f"**Generated:** {datetime.now().strftime('%B %d, %Y at %H:%M:%S')}\n"
            )
            if duration_s is not None:
                header += f"**Execution Time:** {duration_s}s\n"
            header += f"\n---\n\n"

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(header + content)

            logger.info(
                "✔ Artifact saved: %s → %s (%d bytes)%s",
                agent_name, filename, len(content), duration_str,
            )
        except Exception as e:
            logger.error(
                "✘ Failed to save artifact for %s → %s: %s",
                agent_name, filename, e,
                exc_info=True,
            )

    if duration_s is not None:
        logger.info("■ Completed agent: %s%s", agent_name, duration_str)

    return None


def save_tool_artifact(
    output_key: str,
    content: str,
    session_id: str,
    tool_name: str = "Tool",
) -> str | None:
    """Saves a tool's output as a Markdown artifact file.

    Mirrors the agent artifact pattern so tool outputs appear alongside agent
    artifacts in output/<session_id>/artifacts/.  Call this from any tool that
    produces substantial Markdown content worth preserving.

    Args:
        output_key: Key name from ARTIFACT_MAP (e.g. "website_analysis").
        content:    Markdown content to save.
        session_id: Current session ID (from tool_context.session.id).
        tool_name:  Display name used in the artifact header.

    Returns:
        The saved file path on success, or None on failure.
    """
    if not content or not content.strip():
        return None

    entry = ARTIFACT_MAP.get(output_key)
    if not entry:
        logger.warning("save_tool_artifact: unknown output_key %r — skipping", output_key)
        return None

    phase_label, filename = entry
    safe_id = _safe_session_id(session_id)
    artifacts_dir = os.path.join(OUTPUT_DIR, safe_id, "artifacts")

    try:
        os.makedirs(artifacts_dir, exist_ok=True)
        filepath = os.path.join(artifacts_dir, filename)

        header = (
            f"# {phase_label}: {tool_name}\n"
            f"**Generated:** {datetime.now().strftime('%B %d, %Y at %H:%M:%S')}\n"
            f"\n---\n\n"
        )

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(header + content)

        logger.info("✔ Tool artifact saved: %s → %s (%d bytes)", tool_name, filename, len(content))
        return filepath

    except Exception as e:
        logger.error("✘ Failed to save tool artifact %s → %s: %s", tool_name, filename, e, exc_info=True)
        return None
