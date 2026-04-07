"""Phase 6: Audit & Trust Scoring agent — verifies claims and scores report confidence."""

from google.adk.agents import LlmAgent

from ..settings import SUB_AGENT_MODEL
from ..tools.output_formatter import save_audit_report
from ..prompts.audit_prompts import AUDIT_INSTRUCTION
from ..callbacks import ensure_state_defaults, save_agent_artifact


audit_agent = LlmAgent(
    name="AuditAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Audits the generated marketing report by verifying factual claims "
        "against source URLs from the research phase and assigns per-section "
        "trust scores (0-100%)."
    ),
    instruction=AUDIT_INSTRUCTION,
    tools=[save_audit_report],
    output_key="audit_report",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)
