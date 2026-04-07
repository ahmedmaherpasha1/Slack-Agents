# Data Model: Helena Content Pipeline Extension

## New State Keys

### Phase 5: Brand Voice Profiling
```python
"brand_identity": "No brand identity was produced."
```
**Type**: Markdown string containing structured brand identity document
**Set by**: BrandVoiceAgent (output_key)
**Read by**: ContentStrategyAgent, PostGenerationAgent

### Phase 6: Content Strategy
```python
"content_strategy": "No content strategy was produced."
```
**Type**: Markdown string containing content pillars, platform strategies, posting schedule
**Set by**: ContentStrategyAgent (output_key)
**Read by**: PostGenerationAgent, CalendarAssemblyAgent

### Phase 7: Post Generation
```python
"generated_posts": "No posts were generated."
```
**Type**: JSON string containing array of post objects
**Set by**: PostGenerationAgent (output_key)
**Read by**: CalendarAssemblyAgent

### Phase 8: Calendar Assembly
```python
"content_calendar": "No content calendar was produced."
```
**Type**: Markdown string with calendar table + summary statistics
**Set by**: CalendarAssemblyAgent (output_key)
**Read by**: ContentReportCompilerAgent

## New Artifact Map Entries

```python
ARTIFACT_MAP.update({
    "brand_identity":    ("Phase 5", "09_brand_identity.md"),
    "content_strategy":  ("Phase 6", "10_content_strategy.md"),
    "generated_posts":   ("Phase 7", "11_generated_posts.md"),
    "content_calendar":  ("Phase 8", "12_content_calendar.md"),
})
```

## New Agent Output Key Map Entries

```python
AGENT_OUTPUT_KEY_MAP.update({
    "BrandVoiceAgent":          "brand_identity",
    "ContentStrategyAgent":     "content_strategy",
    "PostGenerationAgent":      "generated_posts",
    "CalendarAssemblyAgent":    "content_calendar",
})
```

## Post Object Schema

Each post in the `generated_posts` JSON array:

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| post_number | int | Sequential ID | 1 |
| platform | string | Target platform | "Instagram" |
| post_type | string | Format type | "Carousel" |
| content_pillar | string | Strategy pillar | "Education" |
| caption | string | Full caption with hook + body + CTA | "Ever wondered why..." |
| hashtags | string[] | 8-12 mixed hashtags | ["#coffee", "#morningritual"] |
| visual_direction | string | Image/video description for designer | "Overhead shot of..." |
| posting_day | string | Day of week | "Monday" |
| posting_time | string | Optimal time | "9:00 AM" |
| cta_type | string | Call-to-action type | "question" |
| visual_preview_url | string? | Optional image URL (Phase 2) | null |

## Entity Relationships

```
product_description ──┐
target_market ────────┤
competitors ──────────┤
                      ▼
         [Phases 0-4: Existing Pipeline]
                      │
          competitive_analysis ──┐
          gtm_strategy ──────────┤
          campaign_plan ─────────┤
                                 ▼
                    brand_identity (Phase 5)
                         │
                         ▼
                   content_strategy (Phase 6)
                         │
                         ▼
                   generated_posts (Phase 7)
                         │
                         ▼
                  content_calendar (Phase 8)
                         │
                         ▼
              [Final Summary + Reports]
```

## CSV Export Schema (for social posting tools)

```csv
date,time,platform,post_type,caption,hashtags,visual_direction,content_pillar
2026-04-14,09:00,Instagram,Carousel,"Caption text...","#tag1 #tag2","Image description",Education
```
