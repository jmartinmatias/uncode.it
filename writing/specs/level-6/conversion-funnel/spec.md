---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: pipeline
---

# Conversion Funnel — L6 Copywriting Primitive

## Primitive
The system-level architecture that maps and optimizes the reader's journey from initial awareness through conversion and retention, across multiple touchpoints.

## Role
The conversion funnel is the system that organizes all individual copy pieces into a coherent customer acquisition machine. Each stage of the funnel has different copy requirements: top-of-funnel copy captures attention and delivers value for strangers; middle-of-funnel copy builds relationship and trust with interested prospects; bottom-of-funnel copy converts ready buyers. Funnel thinking prevents two failure modes: writing the wrong copy for the wrong stage (pitching cold audiences), and optimizing individual pieces without understanding how they connect.

## Properties
- **Stage-aware** — copy requirements differ by funnel stage
- **Measurable** — each stage has specific conversion metrics
- **Leakage-finding** — the funnel reveals where the most readers are dropping off

## Behavior
```
ToF (Traffic): ads, content, SEO → capture attention of strangers
MoF (Engagement): nurture, email, content → build relationship with prospects
BoF (Conversion): sales page, call, demo → convert ready buyers
Retention: onboarding, success, upsell → keep buyers and grow revenue
```

## Interactions
- Composes with: `segmentation` — different segments have different funnels
- Composes with: `ab-test` — each funnel stage is independently testable
- Composes with: `conversion data` — funnel metrics reveal where copy work is needed

## Failure Modes
- **All-BoF copy** — pitching to everyone regardless of stage
- **No MoF** — skipping relationship building; prospects who aren't ready never convert
- **Single-channel funnel** — built entirely on one traffic source; fragile

## Composes Into
- `brand-voice` — all funnel stages must express consistent brand voice
- `content-calendar` — content fills the funnel at each stage

## uncode.it Analog
**pipeline** — The conversion funnel is a data pipeline: it processes raw inputs (strangers) through a series of transformation stages (aware → interested → desirous → acting) and outputs converted customers. Like a data pipeline, monitoring each stage reveals where data is being dropped or corrupted.
