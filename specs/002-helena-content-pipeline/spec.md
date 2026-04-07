# Feature Spec: Helena Content Pipeline Extension

## Objective
Extend the Marketing Manager agent with 4 new pipeline phases that transform strategic GTM output into publishable social media content — brand voice profiling, post generation, calendar assembly, and a streamlined summary output format that presents results without overwhelming the user.

## Requirements

### R1: Brand Voice Profiling Agent (Phase 5 — after Campaign Planning)
- Takes competitive analysis + GTM strategy + campaign plan as input
- Produces a structured Brand Identity Document:
  - Brand colors (hex codes), typography recommendations
  - Tone attributes (3-5 adjectives), voice do's and don'ts
  - 2-3 audience personas with demographics, psychographics, social media behavior
  - Key messaging framework: brand promise, value propositions, tagline options

### R2: Content Strategy Agent (Phase 6 — after Brand Voice)
- Takes brand identity + campaign plan as input
- Produces:
  - 4-6 content pillars with descriptions and percentage allocation
  - Platform-specific strategies (Instagram, TikTok, LinkedIn, X)
  - Posting frequency and optimal timing per platform
  - Content mix ratios (educational, entertaining, promotional, community)
  - Hashtag strategy (branded + niche + trending)

### R3: Post Generation Agent (Phase 7 — after Content Strategy)
- Takes brand voice + content strategy + campaign plan as input
- Generates 14-21 individual social media posts (2-3 weeks of content)
- Each post includes: platform, post type, caption with hook + CTA, hashtags (8-12), visual direction, posting day/time, content pillar tag
- Output as structured JSON array stored in state

### R4: Calendar Assembly Agent (Phase 8 — after Post Generation)
- Takes generated posts + content strategy as input
- Arranges posts chronologically across the calendar
- Validates: pillar balance, hashtag diversity, tone consistency, timing optimization
- Produces a final content calendar in structured format with summary statistics

### R5: Streamlined Summary Output
- Replace the current verbose report format with a Helena-style progressive summary
- User sees a clean summary per phase (not raw research dumps)
- Final output: executive summary card + content calendar + downloadable full report
- Hide detailed research behind expandable sections or separate artifact files

### R6: Image Generation Integration (Optional/Phase 2)
- For each generated post, optionally call an image generation API to create visual previews
- Mark as optional — system works without it, but enhances output when configured
- Support DALL-E 3 or Flux via Replicate as backends

### R7: Social Posting Integration (Optional/Phase 2)
- Export calendar in formats compatible with Buffer, Hootsuite, or direct platform APIs
- CSV export as minimum viable integration
- Mark as optional — not blocking for initial release

## Non-Functional Requirements
- New agents follow existing patterns: LlmAgent + output_key + callbacks
- New state keys added to STATE_DEFAULTS and ARTIFACT_MAP
- Tool budgets maintained for any new web search agents
- Pipeline execution time increase < 3 minutes for new phases
- All new prompts in separate files under prompts/
