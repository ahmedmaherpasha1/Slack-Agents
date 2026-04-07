"""Phase 1: Real-Time Intelligence Gathering — parallel research agents.

Note: Gemini's built-in google_search tool cannot be combined with custom
function tools (FunctionTool) in the same agent request. We use Tavily
for all web research instead, which provides richer AI-optimized results.
"""

from google.adk.agents import LlmAgent, ParallelAgent

from ..settings import SUB_AGENT_MODEL
from ..tools.web_research import tavily_search, tavily_search_with_context
from ..tools.scraping import scrape_page
from ..callbacks import ensure_state_defaults, save_agent_artifact
from ..prompts.research_prompts import (
    COMPETITOR_RESEARCH_INSTRUCTION,
    AUDIENCE_SENTIMENT_INSTRUCTION,
    AD_INTELLIGENCE_INSTRUCTION,
)


# Agent 1a: Competitor research (pricing, features, positioning)
competitor_research_agent = LlmAgent(
    name="CompetitorResearchAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Researches competitor pricing, features, positioning, and market presence. "
        "Produces detailed competitor profiles with factual data."
    ),
    instruction=COMPETITOR_RESEARCH_INSTRUCTION,
    tools=[tavily_search, tavily_search_with_context, scrape_page],
    output_key="competitor_research",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)

# Agent 1b: Audience sentiment (reviews, pain points)
audience_sentiment_agent = LlmAgent(
    name="AudienceSentimentAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Analyzes user reviews, forum discussions, and public sentiment about "
        "competitors to identify pain points and unmet needs."
    ),
    instruction=AUDIENCE_SENTIMENT_INSTRUCTION,
    tools=[tavily_search, tavily_search_with_context, scrape_page],
    output_key="audience_sentiment",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)

# Agent 1c: Ad intelligence (messaging, creatives, channels)
ad_intelligence_agent = LlmAgent(
    name="AdIntelligenceAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Researches competitor advertising strategies, messaging themes, "
        "creative approaches, and channel presence."
    ),
    instruction=AD_INTELLIGENCE_INSTRUCTION,
    tools=[tavily_search, tavily_search_with_context, scrape_page],
    output_key="ad_intelligence",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)

# Phase 1 orchestrator: run all 3 research agents concurrently
intelligence_gatherer = ParallelAgent(
    name="IntelligenceGatherer",
    description=(
        "Runs competitor research, audience sentiment analysis, and ad intelligence "
        "gathering in parallel for maximum speed."
    ),
    sub_agents=[
        competitor_research_agent,
        audience_sentiment_agent,
        ad_intelligence_agent,
    ],
)
