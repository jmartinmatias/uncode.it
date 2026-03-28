---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: type + value separation (interface + implementation)
---

# OKRs — L3 Planning Primitive

## Primitive
Objectives and Key Results: qualitative ambition (objective) measured by specific, independently verifiable outcomes (key results); the technique that separates the aspiration from its operationalization.

## Role
OKRs solve the most common planning failure: goals that are stated as aspirations but never operationalized into measurable outcomes. The Objective captures the direction and energy — it should be inspirational and clear. The Key Results answer: how will we know we have achieved this objective? By forcing both halves, OKRs prevent the common pattern where teams work hard on activities without verifying whether those activities are producing the outcomes the objective requires.

## Properties
- **Objective qualities** — aspirational, directional, memorable, time-bounded; states what, not how
- **Key result qualities** — measurable, independently verifiable, outcome-based (not activity-based), aggressive but achievable
- **Separation discipline** — the objective and key results are distinct; key results do not describe how the objective will be achieved, only how we will know it has been achieved
- **Grading** — key results are graded 0.0–1.0 at end of period; 0.6–0.7 average is considered success; 1.0 every time indicates sandbagging
- **Cascade structure** — OKRs cascade from company to team to individual, creating alignment without micromanagement

## Behavior
```
Given: a strategic ambition for a defined period
Apply: OKR formulation — write the Objective, then write 3-5 Key Results that would prove the Objective was achieved
Yield: an (O, KR[]) pair where the KRs are measurable outcomes, not activities
```

## Interactions
- **define** — OKRs are a specific technique for applying the Define operation at the aspirational level
- **goal** — each OKR pair is a structured goal; the Objective is the goal name, the Key Results are the success criteria
- **monitor** — OKR progress is tracked weekly; KR grade is the primary monitoring signal
- **prioritize** — OKRs force prioritization by limiting objectives to a few per period; cannot have twenty objectives
- **SMART-goals** — OKRs and SMART-goals are complementary; SMART criteria apply to Key Results

## Failure Modes
- **Activity key results** — "launch three features" is not a Key Result; "increase daily active users by 20%" is
- **Sandbagging** — writing Key Results that are achievable with current trajectory; OKRs should require stretch
- **Too many OKRs** — more than 3-5 objectives means priorities are not set; each objective dilutes focus
- **OKRs as performance review** — using OKRs for compensation decisions destroys honesty; 0.6 becomes the target, not honest stretch
- **Orphaned OKRs** — team OKRs that do not connect to company OKRs; alignment is the key value of cascade

## Composes Into
- **strategic-plan** — OKRs are the quarterly/annual planning tool within the strategic plan
- **adaptive-planning** — OKRs support adaptive planning through quarterly review and update cycles
- **integrated-planning-cycle** — OKRs are the most common format for the goal-setting phase of the planning cycle
- **goal** — OKRs operationalize goals at every level of the organization

## uncode.it Analog
**type + value separation** — OKRs separate the interface (Objective: what does success look like?) from the implementation (Key Results: how will we measure it?). Just as an interface in a type system specifies what a type must do without specifying how it does it, the Objective specifies what must be achieved without specifying how. The Key Results are the type signature — the specific measurable claims that a valid implementation must satisfy.
