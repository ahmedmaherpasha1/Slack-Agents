# Implementation Plan: Helena Content Pipeline Extension

**Branch**: `002-helena-content-pipeline` | **Date**: 2026-04-07 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/002-helena-content-pipeline/spec.md`

## Summary

Extend the Marketing Manager agent with 4 new phases (Brand Voice, Content Strategy, Post Generation, Calendar Assembly) that transform GTM strategy output into a publishable social media content calendar. Also redesign the output format to show concise Helena-style summaries in chat instead of raw research dumps, while saving full details to artifact files.

## Technical Context

**Language/Version**: Python 3.10+
**Primary Dependencies**: Google ADK v1.0+, google-adk (LlmAgent, SequentialAgent)
**Storage**: File system artifacts under `output/<session_id>/`
**Testing**: pytest + pytest-asyncio
**Target Platform**: Web (ADK built-in web UI)
**Project Type**: Multi-agent AI application
**Performance Goals**: New phases add < 3 minutes to pipeline (currently 5-8 min → target 8-11 min total)
**Constraints**: Token budget per agent, Gemini 2.5 Flash output limits
**Scale/Scope**: Single-user sessions, 14-21 posts per run

## Constitution Check

*GATE: Pass — constitution is unpopulated template (default placeholders only).*

No project-specific constraints defined. Following existing codebase patterns as the de facto constitution.

## Project Structure

### Documentation (this feature)

```text
specs/002-helena-content-pipeline/
├── plan.md              # This file
├── research.md          # Phase 0: technology decisions
├── data-model.md        # Phase 1: state schema + post schema
└── quickstart.md        # Phase 1: implementation summary
```

### Source Code — New Files

```text
marketing_manager/
├── sub_agents/
│   ├── brand_voice_agent.py           # Phase 5: Brand identity profiling
│   ├── content_strategy_agent.py      # Phase 6: Content pillars + platform mix
│   ├── post_generation_agent.py       # Phase 7: Individual post generation
│   └── calendar_assembly_agent.py     # Phase 8: Calendar QA + assembly
├── prompts/
│   ├── brand_voice_prompts.py         # Phase 5 prompt template
│   ├── content_strategy_prompts.py    # Phase 6 prompt template
│   ├── post_generation_prompts.py     # Phase 7 prompt template
│   └── calendar_assembly_prompts.py   # Phase 8 prompt template
└── tools/
    └── calendar_export.py             # CSV export for social scheduling tools
```

### Source Code — Modified Files

```text
marketing_manager/
├── agent.py             # Add 4 new agents to pipeline sequence
├── callbacks.py         # Add 4 new state defaults, artifact map, output key map
├── settings.py          # Add content pipeline config (post count, calendar weeks)
└── tools/
    └── output_formatter.py  # Add content report compilation + summary format
```

**Structure Decision**: Follows existing flat sub_agents/ and prompts/ pattern. Each new agent is one file with one LlmAgent definition, matching the convention of existing agents (gtm_strategy_agent.py, campaign_planning_agent.py, etc.).

---

## Implementation Tasks

### Task 1: State & Configuration Foundation

**Files**: `callbacks.py`, `settings.py`

1. Add new state defaults to `STATE_DEFAULTS`:
   ```python
   "brand_identity": "No brand identity was produced.",
   "content_strategy": "No content strategy was produced.",
   "generated_posts": "No posts were generated.",
   "content_calendar": "No content calendar was produced.",
   ```

2. Add to `ARTIFACT_MAP`:
   ```python
   "brand_identity":    ("Phase 5", "09_brand_identity.md"),
   "content_strategy":  ("Phase 6", "10_content_strategy.md"),
   "generated_posts":   ("Phase 7", "11_generated_posts.md"),
   "content_calendar":  ("Phase 8", "12_content_calendar.md"),
   ```

3. Add to `AGENT_OUTPUT_KEY_MAP`:
   ```python
   "BrandVoiceAgent":       "brand_identity",
   "ContentStrategyAgent":  "content_strategy",
   "PostGenerationAgent":   "generated_posts",
   "CalendarAssemblyAgent": "content_calendar",
   ```

4. Add to `settings.py`:
   ```python
   CONTENT_POST_COUNT = _env_int("MM_CONTENT_POST_COUNT", 21)
   CONTENT_CALENDAR_WEEKS = _env_int("MM_CONTENT_CALENDAR_WEEKS", 3)
   ```

### Task 2: Brand Voice Agent (Phase 5)

**Files**: `prompts/brand_voice_prompts.py`, `sub_agents/brand_voice_agent.py`

**Prompt design** — inject these state keys:
- `{product_description}` — what the product is
- `{target_market}` — who the audience is
- `{competitive_analysis}` — competitor branding data
- `{gtm_strategy}` — positioning and differentiation
- `{campaign_plan}` — channel strategy and messaging themes

**Output**: Structured markdown brand identity document with:
- Colors (primary, secondary, accent with hex codes)
- Typography (heading + body font recommendations)
- Tone attributes (3-5 adjectives)
- Voice do's and don'ts
- 2-3 audience personas
- Messaging framework (brand promise, value props, taglines)

**Agent definition** — follows existing pattern:
```python
brand_voice_agent = LlmAgent(
    name="BrandVoiceAgent",
    model=SUB_AGENT_MODEL,
    description="Creates brand identity document with voice, visuals, and personas",
    instruction=BRAND_VOICE_INSTRUCTION,
    output_key="brand_identity",
    before_agent_callback=ensure_state_defaults,
    after_agent_callback=save_agent_artifact,
)
```

### Task 3: Content Strategy Agent (Phase 6)

**Files**: `prompts/content_strategy_prompts.py`, `sub_agents/content_strategy_agent.py`

**Prompt design** — inject:
- `{brand_identity}` — tone, voice, personas from Phase 5
- `{campaign_plan}` — channels, objectives, KPIs
- `{target_market}`, `{geographical_region}`

**Output**: Structured markdown with:
- 4-6 content pillars (name, description, % allocation, example topics)
- Platform strategies (Instagram, TikTok, LinkedIn, X) with format types, frequency, optimal times
- Content mix ratios
- Hashtag strategy (branded + niche + trending sets)
- Weekly posting schedule template

### Task 4: Post Generation Agent (Phase 7)

**Files**: `prompts/post_generation_prompts.py`, `sub_agents/post_generation_agent.py`

**Prompt design** — inject:
- `{brand_identity}` — voice and tone
- `{content_strategy}` — pillars, platform rules, hashtag sets
- `{campaign_plan}` — messaging themes
- `{product_description}` — product context

**Output**: JSON array of 14-21 post objects. Each post:
```json
{
  "post_number": 1,
  "platform": "Instagram",
  "post_type": "Carousel",
  "content_pillar": "Education",
  "caption": "Hook line here\n\nBody text...\n\nCTA: What's your take?",
  "hashtags": ["#branded", "#niche", "#trending"],
  "visual_direction": "Overhead flat lay of...",
  "posting_day": "Monday",
  "posting_time": "9:00 AM",
  "cta_type": "question"
}
```

**Key prompt rules**:
- Every caption starts with a hook (first line visible in feed)
- Exactly one CTA per post
- Hashtags: 3 branded + 5 niche + 2-4 trending
- Visual direction specific enough for a designer or AI image tool
- Vary formats (no same type on consecutive days)
- Distribute evenly across content pillars

### Task 5: Calendar Assembly Agent (Phase 8)

**Files**: `prompts/calendar_assembly_prompts.py`, `sub_agents/calendar_assembly_agent.py`

**Prompt design** — inject:
- `{generated_posts}` — raw JSON array from Phase 7
- `{content_strategy}` — validation rules (pillar %, platform timing)
- `{brand_identity}` — tone consistency check

**Output**: Markdown calendar with:
- Week-by-week table (Day | Time | Platform | Type | Caption Preview | Pillar)
- QA checklist results (pass/fail for each validation rule)
- Summary statistics: posts per platform, posts per pillar, total posts
- Flagged issues (if any)

**Validation rules embedded in prompt**:
1. Pillar distribution within 10% of target allocation
2. No repeated hashtag sets on consecutive posts
3. Tone consistent with brand voice
4. No same platform+format on consecutive days
5. Posting times match platform best practices

### Task 6: Calendar Export Tool

**File**: `tools/calendar_export.py`

**Function**: `export_calendar_csv(tool_context: ToolContext) -> dict`
- Reads `generated_posts` from state (JSON string)
- Parses into list of dicts
- Writes CSV to `output/<session_id>/content_calendar.csv`
- Columns: date, time, platform, post_type, caption, hashtags, visual_direction, content_pillar
- Returns `{"status": "success", "path": filepath, "post_count": N}`

### Task 7: Output Format Redesign

**File**: `tools/output_formatter.py`

**Changes**:
1. Add `compile_content_reports(executive_summary, tool_context)` tool:
   - Reads brand_identity, content_strategy, generated_posts, content_calendar from state
   - Saves full content report as `content_report_<timestamp>.md`
   - Saves structured JSON as `content_report_<timestamp>.json`
   - Calls `export_calendar_csv` to save CSV

2. Update report compiler agent prompt to produce **concise summary** format:
   ```
   ## Your Marketing Strategy is Ready

   ### Competitors (6 found)
   [One line per competitor with key differentiator]

   ### Key Insight
   [2-3 sentences summarizing the biggest market opportunity]

   ### Your Positioning
   [Brand promise + positioning statement]

   ### Content Calendar
   [X] posts across [N] platforms over [W] weeks
   - [Platform]: [count] posts ([formats])
   - ...

   ### Sample Posts
   [Show 2-3 best posts with caption preview]

   ### Files Saved
   - Full GTM Report: gtm_report_*.md
   - Content Calendar: content_calendar.csv
   - Brand Identity: 09_brand_identity.md
   ```

### Task 8: Pipeline Assembly

**File**: `agent.py`

**Changes**:
1. Import new agents:
   ```python
   from .sub_agents.brand_voice_agent import brand_voice_agent
   from .sub_agents.content_strategy_agent import content_strategy_agent
   from .sub_agents.post_generation_agent import post_generation_agent
   from .sub_agents.calendar_assembly_agent import calendar_assembly_agent
   ```

2. Insert new agents into `marketing_pipeline.sub_agents` after campaign planning, before report compiler:
   ```python
   sub_agents=[
       competitor_discovery_agent,    # Phase 0
       intelligence_gatherer,         # Phase 1
       competitive_analysis_agent,    # Phase 2
       gtm_strategy_agent,            # Phase 3
       campaign_planning_agent,       # Phase 4
       brand_voice_agent,             # Phase 5 (NEW)
       content_strategy_agent,        # Phase 6 (NEW)
       post_generation_agent,         # Phase 7 (NEW)
       calendar_assembly_agent,       # Phase 8 (NEW)
       report_compiler_agent,         # Phase 9 (renumbered)
       audit_agent,                   # Phase 10 (renumbered)
   ]
   ```

3. Add `export_calendar_csv` to report_compiler_agent tools (or create a dedicated content report compiler)

4. Update root agent welcome message to mention content calendar output

### Task 9: Update Report Compiler

**Files**: `sub_agents/report_compiler.py`, `tools/output_formatter.py`

- Add content sections to the compiled report
- Update the report compiler prompt to include brand identity, content strategy, and calendar summary
- Ensure the final chat output is a **clean summary** (not the full report)
- The full report remains in artifact files

### Task 10: Tests

**File**: `tests/test_pipeline.py`

Add tests for:
- New state defaults exist in `STATE_DEFAULTS`
- New artifact map entries exist
- New agent output key map entries exist
- CSV export handles valid JSON posts
- CSV export handles empty/malformed posts gracefully
- Post schema validation (required fields present)
- Calendar validation rules (pillar distribution, hashtag diversity)

---

## Implementation Order

```
Task 1 (foundation) → Task 2 → Task 3 → Task 4 → Task 5 → Task 6 → Task 7 → Task 8 → Task 9 → Task 10
     ↑ must be first    ↑ can be parallel with 3-5 if prompts are independent
```

Recommended sequence:
1. **Task 1** — state + config (unblocks everything)
2. **Tasks 2-5** — all 4 agents + prompts (can be written in parallel since they follow the same pattern)
3. **Task 6** — CSV export tool
4. **Task 7** — output format redesign
5. **Task 8** — pipeline assembly (wires everything together)
6. **Task 9** — report compiler updates
7. **Task 10** — tests

## Complexity Tracking

> No constitution violations — constitution is unpopulated template.
