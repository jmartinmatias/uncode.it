---
reviewed: 2026-03-28
---

# Season — Reasoning Pattern

## Pattern
Seasoning is `retry` — taste, adjust, taste again. Each attempt moves closer to balance. The loop terminates when the dish is balanced or when you've hit the limit of adjustability (over-salted is terminal — no retry).

## Structure
```
Given: dish in progress + target flavor balance
Apply: retry(taste → identify_imbalance → adjust_minimally, until=balanced OR over-corrected)
Yield: balanced dish OR Err("over-seasoned — cannot recover without starting over or changing concept")
```

## When to Use
- Throughout the cooking process, not just at the end
- When a dish tastes flat, one-dimensional, or "something is missing"
- When building flavor incrementally — stock, sauce, braising liquid
- When rescuing a dish that has gone off-balance

## How It Works
1. Taste the dish at its serving temperature (cold food masks flavor)
2. Identify the imbalance: flat (needs salt), sharp/harsh (needs fat or sweet), dull (needs acid), bitter (needs sweet or fat), thin (needs umami)
3. Adjust minimally — add less than you think you need, then retry
4. Taste again after each adjustment; do not add more until you've assessed the last addition
5. Terminate when balanced, or signal Err if a correction has been over-applied

## Example
A risotto tastes flat and one-dimensional. Taste: plenty of salt, but no brightness. Identify: lacks acid. Add a small squeeze of lemon — retry. Better, but now slightly harsh. Add a small knob of butter — retry. The fat rounds the acid and the risotto now has depth, brightness, and richness. The loop ran three times with small adjustments each iteration.

## Failure Modes
- Large adjustments — retry should use small increments; big adds are hard or impossible to undo
- Not tasting between adjustments — stacking corrections without feedback leads to over-correction
- Correcting the wrong imbalance — adding salt when the actual problem is lack of acid
- Seasoning cold food — flavors mute significantly when cold; taste at serving temperature

## Composes With
- **retry** — season is the cooking-domain instantiation of retry with small incremental adjustments
- **guard** — tasting before adding salt is a guard; failing to taste first is a failed guard
- **tap** — log each seasoning step to learn the pattern for this dish

## Antidote
**ratio** — if starting a dish from scratch, working from ratios prevents the need for heavy correction mid-cook.
