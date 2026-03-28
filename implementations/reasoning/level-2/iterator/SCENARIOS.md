# Iterator — Scenarios

Behavioral scenarios that any implementation of iterator must satisfy.

---

## S1: next() returns next element and advances position
Each call to next() yields the current element and moves the internal cursor forward.

## S2: hasNext() returns false when exhausted — subsequent next() fails or returns None
Once all elements have been consumed, hasNext() returns false; calling next() at that point either throws or returns None, as documented.

## S3: Iterator is single-pass — consumed elements are not accessible again
There is no rewind; elements visited by next() cannot be revisited without constructing a new iterator.

## S4: Exhausted iterator's hasNext() consistently returns false
After exhaustion, repeated calls to hasNext() always return false; the result does not change.

## S5: Iterator over empty collection: hasNext() ≡ false from the start
An iterator constructed over an empty collection is immediately exhausted; the first hasNext() call returns false.
