# SPEC: flip

## Purpose
Reverse the argument order of a two-argument function. Tiny but essential for composability — lets you reuse functions in contexts where the argument order is wrong.

## Interface (pseudocode)
```
flip(fn) → function(b, a) → fn(a, b)
```

## Behavior
- flip(fn)(b, a) = fn(a, b)
- flip(flip(fn)) = fn (double flip restores original)
- Works with curried functions: flip(curry(fn))(b)(a) = fn(a, b)
- Must preserve all other behavior of fn

## Why It Exists
- subtract(10, 3) = 7, but flip(subtract)(10, 3) = -7
- Enables: map(flip(partial)(value), [fn1, fn2]) — apply value to many functions
- Common in point-free programming
- Small primitive, massive composability unlock
