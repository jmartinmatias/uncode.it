# Factory — Scenarios

Behavioral scenarios that any implementation of factory must satisfy.

---

## S1: Pass on first attempt
Given: spec S; candidate generation produces C1; council scores C1 above threshold
Expected: C1 locked immediately; factory exits with C1; attempt count = 1
Must NOT: run additional attempts after a passing candidate

## S2: Pass after retries
Given: spec S; C1 fails, C2 fails, C3 passes threshold
Expected: C3 locked; factory exits; attempt count = 3
Must NOT: lock a failing candidate or stop before reaching a passing one

## S3: Exhaustion — spec unachievable
Given: spec S; maxAttempts = 5; all 5 candidates fail threshold
Expected: factory exits with "spec unachievable" signal; highest-scoring candidate reported
Must NOT: exceed maxAttempts or loop indefinitely

## S4: Threshold immutability during build
Given: factory begins with threshold T; someone attempts to lower T mid-build
Expected: threshold remains T; lowering during build is rejected
Must NOT: allow threshold adjustment after factory starts

## S5: Council feedback informs next attempt
Given: C1 fails on elegance dimension with specific feedback
Expected: C2 generation has access to C1's feedback; C2 improves on C1's elegance score
Must NOT: generate C2 without incorporating feedback from C1's council evaluation

## S6: Locked candidate is immutable
Given: factory locks C3 after passing
Expected: C3 cannot be modified after locking; any modification attempt is rejected
Must NOT: allow post-lock modification of locked candidates
