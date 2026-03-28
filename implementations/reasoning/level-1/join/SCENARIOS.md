# Join (async) — Scenarios

Behavioral scenarios that any implementation of join must satisfy.

---

## S1: All inputs must complete before join executes combiner
join waits for every participating async input to resolve before invoking the combiner function.

## S2: combiner receives all results in input declaration order, not completion order
Results are delivered to the combiner in the same order the inputs were listed at definition time, regardless of which settled first.

## S3: If any input fails, join fails with that error
A single failing input causes the entire join to fail; the combiner is not called.

## S4: join does not begin until the last input arrives
The combiner is only invoked after the slowest input has completed; no partial execution occurs.

## S5: join(f, g, h) ≡ wait for f, g, h then combine — not race
join is collective completion, not a race; all inputs contribute to the final result.
