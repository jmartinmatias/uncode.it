---
reviewed: 2026-03-28
level: L5
type: plan-type
uncode_analog: versioned release sequence with feature flags and conditional paths
---

# Product Roadmap — L5 Planning Primitive

## Primitive
A time-ordered sequence of capabilities, features, and outcomes that communicates direction and priority to teams and stakeholders; manages expectations without over-committing to specific dates.

## Role
The product roadmap is the plan type that bridges strategy and sprint. It is not a project plan (it is not commitment-level specific) and not a strategic plan (it is more concrete and near-term). The roadmap communicates: here is where the product is going and in roughly what order. Its primary function is alignment and expectation management across teams, stakeholders, and customers. A good roadmap communicates clear direction without false precision about timing.

## Properties
- **Outcome-oriented** — good roadmaps describe the outcomes to be achieved, not the features to be built; outcomes are more stable than feature specifications
- **Time-bucketed** — roadmaps use time buckets (now/next/later, or Q1/Q2/H2) rather than specific dates; this represents uncertainty honestly
- **Priority signal** — the order on the roadmap communicates priority; items at the top of the now column are most important
- **Hypothesis framing** — each roadmap item is a hypothesis about what will produce value; execution tests the hypothesis
- **Stakeholder alignment tool** — the roadmap's primary function is alignment; it is a communication document, not just an execution guide

## Behavior
```
Given: strategic goals, customer needs, technical direction, and resource constraints
Apply: prioritization and sequencing — order capabilities by value and feasibility; place in time buckets with appropriate uncertainty
Yield: a roadmap that communicates clear direction without false precision; enables stakeholder alignment
```

## Interactions
- **backlog** — the roadmap is the medium-term view of the backlog; the backlog contains the task-level detail
- **strategic-plan** — the roadmap operationalizes the strategic plan for the product dimension
- **adaptive-planning** — roadmaps in adaptive environments are regularly revised based on learning
- **OKRs** — roadmap items connect to OKRs; the roadmap shows how the work will achieve the key results
- **product-roadmap** roadmaps get stale fast and must be actively maintained

## Failure Modes
- **Feature factory roadmap** — a roadmap of features with no outcomes attached; teams build things without knowing why
- **Gantt chart masquerading as roadmap** — a heavily date-specific roadmap that creates over-commitment and constant rescheduling
- **Stakeholder promise roadmap** — roadmap items added to satisfy stakeholder demands rather than to achieve outcomes
- **Quarterly theater** — roadmaps that are revised every quarter to move items that slipped; the roadmap is never achieved
- **Internal-only roadmap** — a roadmap that exists for internal use but is never shared with customers or stakeholders who need it for planning

## Composes Into
- **planning-horizon-cascade** — the product roadmap is the mid-level in the product planning cascade
- **integrated-planning-cycle** — roadmap review is part of the quarterly planning cycle
- **adaptive-planning** — adaptive roadmaps are a core artifact of adaptive planning
- **strategic-plan** — the roadmap translates strategic product direction into sequenced capabilities

## uncode.it Analog
**versioned release sequence with feature flags and conditional paths** — The product roadmap is a versioned release sequence: it defines what capabilities are enabled in which version, with feature flags representing items that are planned but not yet activated, and conditional paths representing items that depend on earlier items succeeding. Just as a release plan shows what ships when and under what conditions, a product roadmap shows what capabilities arrive when and in what order.
