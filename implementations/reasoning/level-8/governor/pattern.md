---
reviewed: 2026-03-27
---

# Governor — Reasoning Pattern

## Pattern
Oversee and evolve the rules that govern a reasoning federation — adjusting weights, thresholds, and policies based on accumulated evidence, while preventing any single change from destabilizing the system.

## Structure
```
Given: [a federation of reasoning systems operating under a set of governing rules, plus accumulated evidence about performance]
Apply: [analyze evidence, propose rule changes, validate them, apply with bounded adjustments]
Yield: [evolved governance rules that better serve the federation's goals, with stability guarantees]
```

## When to Use
- When the rules governing your reasoning system were set at the start and haven't been updated despite changing conditions
- When you have enough performance data to know which rules are helping and which are hindering
- When you need to evolve your reasoning standards without risking catastrophic changes
- When the gap between how your system should reason and how it does reason is growing

## How It Works
1. Attach to a federation and begin collecting evidence about rule effectiveness
2. When sufficient evidence accumulates, analyze patterns — which rules correlate with good outcomes? Which with bad?
3. Propose rule changes — but bound them: weights can shift by at most 0.2, thresholds by at most 0.1
4. Validate proposed changes through the council before applying them
5. If the council accepts, apply the evolution and emit a "rule evolved" event; if rejected, emit "rule rejected" and preserve the current rules

## Example
A company's hiring process has rules: "Technical interview weight: 0.6, Culture fit weight: 0.4, Passing threshold: 0.7." After two years, the governor reviews evidence: hires who scored high on culture fit but low on technical skills had better long-term performance than the reverse. Proposed change: adjust weights to 0.5/0.5. The change is bounded — no single adjustment exceeds 0.2. The council validates: does this change align with company values and recent data? Approved. But the governor won't leap to 0.2/0.8 in one step, even if the evidence seems to support it — stability requires incremental evolution.

## Failure Modes
- Overcorrection — adjusting rules too aggressively based on recent evidence that may not be representative
- Rule ossification — setting bounds so tight that meaningful evolution becomes impossible
- Evidence gaming — optimizing rules for the metrics being measured rather than the outcomes that matter
- Governance overhead — the rule evolution process becomes so heavy that the federation can't adapt quickly enough

## Composes With
- **federation**: Govern the rules that the federation operates under
- **observer**: Use observational insights as evidence for rule evolution
- **council**: Validate proposed rule changes through multi-lens evaluation

## Stability Bounds & Anti-Oscillation
Governor evolves rules — which means it can evolve rules that cause the system to perform worse, which then triggers further rule changes, creating an oscillation loop.

Three mechanisms prevent oscillation:

1. **Bounded adjustment**: Each rule change is bounded by a maximum delta (e.g., ±0.2 on weights, ±0.1 on thresholds). This prevents any single evidence cycle from causing a large swing. Small adjustments allow the system to find the right configuration gradually.
2. **Minimum evidence window**: Rule changes require evidence from at least N independent cases over at least T time. Anomalous events or short-term trends do not justify rule changes — they may be noise.
3. **Rollback capability**: Every rule change must be reversible. If performance degrades after a rule change, the governor must detect the regression and revert. The rollback itself counts as evidence that the direction was wrong — repeated attempts to make the same change that always triggers rollback should be flagged as a deadlock.

The governor is not exempt from governance. Its own evolution — the meta-rules about how it changes rules — must be subject to the same stability bounds it applies to others.

## Antidote
**evolver** — When governance becomes too cautious and incremental, sometimes you need to run a bold experiment that breaks the current rules entirely, rather than adjusting them by 0.1 at a time.

## Rules Proved (29 Nov 2026): the cascade
Proved in `proofs/lean/Uncode/Level8.lean` (`governor_*`) on a model; implementations are tested against them.
- **Follow a change exactly as far as you said you would,** and count each thing once, at its nearest.
- **The thing you changed is not its own casualty,** even when the chain loops back.
- **Looking further never forgets what was already found.**
