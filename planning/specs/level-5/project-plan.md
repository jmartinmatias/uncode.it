---
reviewed: 2026-03-28
level: L5
type: plan-type
uncode_analog: bounded execution context with defined inputs, outputs, and termination
---

# Project Plan — L5 Planning Primitive

## Primitive
A complete plan for a defined deliverable with a clear end date; specifies scope, schedule, resources, risks, and assumptions for a time-bounded initiative with a distinct beginning and end.

## Role
The project plan is the canonical planning artifact. It exists because some work is project-shaped: it has a defined deliverable, a start date, an end date, and a resource envelope. The project plan integrates all the lower-level primitives — WBS, CPM, risk register, assumption log, budget, resource plan — into a coherent structure that guides execution from kickoff to completion. Projects end; this distinguishes them from operations, which are ongoing. The plan's primary function is to make the project's commitments explicit and its execution traceable.

## Properties
- **Scope baseline** — the project plan establishes the scope baseline; changes to scope are formal changes against this baseline
- **Schedule baseline** — the committed timeline against which progress is measured
- **Cost baseline** — the committed budget; cost variance is measured against it
- **Defined end** — project plans have a completion milestone; they do not run indefinitely
- **Integrated** — all plan components (WBS, schedule, risk register, budget) must be internally consistent

## Behavior
```
Given: a defined project with approved scope, schedule, and budget
Apply: integration of WBS, dependency graph, CPM schedule, resource plan, risk register, and assumption log
Yield: a complete, committed project plan that baselines scope, schedule, and cost
```

## Interactions
- **work-breakdown-structure** — the WBS defines the scope component of the project plan
- **critical-path-method** — CPM generates the schedule component
- **risk-register** — the risk register is a required component of every project plan
- **milestone** — milestones structure the project plan into phases
- **project-management-office** — the PMO sets standards for project plan structure and reviews plans before approval

## Failure Modes
- **Plan without baseline** — a plan that is revised without tracking the original; baseline erosion makes variance invisible
- **Components without integration** — WBS exists, schedule exists, budget exists, but they are inconsistent with each other
- **Planning without execution connection** — a project plan that sits in a drawer while the team works from memory
- **Living plan decay** — a project plan that starts as a living document but stops being updated; becomes historical fiction
- **Scope creep without plan revision** — scope expands informally while the plan reflects the original scope; creates invisible deviation

## Composes Into
- **portfolio-planning** — portfolios are collections of project plans managed together
- **project-management-office** — the PMO manages a portfolio of project plans
- **integrated-planning-cycle** — project plans are created and reviewed within the integrated planning cycle
- **planning-toolchain** — project management tools are optimized for creating and maintaining project plans

## uncode.it Analog
**bounded execution context with defined inputs, outputs, and termination** — A project plan is a bounded execution context: it has defined inputs (scope, resources), defined outputs (deliverables), and defined termination (completion milestone). Just as a function has a signature, a body, and a return value, a project plan has a scope (signature), an execution path (body), and a deliverable (return value). The project ends when the return value is produced.
