# Brewing System: Palantir Gap Analysis and Mitigation Plan

## Overview

This document maps the current brewing system's architecture against Palantir Foundry/Gotham's core operational principles, identifies the structural gaps across five dimensions, and defines a phased mitigation plan. The analysis is grounded in what the system currently is — not what a different system would be — and the mitigations are designed to close real epistemic and operational deficiencies while preserving the brewing system's ontological structure.

The fundamental finding: the brewing system is **write-forward only**. Observations never flow backward to update beliefs, revise specs, or trigger downstream consequences. This is the root cause underlying most of the specific gaps identified below.

---

## Current System Inventory

| Layer | Component | Description |
|---|---|---|
| Ontology | L0–L9 spec hierarchy | Flat markdown files organized by abstraction level |
| Transformation | 37 operators | Named functions for transforming between levels |
| Derivation | prior_log links | Informal DAG connecting logs to their antecedents |
| Exploration | Novelty heatmap | Coverage map of unexplored spec territory |
| Value | Value compass | 8-axis radar with preset archetypes and blend interpolation |
| Knowledge | L9 philosophies, L7 traditions | Highest-level guiding frameworks |
| Workflow | Pipeline Kanban + derivation graph | Visual stage management |
| Log lifecycle | hypothesis → in-progress → sensory → published | Status transitions |
| API | Flask endpoints | evaluate_log, create_experiment, get_logs, get_spec_params |

---

## Gap Analysis

### Dimension 1: Ontology

Palantir's object model treats every entity as a live, queryable, typed object with schema enforcement and versioned history. The brewing system treats specs as documents.

| Gap | Current State | Palantir Standard |
|---|---|---|
| Static vs. live entities | Specs are markdown files; no schema enforcement per level | Entities are typed objects with enforced schemas |
| Relationship types | Only informal `prior_log` links | Formal typed relationships: IS_A, DERIVES_FROM, REQUIRES, CONTRADICTS |
| Property inheritance | L8 does not constrain L5; L5 does not constrain L1 | Child entities inherit and are constrained by parent properties |
| Object versioning | Specs mutate in place; no history | Every object version is preserved and addressable |
| Cross-object queries | Cannot ask "all L4 specs with OG > 1.070 using Pilsner malt" | Any property of any object is queryable; cross-entity joins are native |

The inheritance gap is particularly consequential. A brewing philosophy at L9 that specifies "fermentation-forward character" has no formal mechanism to constrain L5 recipe parameters or L1 ingredient selections. The constraint exists as prose, not as enforced logic.

### Dimension 2: Epistemology

Palantir's ontology treats every claim as derived from evidence. The brewing system asserts all parameters without tracing them to the observations that support them.

| Gap | Current State | Palantir Standard |
|---|---|---|
| Assertion vs. evidence | "OG: 1.068–1.082" is asserted; no link to source logs | Every parameter traces to the observations that established it |
| Confidence scoring | A range from one batch carries the same weight as a range from twelve | Confidence is a first-class property, proportional to evidence count |
| Belief revision | Low evaluation scores do not flag or update spec parameters | Observations trigger belief update proposals |
| Contradiction detection | Two logs can produce opposing conclusions without any system signal | Contradictory observations are flagged for resolution |
| Heatmap epistemic status | Explored territory and confirmed territory are indistinguishable | Coverage map differentiates unexplored, explored-uncertain, and confirmed |

A failed experiment registers as "explored" on the heatmap. This is epistemically misleading — a region covered by failed or low-confidence experiments is not the same as a region with confirmed parameters.

### Dimension 3: Axiology

Palantir links optimization targets to measured outcomes. The brewing system's value compass is manually configured and disconnected from sensory data.

| Gap | Current State | Palantir Standard |
|---|---|---|
| Manual value configuration | Compass axis weights are set by hand | Axis positions have statistical grounding in actual measurement data |
| Value drift tracking | No timeline of how the portfolio's value orientation has shifted | Value position is versioned and trackable over time |
| Multi-perspective layering | Single value surface for all roles | Distinct value layers per stakeholder: brewer, QA, consumer, regulator |
| Tradeoff surface | No explicit model of axis tradeoffs | Maximizing one axis at cost to another is modeled and visible |
| Acceptance criteria | No formal success definition before a log begins | Experiments define success criteria before execution begins |

The absence of pre-defined acceptance criteria means every experiment is evaluated post-hoc against implicit standards. This is a confirmation bias risk: the evaluation tends to be shaped by what happened, not by what was intended.

### Dimension 4: Praxis

Palantir treats decisions as first-class objects. The brewing system records actions without recording the reasoning behind them, and actions produce no downstream consequences.

| Gap | Current State | Palantir Standard |
|---|---|---|
| Decision records | No formal record of "why this operator, why this substitution" | Decision records are first-class objects linked to actions |
| Writeback | Evaluation does not propose a spec amendment | Actions generate observations that feed back into the object model |
| Approval gates | Status is self-assigned; no validation required | Status transitions require evidence and human decision |
| Triggered consequences | Publishing a log triggers nothing downstream | Status changes propagate to dependent entities and workflows |
| Experiment sizing | No statistical power calculation before beginning | Sample size and expected effect size are part of experiment design |

The writeback gap is the most operationally costly. A log that yields an OG consistently below spec range contains information that should update the spec. Currently that information goes nowhere.

### Dimension 5: Workflow and Process

Palantir's pipeline enforces evidence at gate transitions. The brewing system's pipeline is visual but not gate-enforced.

| Gap | Current State | Palantir Standard |
|---|---|---|
| Stage-gate criteria | Stages exist; movement between them requires no evidence | Entry and exit criteria are defined and enforced per stage |
| Parallel variant management | No formal A/B designation between concurrent logs | Parallel variants are explicitly linked as controlled comparisons |
| Review threads | No annotation or discussion layer on logs or specs | Every entity supports threaded annotation |
| Portfolio roadmap | No portfolio-level planning layer | Portfolio-level roadmap connects individual experiments to strategic objectives |
| Retrospective structure | No formal retrospective that feeds back to the ontology | Retrospectives produce structured outputs linked to entity updates |

---

## Root Cause Summary

All five dimensions share a single structural root: the system lacks a feedback arc. Data flows in one direction — from spec to experiment to log to evaluation — and stops there. In Palantir's model, the arc closes: evaluation generates a belief update, the belief update is reviewed, and accepted updates revise the spec. The brewing system has the forward half of this arc. It is missing the return half entirely.

---

## Mitigation Plan

The phases below are sequenced by leverage: highest epistemic value first, lower-friction changes before structural ones.

---

### Phase 1: Evidence Chain

**Priority:** Critical. This closes the core write-forward gap between praxis and epistemology.

**What it is:** A formal link from log observations back to the spec parameters they test, with an actionable amendment proposal generated at evaluation time.

**Implementation:**

1. Add an `evidence_for` field to log frontmatter. This field lists the specific spec parameters this experiment was designed to test. Example: `evidence_for: [og_range, fermentation_temp_upper]`.

2. When a log transitions to evaluated status with a `sensory_score`, the system generates a `spec_amendment_proposal` JSON object. The proposal compares the observed values against the current spec range and flags out-of-range observations. Example output: `{"parameter": "og_upper", "current": 1.082, "observed_max": 1.078, "suggestion": "reduce upper bound to 1.078", "evidence_log": "log-042"}`.

3. The pipeline log detail panel surfaces the amendment proposal with three options: Accept, Reject, or Defer. Each choice is recorded with a timestamp and optional rationale.

4. Accepted amendments update the spec frontmatter and record the accepting log in a `last_amended_by` field. This provides a minimal audit trail without requiring a full versioning system at this phase.

**Outcome:** For the first time, observations generate proposals that can revise beliefs. The system has a return arc, even if it is human-gated.

---

### Phase 2: Confidence Scoring

**Priority:** High. Without confidence scoring, accepted amendments from one batch look identical to parameters supported by twelve.

**What it is:** An `evidence_count` property on each spec parameter that tracks how many logs have tested it, with visual differentiation in spec cards and the heatmap.

**Implementation:**

1. Add `evidence_count` as a structured property in spec frontmatter, keyed by parameter name. This is updated automatically when an amendment proposal is accepted or deferred with a note.

2. Spec cards and the ontology view display a confidence indicator per parameter. A simple tier system — low (1–2 logs), medium (3–6 logs), high (7+) — is sufficient for a first pass. Exact thresholds should be calibrated after initial data collection.

3. Update the heatmap to differentiate three states: **unexplored** (no logs), **explored-uncertain** (logs exist, evidence_count low), and **confirmed** (evidence_count above threshold). This corrects the current misleading conflation of coverage with confidence.

**Outcome:** The epistemic status of every spec parameter is visible. Decisions about which experiments to run can be informed by where confidence is weakest, not just where coverage is absent.

---

### Phase 3: Acceptance Criteria and Value Linkage

**Priority:** High. This closes the axiology gap by connecting the value compass to measured outcomes.

**What it is:** Pre-defined success criteria per experiment, mapped to value compass axes, with automatic evaluation of whether criteria were met.

**Implementation:**

1. The experiment creation flow already includes a `success_criteria` field (added in Step 4 of the implementation guide). This phase activates that field structurally by requiring at least one criterion before a log can move from hypothesis to in-progress.

2. Each success criterion is mapped to a value compass axis. Example: `pear_ester_intensity >= 3` maps to the refreshment axis; `clarity >= 4` maps to the craft axis. The mapping is configured per criterion at creation time.

3. After evaluation, the system computes which criteria were met and which were not. This binary outcome — met or unmet — is stored per criterion and per value axis.

4. Value axis confidence scores are updated: axes where criteria were consistently met accumulate confidence; axes where criteria are consistently missed are flagged for compass recalibration.

**Outcome:** The value compass becomes data-grounded over time. Portfolio value drift becomes observable: if the refreshment axis has accumulated strong evidence and the depth axis has not, that is a visible strategic signal.

---

### Phase 4: Workflow Gates

**Priority:** Medium. This enforces the epistemic discipline that phases 1–3 introduce.

**What it is:** Required fields and evidence checks at each stage transition.

**Gate definitions:**

| Transition | Required Evidence |
|---|---|
| hypothesis → in-progress | `failure_mode` field populated; at least one `success_criterion` defined |
| in-progress → sensory | At least one sensory note recorded |
| sensory → published | `evidence_for` field populated; amendment proposal reviewed (accepted, rejected, or deferred) |

**Implementation:**

The status change API validates required fields before allowing the transition. Attempts to move a log without the required evidence return a structured error identifying the missing field. This is a server-side enforcement, not a UI suggestion.

Gate logic should be configurable per log type, since some logs (e.g., process-only changes) may not generate sensory data in the expected sequence.

**Outcome:** The pipeline Kanban reflects actual epistemic progress, not self-reported status. Stage position becomes meaningful as evidence of process completion.

---

### Phase 5: Object Versioning and Query Layer

**Priority:** Lower. This is infrastructure that makes phases 1–4 more powerful, but is not required for them to function.

**What it is:** A minimal version history for specs and a query API that supports cross-entity filtering.

**Implementation:**

1. Spec version history via `git log` integration. No new storage layer required; the existing file history is surfaced through the API as a versioned view of each spec. The `last_amended_by` field introduced in Phase 1 anchors each version to its evidence source.

2. A query API endpoint that accepts filter parameters: operator, spec, status, sensory_score range, evidence_count range. This enables questions like "all in-progress logs that have tested og_upper with evidence_count < 3."

3. A cross-entity search endpoint: given a spec parameter name, return all logs that listed it in `evidence_for`. This directly enables the query "which experiments have tested this parameter?" — a question currently impossible to answer without manual log review.

**Outcome:** The system moves from document retrieval to object querying. The ontology becomes navigable in both directions: from spec to evidence, and from evidence back to spec.

---

## Summary Table

| Phase | Gaps Closed | Effort | Leverage |
|---|---|---|---|
| 1: Evidence chain | Epistemology (belief revision, writeback), Praxis (decision records) | Low–Medium | Critical |
| 2: Confidence scoring | Epistemology (confidence, heatmap accuracy) | Low | High |
| 3: Acceptance criteria + value linkage | Axiology (acceptance criteria, value-outcome linkage) | Medium | High |
| 4: Workflow gates | Workflow (stage-gate criteria), Praxis (approval gates) | Medium | Medium |
| 5: Versioning + query | Ontology (versioning, cross-object queries) | High | Medium |

Phases 1 and 2 together constitute the minimum viable epistemic loop: observations can propose belief updates, and those updates carry explicit confidence. Phases 3 and 4 formalize the value and workflow layers. Phase 5 makes the entire structure queryable and auditable.

---

## What Is Not Addressed

The following Palantir capabilities are out of scope for this mitigation plan because they require architectural changes incompatible with the current system's design, or because their value in the brewing context does not justify the complexity cost:

- Full typed object model with schema enforcement across all levels (would require replacing the markdown spec layer)
- Multi-perspective value layering (brewer vs. consumer vs. regulator) — relevant at scale, premature now
- Statistical power calculation for experiment sizing — valuable but requires a measurement history that does not yet exist
- Automated contradiction detection — requires confidence infrastructure from Phase 2 before it is meaningful

These items are not dismissed; they are deferred until the foundational evidence chain is operational and generating data.
