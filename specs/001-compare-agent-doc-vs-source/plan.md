# Implementation Plan: Compare Helena AI Blueprint vs Marketing Manager Source Code

**Branch**: `001-compare-agent-doc-vs-source` | **Date**: 2026-04-07 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-compare-agent-doc-vs-source/spec.md`

## Summary

Comparison of the Helena AI Reverse Engineering Blueprint (a social media content calendar agent) against the Marketing Manager source code (a GTM strategy agent). Both use multi-agent pipeline architectures with accumulated shared state, but they solve fundamentally different problems: Helena generates publishable social media posts, while Marketing Manager generates strategic competitive intelligence reports.

## Technical Context

**Language/Version**: Python 3.10+ (source code), Framework-agnostic (document)
**Primary Dependencies**: Google ADK v1.0+ (source), LangGraph/CrewAI suggested (document)
**Storage**: File system artifacts (source), Supabase/PostgreSQL suggested (document)
**Testing**: pytest + pytest-asyncio (source)
**Target Platform**: Web (both)
**Project Type**: Multi-agent AI application
**Performance Goals**: 5-8 min full pipeline (source), 2-5 min estimated (document)
**Constraints**: API rate limits, token costs, tool budgets
**Scale/Scope**: Single-user sessions (both)

## Constitution Check

*GATE: Pass — constitution template is unpopulated (default placeholders), no project-specific constraints defined.*

No constitution violations to check — the constitution file contains only template placeholders without project-specific principles.

## Project Structure

### Documentation (this feature)

```text
specs/001-compare-agent-doc-vs-source/
├── plan.md              # This file
├── research.md          # Phase 0 output: 10-dimension comparison
├── data-model.md        # Phase 1 output: state schema comparison
└── quickstart.md        # Phase 1 output: summary and bridging guidance
```

### Source Code (repository root)

```text
marketing_manager/
├── agent.py                  # Root orchestrator + 7-phase pipeline
├── settings.py               # Environment-driven config
├── callbacks.py              # Agent lifecycle + artifact saving
├── usage.py                  # Token counting + API metrics
├── __init__.py               # ADK entry point
├── tools/                    # 6 tool modules (908 lines)
│   ├── web_research.py       # Tavily search
│   ├── scraping.py           # crawl4ai browser pool
│   ├── website_analyzer.py   # URL analysis
│   ├── context_tools.py      # State management
│   ├── output_formatter.py   # Report compilation
│   └── cache.py              # Redis/in-memory cache
├── sub_agents/               # 8 agent definitions
│   ├── competitor_discovery_agent.py
│   ├── research_agent.py
│   ├── competitive_analysis_agent.py
│   ├── gtm_strategy_agent.py
│   ├── campaign_planning_agent.py
│   ├── report_compiler.py
│   └── audit_agent.py
├── prompts/                  # Agent instructions
│   ├── competitor_discovery_prompts.py
│   ├── research_prompts.py
│   ├── analysis_prompts.py
│   ├── strategy_prompts.py
│   ├── campaign_prompts.py
│   └── audit_prompts.py
└── output/                   # Generated deliverables
```

**Structure Decision**: Existing repository structure — analysis only, no code changes in this spec.

## Key Findings

### Agent Pipeline Comparison

| Dimension | Helena AI (Document) | Marketing Manager (Source) |
|-----------|---------------------|---------------------------|
| **Agents** | 6 + orchestrator | 8 + orchestrator + pipeline |
| **Parallelism** | None (linear) | Phase 1: 3 agents parallel |
| **Orchestration** | LangGraph/CrewAI (suggested) | Google ADK (actual) |
| **LLM** | GPT-4/Claude (suggested) | Gemini 2.5 Pro/Flash (actual) |
| **State Model** | Nested typed JSON | Flat string key-value |
| **Output** | Content calendar + posts | GTM report (MD + JSON) |

### Gap Analysis

**Helena has, source code lacks:**
- Brand voice profiling (colors, tone, typography)
- Content pillar framework
- Individual post generation (captions, hashtags, visuals)
- Calendar assembly with scheduling
- Image generation integration
- Social media posting integration

**Source code has, Helena lacks:**
- Parallel agent execution
- Automated competitor discovery (dedicated Phase 0)
- Audit/trust scoring with claim verification
- Production infrastructure (Docker, Redis, retry/backoff)
- Usage tracking and cost visibility
- Tool budgets per agent
- Graceful degradation with state defaults

### Shared Patterns
- Sequential pipeline with accumulated shared context
- Web search for real-time competitor research
- Central orchestrator managing the pipeline
- Streaming progress to chat UI
- Separate prompt templates from agent logic

## Complexity Tracking

> No constitution violations — constitution is unpopulated template.
