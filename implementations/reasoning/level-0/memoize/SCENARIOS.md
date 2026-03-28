# Memoize — Scenarios

Behavioral scenarios that any implementation of memoize must satisfy.

---

## S1: Second call with same args returns cached result without re-executing fn
After the first call, subsequent calls with identical arguments retrieve the result from cache and do not invoke fn again.

## S2: First call executes fn and returns result
On the initial call for a given set of arguments, fn is executed and its return value is both stored and returned.

## S3: Different args produce independent cache entries
Each unique argument set has its own cache slot; a cache hit for one set does not affect another.

## S4: fn is called exactly once per unique input
Over the lifetime of the memoized function, fn is invoked no more than once for any given cache key.

## S5: Memoize does not alter the return value — cached result equals original result
The value returned from cache is strictly equal to the value that fn originally returned for those arguments.

## S6: Cache key — document what constitutes "same args" (reference equality, deep equality, or serialization)
Implementations must specify whether cache keys use reference identity, deep structural equality, or serialization; this choice determines correctness for object arguments.
