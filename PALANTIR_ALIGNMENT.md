# Palantir Alignment for Uncode Systems

## A Pattern Document for Operational Coherence

---

## Preface

Uncode is a discipline before it is a tool. Its value is ontological: you cannot introduce a component into an uncode system without declaring its abstraction level (L0 through L9), its derivation (which entity at the level above does it instantiate), and its operator (the named transformation that produced it). This discipline resists the entropy that defeats most knowledge systems — the gradual slide from structured knowledge into an undifferentiated pile of documents.

Palantir Foundry and Gotham operate on a different but complementary discipline. Where uncode enforces ontological structure at creation time, Palantir enforces epistemic structure at claim time: every assertion traces to its evidence, every action generates a consequence, every transition requires documented justification. Palantir's architecture assumes that knowledge is not static — it is continuously updated by the observations that flow from actions taken in the world.

The alignment this document describes is an operational layer on top of uncode, not a replacement for it. The L0–L9 hierarchy and its operator-mediated transformations remain the foundation. What Palantir alignment adds is a return arc: the loop that closes between action and belief. Without this arc, an uncode system accumulates structure without accumulating verified knowledge. With it, the ontological discipline becomes self-correcting over time.

Five protocols follow. Each is described in terms of what it is, why it matters, its minimum viable implementation, and how it expresses itself natively within uncode's structure.

---

## Protocol 1: The Object Protocol

**What it is**

Every entity in an uncode system — every spec, log, operator definition, or philosophy — is an object with four stable properties: a persistent identifier, a version history, a schema that is enforced at its level, and typed relationships to other objects.

These four properties are not bureaucratic overhead. They are the minimum infrastructure required for the system to reason about itself. Without a stable identifier, you cannot reference an entity from another entity. Without version history, you cannot know when a belief changed or why. Without schema enforcement, the L-level discipline can drift silently — an entity that claims to be L4 but contains L6 properties is undetected noise. Without typed relationships, the derivation graph is prose, not structure.

**Why it matters**

Uncode already has most of this implicitly. Specs exist at declared levels. Operators are named. Derivation exists as `prior_log` or equivalent links. What is missing is enforcement and addressability. An L3 spec that violates its level's schema constraints is invisible as a violation; it just looks like a non-conforming document. An entity referenced by prose cannot be queried; it can only be read.

The gap becomes acute at scale. When a system has twelve entities, schema drift is manageable by inspection. When it has twelve hundred, it is invisible without enforcement.

**Minimum viable implementation**

Define a frontmatter schema per level. At L1 (raw ingredients in brewing, atomic components in a software uncode system), required fields are: `id`, `level`, `derived_from`, `operator`. At L4 (a process recipe in brewing, a service architecture in software), additional fields are required: `version`, `status`, `evidence_for`. The schema does not need to be enforced by a type system at first; a lint step at creation time is sufficient. The goal is to make violations visible, not to make them impossible.

Relationship types should be declared explicitly in frontmatter rather than inferred from prose links. A link to a parent spec is not the same as a link to a contradicting spec. The type carries information that the bare link does not.

**Uncode-native form**

In uncode terms, the Object Protocol is an extension of the level declaration. Every entity already declares its level. The Object Protocol adds: every entity also declares its schema compliance, its version, and the typed nature of each relationship. The L0–L9 ladder does not change. What changes is that each rung of the ladder has a defined shape, and entities either fit the shape or are flagged.

For a brewing system: an L5 style spec has a defined schema (required parameters, required relationship types, required status vocabulary). An L2 ingredient has a different schema. The schema is derived from the level, which is already the foundation of the system.

---

## Protocol 2: The Evidence Protocol

**What it is**

Every claim in an uncode system — every parameter value, every constraint, every property — carries three pieces of metadata: the source entity that produced the claim, the count of independent observations that support it, and the date it was last tested.

A claim without this metadata is an assertion. An assertion may be correct, but it is indistinguishable from a guess. In a system that accumulates many assertions over time, the inability to distinguish well-supported claims from poorly-supported ones is a structural epistemic problem.

**Why it matters**

In brewing: "OG: 1.068–1.082" in a style spec might represent one measurement from one batch recorded three years ago, or it might represent twenty measurements across two years of consistent production. These two situations are not epistemically equivalent, but they are textually identical. The system cannot tell the difference, and therefore cannot prioritize which parameters most need testing.

The same problem appears in any uncode system. A software architecture spec that says "latency target: < 200ms" carries no information about whether that target was ever measured, what evidence it is based on, or how recently it was validated. The claim looks authoritative regardless of its provenance.

**Minimum viable implementation**

Add an `evidence_for` field to the log or action entity. This field lists the specific parameters in the parent spec that the action was designed to test. When the action is evaluated, the evidence count for each listed parameter increments. Parameters with zero evidence count are explicitly unknown. Parameters with evidence count below a threshold are visually differentiated from well-supported parameters.

For a brewing log: `evidence_for: [og_range, fermentation_temp_upper]` in the log frontmatter establishes a direct link between the observation and the claims it bears on. For a software performance test: `evidence_for: [p99_latency, db_connection_pool_size]` creates the same structure.

The evidence count does not need to be sophisticated. A simple integer per parameter, incremented by each relevant action, captures the essential information. Confidence tiers — low, medium, high — based on evidence count are sufficient for a first pass.

**Uncode-native form**

In uncode terms, the Evidence Protocol makes explicit what the derivation DAG implies. The DAG already tracks that log B was derived from spec A using operator X. The Evidence Protocol adds: log B, when evaluated, contributes evidence to specific claims within spec A. The derivation link is the structural connection; the evidence link is the epistemic connection. Both are necessary.

The heatmap, in a brewing or any other uncode context, gains a third state: not just "explored" and "unexplored," but "explored-uncertain" and "confirmed." Territory covered by low-evidence observations is not the same as territory covered by high-evidence observations. This distinction matters for planning which experiments to run next.

---

## Protocol 3: The Feedback Protocol

**What it is**

Every action in an uncode system produces three outputs: an observation (what happened), a belief update proposal (what should change in the parent spec given what happened), and a downstream trigger (what happens next in the workflow because this action completed).

The Feedback Protocol is the structural solution to the write-forward-only problem. Without it, a system can accumulate observations indefinitely without those observations changing anything. The observations sit in log files or action records while the specs they were designed to test remain unchanged. The system grows in volume but not in verified knowledge.

**Why it matters**

A belief update proposal does not need to be automated to be valuable. The minimum viable version is simply this: the system surfaces the proposal for human review. A brewing log that recorded an OG of 1.074 against a spec range of 1.068–1.082 produces no insight on its own. But if the system computes that this is the eighth consecutive batch in which OG fell below 1.076, and surfaces the proposal "consider reducing the upper bound of the OG range to 1.078," the human reviewer has been given actionable information they would otherwise need to extract manually from eight logs.

The proposal does not have to be accepted. Rejecting or deferring a proposal is epistemically valid. What matters is that the proposal exists, is reviewed, and the decision is recorded. A record of "we saw this evidence and chose not to update the spec, because X" is valuable knowledge. A record of "we saw this evidence and it disappeared into the log pile" is a loss.

**Minimum viable implementation**

The evaluate endpoint (or its equivalent in any uncode system) returns a structured `amendment_proposals` array. Each proposal identifies the spec, the parameter, the current value, the observed value, and a plain-language suggestion. Proposals are stored as their own entities, not discarded after the API response.

A proposal has three possible resolutions: Accept (the spec is updated and the proposal references the updating log), Reject (the spec is unchanged; the proposal records the rationale), or Defer (the proposal remains open pending more evidence). Each resolution is a human action, not a system automation.

The downstream trigger is the third output of every action. At minimum, a trigger is a notification: "Log 042 has been evaluated and has generated an amendment proposal for spec Kölsch-L5. Review required." At maturity, triggers can propagate more broadly: when a log is published, related logs in the same spec family are flagged for review.

**Uncode-native form**

In uncode terms, the Feedback Protocol closes the derivation DAG in both directions. Uncode already establishes that a log derives from a spec via an operator. The Feedback Protocol adds the return edge: an evaluated log generates proposals that target the spec it derived from. The DAG becomes a cycle, not a tree.

The operator that mediates the return edge is the evaluate operator. In uncode discipline, this operator should be as formally defined as any other: it takes a log and a spec as inputs and produces an amendment proposal as output. The proposal is an L-level entity in its own right, with its own schema, status vocabulary, and relationship types.

---

## Protocol 4: The Gate Protocol

**What it is**

Every status or stage transition in an uncode system requires: at least one piece of evidence, a recorded human decision, and a timestamp. Gate criteria are defined per transition, not per entity type. The gate is enforced by the system, not suggested by convention.

**Why it matters**

Without gates, status is self-reported. A log moves from hypothesis to published because someone decided it was ready, not because it met defined criteria. This makes pipeline position meaningless as evidence: you cannot tell from a log's status whether it represents rigorous validated work or an optimistic self-assessment.

Gate enforcement is not bureaucratic friction. It is the mechanism by which the workflow layer becomes epistemically meaningful. When a log reaches published status, a gated system guarantees that it has met specific criteria: sensory data was recorded, amendment proposals were reviewed, success criteria were evaluated. An ungated system guarantees only that someone moved it.

In practice, the criteria per transition should be minimal and concrete. The goal is not to create approval overhead; it is to ensure that stage position reflects actual process state.

**Minimum viable implementation**

Define entry and exit criteria for each transition as a list of required fields. For a brewing system: hypothesis to in-progress requires `failure_mode` populated and at least one `success_criterion` defined. In-progress to sensory requires at least one sensory note. Sensory to published requires `evidence_for` populated and amendment proposal reviewed. The status change API validates these fields before allowing the transition and returns a structured error identifying the missing field if validation fails.

Gate criteria should be configurable per log type. A process-change log that does not involve fermentation will not generate the same sensory data as a recipe-change log. The gate definitions are a starting point; they should be adjusted based on what the system actually produces.

For a software architecture uncode system, the equivalent gates might be: draft to review requires at least one implementation log; review to accepted requires amendment proposals addressed; accepted to deprecated requires a replacement entity identified.

**Uncode-native form**

In uncode terms, the Gate Protocol formalizes the operator that mediates status transitions. In uncode discipline, operators are named transformations. Status transitions are transformations of entity state. The Gate Protocol declares that these transformations, like all uncode operators, have defined preconditions. A transition without its preconditions met is not a valid operator application — the same way you cannot apply the substitute operator to an entity that does not yet have a confirmed base ingredient.

---

## Protocol 5: The Value Protocol

**What it is**

Every entity in an uncode system is positioned in value space: it contributes to specific value dimensions, it has a defined target state, and when it is evaluated, the outcome updates the evidence supporting those value dimensions. The value model is not a static configuration; it is a living map that is revised by the observations generated by Protocol 3.

**Why it matters**

A system without a value protocol optimizes implicitly and inconsistently. Individual actors make decisions that feel locally correct but are globally incoherent. In brewing: one log is optimized for ester expression, another for clarity, a third for fermentation efficiency, with no formal model of how these priorities relate or what the portfolio is trying to achieve as a whole.

More subtly: a value compass or equivalent value model that is manually configured and never updated by data will drift out of alignment with what the portfolio actually produces. The compass says the system values refreshment at 70%; the last twelve logs all scored low on the refreshment axis. Without a mechanism to surface this divergence, the compass becomes a statement of intent that is silently falsified by practice.

**Minimum viable implementation**

The success_criteria field on an experiment or action entity maps each criterion to a value dimension. This mapping does not need to be sophisticated: a simple list of `{criterion, axis, direction}` tuples is sufficient. After evaluation, the system computes which criteria were met and increments the evidence count for each corresponding axis.

Over time, axes where criteria are consistently met accumulate confidence. Axes where criteria are consistently missed are flagged — not for automatic recalibration, but for human review: "The depth axis has had criteria defined in nine logs and met in three. Review whether the criteria are well-defined, or whether the system genuinely underperforms here."

Value drift becomes observable when axis evidence counts are time-stamped. If the refreshment axis has accumulated strong evidence from recent logs while the complexity axis has not been tested in six months, that is visible information for portfolio planning.

**Uncode-native form**

In uncode terms, the Value Protocol is the operational expression of the L9 philosophy. L9 is the level of intent: what the system is for, what it values, what success means at the highest level of abstraction. The Value Protocol makes L9 claims testable by connecting them to L1-through-L5 observations. A L9 philosophy that says "fermentation-forward character" generates, through the Value Protocol, measurable criteria at lower levels, and those criteria accumulate evidence over time.

This is the closing of the ontological arc. Uncode's L0–L9 hierarchy runs top-down at construction time: L9 grounds L8 grounds L7 down to L0. The Value Protocol runs bottom-up at evaluation time: L1 observations inform L2 claims, which accumulate into L4 parameter confidence, which eventually tests the L9 philosophy. Both arcs are necessary for the system to be self-correcting.

---

## Summary

| Protocol | Core Mechanism | Minimum Viable Form | Gap It Closes |
|---|---|---|---|
| 1: Object | Schema per level, typed relationships, version history | Frontmatter schema lint at creation; typed relationship fields | Ontology — entities are documents, not objects |
| 2: Evidence | evidence_for links observations to claims; evidence_count per parameter | evidence_for field on log/action frontmatter | Epistemology — claims are assertions, not evidence-backed |
| 3: Feedback | Evaluation generates amendment proposals; proposals are stored and reviewed | amendment_proposals in evaluate response; stored as entities | Praxis — actions do not generate consequences |
| 4: Gate | Status transitions validate required fields server-side | Required fields per transition in status change API | Workflow — pipeline position is self-reported |
| 5: Value | Success criteria map to value axes; evaluation updates axis evidence | success_criteria field with axis mapping; met/unmet computed at evaluation | Axiology — value model is static and data-disconnected |

The protocols are designed to be adopted incrementally. Protocol 3 (Feedback) has the highest leverage because it closes the fundamental write-forward gap that underlies most other deficiencies. Protocols 2 and 5 (Evidence and Value) are natural sequels: once the feedback arc exists, you want to know how much evidence has accumulated and whether the portfolio is moving toward its stated values. Protocols 1 and 4 (Object and Gate) are structural reinforcements that make the system more robust at scale.

None of these protocols require abandoning uncode's foundational discipline. The L0–L9 hierarchy, the operator model, the derivation DAG — these remain the ontological foundation. Palantir alignment is what happens when that foundation is made operational: when the structure that was built forward also supports a return arc, and when the system's knowledge is not only accumulated but verified.

---

## Applicability Beyond Brewing

These protocols apply to any domain that uses an uncode system to manage structured knowledge over time. A few non-brewing examples illustrate the pattern:

A software architecture uncode system: L0 is a primitive (CPU instruction, memory address); L9 is a system philosophy (eventual consistency, service isolation). Architecture decision records are logs. The Evidence Protocol links ADRs to the architectural claims they validate or refute. The Gate Protocol requires that an architecture entity does not move to "accepted" without at least one ADR that tested its critical assumptions.

A research knowledge base: L0 is an observation; L9 is a theoretical framework. Papers and experiments are logs. The Evidence Protocol links each experimental result to the theoretical claim it bears on. The Feedback Protocol generates revision proposals when experimental results challenge existing claims. The Value Protocol tracks which research questions have accumulated strong evidence and which remain theoretical.

A product development system: L0 is a user observation; L9 is a product vision. Features are L5; user stories are L3. The Gate Protocol requires that a feature does not enter development without at least one L3 user story with confirmed acceptance criteria. The Feedback Protocol generates value update proposals after features ship and usage data is analyzed.

In each case, the discipline is the same: close the loop between what was claimed and what was observed, make evidence explicit, enforce gates at transitions, and ground value in measurement. Uncode provides the structure. Palantir alignment provides the return arc.
