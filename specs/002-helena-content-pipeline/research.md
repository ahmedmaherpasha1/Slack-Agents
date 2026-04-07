# Research: Helena Content Pipeline Extension

## R1: Brand Voice Profiling — Best Practices

### Decision: LLM-only agent (no tools needed)
- **Rationale**: Brand voice profiling is a synthesis task — it derives tone, colors, typography from the existing competitive analysis and strategy data already in state. No web search needed because the research agents (Phase 1) already gathered competitor branding data, and the campaign plan contains audience/positioning data.
- **Alternatives considered**:
  - Web scraping competitor brand pages for exact hex codes → rejected: adds latency, fragile, and the LLM can propose appropriate color palettes from the brand category
  - Using a design API (Coolors, Adobe Color) → rejected: over-engineering for v1

### Output Schema
```
brand_identity:
  colors: { primary, secondary, accent — with hex codes }
  typography: { heading_font, body_font, style_notes }
  tone_attributes: [3-5 adjectives]
  voice_guidelines: { dos: [], donts: [] }
  personas: [{ name, age_range, occupation, pain_points, goals, social_behavior }]
  messaging:
    brand_promise: string
    value_propositions: [3-5 strings]
    elevator_pitch: string
    tagline_options: [2-3 strings]
```

## R2: Content Strategy — Prompt Design

### Decision: LLM-only agent with structured output
- **Rationale**: Content strategy is an analytical task that synthesizes brand voice + campaign plan into actionable posting frameworks. Helena's document shows this as a pure LLM step with no tool calls.
- **Key prompt elements**: Must reference content mix research from industry best practices (40/30/20/10 or similar ratios), platform-specific best practices for posting times and formats.

### Platform Coverage
Based on Helena's approach, support these platforms:
- Instagram (Reels, Carousels, Stories, Static)
- TikTok (Short-form video)
- LinkedIn (Articles, Posts, Carousels)
- X/Twitter (Threads, Posts)

## R3: Post Generation — Token Budget

### Decision: Single LLM call generating 14-21 posts as JSON
- **Rationale**: Generating posts individually (one LLM call per post) would be 14-21 separate calls at ~$0.05-0.10 each = expensive and slow. A single call with structured output is more efficient.
- **Risk**: Large output may truncate. Mitigation: use `gemini-2.5-flash` which supports 65K output tokens — 21 posts at ~500 tokens each = ~10K tokens, well within limits.
- **Alternatives considered**:
  - Batch of 7 posts per call (3 calls) → fallback if single call truncates
  - Using function calling for structured output → rejected: ADK output_key captures free text, not function calls

### Post Schema (per Helena blueprint)
```json
{
  "post_number": 1,
  "platform": "Instagram",
  "post_type": "Carousel",
  "content_pillar": "Education",
  "caption": "Full caption with hook + body + CTA",
  "hashtags": ["#branded", "#niche", "#trending"],
  "visual_direction": "Detailed image/video description",
  "posting_day": "Monday",
  "posting_time": "9:00 AM",
  "cta_type": "question"
}
```

## R4: Calendar Assembly — Validation Rules

### Decision: LLM agent with QA checklist in prompt
- **Rationale**: Calendar assembly is primarily sorting + validation, which an LLM can do if given explicit rules. No tools needed — the posts are already in state.
- **Validation rules** (from Helena blueprint):
  1. No content pillar over- or under-represented (within 10% of target allocation)
  2. No repeated hashtag sets across consecutive posts
  3. Tone consistency across all posts (match brand voice doc)
  4. No same platform/format on consecutive days
  5. Optimal posting times per platform

## R5: Output Format — Summary vs Detail

### Decision: Two-tier output — clean summary to chat + full report to files
- **Rationale**: Helena shows each phase as a brief, structured summary in the chat UI. The current Marketing Manager dumps full research text which overwhelms users. The report compiler should produce a concise executive summary for the chat response while saving detailed data to artifact files.
- **Implementation approach**:
  - Modify `ReportCompilerAgent` prompt to produce a **concise summary** as its `output_key` (this is what the user sees in chat)
  - Keep `compile_and_save_reports` tool saving the full detailed report to files
  - Add a new `compile_content_reports` tool for content-specific outputs (calendar CSV, post cards JSON)
- **Summary format per phase**:
  ```
  ## Competitors Found (Phase 0)
  Found 6 competitors: [names]. Key finding: [one sentence].

  ## Market Intelligence (Phase 1-2)
  [3-4 bullet points of key insights]

  ## Strategy (Phase 3-4)
  [Positioning statement + 3 key tactics]

  ## Brand Identity (Phase 5)
  Tone: [attributes]. Colors: [hex swatches].

  ## Content Calendar (Phase 7-8)
  [X] posts across [platforms] over [timeframe].
  [Link to full calendar file]
  ```

## R6: Image Generation — Deferred to Phase 2

### Decision: Design the state schema now, implement later
- **Rationale**: Image generation adds complexity (API keys, cost, latency) and is not core to the content calendar workflow. Design the `visual_preview_url` field in the post schema so it can be populated later.
- **When to implement**: After core content pipeline is validated with users

## R7: Social Posting Integration — Deferred to Phase 2

### Decision: CSV export only for v1
- **Rationale**: Direct API integration with Buffer/Hootsuite requires OAuth, webhooks, and per-platform formatting. CSV export covers 80% of use cases (manual import to scheduling tools).
- **CSV columns**: date, time, platform, post_type, caption, hashtags, visual_direction, content_pillar
