# 🎯 Marketing Manager — Multi-Agent Framework

> An extensible multi-agent AI system built on [Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/) that delivers comprehensive Go-to-Market strategies backed by real-time competitive intelligence.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Google ADK](https://img.shields.io/badge/Google%20ADK-1.0+-green.svg)](https://google.github.io/adk-docs/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
  - [Agent Hierarchy](#agent-hierarchy)
  - [Data Flow](#data-flow)
  - [ADK Patterns Used](#adk-patterns-used)
- [Use Case Scenario](#use-case-scenario)
- [Project Structure](#project-structure)
- [Setup & Installation](#setup--installation)
  - [Prerequisites](#prerequisites)
  - [Local Development](#local-development)
  - [Docker (Recommended for Production)](#docker-recommended-for-production)
  - [Configure API Keys](#configure-api-keys)
- [Running the Agent](#running-the-agent)
  - [ADK Dev UI (Recommended)](#adk-dev-ui-recommended)
  - [Programmatic Usage](#programmatic-usage)
  - [Docker](#docker)
- [Pipeline Deep Dive](#pipeline-deep-dive)
  - [Phase 1: Real-Time Intelligence Gathering](#phase-1-real-time-intelligence-gathering)
  - [Phase 2: Competitive Analysis & Synthesis](#phase-2-competitive-analysis--synthesis)
  - [Phase 3: GTM Strategy Formulation](#phase-3-gtm-strategy-formulation)
  - [Phase 4: Tactical Campaign Planning](#phase-4-tactical-campaign-planning)
  - [Phase 5: Report Compilation](#phase-5-report-compilation)
  - [Phase 6: Audit & Trust Scoring](#phase-6-audit--trust-scoring)
- [Tools Reference](#tools-reference)
- [Output Deliverables](#output-deliverables)
- [Pipeline Hardening](#pipeline-hardening)
- [Usage Tracking](#usage-tracking)
- [Configuration](#configuration)
- [Testing](#testing)
- [Extending the Framework](#extending-the-framework)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

---

## Overview

The **Marketing Manager** is a production-ready, multi-agent AI system that automates the entire process of building a Go-to-Market (GTM) strategy. Just give it a product idea **or a website URL** — it handles everything else, including finding your competitors automatically.

It orchestrates **10 specialized agents** through a **7-phase pipeline** to deliver:

- ✅ **Two ways to start** — describe your idea in text, or drop a URL and let it read your website
- ✅ **Automated competitor discovery** — no need to know your competitors; the pipeline finds them
- ✅ Real-time competitive intelligence from live web data (crawl4ai + Tavily)
- ✅ Structured competitive analysis (market map, feature matrix, SWOT)
- ✅ Complete GTM strategy (ICP, positioning, launch phases)
- ✅ Tactical campaign plan (SMART objectives, channels, budget, KPIs)
- ✅ Professional reports in both Markdown and JSON formats
- ✅ Per-agent artifact saving with execution metrics
- ✅ API usage tracking with tiktoken token counting
- ✅ Redis-backed caching with in-memory fallback
- ✅ Docker infrastructure with Redis and Makefile automation

The framework is designed to be **extensible** — the Marketing Manager is the first "skill," and the architecture supports adding additional skills (Sales, Product, Finance, etc.) by registering new sub-agent modules with the root orchestrator.

---

## Architecture

### Agent Hierarchy

```mermaid
graph TD
    Root["🎯 MarketingManager<br/><i>LlmAgent — gemini-2.5-pro</i><br/>Tools: prepare_analysis, analyze_website"]
    Pipeline["📋 MarketingManagerPipeline<br/><i>SequentialAgent</i>"]

    Phase0["🔍 CompetitorDiscoveryAgent<br/><i>Phase 0 — gemini-2.5-flash</i><br/>Tools: tavily_search, scrape_page, store_competitors<br/>→ competitor_discovery_report"]

    subgraph Phase1["Phase 1: Intelligence Gathering (Parallel)"]
        CR["🔍 CompetitorResearchAgent<br/><i>gemini-2.5-flash</i><br/>Tools: tavily_search, scrape_page<br/>→ competitor_research"]
        AS["💬 AudienceSentimentAgent<br/><i>gemini-2.5-flash</i><br/>Tools: tavily_search, scrape_page<br/>→ audience_sentiment"]
        AI["📢 AdIntelligenceAgent<br/><i>gemini-2.5-flash</i><br/>Tools: tavily_search, scrape_page<br/>→ ad_intelligence"]
    end

    CA["📊 CompetitiveAnalysisAgent<br/><i>Phase 2 — gemini-2.5-flash</i><br/>→ competitive_analysis"]
    GTM["🚀 GTMStrategyAgent<br/><i>Phase 3 — gemini-2.5-flash</i><br/>→ gtm_strategy"]
    CP["📣 CampaignPlanningAgent<br/><i>Phase 4 — gemini-2.5-flash</i><br/>→ campaign_plan"]
    RC["📝 ReportCompilerAgent<br/><i>Phase 5 — gemini-2.5-flash</i><br/>Tools: compile_and_save_reports<br/>→ final_report"]
    AU["🔎 AuditAgent<br/><i>Phase 6 — gemini-2.5-flash</i><br/>Tools: save_audit_report<br/>→ audit_report"]

    Root -->|"prepare_analysis / analyze_website"| Root
    Root -->|transfer_to_agent| Pipeline
    Pipeline --> Phase0
    Phase0 --> Phase1
    Phase1 --> CA
    CA --> GTM
    GTM --> CP
    CP --> RC
    RC --> AU
```

### Data Flow

Data passes between agents via **ADK's shared session state** using `output_key` and `{state_key}` instruction templating:

```mermaid
flowchart TD
    subgraph P1["Phase 1 — Parallel Research"]
        direction LR
        CR["🔍 Competitor<br/>Research Agent"]
        AS["💬 Audience<br/>Sentiment Agent"]
        AI["📢 Ad Intelligence<br/>Agent"]
    end

    CR -->|"competitor_research"| CA
    AS -->|"audience_sentiment"| CA
    AI -->|"ad_intelligence"| CA

    CA["📊 Competitive Analysis Agent<br/><i>Market Map · Feature Matrix · SWOT</i>"]

    CA -->|"competitive_analysis"| GTM
    CA -->|"competitive_analysis"| CP

    GTM["🚀 GTM Strategy Agent<br/><i>ICP · Positioning · Launch Phases</i>"]

    GTM -->|"gtm_strategy"| CP

    CP["📣 Campaign Planning Agent<br/><i>SMART Goals · Channels · KPIs</i>"]

    CA -->|"competitive_analysis"| RC
    GTM -->|"gtm_strategy"| RC
    CP -->|"campaign_plan"| RC

    RC["📝 Report Compiler Agent"]

    CR -->|"competitor_research"| AU
    AS -->|"audience_sentiment"| AU
    AI -->|"ad_intelligence"| AU
    CA -->|"competitive_analysis"| AU
    GTM -->|"gtm_strategy"| AU
    CP -->|"campaign_plan"| AU

    AU["🔎 Audit Agent<br/><i>Trust Scoring · Source Verification</i>"]

    RC -->|"saves"| MD["📄 gtm_report.md"]
    RC -->|"saves"| JSON["📋 gtm_report.json"]
    RC -->|"saves"| USAGE["📊 usage_report.json"]
    AU -->|"saves"| AUDIT["🔎 audit_report.json"]
```

### ADK Patterns Used

| Pattern | Where Used | Purpose |
|---------|-----------|---------|
| `SequentialAgent` | `MarketingManagerPipeline` | Ensures 7 phases run in strict order |
| `ParallelAgent` | `IntelligenceGatherer` | 3 research agents run concurrently |
| `output_key` | All sub-agents | Stores output in shared session state |
| `{state_key}` templating | Agent instructions | Reads predecessor outputs from state |
| `before_agent_callback` | All sub-agents | Pre-populates state defaults; skips Phase 0 if competitors already provided |
| `after_agent_callback` | All pipeline agents | Saves individual artifacts to `output/<session_id>/artifacts/` |
| Custom `FunctionTool` | Tavily, scraping, file output | Extends agent capabilities |
| `ToolContext` state access | `prepare_analysis`, `analyze_website`, `compile_and_save_reports` | Read/write session state from within tools |
| LLM-driven delegation | Root orchestrator | Routes to pipeline based on user intent |

---

## Use Case Scenario

**Persona:** A startup founder preparing to launch a new SaaS product.

### Option A — Describe your idea

> *"I'm launching a new AI scheduling tool for marketing agencies next month."*

No competitors needed — the pipeline discovers them automatically.

### Option B — Share your website URL

> *"https://myproduct.com — build me a GTM strategy"*

The agent reads the website, extracts the product description and target market, confirms the details with you, then kicks off the full pipeline.

**What the system does in both cases:**

1. **Phase 0 — Competitor Discovery:** Autonomously searches the web to identify 5–8 direct and indirect competitors; stores them for all downstream phases
2. **Phase 1:** Concurrently researches each competitor's pricing, features, user reviews, and ad strategies using live web data
3. **Phase 2:** Synthesizes research into a market map, feature comparison matrix, and SWOT analysis
4. **Phase 3:** Creates a complete GTM strategy with ICP, positioning framework, messaging hierarchy, and launch phases
5. **Phase 4:** Builds a tactical campaign brief with SMART objectives, channel strategies, budget allocation, and KPI measurement plan
6. **Phase 5:** Compiles everything into polished Markdown and JSON reports saved to `marketing_manager/output/`
7. **Phase 6:** Audits all key claims with per-section trust scores (0–100%)

---

## Project Structure

```
Slack_Agents/
├── pyproject.toml                          # Project metadata & dependencies
├── Dockerfile                              # Multi-stage Python 3.12 container
├── docker-compose.yml                      # App + Redis 7 service stack
├── Makefile                                # 16 automation targets (build, up, test, etc.)
├── .env.example                            # Template for environment variables
│
├── marketing_manager/                      # ADK agent package (root)
│   ├── __init__.py                         # ADK entry point: exports root_agent
│   ├── agent.py                            # Root orchestrator + pipeline assembly + ROOT_INSTRUCTION
│   ├── settings.py                         # Externalized config via env vars
│   ├── callbacks.py                        # Agent lifecycle callbacks (state, artifacts, logging)
│   ├── usage.py                            # API usage tracking with tiktoken token counting
│   ├── .env                                # API keys (GOOGLE_API_KEY, TAVILY_API_KEY)
│   │
│   ├── tools/                              # Custom tool functions
│   │   ├── __init__.py
│   │   ├── web_research.py                 # Tavily search with retries, rate limiting, caching
│   │   ├── scraping.py                     # crawl4ai scraper (persistent browser, retry, rate limit)
│   │   ├── website_analyzer.py             # analyze_website tool — scrape URL, save artifact
│   │   ├── context_tools.py                # State management (prepare_analysis, store_competitors)
│   │   ├── cache.py                        # Redis / in-memory cache abstraction
│   │   └── output_formatter.py             # Compile & save final reports (MD + JSON + usage)
│   │
│   ├── sub_agents/                         # Agent definitions (one per phase)
│   │   ├── __init__.py
│   │   ├── competitor_discovery_agent.py   # Phase 0: Automated competitor discovery
│   │   ├── research_agent.py               # Phase 1: 3 parallel research agents
│   │   ├── competitive_analysis_agent.py   # Phase 2: Analysis & synthesis
│   │   ├── gtm_strategy_agent.py           # Phase 3: GTM strategy
│   │   ├── campaign_planning_agent.py      # Phase 4: Campaign planning
│   │   ├── report_compiler.py              # Phase 5: Report compilation
│   │   └── audit_agent.py                  # Phase 6: Audit & trust scoring
│   │
│   ├── prompts/                            # Detailed agent instructions (budget-injected templates)
│   │   ├── __init__.py
│   │   ├── competitor_discovery_prompts.py # Phase 0 prompt
│   │   ├── research_prompts.py             # Phase 1 prompts (3 research agents)
│   │   ├── analysis_prompts.py             # Phase 2 prompt (competitive analysis)
│   │   ├── strategy_prompts.py             # Phase 3 prompt (GTM strategy)
│   │   ├── campaign_prompts.py             # Phase 4 prompt (campaign planning)
│   │   └── audit_prompts.py                # Phase 6 prompt (audit & trust scoring)
│   │
│   └── output/                             # Generated deliverables (gitignored)
│       └── <session_id>/                   # Per-session output directory
│           ├── gtm_report_*.md             # Final Markdown report (includes Part 0 discovery)
│           ├── gtm_report_*.json           # Final JSON report
│           ├── audit_report.json           # Trust scores + verified/unverified claims
│           ├── usage_report.json           # API usage & token counts
│           ├── pipeline.log                # Full execution log
│           ├── run_history.log             # Run versioning log
│           └── artifacts/                  # Individual agent artifacts (saved as pipeline runs)
│               ├── 00_website_analysis.md  # (if URL was provided)
│               ├── 01_competitor_discovery.md
│               ├── 02_competitor_research.md
│               ├── 03_audience_sentiment.md
│               ├── 04_ad_intelligence.md
│               ├── 05_competitive_analysis.md
│               ├── 06_gtm_strategy.md
│               ├── 07_campaign_plan.md
│               └── 08_audit_report.md
│
└── tests/
    ├── test_pipeline.py                    # 55 unit tests (validation, retry, cache, usage, scraping)
    └── test_e2e.py                         # End-to-end integration test with real APIs
```

---

## Setup & Installation

### Prerequisites

| Requirement | Version | Purpose |
|------------|---------|---------|
| Python | 3.10+ | Runtime |
| Google API Key | — | Gemini model access |
| Tavily API Key | — | AI-optimized web search |
| Docker & Docker Compose | (optional) | Containerized deployment with Redis |

### Local Development

```bash
# Clone or navigate to the project
cd Slack_Agents

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate    # macOS/Linux
# .venv\Scripts\activate.bat  # Windows CMD

# Install in editable mode (installs all dependencies)
pip install -e .

# Required: download Playwright's Chromium browser used by crawl4ai for JS-rendered page scraping
crawl4ai-setup
# or equivalently: python -m playwright install --with-deps chromium
```

### Docker (Recommended for Production)

Docker provides a pre-configured environment with Redis caching:

```bash
# Copy the env template and fill in your API keys
cp .env.example marketing_manager/.env

# Build and start (app + Redis)
make up

# Or without Make:
docker compose up --build -d
```

See the [Docker](#docker) section below for all available Make targets.

### Configure API Keys

Edit `marketing_manager/.env` with your actual keys:

```env
# Google Gemini API Key (required)
# Get yours at: https://aistudio.google.com/apikey
GOOGLE_API_KEY=your_actual_google_api_key

# Tavily API Key (required for AI-optimized search)
# Get yours at: https://tavily.com (free tier: 1000 searches/month)
TAVILY_API_KEY=your_actual_tavily_api_key

# Redis (optional — falls back to in-memory cache if not set)
REDIS_URL=redis://localhost:6379/0
```

> **Alternative Google Auth:** Instead of `GOOGLE_API_KEY`, you can set `GOOGLE_GENAI_USE_VERTEXAI=TRUE` and authenticate via `gcloud auth application-default login` if you prefer Vertex AI.

---

## Running the Agent

### ADK Dev UI (Recommended)

The ADK Dev UI provides a browser-based interactive chat interface with agent debugging tools:

```bash
# Make sure you're in the PARENT directory of marketing_manager/
cd Slack_Agents

# Activate the virtual environment
source .venv/bin/activate

# Launch the ADK Dev UI
adk web
```

Then:
1. Open the URL shown in terminal (typically `http://localhost:8000`)
2. Select **`marketing_manager`** from the agent dropdown
3. Start with a greeting (`hi`, `hello`) to see the welcome message, or jump straight in with your idea or URL

The Dev UI shows:
- Real-time agent execution trace
- Which sub-agent is currently active
- Tool calls and their responses
- Session state values
- Full event history

### Programmatic Usage

You can also invoke the agent programmatically in Python:

```python
import asyncio
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from marketing_manager.agent import root_agent

APP_NAME = "marketing_manager"
USER_ID = "user_1"
SESSION_ID = "session_1"


async def main():
    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
        state={
            # Pre-set state keys if you want to skip the extraction step
            "product_description": "AI scheduling tool for marketing agencies",
            "competitors": "Calendly, Chili Piper",
            "target_market": "Marketing agencies",
            "launch_timeline": "Next month",
        },
    )

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    prompt = (
        "I'm launching a new AI scheduling tool for marketing agencies next month. "
        "My main competitors are Calendly and Chili Piper. "
        "Can you help me analyze their current strategies, build a Go-to-Market plan, "
        "and create a campaign brief for my launch?"
    )

    message = types.Content(
        role="user",
        parts=[types.Part(text=prompt)],
    )

    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=SESSION_ID,
        new_message=message,
    ):
        if event.is_final_response():
            print("Final Response:", event.content.parts[0].text)


asyncio.run(main())
```

### Docker

The project includes full Docker infrastructure with Redis caching:

```bash
# Build and start all services
make up              # docker compose up --build -d

# View logs
make logs            # docker compose logs -f

# Open a shell in the container
make shell           # docker compose exec app bash

# Run unit tests in container
make test            # docker compose exec app pytest

# Stop services
make down            # docker compose down

# Full list of targets
make help
```

**Available Make targets:**

| Target | Description |
|--------|-------------|
| `make build` | Build Docker image |
| `make up` | Build and start app + Redis |
| `make down` | Stop and remove containers |
| `make restart` | Restart services |
| `make logs` | Tail container logs |
| `make shell` | Open bash in app container |
| `make test` | Run unit tests |
| `make test-e2e` | Run E2E integration test |
| `make lint` | Run linter (if configured) |
| `make clean` | Remove containers, volumes, images |
| `make redis-cli` | Open Redis CLI |
| `make status` | Show container status |

---

## Pipeline Deep Dive

### Phase 0: Automated Competitor Discovery

**Agent:** `CompetitorDiscoveryAgent` (`LlmAgent`)  
**Model:** `gemini-2.5-flash`  
**Tools:** `tavily_search`, `tavily_search_with_context`, `scrape_page`, `store_competitors`  
**Skipped automatically** if the user explicitly provided competitors

Autonomously researches the market to identify 5–8 direct and indirect competitors before any other phase begins. Searches review platforms (G2, Capterra), market reports, and industry databases.

**Deliverables:**
- Detailed per-competitor profiles (overview, target market, pricing, strengths/weaknesses)
- Market landscape overview with segment summary
- Research log table (query → sources used)
- Final competitor list stored in session state for all downstream phases

**Artifact saved:** `01_competitor_discovery.md`

---

### Phase 1: Real-Time Intelligence Gathering

**Agent Type:** `ParallelAgent` wrapping 3 `LlmAgent` instances  
**Model:** `gemini-2.5-flash`  
**Execution:** All 3 agents run **concurrently** for speed

| Sub-Agent | Focus | Tools | Output Key |
|-----------|-------|-------|------------|
| `CompetitorResearchAgent` | Pricing pages, feature lists, product positioning, market presence | `tavily_search`, `tavily_search_with_context`, `scrape_page` | `competitor_research` |
| `AudienceSentimentAgent` | G2/Capterra reviews, Reddit discussions, pain points, satisfaction themes | `tavily_search`, `tavily_search_with_context`, `scrape_page` | `audience_sentiment` |
| `AdIntelligenceAgent` | Ad creatives, messaging themes, channel presence, content marketing | `tavily_search`, `tavily_search_with_context`, `scrape_page` | `ad_intelligence` |

**What it produces:**
- Detailed competitor profiles with pricing tiers and features
- User sentiment analysis with pain points ranked by frequency/severity
- Advertising strategy breakdown with messaging themes and channel analysis

### Phase 2: Competitive Analysis & Synthesis

**Agent:** `CompetitiveAnalysisAgent` (`LlmAgent`)  
**Model:** `gemini-2.5-flash`  
**Reads from state:** `{competitor_research}`, `{audience_sentiment}`, `{ad_intelligence}`

**Deliverables:**

1. **Market Map** — Positions all players in context with market dynamics
2. **Feature Comparison Matrix** — Side-by-side table with ✅/⚠️/❌ indicators
3. **SWOT Analysis** — Structured quadrant analysis with strategic implications

### Phase 3: GTM Strategy Formulation

**Agent:** `GTMStrategyAgent` (`LlmAgent`)  
**Model:** `gemini-2.5-flash`  
**Reads from state:** `{competitive_analysis}`

**Deliverables:**

1. **Target Audience & ICP** — Primary/secondary profiles, anti-personas
2. **Positioning & Messaging Framework** — Positioning statement, messaging hierarchy, competitive counter-messaging
3. **Launch Phases** — Pre-launch, launch week, post-launch with specific activities
4. **Pricing Strategy** — Competitive pricing analysis and recommendations
5. **Distribution Strategy** — Channels ranked by expected ROI

### Phase 4: Tactical Campaign Planning

**Agent:** `CampaignPlanningAgent` (`LlmAgent`)  
**Model:** `gemini-2.5-flash`  
**Reads from state:** `{competitive_analysis}`, `{gtm_strategy}`

**Deliverables:**

1. **SMART Objectives** — 3-5 measurable goals with specific metrics
2. **Channel Strategy** — Per-channel tactical plans with targeting, creative briefs, and benchmarks
3. **Budget Allocation** — Channel-by-channel spend with expected CPL
4. **Creative Requirements** — Asset list with specs and deadlines
5. **KPI Framework** — Primary/secondary KPIs, reporting cadence, optimization triggers
6. **Risk Mitigation** — Risk matrix with contingency plans

### Phase 5: Report Compilation

**Agent:** `ReportCompilerAgent` (`LlmAgent`)  
**Model:** `gemini-2.5-flash`  
**Tools:** `compile_and_save_reports`

Compiles all phase outputs into:
- **Markdown report** — Professional document with executive summary and full analysis
- **JSON report** — Structured data with parsed sections for programmatic consumption
- **Usage report** — API call counts, token usage per agent, cache hit rates

All files are saved to `marketing_manager/output/<session_id>/`.

### Phase 6: Audit & Trust Scoring

**Agent:** `AuditAgent` (`LlmAgent`)  
**Model:** `gemini-2.5-flash`  
**Tools:** `save_audit_report`  
**Reads from state:** All Phase 1 research + Phases 2–4 outputs

The audit agent cross-references every factual claim in the report against source URLs from the research phase:

```mermaid
flowchart LR
    subgraph Input["Reads All Pipeline Outputs"]
        R["Phase 1 Research<br/>(with [Source: URL] citations)"]
        A["Phase 2-4 Analysis<br/>(claims to verify)"]
    end

    Input --> V["🔎 AuditAgent<br/>Claim Extraction<br/>Source Matching<br/>Confidence Scoring"]

    V --> S1["competitive_analysis: 85%"]
    V --> S2["gtm_strategy: 70%"]
    V --> S3["campaign_plan: 65%"]
    V --> OV["Overall: 73%"]

    V -->|saves| AR["audit_report.json"]
```

**Deliverables:**
- **Per-section trust scores** (0–100%) for competitive analysis, GTM strategy, and campaign plan
- **Claim verification** — each factual claim classified as verified, partially verified, or unverified
- **Source inventory** — total unique sources, sources actually used in analysis
- **Recommendations** — suggestions for improving low-confidence sections

---

## Tools Reference

### Custom Tools

| Tool | Module | Description |
|------|--------|-------------|
| `prepare_analysis` | `tools/context_tools.py` | Extracts and validates user parameters (product, competitors, market, timeline) and stores them in session state. Competitors are optional — omit to trigger auto-discovery. |
| `analyze_website` | `tools/website_analyzer.py` | Scrapes a product website URL with crawl4ai and returns clean Markdown content for the root agent to extract product context from. Saves a `00_website_analysis.md` artifact automatically. |
| `store_competitors` | `tools/context_tools.py` | Called by `CompetitorDiscoveryAgent` to persist the discovered competitor list to session state for all downstream phases. |
| `tavily_search` | `tools/web_research.py` | AI-optimized web search via Tavily API with automatic retries (exponential backoff), thread-safe rate limiting, and Redis/in-memory caching. Returns structured results with title, URL, content, and relevance score. |
| `tavily_search_with_context` | `tools/web_research.py` | Tavily search that returns an AI-synthesized summary from multiple sources. Same retry, rate limiting, and caching as `tavily_search`. |
| `scrape_page` | `tools/scraping.py` | Fetches a URL using crawl4ai's persistent headless Chromium browser. Handles JS-rendered pages, produces clean fit_markdown output, retries on failure, rate-limited, configurable content threshold. |
| `compile_and_save_reports` | `tools/output_formatter.py` | Reads all pipeline state, compiles Markdown + structured JSON reports (including Part 0 discovery), saves usage report, and logs execution summary. |
| `save_audit_report` | `tools/output_formatter.py` | Saves the audit trust-scoring report as `audit_report.json`. Validates JSON structure, adds metadata, and writes to session output directory. |

### Tool Signature Examples

```python
# Scrape a product website for context extraction (root agent)
result = await analyze_website(url="https://myproduct.com", tool_context=ctx)
# Returns: {"status": "success", "title": "...", "content": "...", "content_length": 8234}
# Also saves: artifacts/00_website_analysis.md

# Tavily search (with retries, rate limiting, and caching)
result = tavily_search(query="Calendly pricing plans 2026", max_results=5)
# Returns: {"status": "success", "results": [{"title": "...", "url": "...", "content": "...", "score": 0.95}]}

# Web scraping (persistent browser, retry, LLM-ready markdown)
result = await scrape_page(url="https://calendly.com/pricing")
# Returns: {"status": "success", "url": "...", "title": "...", "content": "..."}

# Compile reports (called by ReportCompilerAgent via ToolContext)
result = compile_and_save_reports(executive_summary="...", tool_context=ctx)
# Returns: {"status": "success", "markdown_path": "...", "json_path": "..."}
```

---

## Output Deliverables

After a successful run, all outputs are saved under `marketing_manager/output/<session_id>/`:

```mermaid
graph LR
    subgraph Output["output/&lt;session_id&gt;/"]
        MD["📄 gtm_report_*.md"]
        JSON["📋 gtm_report_*.json"]
        USAGE["📊 usage_report.json"]
        LOG["📝 pipeline.log"]
        HIST["📜 run_history.log"]

        subgraph Artifacts["artifacts/"]
            A0["00_website_analysis.md (if URL input)"]
            A1["01_competitor_discovery.md"]
            A2["02_competitor_research.md"]
            A3["03_audience_sentiment.md"]
            A4["04_ad_intelligence.md"]
            A5["05_competitive_analysis.md"]
            A6["06_gtm_strategy.md"]
            A7["07_campaign_plan.md"]
            A8["08_audit_report.md"]
        end
    end
```

| File | Description |
|------|-------------|
| `gtm_report_*.md` | Final consolidated Markdown report with executive summary |
| `gtm_report_*.json` | Structured JSON with parsed sections for programmatic use |
| `usage_report.json` | API usage: token counts per agent, Tavily/scrape call stats, cache hit rates |
| `audit_report.json` | Trust scores per section (0–100%), verified/unverified claims, source inventory |
| `pipeline.log` | Full execution log with timestamps, tool calls, and agent transitions |
| `run_history.log` | Append-only version log of all runs in this session |
| `artifacts/*.md` | Individual agent outputs saved as standalone files with metadata headers |

Each artifact is saved automatically via an `after_agent_callback` as soon as its agent completes, so intermediate results are preserved even if a later phase fails.

### Markdown Report (`gtm_report_YYYYMMDD_HHMMSS.md`)

A comprehensive, stakeholder-ready document containing:

```
# Go-to-Market Strategy Report: [Product Name]

## Executive Summary
## Part 0: Competitor Discovery      ← included when auto-discovery ran
## Part 1: Competitive Landscape Analysis
  - Market Map
  - Feature Comparison Matrix
  - SWOT Analysis
## Part 2: Go-to-Market Strategy
  - Target Audience & ICP
  - Positioning & Messaging Framework
  - Launch Phases & Timeline
  - Pricing Strategy
## Part 3: Campaign Execution Plan
  - SMART Objectives
  - Channel Strategy & Tactics
  - Budget Allocation
  - KPIs & Measurement Framework
```

### Usage Report (`usage_report.json`)

Per-run API consumption breakdown:

```json
{
  "pipeline": { "elapsed_seconds": 236.2 },
  "gemini": {
    "total_calls": 6,
    "total_tokens": 24708,
    "total_tool_calls": 26
  },
  "agents": {
    "CompetitorResearchAgent": { "input_tokens": 29, "output_tokens": 3170, "tool_calls": 6 },
    "AudienceSentimentAgent": { "input_tokens": 29, "output_tokens": 1926, "tool_calls": 10 }
  },
  "tavily": { "total_calls": 23, "cache_hits": 0, "hit_rate": 0.0 },
  "scrape": { "total_calls": 3, "successes": 2, "bytes_fetched": 15817 }
}
```

### Individual Artifacts (`artifacts/`)

Each agent's raw output is saved as a standalone Markdown file with metadata headers:

```markdown
# Phase 1: CompetitorResearchAgent
**Generated:** March 27, 2026 at 11:46:46
**Execution Time:** 31.4s

---

[Full agent output here...]
```

This makes it easy to review, debug, or share any individual phase's output without digging through the consolidated report.

---

## Pipeline Hardening

The pipeline includes production-grade resilience features:

```mermaid
flowchart LR
    subgraph Resilience
        A["🔄 Retries<br/>Exponential backoff<br/>3 attempts"]
        B["⏱️ Rate Limiting<br/>Thread-safe<br/>1s between calls"]
        C["💾 Caching<br/>Redis or in-memory<br/>SHA256 keys"]
    end

    subgraph Observability
        D["📝 Logging<br/>Per-session file<br/>+ console"]
        E["📊 Usage Tracking<br/>Tokens per agent<br/>tiktoken"]
        F["✅ Validation<br/>Input sanitization<br/>+ defaults"]
    end
```

| Feature | Details |
|---------|---------|
| **Retry Logic** | Exponential backoff (2s → 4s → 8s, max 10s) on all Tavily API calls |
| **Rate Limiting** | Thread-safe lock with configurable delay between Tavily calls (default 1s) |
| **Caching** | Redis-backed (with `REDIS_URL`) or automatic in-memory fallback. SHA256 cache keys, configurable TTL |
| **Input Validation** | `prepare_analysis` validates product/competitor inputs before pipeline starts |
| **State Resilience** | `before_agent_callback` populates all state keys with safe defaults to prevent `KeyError` crashes |
| **Structured Logging** | Per-session `pipeline.log` with timestamps, agent transitions, tool calls, and errors |
| **Run Versioning** | `run_history.log` tracks all runs per session for auditability |
| **Edge-Case Prompts** | All agent prompts handle scenarios like single competitor, vague descriptions, or niche markets |

---

## Usage Tracking

Every pipeline run generates a `usage_report.json` with detailed API consumption data:

```mermaid
flowchart TD
    subgraph Tracking["📊 UsageTracker (Thread-Safe Singleton)"]
        G["Gemini LLM<br/>• Token counts via tiktoken (cl100k_base)<br/>• Input/output per agent<br/>• Call count & duration"]
        T["Tavily API<br/>• Total/cached/missed calls<br/>• Cache hit rate %<br/>• Errors & latency"]
        S["Scrape Tool<br/>• Success/failure count<br/>• Bytes fetched<br/>• Latency"]
    end

    G --> R["usage_report.json"]
    T --> R
    S --> R
    R --> L["pipeline.log summary"]
```

**How it works:**
- Token counting uses **tiktoken** with the `cl100k_base` encoding (GPT-4/Gemini-compatible estimation)
- Per-agent attribution uses `contextvars.ContextVar` for correct isolation in asyncio parallel execution
- The tracker is a thread-safe singleton, reset once per session
- Usage summary is logged to `pipeline.log` and saved as `usage_report.json` alongside reports

---

## Configuration

All settings are externalized via environment variables with sensible defaults:

### Models

| Variable | Default | Description |
|----------|---------|-------------|
| `MM_ORCHESTRATOR_MODEL` | `gemini-2.5-pro` | Root agent model (higher capability) |
| `MM_SUB_AGENT_MODEL` | `gemini-2.5-flash` | Sub-agent model (fast & cost-effective) |

### API Keys

| Variable | Required | Description |
|----------|----------|-------------|
| `GOOGLE_API_KEY` | Yes* | Gemini API key from [AI Studio](https://aistudio.google.com/apikey) |
| `TAVILY_API_KEY` | Yes | Tavily API key from [tavily.com](https://tavily.com) |
| `GOOGLE_GENAI_USE_VERTEXAI` | No | Set to `TRUE` for Vertex AI auth |

*Either `GOOGLE_API_KEY` or Vertex AI auth is required.

### Retry & Rate Limiting

| Variable | Default | Description |
|----------|---------|-------------|
| `MM_TAVILY_MAX_RETRIES` | `3` | Max retry attempts for Tavily API calls |
| `MM_TAVILY_RETRY_MIN_WAIT` | `2` | Min wait (seconds) for exponential backoff |
| `MM_TAVILY_RETRY_MAX_WAIT` | `10` | Max wait (seconds) for exponential backoff |
| `MM_TAVILY_RATE_LIMIT_DELAY` | `1.0` | Min delay (seconds) between Tavily calls |

### Scraping

| Variable | Default | Description |
|----------|---------|-------------|
| `MM_SCRAPE_TIMEOUT` | `30` | Browser timeout (seconds) per page — increased for JS-heavy sites |
| `MM_SCRAPE_MAX_CHARS` | `8000` | Max characters extracted per page |
| `MM_SCRAPE_MAX_RETRIES` | `2` | Retry attempts on scrape failure (exponential backoff) |
| `MM_SCRAPE_RATE_LIMIT_DELAY` | `0.5` | Min delay (seconds) between scrape calls |
| `MM_SCRAPE_CONTENT_THRESHOLD` | `0.4` | PruningContentFilter threshold (0–1); lower = more content kept |

### Tool Budgets

| Variable | Default | Description |
|----------|---------|-------------|
| `MM_AGENT_MAX_SEARCHES` | `8` | Max Tavily searches per agent per run |
| `MM_AGENT_MAX_SCRAPES` | `3` | Max scrape calls per agent per run |

### Caching

| Variable | Default | Description |
|----------|---------|-------------|
| `REDIS_URL` | *(empty)* | Redis connection URL. If unset, uses in-memory cache |
| `MM_CACHE_TTL_SECONDS` | `3600` | Cache entry time-to-live (seconds) |

### Output

| Variable | Default | Description |
|----------|---------|-------------|
| `MM_OUTPUT_DIR` | `marketing_manager/output` | Base directory for all output files |

---

## Testing

### Unit Tests

```bash
# Run all 55 unit tests
python -m pytest tests/test_pipeline.py -v
```

Tests cover: input validation (9), store_competitors (5), retry & caching (5), callbacks (5), website analyzer (9), output formatting (3), settings (2), cache abstraction (5), scraping (2), usage tracking (6), audit tool (4).

### End-to-End Test

```bash
# Full pipeline test with real APIs (requires GOOGLE_API_KEY + TAVILY_API_KEY)
python tests/test_e2e.py <session_id>
```

The E2E test runs the complete 7-phase pipeline and validates:
- All 10 agents execute successfully
- All 8 artifacts are generated with minimum content thresholds
- `00_website_analysis.md` is saved when a URL is provided (tested separately)
- Markdown and JSON reports are saved and parseable (including Part 0 discovery section)
- `usage_report.json` contains non-zero Tavily calls and Gemini tokens
- `pipeline.log` and `run_history.log` exist
- Typical run time: 5–8 minutes

### Docker Tests

```bash
make test          # Run unit tests in container
make test-e2e      # Run E2E test in container (requires API keys in .env)
```

---

## Extending the Framework

The architecture is designed for extensibility. Here's how to add new "skills":

### Adding a New Skill (e.g., Sales Strategy)

1. **Create a new prompt module:**
   ```
   marketing_manager/prompts/sales_prompts.py
   ```

2. **Create a new sub-agent:**
   ```python
   # marketing_manager/sub_agents/sales_agent.py
   from google.adk.agents import LlmAgent, SequentialAgent
   from ..settings import SUB_AGENT_MODEL

   sales_research_agent = LlmAgent(
       name="SalesResearchAgent",
       model=SUB_AGENT_MODEL,
       instruction="...",
       output_key="sales_research",
   )

   sales_pipeline = SequentialAgent(
       name="SalesPipeline",
       sub_agents=[sales_research_agent, ...],
   )
   ```

3. **Register with the root orchestrator** in `agent.py`:
   ```python
   root_agent = LlmAgent(
       name="MarketingManager",
       model=ORCHESTRATOR_MODEL,
       instruction="... updated to include sales skill routing ...",
       sub_agents=[marketing_pipeline, sales_pipeline],
   )
   ```

### Adding a New Tool

1. Create a new function in `marketing_manager/tools/`:
   ```python
   def my_custom_tool(param: str) -> dict:
       """Tool description for the LLM.

       Args:
           param: Description of the parameter.

       Returns:
           dict: Contains 'status' and result data.
       """
       # Implementation
       return {"status": "success", "data": "..."}
   ```

2. Add it to the relevant agent's `tools` list in `sub_agents/`.

### Adding a New Phase

1. Create the agent in `sub_agents/`
2. Add it to the `sub_agents` list in `MarketingManagerPipeline` (order matters!)
3. Set `output_key` and reference predecessor keys in the instruction via `{key}` templating

---

## Troubleshooting

### Common Issues

| Issue | Cause | Fix |
|-------|-------|-----|
| `ModuleNotFoundError: google.adk` | ADK not installed | `pip install -e .` or `make build` |
| `playwright._impl._errors.Error` | Chromium not installed | Run `crawl4ai-setup` after `pip install -e .` |
| `TAVILY_API_KEY not configured` | Missing or placeholder API key | Edit `marketing_manager/.env` with real key |
| `429 Too Many Requests` | Gemini/Tavily rate limit | Built-in retry with backoff handles this; increase `MM_TAVILY_RATE_LIMIT_DELAY` |
| `scrape_page returns error` | Target site blocks scraping | Agent retries automatically; falls back to search-based summaries |
| `adk web` not found | ADK CLI not in PATH | Ensure venv is activated: `source .venv/bin/activate` |
| `Redis connection refused` | Redis not running | Start Redis (`make up`) or unset `REDIS_URL` for in-memory fallback |
| All zeros in `usage_report.json` | Tracker reset bug | Ensure you're on latest code (fixed in pipeline-hardening) |

### Debugging Tips

1. **Check `pipeline.log`** — Every agent transition, tool call, and error is logged to `output/<session_id>/pipeline.log` with timestamps.

2. **Use the ADK Dev UI** — It shows the full execution trace, including which agent is active, tool calls, and state changes.

3. **Review `usage_report.json`** — Check token consumption per agent and cache hit rates to optimize costs.

4. **Check session state** — In the Dev UI, inspect the state panel to verify `output_key` values are being set correctly between phases.

5. **Test individual agents** — You can test sub-agents in isolation:
   ```python
   from marketing_manager.sub_agents.research_agent import competitor_research_agent
   # Use with a Runner to test just this agent
   ```

6. **Run unit tests** — `python -m pytest tests/test_pipeline.py -v` to verify all components work.

---

## Contributing

Contributions are welcome! Areas where help is especially appreciated:

- **New skills** — Sales, Product Management, Financial Analysis
- **Additional tools** — LinkedIn API, CrunchBase, SimilarWeb integrations
- **Prompt improvements** — Better structured outputs, more specific frameworks
- **Testing** — Unit tests for tools, integration tests for the pipeline
- **Documentation** — More examples, video walkthroughs

---

<p align="center">
  Built with ❤️ using <a href="https://google.github.io/adk-docs/">Google Agent Development Kit (ADK)</a>
</p>
