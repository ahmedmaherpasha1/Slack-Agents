"""Phase 2: Competitive Analysis & Synthesis agent."""

from google.adk.agents import LlmAgent

from ..settings import SUB_AGENT_MODEL
from ..prompts.analysis_prompts import COMPETITIVE_ANALYSIS_INSTRUCTION
from ..callbacks import ensure_state_defaults, save_agent_artifact


competitive_analysis_agent = LlmAgent(
    name="CompetitiveAnalysisAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Synthesizes raw research data into structured competitive analysis: "
        "market map, feature comparison matrix, and SWOT analysis."
    ),
    instruction=COMPETITIVE_ANALYSIS_INSTRUCTION,
    output_key="competitive_analysis",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)
