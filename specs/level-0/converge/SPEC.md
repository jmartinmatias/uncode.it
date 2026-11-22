# SPEC: converge

## Purpose
Give one input to two functions and combine their answers. With identity and constant, it is the third of the three combinators (I, K, S) that every other function can be built from. Added 22 Nov 2026: level 0 had I (identity) and K (constant) but not S.

## Interface (pseudocode)
```
converge(combine, f, g) → function(x) → combine(f(x), g(x))
```

## Behavior
- converge(combine, f, g)(x) = combine(f(x), g(x))
- f and g each receive the same input, x, exactly once
- converge(pair, f, g)(x) = pair(f(x), g(x)) (run two functions side by side)
- converge(combine, identity, g)(x) = combine(x, g(x)) (this is the S combinator)
- compose(h, converge(combine, f, g)) = converge(combine, compose(h, f), compose(h, g))
- Lazy: nothing runs until the returned function is called
- If f, g or combine throws, the error propagates

## Why It Exists
- Many questions need two views of one value: average = converge(divide, sum, length)
- A range check: converge(and, isAbove(lo), isBelow(hi))
- Without it, the input has to be named and passed twice by hand at every higher level
- Proved in Lean: proofs/lean/Uncode/Level0.lean (converge_*, S_is_converge_with_identity, SKK_is_identity)
