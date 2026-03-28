# unplan.it Ontology

What exists in planning. The categories of things that planning primitives refer to.

Ontology precedes epistemology: before we ask how we know things, we must ask what kinds of things there are. The planning domain has five fundamental categories. Every primitive belongs to at least one; most belong to several.

---

## 1. Intent

Intent is the desired future that organizes planning. It is what the plan is for.

Intent includes goals, priorities, and the assumptions about what is worth achieving. Before any action can be planned, there must be an intention — a direction, a target, a state worth moving toward. Intent is not merely preference; it is the organizing principle that distinguishes planning from random action.

The planological commitment here is that intent precedes planning. You cannot plan toward nothing. But intent is also the most dangerous category to get wrong, because all subsequent planning inherits the mistakes of intent formation. A well-executed plan toward the wrong goal is efficient failure.

Key intent distinctions:
- **Goal vs. Activity** — goals are desired states; activities are things done; planning confuses them at enormous cost
- **Goal vs. Vision** — goals are testable; visions are directional; vision without goals is inspiration without execution
- **Primary vs. Secondary goals** — when goals conflict, which takes precedence? Unstated priority between goals creates execution confusion
- **Goal vs. Constraint** — constraints define what cannot be done; goals define what must be achieved; the boundary between them is important

The `goal` primitive (L0) is the central intent atom. `priority` (L0) establishes the ordering among goals. `define` (L1) is the operation that converts vague intent into plannable goals. `SMART-goals` and `OKRs` (L3) are the dominant techniques for operationalizing intent.

---

## 2. Reality

Reality is the given conditions within which the plan must operate — the current state of the world as it is, not as it is wished to be.

Reality includes the current state of the system being planned, the constraints that bound what is possible, the resources available to take action, and the risks that could prevent goal achievement. Planning that ignores reality produces fantasy. Planning that is too constrained by current reality fails to explore the full space of what is possible.

The planner's foundational skill is seeing reality clearly without being defeated by it. Constraints are real and must be respected. Resources are finite and must be acknowledged. Risks are genuine and must be managed. But current reality is not destiny — it is the starting point.

Key reality distinctions:
- **State vs. Trend** — current state and direction of change; the same state has different implications depending on whether it is improving or deteriorating
- **Real constraint vs. Assumed constraint** — many constraints are self-imposed assumptions; testing which is which unlocks new plans
- **Known risk vs. Unknown risk** — identified risks can be managed; unidentified risks cannot; the risk identification process is itself a reality-discovery activity
- **Available resource vs. Committed resource** — total resource and resource already allocated to other work; only the difference is available

The `state` primitive (L0) captures current reality. `constraint` (L0) captures what is non-negotiable. `resource` (L0) captures what is finite. `risk` (L0) captures what could prevent goal achievement. `assumption` (L0) is the boundary object: what the planner treats as real without verification.

---

## 3. Sequence

Sequence is the ordering logic that connects actions to each other and to time.

Sequence is what makes a plan a plan rather than a list. It specifies the relationships between actions: which must precede which, which can run in parallel, which are conditional on the outcomes of others. Sequence is derived from dependency — the logical requirement that some work cannot begin until other work is complete — and expressed in time through scheduling.

The sequence category is where planning meets execution. A plan without sequence is a goal with a list of activities. A plan with sequence is an executable program for transforming current state into goal state.

Key sequence distinctions:
- **Logical sequence vs. Calendar schedule** — what must precede what (logical) vs. when things are placed in time (temporal); both are required but they are distinct
- **Serial vs. Parallel** — tasks that must run in series (because of dependencies) vs. tasks that can run in parallel (because of independence)
- **Critical path vs. Float** — tasks where any delay delays the project (critical) vs. tasks that can be delayed without affecting completion (float)
- **Dependency vs. Preference** — logical requirements vs. convenient orderings that could be violated if needed

The `dependency` primitive (L0) is the fundamental sequence atom. `sequence` (L1) is the operation that orders actions. `dependency-graph` (L2) is the structure that maps all sequences. `critical-path-method` (L3) is the technique that analyzes sequence to find the critical path. `timeline` (L2) is sequence placed in calendar time.

---

## 4. Uncertainty

Uncertainty is the fundamental condition of planning: the future is not fully known, cannot be fully known, and planning must proceed anyway.

Uncertainty is not a problem to be solved. It is the ontological condition that makes planning necessary and difficult. If the future were known with certainty, planning would be mere scheduling. Because it is not, planning involves making commitments in the face of incomplete information, building contingencies for outcomes that cannot be predicted, and creating plans that remain useful across a range of possible futures.

The planning discipline is not to eliminate uncertainty but to work with it honestly. Hidden uncertainty is dangerous; acknowledged uncertainty is manageable. A plan that pretends to certainty it does not have is not optimistic — it is brittle.

Key uncertainty distinctions:
- **Reducible vs. Irreducible uncertainty** — uncertainty that can be reduced through analysis and information gathering vs. uncertainty that persists regardless of how much is known
- **Risk vs. Knightian uncertainty** — risks have estimable probabilities; Knightian uncertainty does not; the distinction matters for how they are managed
- **Assumption vs. Fact** — conditions treated as known vs. conditions actually verified; the boundary between them is where most planning failures originate
- **Aleatory vs. Epistemic uncertainty** — inherent randomness vs. incomplete knowledge; the latter can be reduced, the former cannot

The `uncertainty` primitive (L0) captures the general condition. `assumption` (L0) is the formal acknowledgment of unverified conditions. `risk` (L0) is uncertainty with negative consequences. `buffer` (L1) is time and resource reserved to absorb uncertainty. `scenario-planning` (L3) and `monte-carlo-simulation` (L3) are the primary techniques for managing uncertainty analytically.

---

## 5. Commitment

Commitment is what makes a plan binding — the transformation of intentions into accountable obligations.

Commitment is the category that separates planning from daydreaming. Plans that are never committed are never executed. The commit operation transforms a draft plan into a contract: these goals will be pursued, these actions will be taken, by these people, by these dates. Commitment creates accountability — the conditions under which someone is held responsible for plan outcomes.

But commitment is also the category that creates brittleness when taken too far. Over-commitment produces plans that cannot respond to change. Under-commitment produces plans that are never executed. The planning discipline is calibrating commitment appropriately to the context: firm enough to enable execution, flexible enough to accommodate learning.

Key commitment distinctions:
- **Commitment vs. Aspiration** — a commitment creates accountability; an aspiration does not; the difference is whether there are consequences for non-delivery
- **Input commitment vs. Output commitment** — committing to do the work vs. committing to achieve the outcome; these have very different risk profiles
- **Firm commitment vs. Provisional commitment** — commitment that requires explicit revision if circumstances change vs. commitment that is understood to be conditional
- **Committed scope vs. Committed resources** — what will be done vs. what will be spent; these can be fixed or variable independently

The `commit` operation (L1) is the act of creating commitment. `plan` (L2) is what is committed to. `milestone` (L2) is the periodic checkpoint for commitment review. `assign` (L1) creates individual commitment. `monitor` (L1) tracks whether commitments are being met. The philosophies of `commitment-under-uncertainty` (L9) and `plan-as-hypothesis` (L9) define the appropriate relationship between commitment and learning.
