"""Phase 7: Social Media Post Generation agent."""

from google.adk.agents import LlmAgent

from ..settings import SUB_AGENT_MODEL
from ..prompts.post_generation_prompts import POST_GENERATION_INSTRUCTION
from ..callbacks import ensure_state_defaults, save_agent_artifact


post_generation_agent = LlmAgent(
    name="PostGenerationAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Generates 14-21 individual social media posts as a JSON array, "
        "each with caption, hashtags, visual direction, platform, and timing."
    ),
    instruction=POST_GENERATION_INSTRUCTION,
    output_key="generated_posts",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)
