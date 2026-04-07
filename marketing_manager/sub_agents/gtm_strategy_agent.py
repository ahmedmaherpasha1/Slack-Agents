"""Phase 3: Go-to-Market Strategy Formulation agent."""

from google.adk.agents import LlmAgent

from ..settings import SUB_AGENT_MODEL
from ..prompts.strategy_prompts import GTM_STRATEGY_INSTRUCTION
from ..callbacks import ensure_state_defaults, save_agent_artifact


gtm_strategy_agent = LlmAgent(
    name="GTMStrategyAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Creates a comprehensive Go-to-Market strategy including ICP definition, "
        "positioning framework, launch phases, and channel strategy."
    ),
    instruction=GTM_STRATEGY_INSTRUCTION,
    output_key="gtm_strategy",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)
