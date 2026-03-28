# Governor — Scenarios

Behavioral scenarios that any implementation of governor must satisfy.

---

## S1: Rule change within bounds
Given: weight currently 0.6; evidence supports increase; max delta = 0.2
Expected: new weight ≤ 0.8; change applied after council approval
Must NOT: apply change exceeding the maximum delta in a single cycle

## S2: Rule change rejected by council
Given: proposed weight change of +0.15; council rejects
Expected: current weight preserved; "rule rejected" event emitted; no change applied
Must NOT: apply rejected changes or silently discard the rejection

## S3: Regression detection and rollback
Given: rule change applied; subsequent performance degrades below pre-change baseline
Expected: governor detects regression; rolls back to pre-change rules
Must NOT: maintain degraded rules after regression detected

## S4: Minimum evidence window
Given: 2 anomalous cases (below minimum evidence window of 10) suggest a rule change
Expected: change deferred; "insufficient evidence" logged; no proposal generated
Must NOT: propose rule changes from insufficient evidence

## S5: Oscillation detection
Given: governor tries to increase weight X; triggers regression; rolls back; tries again; triggers regression again
Expected: after N oscillations, governor flags as deadlock; stops attempting this change
Must NOT: indefinitely retry a change that consistently triggers regression

## S6: Governor applies its own bounds to itself
Given: governor's meta-rules suggest a large change to its own adjustment bounds
Expected: meta-rule change is subject to the same delta bounds as regular rule changes
Must NOT: governor exempt itself from the stability bounds it applies to others
