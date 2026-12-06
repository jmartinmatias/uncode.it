# SPEC: attempt

## Behavior
- Calls operation; if it succeeds, returns its result at once
- Tries at most `times` times, and at least once
- Throws the LAST error if all attempts are exhausted
