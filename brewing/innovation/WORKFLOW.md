# Brewing Algebra — Operational Workflow

## From Observation to Portfolio

This document is the entry point for using the framework in practice. It describes every step from "I have an idea" to "this is in the brewery's portfolio."

---

## The Cycle

```
OBSERVE → SELECT → HYPOTHESIZE → VALIDATE → BREW → ASSESS → DECIDE → PROMOTE
    ↑                                                              ↓
    └──────────────────── LEARN ───────────────────────────────────┘
```

---

## Step 1 — OBSERVE

Something prompts the innovation question. It may be:

- A gap: "We don't have a beer that works for X occasion"
- A curiosity: "What would happen if we did Y?"
- An external signal: a new ingredient, a new technique gaining traction, a competitor doing something interesting
- A failure: a batch went wrong in an interesting way
- A constraint: the seasonal ingredient is available now; what can we do with it?
- A derivation log `next` entry: a previous experiment specified what to try next

Write the observation down in one sentence before going further. If you cannot state it in one sentence, it is not yet specific enough to act on.

```
Observation: Our IPA's dry-hop aroma fades within 3 weeks of packaging; consumers who drink it fresh love it; consumers who drink it at week 5 do not.
```

---

## Step 2 — SELECT OPERATOR AND LAYER

Open `operators/SELECTION_GUIDE.md`. Follow the decision tree to identify which operator addresses your observation.

**Key questions:**
- What layer is the observation in? (Recipe/ingredient? Encounter/experience? Institutional? Knowledge gap?)
- What is the class of change you want to make?

If uncertain between two operators, start with the simpler one. Complex compositions come after the single operator is understood.

```
Observation → fade of dry-hop aroma
Layer 1 (product) — this is a process timing question
Operator candidates: sequence (change when dry-hop is added), scale (change contact time or rate), stack (add a second dry-hop addition)
Selected: stack(dry_hop, 2) — add a second dry-hop at a later stage to extend aroma freshness window
```

---

## Step 3 — HYPOTHESIZE

Before brewing, write the prediction. What do you expect the operator to produce? Be specific about the mechanism and the expected delta from the base recipe.

A hypothesis has three parts:
1. **Mechanism** — why should this work?
2. **Expected delta** — what specific change in the finished beer?
3. **Failure mode** — what would indicate the hypothesis was wrong?

```
Mechanism: a second dry-hop addition at cold conditioning captures late-extraction volatile esters and thiols that
degrade in the warmer biotransformation addition; the cold-side addition preserves freshness longer.

Expected delta: panel score on hop aroma dimension improves by ≥1 point at week 4 vs. control;
aroma decay rate (score drop per week) decreases.

Failure mode: no measurable difference from control at week 4; or vegetative/grassy off-note from extended
contact introduces new defect.
```

Record the hypothesis in a derivation log entry (use `logs/TEMPLATE.md`) before the brew day.

---

## Step 4 — PRE-BREW VALIDATION

Before brewing, check:

**4a. Interactions check**
Open the spec files for every element involved in the hypothesis. Read the `Interactions` section. Does the proposed combination have known conflicts?

```
dry-hopping/spec.md Interactions: chlorophyll extraction above 7 days at cold → vegetative note
→ constrain cold-side addition to ≤5 days contact; monitor for grassy character
```

**4b. Failure Modes check**
Read the `Failure Modes` section of the relevant specs. What specifically can go wrong in this combination?

**4c. Equipment and process feasibility**
Can this hypothesis be executed with available equipment? Are the required process steps within the brewery's capability?

**4d. Confound control**
What other variables might change between the control and the experimental batch? Plan to control them.
For a `partition` experiment: split the batch post-primary to hold all pre-fermentation variables constant.
For a new batch: use the same yeast generation, same brew water, same malt lot.

---

## Step 5 — BREW AND DOCUMENT

Execute the brew. Complete the derivation log entry in real time — not from memory at the end of the day.

**Minimum documentation for any innovation batch:**
- All parameters in the `logs/TEMPLATE.md` fields
- Any deviation from the planned parameters (note what changed and why)
- Inline observations: anything unexpected at any stage goes into the `operator_notes` field immediately

**Minimum sensory documentation:**
- Evaluation at packaging
- Evaluation at 2 weeks post-packaging
- Evaluation at 4 weeks post-packaging (minimum)

For hypotheses that involve aging or lifecycle effects, add evaluations at relevant checkpoints.

---

## Step 6 — ASSESS

Compare the result against the hypothesis. Three questions:

**6a. Was the mechanism correct?**
Did the expected mechanism operate? If the hypothesis predicted a specific process change would produce a specific compound, was that compound present at higher levels?

**6b. Was the delta real and in the right direction?**
Compare panel scores, measurements, or sensory notes against the control and against the hypothesis's expected delta. Use `benchmark` against the prior batch.

**6c. Was the failure mode triggered?**
If the failure mode was triggered, the hypothesis was falsified. Document what actually happened.

```
Assessment example:
- Panel hop aroma score at week 4: experimental 4.1, control 3.3 (Δ = +0.8 — short of predicted ≥1.0 but directionally correct)
- Vegetative/grassy note detected in 2/6 panelists at day 7 of cold contact — failure mode partially triggered
- Mechanism appears correct; cold-side contact window too long; reduce to 4 days
- Hypothesis: partially confirmed; delta smaller than predicted; failure mode requires parameter tightening
```

---

## Step 7 — DECIDE

Four possible outcomes:

| Outcome | Definition | Action |
|---|---|---|
| **Dead end** | Hypothesis falsified; result is a defect or no improvement; no interesting lead | Close record; note why; do not repeat |
| **Variant** | Works but is a minor refinement; not distinct enough to warrant a new spec | Keep parameters; use in production if preferred over prior version; no new spec |
| **Significant** | Clear, repeatable improvement or genuinely new character; interesting | Brew 2 more confirmation batches; if confirmed, proceed to promotion |
| **Candidate** | Produces something genuinely new that no existing spec covers | Open promotion process (see `PROMOTION_PROTOCOL.md`) |

Update the `assessment` field in the derivation log with the chosen outcome label.

Fill in the `next` field with the specific thing the next batch should change — even if the outcome is dead end, note what a future experimenter might try differently.

---

## Step 8 — PROMOTE (if Significant or Candidate)

If the outcome is `significant` or `candidate`, follow `PROMOTION_PROTOCOL.md`.

Summary:
- Brew 2+ confirmation batches with documented results
- If confirmed: write a draft spec or an updated spec
- Submit for review
- If accepted: merge spec; update `NOVELTY_MAP.md`; archive derivation records

---

## Running Multiple Threads

The derivation log supports multiple concurrent innovation threads. Each thread has:
- Its own ID prefix (e.g., `trans-` for transpose experiments, `fix-` for fix series)
- Its own base spec
- Its own progression of records

Threads are independent. A dead end in one thread does not affect others. New observations may open new threads at any time.

**Recommended workload:** 2–4 active threads per quarter, depending on brewery scale. More than 6 active threads typically exceeds the assessment bandwidth — results accumulate faster than they can be evaluated properly.

---

## Quick Reference

```
1. Write the observation (one sentence)
2. Select operator: open SELECTION_GUIDE.md
3. Write the hypothesis (mechanism + expected delta + failure mode) in a log entry
4. Check Interactions and Failure Modes in relevant specs
5. Brew; document in real time
6. Assess: was mechanism correct? was delta real? was failure mode triggered?
7. Label outcome: dead end / variant / significant / candidate
8. Fill in next
9. If significant/candidate: confirm × 2, then promote
10. Update NOVELTY_MAP.md
```
