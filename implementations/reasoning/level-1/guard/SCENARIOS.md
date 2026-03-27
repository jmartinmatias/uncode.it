# Guard — Scenarios

Behavioral scenarios that any implementation of guard must satisfy.

---

## S1: All predicates pass → operation proceeds, result returned
When every guard predicate returns true, the guarded operation is executed and its result is the output.

## S2: Any predicate fails → operation blocked, failure signal returned
If any predicate returns false, the operation is not called and a failure signal (error, None, etc.) is returned.

## S3: Predicates are evaluated before the operation — operation never runs if guard fails
Predicate evaluation always precedes operation invocation; there is no case where the operation runs despite a failed guard.

## S4: Multiple predicates — all must pass (AND semantics)
guard requires every predicate to pass; a single failure is sufficient to block the operation.

## S5: Guard does not modify the input — it only decides whether to allow the operation
The input passed to the operation (when guards pass) is identical to the input received by the guard.
