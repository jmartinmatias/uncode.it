# Loop — Scenarios

Behavioral scenarios that any implementation of loop must satisfy.

---

## S1: Executes body while condition is true
The body is called repeatedly as long as the condition returns true.

## S2: Condition false on first check → body never executed, loop exits immediately
In the while-loop variant, the body is skipped entirely if the condition is false from the start.

## S3: Body runs at least once in do-while variant
When the do-while form is used, the body executes before the condition is checked for the first time.

## S4: Loop terminates — requires a termination condition that eventually becomes false
A loop that never terminates is a defect; the condition must become false within a finite number of iterations.

## S5: Accumulates results if configured to do so; otherwise side-effectful
Implementations may either collect body results into a value or operate purely through side effects; both modes must be explicitly documented.
