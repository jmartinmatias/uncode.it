---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: join
---

# Service-Timing — L6 Cooking Primitive

## Primitive
Coordination of multiple dishes to plate together at the same moment; the join pattern applied to cooking time.

## Role
Service timing is the hardest skill in cooking for multiple people. The roast, the sauce, the vegetable, and the starch must all be ready at the same moment. Each has different preparation times. The cook must work backwards from service time, scheduling each component's start based on its required duration. Failure produces the classic dinner party failure: everything ready at different times, first course cold while last finishes.

## Properties
- **Backwards planning** — from target service time, work backwards to determine start time for each component
- **Critical path** — the longest-duration component determines when everything else must start
- **Hold capacity** — some components hold well; others don't; this affects timing flexibility
- **Service window** — most dishes have a brief window of optimal state; timing must hit this window
- **Parallel execution** — multiple dishes in progress simultaneously; each monitored

## Behavior
```
Given: a set of dishes with known preparation times; a target service time
Apply: calculate start time for each component from its duration;
       sequence so all finish in the service window simultaneously
Yield: all components ready simultaneously; service happens in the optimal state
```

## Interactions
- **mise-en-place-system** — mise en place preparation reduces the timing variables during execution
- **course-structure** — different courses have different timing requirements
- **rest** — resting times for proteins are part of the timing calculation
- **sensory-eval** — checking doneness of multiple components against timing expectations

## Failure Modes
- **Underestimated duration** — component takes longer than planned; everything else waits
- **No hold strategy** — components that can hold were not identified; first components degrade
- **Simultaneous peak demands** — all components requiring active attention at the same moment
- **Forgetting carry-over** — protein removed from heat while still cooking internally; timing thrown off

## Composes Into
- **dinner party execution** — the meta-skill of simultaneous multi-dish service
- **restaurant service** — professional timing as a choreographed system
- **the station system** — each cook responsible for specific timing domains

## uncode.it Analog
**join** — Service timing is the join primitive: it combines multiple parallel cooking processes and waits for all to complete before allowing service to begin. Like join that merges parallel threads into a single synchronized result, service timing ensures all components are ready simultaneously before the meal is served.
