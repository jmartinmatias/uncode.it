# SPEC: compose

## Purpose
Function composition. The most fundamental combinator. Takes two functions and returns a new function that applies them in sequence. Everything else is built from this.

## Interface (pseudocode)
```
compose(f, g) → function(x) → g(f(x))        // left-to-right (f first, then g)
composeRight(f, g) → function(x) → f(g(x))   // right-to-left (mathematical convention)
composeAll(...fns) → function(x) → result     // N-ary left-to-right composition
```

## Behavior
- compose(f, g)(x) applies f first, then g to the result
- composeRight(f, g)(x) applies g first, then f (traditional math notation)
- composeAll(f, g, h)(x) = h(g(f(x)))
- composeAll() with no functions = identity
- composeAll(f) with one function = f
- compose(identity, f) ≡ f (left identity)
- compose(f, identity) ≡ f (right identity)
- compose(compose(f, g), h) ≡ compose(f, compose(g, h)) (associativity)
- Must return a function (lazy — does not execute until called)

## Why It Exists
- This IS the primitive. pipe = composeAll. Everything chains through compose.
- Function composition is to code what multiplication is to arithmetic: the way small things become big things.
