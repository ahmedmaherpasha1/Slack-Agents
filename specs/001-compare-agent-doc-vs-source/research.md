# Research: Helena AI Blueprint vs Marketing Manager Source Code

## Phase 0 Research: Side-by-Side Comparison

### 1. Core Purpose & Domain

| Dimension | Helena AI (Document) | Marketing Manager (Source Code) |
|-----------|---------------------|-------------------------------|
| **Primary Goal** | Generate publishable social media content calendars | Generate go-to-market (GTM) strategy reports |
| **Domain** | Social media content creation | Competitive intelligence & marketing strategy |
| **Input** | Brand brief (name, URL, audience, goals) | Product description, target market, region, competitors |
| **Output** | Content calendar with individual posts (captions, hashtags, visuals) | GTM report (Markdown + JSON) with competitive analysis, strategy, campaign plan |
| **End User** | Social media managers, brand marketers | Product marketers, founders, strategy teams |

**Decision**: These are fundamentally **different products** solving adjacent but distinct problems. Helena focuses on content execution (what to post), while Marketing Manager focuses on strategic research (what to compete against).

### 2. Agent Pipeline Architecture

| Dimension | Helena AI (Document) | Marketing Manager (Source Code) |
|-----------|---------------------|-------------------------------|
| **Total Agents** | 6 sub-agents + 1 orchestrator | 8 sub-agents + 1 orchestrator + 1 pipeline container |
| **Orchestration Pattern** | Sequential chain (linear) | Sequential + Parallel hybrid (Phase 1 runs 3 agents in parallel) |
| **Framework** | LangGraph/CrewAI/custom (suggested) | Google ADK (actual) |
| **LLM** | OpenAI GPT-4 / Claude (suggested) | Google Gemini 2.5 Pro/Flash (actual) |

**Decision**: The source code has a more sophisticated orchestration pattern with parallel execution in Phase 1, while the document describes a purely linear pipeline.

### 3. Agent Role Mapping

| Phase | Helena AI Agent | Marketing Manager Agent | Overlap |
|-------|----------------|------------------------|---------|
| 0 | (implicit in Research) | CompetitorDiscoveryAgent | Partial — Helena bundles discovery into research |
| 1 | Research & Discovery Agent | IntelligenceGatherer (3 parallel): CompetitorResearchAgent, AudienceSentimentAgent, AdIntelligenceAgent | High — same goal, source code splits into 3 specialized agents |
| 2 | Competitor Analysis Agent | CompetitiveAnalysisAgent | High — both synthesize research into analysis |
| 3 | Brand Voice & Audience Agent | GTMStrategyAgent | Low — Helena profiles brand identity; source code creates GTM strategy |
| 4 | Content Strategy Agent | CampaignPlanningAgent | Medium — Helena creates content pillars/posting schedule; source code creates campaign tactics with budgets |
| 5 | Post Generation Agent | ReportCompilerAgent | None — Helena generates individual social posts; source code compiles a strategy report |
| 6 | Calendar Assembly & QA Agent | AuditAgent | Low — Helena assembles calendar + tone QA; source code performs trust scoring + claim verification |

**Key Gap**: Helena has agents for **Brand Voice**, **Post Generation**, and **Calendar Assembly** that have no equivalent in the source code. The source code has an **Audit/Trust Scoring** agent that Helena lacks.

### 4. Tool & API Comparison

| Tool Category | Helena AI (Document) | Marketing Manager (Source Code) |
|--------------|---------------------|-------------------------------|
| **Web Search** | Serper/SerpAPI/Tavily/Brave (suggested) | Tavily (actual, with retry + rate limiting + caching) |
| **Web Scraping** | RapidAPI/Apify/Phantombuster (suggested) | crawl4ai with persistent Chromium pool (actual) |
| **LLM** | GPT-4/Claude (suggested) | Gemini 2.5 Pro + Flash (actual) |
| **Image Generation** | DALL-E/Stable Diffusion/Midjourney (suggested) | None |
| **Caching** | Not mentioned | Redis + in-memory fallback (actual) |
| **Scheduling/Posting** | Buffer/Hootsuite (suggested) | None |
| **Database** | Supabase/Firebase/PostgreSQL (suggested) | File system (actual output to /output/) |
| **Token Tracking** | Not mentioned | tiktoken-based usage tracking (actual) |

**Decision**: The source code has production-grade tool infrastructure (caching, retry, rate limiting, usage tracking) that the document doesn't address. The document suggests integrations (image gen, social posting) that the source code hasn't implemented.

### 5. Prompt Engineering Comparison

| Aspect | Helena AI (Document) | Marketing Manager (Source Code) |
|--------|---------------------|-------------------------------|
| **Prompt Format** | Inline text templates with role + task + output format | Separate prompt files in `/prompts/` directory with string templates |
| **Output Schema** | JSON schemas for posts, structured markdown for reports | Free-form markdown stored in session state |
| **Tool Budget** | Not mentioned | Explicit: max 8 searches + 3 scrapes per agent |
| **Context Passing** | Shared state object (described conceptually) | ADK `session.state` with `output_key` (implemented) |
| **Prompt Count** | 7 prompts (orchestrator + 6 agents) | 8 prompt templates (across 6 prompt files) |

### 6. Data Flow & State Management

| Aspect | Helena AI (Document) | Marketing Manager (Source Code) |
|--------|---------------------|-------------------------------|
| **State Model** | Nested JSON object (`brand{}`, `research{}`, `strategy{}`, `posts[]`, `calendar{}`) | Flat key-value state dict via ADK `session.state` |
| **Persistence** | Database (Supabase/Firebase suggested) | File system artifacts + in-memory state |
| **Session Management** | Sidebar with saved brands/sessions | Session ID-based output directories |
| **State Defaults** | Not mentioned | `STATE_DEFAULTS` dict with fallback values for every key |

### 7. Output & Deliverables

| Aspect | Helena AI (Document) | Marketing Manager (Source Code) |
|--------|---------------------|-------------------------------|
| **Primary Output** | Content calendar (posts with captions, hashtags, visuals, timing) | GTM strategy report (Markdown + JSON) |
| **Secondary Outputs** | Individual post cards, brand identity doc | Audit report, usage report, per-phase artifacts |
| **Export Formats** | CSV, PDF, scheduling API (suggested) | Markdown, JSON (actual) |
| **UI** | 3-panel layout (sidebar + chat + calendar preview) | ADK built-in web UI |

### 8. What Helena Has That Source Code Lacks

1. **Brand Voice & Identity Profiling** — colors, typography, tone attributes, voice guidelines
2. **Content Pillar Framework** — thematic categories for social content
3. **Individual Post Generation** — captions, hashtags, CTAs, visual direction per post
4. **Content Calendar Assembly** — chronological scheduling with platform-specific timing
5. **Image Generation Integration** — visual content for post previews
6. **Social Media Posting Integration** — direct scheduling to platforms
7. **Rich UI** — 3-panel layout with calendar view, post cards, drag-and-drop
8. **Multi-brand Support** — save and reuse brand profiles

### 9. What Source Code Has That Helena Lacks

1. **Parallel Agent Execution** — 3 research agents run concurrently (Phase 1)
2. **Automated Competitor Discovery** — Phase 0 discovers competitors automatically
3. **Audit & Trust Scoring** — per-section trust scores (0-100%) with claim verification
4. **Production Infrastructure** — Docker, Redis caching, retry/backoff, rate limiting
5. **Usage Tracking** — token counting, API call metrics, cost visibility
6. **Tool Budgets** — explicit limits on searches/scrapes per agent
7. **Artifact System** — numbered phase outputs saved to disk
8. **Graceful Degradation** — state defaults, cache failover, error resilience

### 10. Shared Patterns

1. Both use sequential multi-agent pipelines with accumulated context
2. Both start with web research and competitor analysis
3. Both use a central orchestrator that routes and manages the pipeline
4. Both stream progress to the user via a chat-like interface
5. Both use web search APIs (Tavily) for real-time research
6. Both separate agent logic from prompt templates
