# If-Then — Scenarios

Behavioral scenarios that any implementation of if-then must satisfy.

---

## S1: Condition true → then-branch result returned
When the condition evaluates to true, the then-branch is executed and its result is the output.

## S2: Condition false → else-branch result returned (or nothing if no else)
When the condition is false, the else-branch is executed if present; otherwise nothing/void is returned.

## S3: Untaken branch is not executed
Only the branch selected by the condition runs; the other branch is not evaluated.

## S4: if-then returns a value — it is an expression, not a statement
The result of if-then is the value produced by the taken branch; callers can use it directly in expressions.

## S5: Condition is evaluated exactly once
The condition expression is evaluated one time; implementations must not re-evaluate it or cache it across invocations.
