# Evolver — Scenarios

Behavioral scenarios that any implementation of evolver must satisfy.

---

## S1: Variant scores higher than control → variant adopted as new baseline
Input/Given: Control scores 4.2; variant scores 4.7 across all dimensions.
Expected: The variant becomes the new baseline; subsequent evolution uses the variant as control.
Must NOT: Retain the control when the variant is strictly better on all dimensions; require manual confirmation to adopt.

---

## S2: Variant scores lower or equal → control retained
Input/Given: Control scores 4.5; variant scores 4.3.
Expected: The control is retained as baseline; the variant is discarded.
Must NOT: Adopt the variant when it scores lower than the control; treat equal scores as an improvement.

---

## S3: Variant adopted only if no regression on any individual dimension
Input/Given: Variant has higher average score than control but the security dimension dropped from 4.8 to 3.9.
Expected: The variant is rejected; the control is retained; the regression in security is reported.
Must NOT: Adopt a variant with any per-dimension regression, even if the average is higher.

---

## S4: Adoption emits "approach evolved" event; rejection emits "approach retained"
Input/Given: Any evolution cycle that reaches a decision.
Expected: Exactly one event is emitted — either "approach evolved" (adoption) or "approach retained" (rejection).
Must NOT: Emit both events; emit no event; emit "approach evolved" on rejection.

---

## S5: Evolution stops after max generations regardless of whether threshold was met
Input/Given: max_generations set to 5; no variant has ever beaten the control.
Expected: Evolution halts after 5 generations; the current baseline (control) is returned as the final result.
Must NOT: Continue evolving beyond max_generations; return Err when max generations is reached without improvement.
