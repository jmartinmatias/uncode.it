# Result — Scenarios

Behavioral scenarios that any implementation of result must satisfy.

---

## S1: Ok carries value
Given: operation succeeds with value V
Expected: Ok(V) — value is accessible; isOk() returns true; isErr() returns false
Must NOT: wrap value in nested Ok or lose the value

## S2: Err carries reason
Given: operation fails with reason R
Expected: Err(R) — reason is accessible; isErr() returns true; isOk() returns false
Must NOT: lose the specific reason or coerce it to a generic error

## S3: Chain short-circuits on Err
Given: pipeline of 3 operations; 2nd returns Err(R)
Expected: 3rd operation never called; Err(R) propagates to end
Must NOT: call downstream operations after Err

## S4: Chain continues on Ok
Given: pipeline of 3 operations; all return Ok
Expected: all 3 operations called in sequence; final Ok value propagates
Must NOT: short-circuit on Ok

## S5: Fold handles both cases
Given: Result.fold(okFn, errFn) on both Ok and Err
Expected: Ok(V) → okFn(V); Err(R) → errFn(R); both return a plain value (not wrapped)
Must NOT: fold return a Result — it unwraps to a plain value

## S6: Ok/Err are not thrown — they are values
Given: Err(R) passed around, stored, mapped over
Expected: Err is a first-class value; it does not interrupt control flow
Must NOT: Err act like an exception (propagate up the call stack unhandled)

## S7: Go error tuple equivalence
Given: function returns (value, nil) for success; (zero, error) for failure
Expected: (value, nil) ≡ Ok(value); (zero, error) ≡ Err(error)
Must NOT: nil error be treated as Err; non-nil error be treated as Ok
