# SPEC: curry

## Purpose
Transform a multi-argument function into a chain of single-argument functions. The structural version of partial — where partial fixes specific arguments, curry transforms the entire calling convention.

## Interface (pseudocode)
```
curry(fn) → curriedFn

Where:
  fn: (a, b, c, ...) → result
  curriedFn: a → b → c → ... → result
  Also accepts multiple args at once: curriedFn(a, b)(c) === curriedFn(a)(b)(c)
```

## Behavior
- Returns a function that accepts arguments one at a time (or in groups)
- When enough arguments are collected (fn.length), calls the original function
- Supports partial application at each step: curry(f)(a, b) === curry(f)(a)(b)
- Extra arguments beyond fn.length are ignored
- If fn.length is 0: returns fn() immediately (no currying needed)
- If fn.length is 1: returns fn as-is (already unary)
- Curried function preserves fn.length at each step (remaining arity)
- Does NOT mutate the original function
- Works with any function (not just pure — but currying is most useful with pure functions)

## Why It Exists
- Enables point-free style: map(add(1)) instead of map(x => add(1, x))
- Every Level 1 molecule that's "curried" depends on this primitive
- The bridge between multi-argument and compositional worlds
- partial fixes from the left; curry restructures the entire signature
