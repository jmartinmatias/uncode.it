---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: schema
---

# Messaging Hierarchy — L6 Copywriting Primitive

## Primitive
The system-level architecture of a brand's claims, organized from highest-level positioning statement down to specific feature-level proof points, ensuring all copy is coherent and non-contradictory.

## Role
The messaging hierarchy is the source of truth for what the brand says about itself. Without it, individual copywriters make individual claims that may contradict each other, dilute the core positioning, or address the wrong reader. With it, every piece of copy can be traced back to the same foundational claims, expressed at the right level of specificity for its context. The hierarchy ensures that headline copy and product description copy and social proof all reinforce the same core promise.

## Properties
- **Hierarchical** — organized from positioning → value propositions → benefit statements → feature proof points
- **Non-contradictory** — claims at lower levels must support, not contradict, claims at higher levels
- **Audience-segmented** — different audience segments may have different hierarchies sharing the same top-level positioning

## Behavior
```
Level 1: Positioning (who we are for, what we do, what makes us different)
Level 2: Core value propositions (3-5 key benefits for the target audience)
Level 3: Benefit statements (specific outcomes for specific use cases)
Level 4: Feature proof points (specific evidence for each benefit)
```

## Interactions
- Composes with: `brand-voice` — the hierarchy defines what to say; brand voice defines how to say it
- Composes with: `segmentation` — different segments may access different branches of the hierarchy
- Composes with: `ab-test` — hierarchy claims are tested to find which resonates most with each segment

## Failure Modes
- **No hierarchy** — copywriters making independent claims that may contradict each other
- **Over-hierarchical** — so many levels that the hierarchy becomes unusable in practice
- **Hierarchy without enforcement** — exists as a document no one reads

## Composes Into
- `brand-voice` — the hierarchy tells writers what to say
- `conversion-funnel` — the hierarchy ensures consistent messaging across funnel stages

## uncode.it Analog
**schema** — Messaging hierarchy is a schema: it defines the structure and valid values of what can be communicated, at every level. Just as a database schema prevents inconsistent data entry, a messaging hierarchy prevents inconsistent claim-making across the organization.
