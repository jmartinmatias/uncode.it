# Identity — Scenarios

Behavioral scenarios that any implementation of identity must satisfy.

---

## S1: Pass-through — value unchanged
Input: any value X (string, number, boolean, object, function)
Expected: output is X, indistinguishable from input
Must NOT: add wrapper, transform, copy (unless copy is indistinguishable from original)

## S2: Neutral in composition
Given: `compose(f, identity)` and `compose(identity, f)` for any function f
Expected: both are behaviorally equivalent to f alone
Must NOT: identity composition change the output of f for any input

## S3: Chain of identities
Given: `compose(identity, identity, identity)`
Expected: equivalent to a single identity
Must NOT: multiple identities change any value

## S4: Identity on failure values
Input: null, undefined, empty string, 0, NaN, false
Expected: each is returned unchanged — identity does not filter or convert falsy values
Must NOT: identity treat absence as special

## S5: Identity preserves reference
Input: an object O
Expected: `identity(O) === O` (same reference, not a copy)
Must NOT: identity deep-clone or shallow-copy the input
