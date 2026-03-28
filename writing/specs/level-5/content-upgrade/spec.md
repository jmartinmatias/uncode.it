---
reviewed: 2026-03-28
level: L5
type: complete-form
uncode_analog: hook
---

# Content Upgrade — L5 Copywriting Primitive

## Primitive
The fully specified lead generation asset: a piece of high-value content offered in exchange for an email address, with the copy that presents and delivers it.

## Role
The content upgrade is the opt-in offer — the specific asset that converts a content reader into a subscriber. The copy around the content upgrade has a very specific job: it must make the upgrade feel like a natural, valuable extension of what the reader is already consuming, and lower the perceived cost of providing their email. The upgrade itself must over-deliver on its promise; under-delivery destroys trust before the email relationship begins.

## Properties
- **Hyper-relevant** — the upgrade is specifically relevant to the content the reader is already consuming
- **High-perceived-value** — the reader must feel they're getting more than they're giving
- **Immediate delivery** — must arrive when the desire is active, not hours later

## Behavior
```
Placement: within the content, at the peak relevance moment
Offer: the specific asset + specific value proposition in 1-2 sentences
CTA: one-field opt-in; minimal friction
Delivery: immediate; the first interaction with the email relationship
```

## Interactions
- Composes with: `desire` — the upgrade must activate desire at the moment of highest relevance
- Composes with: `friction` — low-friction opt-in; the value must clearly exceed the cost
- Composes with: `email-campaign` — the content upgrade is the entry point to the email campaign

## Failure Modes
- **Generic upgrade** — a generic lead magnet not connected to the specific content; conversion plummets
- **Over-friction** — asking for too much information at opt-in
- **Under-delivery** — the upgrade doesn't deliver the value promised; destroys trust at first touch

## Composes Into
- `email-campaign` — the content upgrade is the entry point
- `conversion-funnel` — the top of the funnel for content-led businesses

## uncode.it Analog
**hook** — The content upgrade is a hook in the event-listener sense: it's attached to specific content events (the reader reaches a certain point) and triggers a subscriber acquisition flow. `content.on('peak_engagement', show_upgrade_offer)`.
