# Quickstart: Helena Content Pipeline Extension

## What This Adds

4 new pipeline phases that transform the existing GTM strategy output into publishable social media content, plus a streamlined summary output format.

**Before**: Marketing Manager stops at GTM report (strategy-level output)
**After**: Marketing Manager continues through brand voice → content strategy → post generation → content calendar (execution-level output)

## New Pipeline Flow

```
[Existing Phases 0-4] → GTM Strategy + Campaign Plan
        │
        ▼
Phase 5: Brand Voice Agent → Brand identity, tone, personas
        │
        ▼
Phase 6: Content Strategy Agent → Pillars, platform mix, schedule
        │
        ▼
Phase 7: Post Generation Agent → 14-21 individual posts (JSON)
        │
        ▼
Phase 8: Calendar Assembly Agent → Organized calendar + QA
        │
        ▼
[Summary Report] → Clean executive summary (chat) + full files (disk)
```

## New Files to Create

| File | Purpose |
|------|---------|
| `sub_agents/brand_voice_agent.py` | Phase 5 agent definition |
| `sub_agents/content_strategy_agent.py` | Phase 6 agent definition |
| `sub_agents/post_generation_agent.py` | Phase 7 agent definition |
| `sub_agents/calendar_assembly_agent.py` | Phase 8 agent definition |
| `prompts/brand_voice_prompts.py` | Phase 5 prompt template |
| `prompts/content_strategy_prompts.py` | Phase 6 prompt template |
| `prompts/post_generation_prompts.py` | Phase 7 prompt template |
| `prompts/calendar_assembly_prompts.py` | Phase 8 prompt template |
| `tools/calendar_export.py` | CSV export tool for calendar |

## Files to Modify

| File | Change |
|------|--------|
| `agent.py` | Add new agents to pipeline, update imports |
| `callbacks.py` | Add new state defaults, artifact map entries, agent output key map |
| `settings.py` | Add content pipeline settings (post count, calendar duration) |
| `tools/output_formatter.py` | Add content report compilation, update summary format |

## Deferred (Phase 2)

- Image generation integration (DALL-E 3 / Flux)
- Direct social platform posting (Buffer/Hootsuite API)
