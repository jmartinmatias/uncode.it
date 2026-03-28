---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: compare
---

# Priority — L0 Planning Primitive

## Primitive
The relative importance of goals or actions when resources are insufficient to pursue everything; always relational, never absolute.

## Role
Priority exists because resources are finite and goals are multiple. If every goal could be fully resourced simultaneously, priority would be unnecessary. In practice, every plan operates under scarcity, and priority is the discipline of deciding what gets resources first. The planner who cannot or will not prioritize produces plans that pursue everything equally and achieve nothing completely. Priority is not about saying things are unimportant — it is about being honest about the order in which limited capacity will be deployed.

## Properties
- **Relationality** — priority is always relative; saying "this is high priority" is meaningless without specifying relative to what
- **Dynamism** — priorities change as conditions change; a priority set at planning time may not be correct at execution time
- **Scarcity dependence** — priority only matters when resources are insufficient; if capacity were infinite, everything could be done at once
- **Explicit vs. implicit** — unstated priorities are still operating priorities; the work that actually gets done reveals the real priority
- **Decision forcing** — priority forces the planner to make hard choices that pure aspiration avoids

## Behavior
```
Given: multiple goals or actions competing for the same limited resource
Apply: comparison across dimensions of value, urgency, and strategic importance
Yield: an ordered list where the highest-priority items receive resources first
```

## Interactions
- **goal** — goals are what is being prioritized; the priority of a goal determines how much resource it receives
- **resource** — priority determines the order of resource allocation; resources flow to highest-priority items first
- **constraint** — some items must be prioritized regardless of relative value because constraints require them
- **defer** — lower-priority items are deferred when resources are insufficient; priority determines what gets deferred
- **backlog** — the ordered list of work is a direct expression of priority

## Failure Modes
- **Priority inflation** — everything is marked urgent/high priority; destroys the information content of prioritization
- **Recency bias** — the most recently requested work rises to the top regardless of importance
- **Squeaky wheel prioritization** — the person who complains loudest gets their work done first, regardless of value
- **False urgency** — treating near-term deadlines as the primary priority signal when long-term importance matters more
- **Priority paralysis** — inability to assign different priorities because every stakeholder insists theirs is highest

## Composes Into
- **backlog** — the priority-ordered list of future work
- **prioritize** — the operation that applies priority logic to a set of goals or actions
- **portfolio-planning** — the system-level process of prioritizing across multiple projects
- **OKRs** — structures that force explicit prioritization through the key result framework

## uncode.it Analog
**compare** — Priority is `compare`: always relational, never absolute. Just as `compare(a, b)` returns an ordering relationship between two values, priority establishes an ordering relationship between two goals or actions. Priority without a second item to compare against is undefined — just as `compare(a)` with no second argument is not a valid operation.
