"""Phase 5: Brand Voice & Identity Profiling agent."""

from google.adk.agents import LlmAgent

from ..settings import SUB_AGENT_MODEL
from ..prompts.brand_voice_prompts import BRAND_VOICE_INSTRUCTION
from ..callbacks import ensure_state_defaults, save_agent_artifact


brand_voice_agent = LlmAgent(
    name="BrandVoiceAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Creates a comprehensive brand identity document including visual identity, "
        "voice and tone guidelines, audience personas, and messaging framework."
    ),
    instruction=BRAND_VOICE_INSTRUCTION,
    output_key="brand_identity",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)
