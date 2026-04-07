"""Phase 4: Tactical Campaign Planning agent."""

from google.adk.agents import LlmAgent

from ..settings import SUB_AGENT_MODEL
from ..prompts.campaign_prompts import CAMPAIGN_PLANNING_INSTRUCTION
from ..callbacks import ensure_state_defaults, save_agent_artifact


campaign_planning_agent = LlmAgent(
    name="CampaignPlanningAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Translates GTM strategy into an actionable campaign brief with "
        "SMART objectives, channel tactics, budget allocation, and KPIs."
    ),
    instruction=CAMPAIGN_PLANNING_INSTRUCTION,
    output_key="campaign_plan",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)
