---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: fuzzing the assumption space for failure paths
---

# Pre-Mortem — L3 Planning Primitive

## Primitive
Before execution begins, imagine that the plan has failed completely; work backward to identify the most plausible causes of that failure; surface the risks and assumptions that optimism and social pressure suppress.

## Role
The pre-mortem is the technique that fights planning optimism. When a team has invested effort in creating a plan, social pressure strongly discourages skepticism — nobody wants to be the person who says "this won't work" after everyone has committed. The pre-mortem defeats this by making skepticism the required exercise: "we have decided we will do this; now let us assume it failed; what went wrong?" This framing liberates team members to surface real concerns without appearing to oppose the plan. It consistently surfaces risks that risk identification exercises miss.

## Properties
- **Temporal framing** — "it is 12 months from now and the project failed catastrophically" — the imagined failure is real and complete
- **Written generation** — each participant independently writes their list of failure causes before group discussion; prevents groupthink
- **Exhaustiveness goal** — the exercise tries to generate as many failure causes as possible, not just the most likely ones
- **Prioritization step** — after generation, failure causes are ranked by probability and impact to focus mitigation effort
- **Action conversion** — pre-mortem value is realized only when identified risks are converted into risk register entries and contingencies

## Behavior
```
Given: a plan that has been drafted and is approaching commitment
Apply: prospective hindsight — each participant independently imagines the plan has failed and writes the most plausible causes; share, group, and prioritize
Yield: a list of failure scenarios that supplements the risk register with risks that optimism previously suppressed
```

## Interactions
- **risk-register** — pre-mortem outputs go directly into the risk register
- **assumption-log** — the pre-mortem surfaces hidden assumptions; discovered assumptions go into the assumption log
- **commit** — pre-mortem should be conducted just before commit; it is the final risk check before the plan becomes binding
- **contingency** — high-priority pre-mortem findings should generate contingencies
- **risk** — the pre-mortem is primarily a risk identification technique

## Failure Modes
- **Sanitized pre-mortem** — the team lists only risks already in the risk register; defeats the purpose
- **No action conversion** — running the pre-mortem but not updating the risk register or generating contingencies
- **Brevity disease** — allowing only 5 minutes for the exercise; not enough time for honest reflection
- **Authority bias** — senior people speak first, anchoring the group on their concerns; written independent generation must precede discussion
- **Pre-mortem without plan quality** — conducting the pre-mortem on a poorly defined plan; you cannot meaningfully imagine failure if the plan is vague

## Composes Into
- **risk-register** — the primary artifact updated by pre-mortem outputs
- **assumption-log** — hidden assumptions discovered in the pre-mortem are added to the assumption log
- **contingency** — pre-mortem findings generate contingencies
- **pre-commit process** — the pre-mortem is a standard step in the commit process for high-stakes plans

## uncode.it Analog
**fuzzing the assumption space for failure paths** — The pre-mortem is fuzzing applied to the plan's assumption space: systematically probe edge cases and unexpected inputs to find the paths that produce failure. Just as a fuzzer generates unexpected inputs to expose bugs, the pre-mortem generates unexpected scenarios to expose plan fragilities. The difference is that fuzzing is automated and exhaustive; the pre-mortem is human and creative.
