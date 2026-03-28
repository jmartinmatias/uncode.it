---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: pipe made explicit and recorded
---

# Plan — L2 Planning Primitive

## Primitive
The complete artifact of planning: goals, actions, sequence, timeline, resource allocations, risks, and assumptions — the recorded structure that guides execution.

## Role
The plan is the central output of the planning process. It is not a document — it is a system of structured commitments about how the future will be navigated. A plan encodes what is to be achieved, how it will be achieved, who will achieve it, when each piece will be done, what resources will be consumed, what risks have been identified, and what assumptions are being made. The plan's primary function is not to predict the future accurately — it is to give all participants a shared model of what they are trying to do together.

## Properties
- **Completeness** — a plan that omits goals, actions, assignments, timeline, or risks is a partial plan; partial plans mislead
- **Coherence** — all components of a plan must be internally consistent; timeline must be feasible given resources; goals must be achievable given constraints
- **Versioned** — plans change; version control enables comparison between plan versions and tracks how reality caused adaptation
- **Living document** — a plan that is never updated becomes a historical artifact; living plans are actively maintained
- **Shared model** — a plan's primary value is as a shared mental model for everyone involved in execution

## Behavior
```
Given: a defined goal, decomposed actions, sequence, estimates, assignments, identified risks, and stated assumptions
Apply: integration — assemble all components into a coherent, internally consistent structure
Yield: a complete plan that can be committed, communicated, and executed
```

## Interactions
- **goal** — the goal is what the plan is for; without a defined goal there is no plan, only a list of actions
- **milestone** — milestones are the checkpoints embedded in the plan that signal phase completion
- **timeline** — the timeline is the temporal dimension of the plan; it places all actions in calendar time
- **risk-register** — the plan includes a risk register documenting all identified risks and their mitigations
- **assumption-log** — the plan includes an assumption log documenting all planning assumptions

## Failure Modes
- **Activity list masquerading as plan** — a list of tasks without goals, assignments, timelines, or risks is not a plan
- **Over-engineering** — plans so detailed that they take longer to maintain than the work they describe takes to execute
- **Single-scenario planning** — building a plan around one future scenario without acknowledging uncertainty
- **Plan as decoration** — a plan that exists but is never consulted during execution; the work proceeds by instinct while the plan collects dust
- **Component isolation** — creating all plan components but never integrating them into a coherent structure

## Composes Into
- **project-plan** — the specific instantiation of Plan for project work
- **strategic-plan** — the highest-level plan, setting direction for all sub-plans
- **integrated-planning-cycle** — the system that creates and updates plans continuously
- **portfolio-planning** — the coordination of multiple plans sharing resources and intent

## uncode.it Analog
**pipe made explicit and recorded** — A plan is a `pipe` made explicit and recorded: the sequence of state transformations from current state to goal state, written down so all participants share the same model of the path. Just as a dataflow pipeline specifies exactly which functions operate in which order on which inputs, a plan specifies exactly which actions execute in which order to transform the current situation into the desired one.
