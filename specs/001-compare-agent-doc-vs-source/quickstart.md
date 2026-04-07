# Quickstart: Understanding the Agent Comparison

## What This Analysis Covers

A detailed comparison between:
- **Helena AI** (documented in the reverse engineering blueprint) — a social media content calendar agent
- **Marketing Manager** (implemented in this repository) — a competitive intelligence and GTM strategy agent

## Key Takeaway

These are **not the same agent**. They share a similar multi-agent pipeline architecture but solve different problems:

| | Helena AI | Marketing Manager |
|---|-----------|------------------|
| **Solves** | "What should I post on social media?" | "How should I position and market my product?" |
| **Output** | Content calendar with posts | GTM strategy report |
| **Depth** | Content execution | Strategic research |

## To Bridge the Gap

If the goal is to make the Marketing Manager produce Helena-like outputs, these agents would need to be added:

1. **Brand Voice Agent** — profile tone, colors, typography, messaging framework
2. **Content Strategy Agent** — define content pillars, posting cadence, platform mix
3. **Post Generation Agent** — create individual posts with captions, hashtags, visual direction
4. **Calendar Assembly Agent** — arrange posts into a publishable schedule

The existing research pipeline (Phases 0-2) could feed directly into these new agents since competitor and audience data is already gathered.

## Files in This Spec

| File | Contents |
|------|----------|
| `spec.md` | Feature specification |
| `research.md` | Full side-by-side comparison (10 dimensions) |
| `data-model.md` | State schema comparison |
| `quickstart.md` | This file |
| `plan.md` | Implementation plan |
