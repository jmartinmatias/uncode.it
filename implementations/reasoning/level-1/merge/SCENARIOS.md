# Merge — Scenarios

Behavioral scenarios that any implementation of merge must satisfy.

---

## S1: merge(a, b) combines both inputs into a single output
The result of merge contains information from both a and b.

## S2: Properties/keys from both inputs are present in output
Every key present in either a or b appears in the merged result.

## S3: Conflict resolution — when both inputs have the same key, document which wins (typically right-side wins)
When a and b share a key, the implementation must specify and consistently apply a resolution rule; right-side (b) precedence is the conventional default.

## S4: merge is non-destructive — originals are not modified
Neither a nor b is mutated; merge returns a new value.

## S5: merge(a, {}) ≡ a (merging with empty is identity)
Merging any value with an empty structure leaves the value unchanged.
