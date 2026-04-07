"""Phase 8: Calendar Assembly & Quality Assurance agent."""

from google.adk.agents import LlmAgent

from ..settings import SUB_AGENT_MODEL
from ..prompts.calendar_assembly_prompts import CALENDAR_ASSEMBLY_INSTRUCTION
from ..callbacks import ensure_state_defaults, save_agent_artifact


calendar_assembly_agent = LlmAgent(
    name="CalendarAssemblyAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Assembles generated posts into a chronological content calendar, "
        "validates quality against brand strategy, and produces summary statistics."
    ),
    instruction=CALENDAR_ASSEMBLY_INSTRUCTION,
    output_key="content_calendar",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)
