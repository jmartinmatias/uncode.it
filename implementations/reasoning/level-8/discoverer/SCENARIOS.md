# Discoverer — Scenarios

Behavioral scenarios that any implementation of discoverer must satisfy.

---

## S1: Recurring composition without a named capability → gap proposal generated
Input/Given: The same composition pattern (e.g., retry+timeout) observed repeatedly without a named capability covering it.
Expected: A gap proposal is generated naming the missing capability with a description of the pattern.
Must NOT: Silently discard recurring compositions; require manual triggering to generate proposals.

---

## S2: Gap already in registry under different name → duplicate suppressed
Input/Given: A composition pattern matching "bounded-retry" which already exists in the registry as "resilient-call".
Expected: No new gap proposal is generated; the existing capability is identified as covering the gap.
Must NOT: Generate a duplicate proposal; require an exact name match to suppress duplicates.

---

## S3: Gap below confidence threshold → not proposed
Input/Given: A pattern observed twice with confidence 0.51; confidence threshold set at 0.75.
Expected: No gap proposal is emitted for that pattern.
Must NOT: Propose gaps below the confidence threshold; silently accumulate low-confidence signals without tracking them.

---

## S4: Rate limit reached → remaining gaps deferred to next cycle, not lost
Input/Given: 8 gap proposals generated; rate limit set at 5 per cycle.
Expected: 5 proposals are emitted; the remaining 3 are recorded for the next cycle.
Must NOT: Discard the 3 deferred proposals; exceed the rate limit; silently drop proposals.

---

## S5: Two observations of same gap → signals merged, confidence increases
Input/Given: The same gap pattern observed independently in two separate ecosystems.
Expected: The two signals are merged into a single gap proposal with higher combined confidence.
Must NOT: Emit two separate proposals for the same gap; discard one observation when merging.
