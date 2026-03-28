# Select — Scenarios

Behavioral scenarios that any implementation of select must satisfy.

---

## S1: Evaluates conditions in order; returns result of first matching branch
select tests conditions sequentially and executes the handler of the first condition that is true.

## S2: No branch matches → default/fallback returned (or failure if no default)
When no condition matches, a declared default is used; if there is no default, a failure signal is returned.

## S3: Only the matching branch is executed — others are not evaluated
After the first matching branch runs, remaining branches (both condition and handler) are skipped.

## S4: Conditions are evaluated in declaration order — first match wins
Earlier branches take precedence; later branches are never reached if an earlier one matches.

## S5: select with a single branch ≡ if-then
A select with exactly one branch behaves identically to an if-then with a condition and a then-branch.
