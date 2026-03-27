# Reduce — Scenarios

Behavioral scenarios that any implementation of reduce must satisfy.

---

## S1: reduce(fn, init, [a, b, c]) ≡ fn(fn(fn(init, a), b), c)
The accumulator is threaded left-to-right through all elements, with fn applied at each step.

## S2: Empty collection with init → init returned
When the collection is empty, reduce returns the initial accumulator without calling fn.

## S3: Single element → fn(init, element)
With one element, fn is called exactly once with the initial value and that element.

## S4: Init is the starting accumulator — fn is not called before the first element
The initial value is passed directly as the accumulator for the first call to fn; there is no warm-up invocation.

## S5: reduce is left-fold — elements processed left to right
Elements are consumed in index order from first to last; reduce is not right-fold.

## S6: fn receives (accumulator, currentElement) in that order
The accumulator is always the first argument to fn, and the current element is always the second.
