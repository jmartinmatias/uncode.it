# EsperantCode — Level Map

## Level 0: Logical Primitives (the axioms)
The irreducible atoms. You cannot decompose these further. Everything else is built from combinations of these.

```
identity    — x → x (the do-nothing function, the zero of composition)
constant    — x → () → x (always returns the same value)
not         — bool → bool (logical negation)
and         — (bool, bool) → bool (logical conjunction)
or          — (bool, bool) → bool (logical disjunction)
equals      — (a, b) → bool (structural equality)
compare     — (a, b) → -1 | 0 | 1 (ordering)
compose     — (f, g) → x → g(f(x)) (right-to-left function composition — the primitive, pipe is sugar)
```

These 8 are the foundation. They are to code what {NOT, AND, OR} are to logic gates, what {0, successor} are to natural numbers.

## Level 1: Control Primitives (built from Level 0)
```
if-then     — compose + not/and/or + branching
select      — if-then applied N times with short-circuit
guard       — and + equals + error collection
pipe        — compose applied left-to-right (syntactic inversion of compose)
apply       — f → x → f(x) (function application)
partial     — f(a, b) → a → f_b(b) (partial application / currying)
```

## Level 2: Iteration Primitives (built from Level 1)
```
loop        — if-then + recursive apply (map, filter, reduce, until)
retry       — loop + guard + timeout-aware
timeout     — compose + race between operation and timer
```

## Level 3: Data Primitives (built from Level 0-2)
```
pair        — (a, b) → {first, second} (the simplest container)
option      — value | nothing (nullable without null)
result      — ok(value) | error(message) (guard's output formalized)
list        — pair of (head, tail) (linked list from pairs)
```

## Level 4: Composition Patterns (built from Level 0-3)
```
validator   — guard + select + if-then
transformer — pipe + loop + guard
fetcher     — retry + timeout + guard
matcher     — select + pipe
emitter     — constant + apply (event pattern)
```

## Level 5: Functional Units (built from Level 4)
```
api-client, state-machine, pipeline, queue, cache
```

## Level 6+: Systems, Applications
Built entirely from locked lower levels.

---

Each level is the minimum set needed to build the next.
No level can reference anything from above it.
Optimization at Level 0 cascades through everything.
