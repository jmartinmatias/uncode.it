# EsperantCode — Level Map

## Level 0: Primitives (the axioms)
The irreducible atoms. You cannot decompose these further. Everything else is built from combinations of these.

### Functions & Composition
```
identity    — x → x (the zero of composition)
constant    — x → () → x (fixed value factory)
compose     — (f, g) → x → g(f(x)) (the fundamental combinator)
apply       — (f, x) → f(x) (function application made explicit)
partial     — (f, ...args) → f with some args fixed (currying)
flip        — f(a,b) → f(b,a) (argument reordering)
tap         — (f) → x → { f(x); return x } (controlled side-effect window)
memoize     — f → cached f (trade space for time)
```

### Logic
```
not         — bool → bool (negation)
and         — (bool, bool) → bool (conjunction, short-circuit)
or          — (bool, bool) → bool (disjunction, short-circuit)
```

### Comparison
```
equals      — (a, b) → bool (structural equality)
compare     — (a, b) → -1 | 0 | 1 (ordering)
```

### Data & Types
```
pair        — (a, b) → Pair (simplest container, atom of data structures)
nothing     — the absence value (terminates lists, represents optional)
is-type     — value → type name (runtime type inspection)
```

These 16 are the foundation. {NOT, AND, OR} = complete boolean algebra. compose + apply + partial = complete function manipulation. pair + nothing = complete data construction. is-type = runtime dispatch.

## Level 1: Control Primitives (built from Level 0)
```
if-then     — compose + not/and/or + branching
select      — if-then applied N times with short-circuit
guard       — and + equals + error collection
pipe        — compose applied left-to-right (syntactic sugar for compose chain)
```

## Level 2: Iteration Primitives (built from Level 1)
```
loop        — if-then + recursive apply (map, filter, reduce, until)
retry       — loop + guard + timeout-aware
timeout     — compose + race between operation and timer
```

## Level 3: Data Primitives (built from Level 0-2)
```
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
