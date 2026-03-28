---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: tap
---

# Taste — L1 Cooking Primitive

## Primitive
Evaluate current flavor state against target; generate a correction signal that guides the next seasoning or technique decision.

## Role
Taste is the operational execution of sensory-eval at the flavor level. It is the feedback loop that makes cooking corrective rather than open-loop. Without tasting, a cook is guessing. Tasting continuously — at each stage, not just at the end — is what separates confident cooks from tentative ones. The information from a taste determines every subsequent action.

## Properties
- **Feedback generation** — tasting produces an actionable signal: too salty, needs acid, needs more depth
- **Stage-specific** — tasting means something different at the start vs. mid-cook vs. final seasoning
- **Calibration requirement** — a taste is only useful if the cook has a reference for what the target state tastes like
- **Palate fatigue risk** — frequent tasting desensitizes; breaks between tasting sessions help reset perception
- **Temperature dependence** — same dish tastes different at different temperatures; taste at serving temperature

## Behavior
```
Given: a dish in any state of preparation
Apply: sensory evaluation of flavor, acidity, salinity, bitterness, umami, and aroma
Yield: a signal describing current state relative to target;
       specific correction indicated (add salt, add acid, reduce further, done)
```

## Interactions
- **season** — taste generates the signal; season executes the correction
- **sensory-eval** — taste is the L1 operation; sensory-eval is the L0 atom it instantiates
- **reduce** — must taste after reduction; salt concentration increases
- **plate** — final taste before plating is the last chance for correction
- **all techniques** — tasting during and after each stage is universal good practice

## Failure Modes
- **Not tasting at all** — cooking blind; corrections happen only at the end when options are limited
- **Tasting only at the end** — missing correction opportunities earlier in the process
- **Tasting too frequently** — palate fatigue; losing accurate reference
- **Evaluating at wrong temperature** — tasting cold for a hot dish; fat perception is muted when cold
- **Acting on a single taste** — one taste may be misleading; two confirmatory tastes are better

## Composes Into
- **season** — the operation taste generates signals for
- **all recipes** — continuous tasting loops are built into every competent cook's process
- **fermentation monitoring** — tasting the evolving flavor of a ferment to judge progress
- **sauce finishing** — tasting reduction and balance before mounting with butter

## uncode.it Analog
**tap** — Taste is the tap primitive: it inspects the current state of the dish at a point in the pipeline without altering what flows through. Like tap that observes a value without consuming or changing it, taste observes the current flavor state and generates a signal while leaving the dish itself unchanged.
