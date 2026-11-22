# Chain — Scenarios

Behavioral scenarios that any use of the chain pattern must satisfy.

---

## S1: An unedited record checks out
Every step names the fingerprint of the history before it, and each fingerprint can be recomputed.

## S2: An edited step is found, and where
Change the wording of step 2 of 5 and the check fails at step 2; steps 0 and 1 still stand.

## S3: A rewritten step breaks the next one
Change step 2 and recompute its fingerprint: step 3 names the old one, so the check fails at step 3.

## S4: A cut record needs an outside fingerprint
Steps 0 to 3 of a five-step record check out on their own. Only the final fingerprint, held by someone else, shows two are missing.

## S5: Order is part of the record
The same steps in another order give another final fingerprint.

## S6: Valid is not the same as right
A record of a wrong conclusion checks out. The chain protects the record, not the reasoning in it.
