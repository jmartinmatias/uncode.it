# unplan.it — Universal Planning Primitive Library

unplan.it is a universal library of planning primitives. Planning is the cognitive act of bridging present state to desired future state under uncertainty — and every plan, from a weekend trip to a five-year corporate strategy, is composed from the same universal primitives.

This is not a methodology. It is a knowledge system.

## What unplan.it is

Every planning decision ever made is a composition of a small set of universal primitives. A sprint plan and a military campaign and a product roadmap and a personal annual review — different scales, different domains, different stakes — but the same underlying operations: a goal defined precisely enough to plan toward, constraints that bound which paths are valid, resources that are finite and must be allocated, actions that transform current state, and uncertainty that must be acknowledged and managed.

unplan.it names and specifies those primitives precisely. Each one has a definition, properties, failure modes, and a set of things it composes into. Together, 85 primitives at 10 levels describe the complete space of planning reasoning.

## The fundamental distinction from adjacent domains

Planning is distinct from management, which coordinates people. Distinct from investing, which allocates capital. Distinct from trading, which captures price movement. Planning is the cognitive act of bridging present state to desired future state under uncertainty — it is the precondition for all other purposeful action.

This distinction matters:
- **Risk** means something specific in planning: a future event that could prevent goal achievement. Not the market risk of the investor or the execution risk of the operator — specifically, the probability that a planned outcome will not be achieved.
- **Priority** in planning is always relational. It answers: given finite resources, what happens first? Without scarcity, there is no priority problem.
- **Revision** in planning is not failure. It is the epistemically correct response to violated assumptions. Plans that are never revised are not signs of good planning — they are signs of sandbagging or luck.

## All planning is composition

A critical path is a `pipe` where every step has zero float. A milestone is a `guard` in a pipeline — execution cannot proceed until it passes. A backlog is a `queue` — items are added, prioritized, and consumed in order. Scenario planning is `split` across possible futures — multiple execution paths prepared for multiple possible inputs. And every plan is a `constant` held as true until reality falsifies it.

The primitive structure reveals why certain planning approaches work and others fail. Rolling-wave planning works because it respects the fundamental epistemological constraint that estimate quality improves as work approaches — it is lazy evaluation applied to planning. Pre-mortem works because it defeats the social dynamics that suppress honest risk identification by making skepticism the required exercise. The planning fallacy (systematic underestimation) is a known property of human cognition that better planning processes can partially compensate for through reference class estimation and explicit buffer accounting.

## The fundamental commitment

Planning is not prediction. It is structured preparation that makes you faster to respond when reality diverges from the plan — and it always does.

A good plan is not one that was executed exactly as written. A good plan is one that aligned human attention and effort toward a goal, detected deviation early, enabled fast course-correction, and ultimately led to goal achievement (or to the conscious decision that the goal was no longer the right one). The plan is a tool, not a contract.

## Level structure

| Level | Type | Count | Description |
|-------|------|-------|-------------|
| L0 | Atoms | 12 | Irreducible fundamentals. Goal, constraint, resource, time, uncertainty, action, state, priority, dependency, assumption, risk, horizon. |
| L1 | Operations | 13 | What planners DO. Define, decompose, sequence, estimate, prioritize, assign, schedule, buffer, commit, defer, cancel, revise, monitor. |
| L2 | Structures | 10 | The stable forms that emerge from operations. Plan, milestone, task, dependency-graph, timeline, budget, backlog, contingency, risk-register, assumption-log. |
| L3 | Techniques | 10 | Systematic methods with defined contracts. WBS, CPM, OKRs, SMART goals, scenario planning, rolling wave, backward planning, Monte Carlo, pre-mortem, resource leveling. |
| L4 | Patterns | 8 | Recognizable multi-step planning workflows. Top-down, bottom-up, adaptive, constraint-first, parallel, contingency, horizon cascade, assumption surfacing. |
| L5 | Plan Types | 7 | Complete plan forms for specific purposes. Project plan, strategic plan, product roadmap, operational plan, personal plan, contingency plan, resource plan. |
| L6 | Systems | 7 | Institutional-grade processes for ongoing planning management. PMO, portfolio planning, capacity planning, integrated planning cycle, demand planning, scenario planning system, planning toolchain. |
| L7 | Frameworks | 7 | Theoretical models that explain how planning works and fails. Systems dynamics, theory of constraints, wicked problems, complexity theory, decision theory, game theory, bounded rationality. |
| L8 | Evolution | 6 | How planning practices change over time. Waterfall-to-agile, continuous planning, data-driven planning, AI-augmented planning, participatory planning, beyond budgeting. |
| L9 | Philosophies | 5 | The meta-level. Intentionality, plan-as-hypothesis, commitment under uncertainty, adaptability over accuracy, planning is for humans. |

**Total: 85 primitives.**

## Relationship to uncode.it

Every planning primitive has a structural analog in uncode.it. The relationships are not metaphors — they are isomorphisms. The same logical structure that describes a `pipe` in computation describes a `sequence` of dependent actions in planning. The same structure that describes a `guard` describes a `milestone`. The same structure that describes `lazy evaluation` describes `rolling-wave planning`.

The key difference: computation operates on deterministic inputs; planning operates in a probabilistic, adversarial, and partially-observable world. This is why failure modes matter as much as success paths — and why the epistemology of planning is more demanding than the epistemology of code. A program that runs correctly in one environment will run correctly in every identical environment. A plan that worked once provides evidence but not certainty about whether it will work in a similar but not identical future.

## Who this is for

**Practitioners** who want a shared vocabulary for planning conversations that cuts through the noise of competing methodologies. The primitives are methodology-neutral — they describe what every approach is doing, whether it calls itself agile or waterfall, OKR-driven or constraint-first.

**LLMs** reasoning about planning problems. When a user asks "how do I plan this project?" or "why is my sprint planning not working?", the planning primitive library provides the conceptual vocabulary to give a precise, substantive answer rather than generic methodology advice.

**Learners** who want to understand planning as a discipline rather than as a collection of tools. The primitive structure reveals the underlying logic that all good planning shares.
