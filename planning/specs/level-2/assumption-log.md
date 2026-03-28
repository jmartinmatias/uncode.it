---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: list of constants that need validation
---

# Assumption Log — L2 Planning Primitive

## Primitive
A documented list of the conditions the plan treats as true without verification; reviewed regularly to detect when assumptions have been violated and the plan must be revised.

## Role
The assumption log is the plan's transparency mechanism. It acknowledges, explicitly, that the plan is built on conditions that may not hold. By documenting each assumption — what it is, why it is being assumed, what would falsify it, who is responsible for monitoring it — the assumption log transforms hidden fragility into visible risk. When an assumption is violated, the violation is detectable and the plan can be revised before significant resources are wasted on a path that no longer applies.

## Properties
- **Explicitness** — an assumption not in the log is not managed; the log's value is making the invisible visible
- **Testability** — each assumption must be stated in a way that admits falsification; "the market will grow" must become "the market will grow by at least 10% in FY26"
- **Owner assignment** — each assumption has an owner responsible for monitoring whether it remains valid
- **Review cadence** — the log must be reviewed at defined intervals; assumptions valid at week one may be false by week eight
- **Criticality rating** — some assumptions are load-bearing (the plan fails if they are wrong); others are minor; criticality determines monitoring intensity

## Behavior
```
Given: a plan in development
Apply: assumption surfacing — identify every condition being treated as true without verification; document with criticality and monitoring plan
Yield: an assumption log where every load-bearing assumption has an owner, a testability criterion, and a review date
```

## Interactions
- **assumption** — the log collects all assumption atoms; each row is an instantiated assumption
- **risk-register** — violated assumptions become risks; the two documents feed each other
- **pre-mortem** — the technique that surfaces hidden assumptions by imagining failure
- **assumption-surfacing** — the pattern of making assumptions explicit before commitment
- **revise** — violated assumptions trigger plan revision; the assumption log is the trigger mechanism

## Failure Modes
- **Superficial assumptions** — documenting only obvious, non-load-bearing assumptions while load-bearing ones remain implicit
- **Unreviewed log** — creating the log at project start and never reviewing it; violates the log's entire purpose
- **No falsifiability** — assumptions stated as unfalsifiable ("the technology will work"); these cannot be monitored
- **Assumption log as compliance** — organizations that require assumption logs but do not act on them teach teams that the practice is bureaucracy
- **Missing cascade** — an assumption is flagged as violated but the implications for the plan are not worked through

## Composes Into
- **plan** — the assumption log is a required component of a complete plan
- **risk-register** — violated assumptions populate the risk register
- **pre-mortem** — the pre-mortem is the technique that populates the assumption log for hidden assumptions
- **assumption-surfacing** — the pattern that the assumption log institutionalizes

## uncode.it Analog
**list of constants that need validation** — The assumption log is a `list` of `constant` values marked for validation: things currently treated as fixed that actually need to be checked. Just as configuration values in a system might be documented as "these values assumed to be correct for production; validate before deploy," the assumption log documents "these conditions assumed to be true for the plan; validate during execution." The difference from actual constants is that planning assumptions can be wrong, and the log exists to catch when they are.
