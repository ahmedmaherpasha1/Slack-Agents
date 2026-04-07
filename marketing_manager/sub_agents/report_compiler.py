"""Phase 5: Report Compiler agent — assembles all outputs into final deliverables."""

from google.adk.agents import LlmAgent

from ..settings import SUB_AGENT_MODEL
from ..tools.output_formatter import compile_and_save_reports
from ..callbacks import ensure_state_defaults


REPORT_COMPILER_INSTRUCTION = """You are a professional report editor.

Your job is simple: write a concise executive summary, then call the `compile_and_save_reports` tool to save the full reports.

The tool will automatically read all the pipeline data (competitive analysis, GTM strategy, campaign plan) from the session and compile both Markdown and JSON reports. You do NOT need to repeat or rewrite any of that content.

**Your ONLY tasks:**

1. Write an executive summary (200-300 words) that captures:
   - The competitive landscape overview
   - The key strategic recommendations
   - The top 3 action items for the launch
   - Expected outcomes if the plan is executed

2. Call the `compile_and_save_reports` tool with your executive summary.

3. After the tool confirms success, tell the user where to find their reports.

**IMPORTANT:** Do NOT try to reproduce the full analysis content. Just write the executive summary and call the tool."""


report_compiler_agent = LlmAgent(
    name="ReportCompilerAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Writes an executive summary and compiles all analysis phases into "
        "Markdown and JSON deliverables saved to the output directory."
    ),
    instruction=REPORT_COMPILER_INSTRUCTION,
    tools=[compile_and_save_reports],
    output_key="final_report",
    before_agent_callback=ensure_state_defaults,
)
