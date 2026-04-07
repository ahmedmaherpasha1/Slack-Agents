"""Phase 6: Content Strategy agent."""

from google.adk.agents import LlmAgent

from ..settings import SUB_AGENT_MODEL
from ..prompts.content_strategy_prompts import CONTENT_STRATEGY_INSTRUCTION
from ..callbacks import ensure_state_defaults, save_agent_artifact


content_strategy_agent = LlmAgent(
    name="ContentStrategyAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Creates a content strategy with content pillars, platform-specific strategies, "
        "posting schedule, hashtag strategy, and engagement guidelines."
    ),
    instruction=CONTENT_STRATEGY_INSTRUCTION,
    output_key="content_strategy",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)
