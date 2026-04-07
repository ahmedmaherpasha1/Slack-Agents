"""Phase 0: Automated Competitor Discovery Agent.

Runs before the main pipeline to autonomously identify competitors via deep
web research when the user has not manually specified any competitors.
Skips automatically if competitors were already provided by the user.
"""

import logging

from google.adk.agents import LlmAgent
from google.adk.agents.callback_context import CallbackContext
from google.genai import types as genai_types

from ..settings import SUB_AGENT_MODEL
from ..tools.web_research import tavily_search, tavily_search_with_context
from ..tools.scraping import scrape_page
from ..tools.context_tools import store_competitors
from ..callbacks import ensure_state_defaults, save_agent_artifact
from ..prompts.competitor_discovery_prompts import COMPETITOR_DISCOVERY_INSTRUCTION

logger = logging.getLogger(__name__)

# Sentinel value written by `prepare_analysis` when the user did not supply competitors
_NO_COMPETITORS = "Not specified"


def _skip_if_competitors_provided(
    callback_context: CallbackContext,
) -> genai_types.Content | None:
    """Before-agent callback: skip Phase 0 if competitors are already set.

    Returns a synthetic LLM response so ADK treats the agent as 'done' without
    invoking the model, when the user has already specified competitors.
    """
    # Also ensure state defaults are applied (same as the normal before_agent_callback)
    ensure_state_defaults(callback_context)

    competitors = callback_context.state.get("competitors", _NO_COMPETITORS)
    if competitors and competitors.strip() not in ("", _NO_COMPETITORS):
        logger.info(
            "CompetitorDiscoveryAgent: competitors already provided (%r) — skipping Phase 0",
            competitors[:80],
        )
        # Write a placeholder artifact so callbacks don't error on a missing key
        callback_context.state["competitor_discovery_report"] = (
            f"# Competitor Discovery\n\n"
            f"_Skipped — competitors were provided manually._\n\n"
            f"**Competitors:** {competitors}"
        )
        # Return a Content object to short-circuit the agent (ADK treats non-None as final reply)
        return genai_types.Content(
            role="model",
            parts=[genai_types.Part(text="Competitors already provided — Phase 0 skipped.")],
        )

    return None  # Proceed normally


competitor_discovery_agent = LlmAgent(
    name="CompetitorDiscoveryAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Autonomously discovers relevant competitors through deep web research "
        "when the user has not manually specified any. Searches review platforms, "
        "market reports, and industry sources to identify 5–8 direct and indirect "
        "competitors, then stores them in session state for the pipeline."
    ),
    instruction=COMPETITOR_DISCOVERY_INSTRUCTION,
    tools=[tavily_search, tavily_search_with_context, scrape_page, store_competitors],
    output_key="competitor_discovery_report",
    before_agent_callback=_skip_if_competitors_provided,
    after_agent_callback=save_agent_artifact,
)
