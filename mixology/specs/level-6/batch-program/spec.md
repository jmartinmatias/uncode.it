---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: memoize
---

# Batch Program — L6 Mixology System

## Primitive
Pre-mixed, pre-diluted cocktail service at scale; the speed and consistency system for high-volume operations.

## Role
The batch program is the operational strategy that allows a high-volume bar to serve cocktail-quality drinks without sacrificing quality for speed. By pre-mixing large quantities of stable cocktail components — often enough for an entire service — the batch program reduces individual cocktail preparation to a pour rather than a build. The challenge is in the preparation: perfect ratios, correct dilution, correct storage, and constant taste-monitoring to ensure the batch hasn't changed character during service.

## Properties
- **Scale** — typically 10x to 50x single recipe; bottled or kegged
- **Components included** — all stable spirits and modifiers; syrups; pre-measured bitters
- **Components excluded** — fresh citrus juice (prepare fresh or within 4–8 hours), egg white, dairy (texture-unstable)
- **Pre-dilution** — 25–30% added water by weight; compensates for ice dilution not occurring during service
- **Storage** — sealed, labeled, dated, refrigerated; citrus-containing batches within 24 hours; spirit-only batches weeks

## Behavior
```
Given: a cocktail menu with high-volume items that benefit from pre-preparation
Apply: identify batch-suitable components; scale recipes by weight;
       add pre-dilution water; taste-verify the batch; bottle, label, date, refrigerate
Yield: service-ready cocktail components that reduce preparation time from 60 seconds to 5 seconds;
       consistent quality across all service periods; reduced labor cost
```

## Interactions
- **batch** — the L2 structure; batch-program is the operational system built around it
- **spec-system** — batch recipes are documented specs; the batch-program and spec-system are inseparable
- **mise-en-place** — batching is the highest-leverage mise en place activity
- **costing-system** — batching reduces labor cost and increases speed; significant financial impact

## Failure Modes
- **Wrong pre-dilution** — batch served over ice without pre-dilution; drink never reaches balance
- **Citrus in long batches** — oxidized citrus ruins the entire batch within hours
- **Unlabeled batches** — multiple unlabeled batches; wrong batch used; inconsistent cocktails
- **Not taste-testing batches** — a scaled recipe that is theoretically correct but actually off; the batch becomes wrong at scale

## Composes Into
- **menu-design** — batch program shapes what cocktails are on the menu (high-volume items are batched)
- **costing-system** — batch economics are the most favorable production format
- **carbonation-in-bottle** — the carbonated batch program

## uncode.it Analog
**memoize** — The batch program is the memoize system: it takes the expensive computation (individually making each cocktail) and wraps it in a cache (the batch), so that each service request is fulfilled from the cache rather than recomputed. The first batch is the computation; each subsequent pour is the cache hit. The batch program is the infrastructure that makes memoization reliable, verifiable, and operationally sound at bar scale.
