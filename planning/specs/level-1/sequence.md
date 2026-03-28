---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: pipe
---

# Sequence — L1 Planning Primitive

## Primitive
Order actions by their dependency and logical constraints to establish a valid execution path where each action follows the ones it requires.

## Role
Sequence is how dependency structure becomes execution order. Given a set of actions and their dependencies, sequence produces the ordered path through which they must be executed. The sequence operation identifies what must be done first, what can be done in parallel, and what cannot begin until certain predecessors complete. Getting sequence wrong produces plans that fail at execution because tasks begin before their prerequisites are ready.

## Properties
- **Validity** — a sequence is valid only if it satisfies all dependencies; an action cannot appear before its prerequisites
- **Optimality** — among valid sequences, the optimal one minimizes elapsed time by maximizing parallelism
- **Uniqueness question** — most projects have many valid sequences; the best one requires both dependency satisfaction and resource availability
- **Criticality** — the critical path is the longest valid sequence; it determines the minimum project duration
- **Flexibility** — actions not on the critical path have float; they can be moved without affecting completion date

## Behavior
```
Given: a set of actions with defined dependencies
Apply: topological sort — order actions so that every action comes after all its prerequisites
Yield: one or more valid execution sequences, with the critical path identified
```

## Interactions
- **dependency** — dependency is the constraint that sequence must satisfy; sequence is the application of dependency structure to execution order
- **schedule** — schedule places the sequenced actions in calendar time; sequence is logical, schedule is temporal
- **critical-path-method** — the technique that identifies the critical (longest) sequence
- **parallel-planning** — the pattern of running multiple sequence chains simultaneously where dependencies allow
- **dependency-graph** — the data structure that sequence operates on

## Failure Modes
- **Violated dependencies** — placing an action before its prerequisites; the most basic sequencing error
- **Serial fallacy** — sequencing all actions serially when many could run in parallel; extends project duration unnecessarily
- **Missing dependencies** — sequencing actions without knowing all their dependencies; plan fails when hidden dependency emerges
- **Sequence rigidity** — refusing to re-sequence when new information reveals a better order
- **Sequence-schedule conflation** — confusing logical sequence (what must precede what) with calendar schedule (when exactly things happen)

## Composes Into
- **timeline** — sequence applied to calendar time produces the timeline
- **critical-path-method** — the technique that analyzes sequence to find the critical path
- **dependency-graph** — the structure that encodes sequence relationships
- **parallel-planning** — the pattern of running multiple sequences simultaneously

## uncode.it Analog
**pipe** — Sequence is `pipe`: establish the order of composition. Just as `a |> b |> c` means a executes first, its output flows to b, and b's output flows to c, a planning sequence means Action A must complete before Action B can begin, and Action B before Action C. The pipe metaphor is exact: information and state flow from action to action through the sequence.
