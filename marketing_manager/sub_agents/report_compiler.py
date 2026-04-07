"""Phase 9: Report Compiler agent — assembles all outputs into final deliverables."""

from google.adk.agents import LlmAgent

from ..settings import SUB_AGENT_MODEL
from ..tools.output_formatter import compile_content_reports
from ..tools.calendar_export import export_calendar_csv
from ..callbacks import ensure_state_defaults


REPORT_COMPILER_INSTRUCTION = """You are a professional report editor who creates concise, actionable summaries.

Your job is to write a clean executive summary, then call the `compile_content_reports` tool to save the full reports (including GTM strategy, brand identity, content strategy, and content calendar).

The tool will automatically read all pipeline data from the session, compile Markdown + JSON reports, and export a CSV content calendar. You do NOT need to repeat or rewrite any of the detailed analysis content.

**Your ONLY tasks:**

1. Write a concise executive summary (300-500 words) in this EXACT format:

---

## Your Marketing Strategy & Content Calendar is Ready

### Competitors Found
[List each competitor with one-line differentiator]

### Key Market Insight
[2-3 sentences summarizing the biggest opportunity or gap found]

### Your Positioning
> "[Positioning statement from the GTM strategy]"

### Brand Identity
- **Tone:** [3-5 tone attributes from brand identity]
- **Colors:** [Primary and secondary colors with hex codes]
- **Tagline:** [Best tagline option]

### Content Calendar Overview
- **Total Posts:** [X] posts across [N] platforms over [W] weeks
- **Platform Breakdown:** Instagram: [X], TikTok: [X], LinkedIn: [X], X: [X]
- **Content Pillars:** [List pillar names with percentages]

### Sample Posts
[Show 2-3 of the best posts with platform, caption preview (first 2 lines), and format]

### Top 3 Action Items
1. [Most important next step]
2. [Second priority]
3. [Third priority]

### Files Saved
[The tool will provide file paths — list them here after calling the tool]

---

2. Call the `compile_content_reports` tool with your executive summary.

3. After the tool confirms success, append the file paths to your summary under "Files Saved".

**IMPORTANT:** Keep the summary SHORT and SCANNABLE. No walls of text. Use bullet points and tables. The user should understand the full strategy in 60 seconds. All details are in the saved report files."""


report_compiler_agent = LlmAgent(
    name="ReportCompilerAgent",
    model=SUB_AGENT_MODEL,
    description=(
        "Writes a concise executive summary and compiles all analysis phases "
        "including content pipeline into Markdown, JSON, and CSV deliverables."
    ),
    instruction=REPORT_COMPILER_INSTRUCTION,
    tools=[compile_content_reports, export_calendar_csv],
    output_key="final_report",
    before_agent_callback=ensure_state_defaults,
)
