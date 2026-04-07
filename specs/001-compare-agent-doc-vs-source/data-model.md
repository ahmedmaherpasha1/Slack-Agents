# Data Model: Agent Comparison

## Entity: Agent Definition

| Field | Helena AI (Document) | Marketing Manager (Source) |
|-------|---------------------|---------------------------|
| name | String | String |
| role | Free text | ADK LlmAgent instruction |
| model | GPT-4/Claude | gemini-2.5-pro / gemini-2.5-flash |
| tools | List of tool names | List of Python function references |
| input_keys | Implicit (shared state fields) | Explicit `output_key` on upstream agents |
| output_key | Implicit | Explicit string key in `session.state` |
| prompt | Inline system prompt | Separate file in `/prompts/` |

## Entity: Pipeline State

### Helena AI State Schema (from document Section 6)
```
session_id: UUID
brand: { name, category, url, description }
research: { competitors[], market_trends[], audience_insights }
brand_identity: { colors, typography, tone_attributes[], voice_guidelines }
audience_personas: [{ name, age, demographics, psychographics }]
strategy: { content_pillars[], platform_strategies, posting_schedule, hashtag_sets }
posts: [{ id, platform, type, caption, hashtags, visual_direction, posting_time, content_pillar }]
calendar: { week_view, month_view, statistics }
```

### Marketing Manager State Schema (from source code)
```
product_description: String
competitors: String (comma-separated)
target_market: String
geographical_region: String
competitor_scope: String ("regional" | "international")
website_analysis: String (markdown)
competitor_discovery_report: String
competitor_research: String
audience_sentiment: String
ad_intelligence: String
competitive_analysis: String
gtm_strategy: String
campaign_plan: String
audit_report: String
```

## Key Structural Differences

1. **Helena**: Nested, typed JSON objects (structured data). Designed for UI rendering (post cards, calendar views).
2. **Marketing Manager**: Flat string-based state. Designed for document generation (markdown reports). No structured post or calendar entities.
3. **Helena**: State includes presentation-layer data (colors, typography, visual direction). 
4. **Marketing Manager**: State is purely analytical (research findings, strategy text, audit scores).
