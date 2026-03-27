# Try-Catch — Scenarios

Behavioral scenarios that any implementation of try-catch must satisfy.

---

## S1: Success path — handler not invoked
Given: fn succeeds and returns value V
Expected: V returned; handler never called
Must NOT: invoke handler on success

## S2: Failure path — handler invoked with error and input
Given: fn(input) throws error E
Expected: handler(E, input) called; handler's return value is the output
Must NOT: lose either the error or the original input in the handler call

## S3: Handler receives full context
Given: fn(42) throws; handler checks that input === 42
Expected: handler receives 42 as the original input
Must NOT: handler receive a transformed or undefined input

## S4: Handler error propagates
Given: fn throws E1; handler also throws E2
Expected: E2 propagates unhandled (handler failure is not caught by try-catch itself)
Must NOT: silently swallow handler errors

## S5: Async — handler invoked after await rejection
Given: async fn rejects with error E
Expected: handler(E, input) called; async result resolves with handler's return
Must NOT: synchronous try-catch ignore async rejection

## S6: Error model — exception type (TS/Python)
Given: fn throws a typed exception class
Expected: handler receives the exception instance with its type intact
Must NOT: wrap or lose exception type information

## S7: Error model — error return (Go)
Given: fn returns (result, error) where error is non-nil
Expected: handler called with the non-nil error and original input
Must NOT: treat a non-nil error return as success
