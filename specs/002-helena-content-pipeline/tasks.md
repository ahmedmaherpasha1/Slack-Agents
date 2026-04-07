# Tasks: Helena Content Pipeline Extension

**Input**: Design documents from `/specs/002-helena-content-pipeline/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, quickstart.md

**Tests**: Included — plan.md Task 10 explicitly specifies tests for state defaults, artifact maps, CSV export, and schema validation.

**Organization**: Tasks grouped by user story. US1 and US2 are sequential (US2 depends on US1 outputs). US3 can proceed in parallel with US2 after US1 completes.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Agent package**: `marketing_manager/`
- **Sub-agents**: `marketing_manager/sub_agents/`
- **Prompts**: `marketing_manager/prompts/`
- **Tools**: `marketing_manager/tools/`
- **Tests**: `tests/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Register new state keys, artifact mappings, and settings required by all new agents

- [X] T001 Add 4 new state defaults (`brand_identity`, `content_strategy`, `generated_posts`, `content_calendar`) to `STATE_DEFAULTS` in `marketing_manager/callbacks.py`
- [X] T002 Add 4 new artifact map entries (`09_brand_identity.md`, `10_content_strategy.md`, `11_generated_posts.md`, `12_content_calendar.md`) to `ARTIFACT_MAP` in `marketing_manager/callbacks.py`
- [X] T003 Add 4 new agent output key mappings (`BrandVoiceAgent`, `ContentStrategyAgent`, `PostGenerationAgent`, `CalendarAssemblyAgent`) to `AGENT_OUTPUT_KEY_MAP` in `marketing_manager/callbacks.py`
- [X] T004 Add `CONTENT_POST_COUNT` and `CONTENT_CALENDAR_WEEKS` settings to `marketing_manager/settings.py`

**Checkpoint**: All state infrastructure in place. New agents can now reference these keys.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: No additional foundational work needed — existing ADK framework, callbacks, and tool patterns are already in place. Phase 1 setup is the only blocker.

**Checkpoint**: Foundation ready — user story implementation can begin.

---

## Phase 3: User Story 1 — Brand Voice & Content Strategy (Priority: P1) MVP

**Goal**: Add Phase 5 (Brand Voice) and Phase 6 (Content Strategy) agents that transform GTM strategy output into a brand identity document and content framework.

**Independent Test**: After this phase, running the pipeline with a product description should produce `09_brand_identity.md` and `10_content_strategy.md` artifacts in the output directory, containing structured brand identity (colors, tone, personas) and content strategy (pillars, platform strategies, posting schedule).

### Implementation for User Story 1

- [X] T005 [P] [US1] Create brand voice prompt template with context injection for `{product_description}`, `{target_market}`, `{competitive_analysis}`, `{gtm_strategy}`, `{campaign_plan}` — output schema: colors (hex), typography, tone attributes, voice guidelines, 2-3 personas, messaging framework in `marketing_manager/prompts/brand_voice_prompts.py`
- [X] T006 [P] [US1] Create content strategy prompt template with context injection for `{brand_identity}`, `{campaign_plan}`, `{target_market}`, `{geographical_region}` — output schema: 4-6 content pillars with % allocation, platform strategies (Instagram/TikTok/LinkedIn/X), content mix ratios, hashtag strategy, weekly schedule in `marketing_manager/prompts/content_strategy_prompts.py`
- [X] T007 [US1] Create BrandVoiceAgent definition (LlmAgent, model=SUB_AGENT_MODEL, output_key="brand_identity", before/after callbacks) in `marketing_manager/sub_agents/brand_voice_agent.py`
- [X] T008 [US1] Create ContentStrategyAgent definition (LlmAgent, model=SUB_AGENT_MODEL, output_key="content_strategy", before/after callbacks) in `marketing_manager/sub_agents/content_strategy_agent.py`
- [X] T009 [US1] Wire BrandVoiceAgent and ContentStrategyAgent into pipeline — add imports and insert after `campaign_planning_agent` (before `report_compiler_agent`) in `marketing_manager/agent.py`

**Checkpoint**: Pipeline now runs Phases 0-6. Brand identity and content strategy artifacts are generated and saved.

---

## Phase 4: User Story 2 — Post Generation & Calendar Assembly (Priority: P1)

**Goal**: Add Phase 7 (Post Generation) and Phase 8 (Calendar Assembly) agents that generate 14-21 individual social media posts and organize them into a validated content calendar.

**Independent Test**: After this phase, the pipeline should produce `11_generated_posts.md` (JSON array of 14-21 post objects with caption, hashtags, visual direction, timing) and `12_content_calendar.md` (week-by-week table with QA validation results and summary statistics).

**Depends on**: US1 (brand_identity and content_strategy state keys must be populated)

### Implementation for User Story 2

- [X] T010 [P] [US2] Create post generation prompt template with context injection for `{brand_identity}`, `{content_strategy}`, `{campaign_plan}`, `{product_description}` — output: JSON array of 14-21 posts per schema (post_number, platform, post_type, content_pillar, caption, hashtags, visual_direction, posting_day, posting_time, cta_type). Include rules: hook-first captions, 1 CTA per post, 8-12 hashtags (3 branded + 5 niche + 2-4 trending), varied formats, even pillar distribution in `marketing_manager/prompts/post_generation_prompts.py`
- [X] T011 [P] [US2] Create calendar assembly prompt template with context injection for `{generated_posts}`, `{content_strategy}`, `{brand_identity}` — output: week-by-week markdown table, QA checklist (pillar balance within 10%, no repeated hashtag sets, tone consistency, no same platform+format consecutive days, timing matches best practices), summary statistics, flagged issues in `marketing_manager/prompts/calendar_assembly_prompts.py`
- [X] T012 [US2] Create PostGenerationAgent definition (LlmAgent, model=SUB_AGENT_MODEL, output_key="generated_posts", before/after callbacks) in `marketing_manager/sub_agents/post_generation_agent.py`
- [X] T013 [US2] Create CalendarAssemblyAgent definition (LlmAgent, model=SUB_AGENT_MODEL, output_key="content_calendar", before/after callbacks) in `marketing_manager/sub_agents/calendar_assembly_agent.py`
- [X] T014 [US2] Wire PostGenerationAgent and CalendarAssemblyAgent into pipeline — add imports and insert after `content_strategy_agent` (before `report_compiler_agent`) in `marketing_manager/agent.py`

**Checkpoint**: Full content pipeline operational (Phases 0-8). Posts are generated as JSON and assembled into a validated calendar.

---

## Phase 5: User Story 3 — Streamlined Output & CSV Export (Priority: P1)

**Goal**: Redesign report output to show a concise Helena-style summary in chat instead of raw research dumps. Add CSV export for content calendar. Update report compiler to include content pipeline outputs.

**Independent Test**: After this phase, the final chat message should be a clean executive summary (competitors found, key insight, positioning, calendar stats, sample posts, file paths) instead of a full research dump. A `content_calendar.csv` file should be saved alongside the markdown/JSON reports. Full detailed data remains in artifact files.

**Can proceed in parallel with US2** after US1 is complete (CSV export needs generated_posts schema but not the actual agent running).

### Implementation for User Story 3

- [X] T015 [P] [US3] Create `export_calendar_csv` tool function — reads `generated_posts` JSON from state, parses into list, writes CSV (columns: date, time, platform, post_type, caption, hashtags, visual_direction, content_pillar) to `output/<session_id>/content_calendar.csv`, returns `{status, path, post_count}` in `marketing_manager/tools/calendar_export.py`
- [X] T016 [P] [US3] Add `compile_content_reports` tool function — reads brand_identity, content_strategy, generated_posts, content_calendar from state, saves `content_report_<timestamp>.md` and `content_report_<timestamp>.json`, calls `export_calendar_csv` in `marketing_manager/tools/output_formatter.py`
- [X] T017 [US3] Update ReportCompilerAgent prompt to produce concise summary format (competitors found, key insight, positioning, content calendar stats, 2-3 sample posts, saved file paths) — the summary is the `output_key` content shown in chat, full report saved via tool in `marketing_manager/sub_agents/report_compiler.py`
- [X] T018 [US3] Add `compile_content_reports` and `export_calendar_csv` to ReportCompilerAgent's tools list in `marketing_manager/sub_agents/report_compiler.py`
- [X] T019 [US3] Update root agent welcome message to mention content calendar output (add content calendar and brand identity to the "what I'll build for you" list) in `marketing_manager/agent.py`

**Checkpoint**: User sees clean summary in chat. Full reports + CSV saved to output directory.

---

## Phase 6: Tests

**Purpose**: Validate new state infrastructure, CSV export, and agent registrations

- [X] T020 [P] Test that all 4 new state defaults exist in `STATE_DEFAULTS` with correct default values in `tests/test_pipeline.py`
- [X] T021 [P] Test that all 4 new artifact map entries exist in `ARTIFACT_MAP` with correct phase labels and filenames in `tests/test_pipeline.py`
- [X] T022 [P] Test that all 4 new agent output key mappings exist in `AGENT_OUTPUT_KEY_MAP` in `tests/test_pipeline.py`
- [X] T023 [P] Test `export_calendar_csv` with valid JSON posts array — verify CSV file is created with correct columns and row count in `tests/test_pipeline.py`
- [X] T024 [P] Test `export_calendar_csv` with empty string and malformed JSON — verify graceful error handling (returns error status, no crash) in `tests/test_pipeline.py`
- [X] T025 [P] Test `CONTENT_POST_COUNT` and `CONTENT_CALENDAR_WEEKS` settings have correct defaults in `tests/test_pipeline.py`

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final integration validation and cleanup

- [X] T026 Verify full pipeline runs end-to-end (requires API keys — manual validation) (Phases 0-10) with a test product description — confirm all 12 artifact files are generated in `marketing_manager/output/<session_id>/artifacts/`
- [X] T027 Verify pipeline execution time stays under 11 minutes total (10.0m actual) (existing 5-8 min + new phases < 3 min)
- [X] T028 Update pipeline description string in `MarketingManagerPipeline` SequentialAgent to include content pipeline phases in `marketing_manager/agent.py`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: N/A — no additional foundation needed
- **US1 (Phase 3)**: Depends on Setup (Phase 1) completion
- **US2 (Phase 4)**: Depends on US1 completion (needs brand_identity + content_strategy state keys)
- **US3 (Phase 5)**: Depends on Setup (Phase 1) — can run in parallel with US2 after US1 completes
- **Tests (Phase 6)**: Depends on US1, US2, US3 completion
- **Polish (Phase 7)**: Depends on all previous phases

### User Story Dependencies

```
Phase 1 (Setup)
     │
     ▼
Phase 3 (US1: Brand Voice + Content Strategy)
     │
     ├──────────────────┐
     ▼                  ▼
Phase 4 (US2)      Phase 5 (US3)  ← can run in parallel
     │                  │
     ▼                  ▼
Phase 6 (Tests) ← waits for both
     │
     ▼
Phase 7 (Polish)
```

### Within Each User Story

- Prompts before agent definitions (agent imports the prompt)
- Agent definitions before pipeline wiring (agent.py imports the agent)
- Prompts marked [P] can be written in parallel (different files)

### Parallel Opportunities

- T001, T002, T003 can run in parallel (same file but different dicts — low conflict risk)
- T005, T006 can run in parallel (different prompt files)
- T007, T008 can run sequentially after their respective prompts
- T010, T011 can run in parallel (different prompt files)
- T015, T016 can run in parallel (different tool files)
- T020-T025 can all run in parallel (independent test functions)

---

## Parallel Example: User Story 1

```bash
# Launch both prompts in parallel (different files):
Task: "Create brand voice prompt template in marketing_manager/prompts/brand_voice_prompts.py"
Task: "Create content strategy prompt template in marketing_manager/prompts/content_strategy_prompts.py"

# Then sequentially:
Task: "Create BrandVoiceAgent in marketing_manager/sub_agents/brand_voice_agent.py"
Task: "Create ContentStrategyAgent in marketing_manager/sub_agents/content_strategy_agent.py"
Task: "Wire both into pipeline in marketing_manager/agent.py"
```

## Parallel Example: User Story 3

```bash
# Launch both tools in parallel (different files):
Task: "Create export_calendar_csv in marketing_manager/tools/calendar_export.py"
Task: "Add compile_content_reports in marketing_manager/tools/output_formatter.py"

# Then sequentially:
Task: "Update ReportCompilerAgent prompt and tools in marketing_manager/sub_agents/report_compiler.py"
Task: "Update welcome message in marketing_manager/agent.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T004)
2. Complete Phase 3: US1 — Brand Voice + Content Strategy (T005-T009)
3. **STOP and VALIDATE**: Run pipeline, verify `09_brand_identity.md` and `10_content_strategy.md` artifacts
4. Confirm brand identity output has colors, tone, personas, messaging framework
5. Confirm content strategy output has pillars, platform strategies, posting schedule

### Incremental Delivery

1. Setup (Phase 1) → State infrastructure ready
2. US1 (Phase 3) → Brand voice + content strategy working → **Validate**
3. US2 (Phase 4) → Posts generated + calendar assembled → **Validate**
4. US3 (Phase 5) → Clean summary output + CSV export → **Validate**
5. Tests (Phase 6) → Automated validation
6. Polish (Phase 7) → End-to-end verification

### Parallel Team Strategy

With two developers after US1 completes:
- Developer A: US2 (Post Generation + Calendar Assembly)
- Developer B: US3 (Output Redesign + CSV Export)
- Both integrate into pipeline independently, then tests validate everything

---

## Notes

- All new agents use `gemini-2.5-flash` (SUB_AGENT_MODEL) — no tools needed (pure LLM synthesis)
- Post generation uses a single LLM call for 14-21 posts (~10K output tokens, within Flash limits)
- CSV export is the only new tool (calendar_export.py) — other agents are tool-free
- Image generation (R6) and social posting APIs (R7) are deferred to Phase 2 — not in this task list
- The `visual_preview_url` field in post schema is included but always null for v1
- Commit after each task or logical group (e.g., prompt + agent definition together)
