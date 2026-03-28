---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: branch
---

# Segmentation — L6 Copywriting Primitive

## Primitive
The system for dividing an audience into groups with meaningfully different copy needs and routing each group to the copy that is most relevant to their specific situation.

## Role
Segmentation is the system-level operationalization of the reader primitive. One message cannot serve all readers equally well. The reader who bought last month needs different copy than the reader who signed up yesterday. The reader who clicked the pricing page needs different copy than the reader who only ever reads the newsletter. Segmentation makes it possible to write copy that speaks precisely to a specific reader situation, dramatically increasing relevance and conversion.

## Properties
- **Behaviorally grounded** — the most useful segments are defined by what readers have done, not just who they are
- **Copy-meaningful** — segmentation is only worth doing if the segments need meaningfully different copy
- **Dynamically updated** — readers move between segments as their behavior and situation changes

## Behavior
```
Define: the dimensions on which copy needs differ (stage, behavior, demographic, intent)
Identify: the minimum segments that require distinct copy
Route: each reader to their appropriate copy branch
Review: whether segments are performing as expected; merge or split as needed
```

## Interactions
- Composes with: `reader` — segmentation is reader differentiation at scale
- Composes with: `personalization` — segmentation is the prerequisite for personalization
- Composes with: `email-campaign` — segmented campaigns dramatically outperform broadcast campaigns

## Failure Modes
- **Too many segments** — more segments than copy production capacity can serve; quality drops
- **Segments without copy differences** — the same copy sent to "different" segments
- **Static segments** — segments that don't update as reader behavior changes

## Composes Into
- `personalization` — segmentation creates the groups; personalization tailors the copy within them
- `conversion-funnel` — different segments often have different funnel paths
- `email-campaign` — segmentation is the routing layer of the email campaign

## uncode.it Analog
**branch** — Segmentation is a branch: it evaluates the reader's attributes and routes them to the appropriate copy path. `if (segment == "high_intent") { show_conversion_copy } else { show_nurture_copy }`. Each branch executes different logic appropriate to the reader's state.
