# uncode.it — Level Map

## Level -3: Mathematics (the theoretical contract)
The ideas that prove computation is possible. Hardware implements these in silicon. Everything above is a projection of this layer.

### Foundations
```
propositional logic — AND/OR/NOT/IMPLIES, truth tables (Boole)
first-order logic   — quantifiers ∀/∃, predicates, variables (Frege, Gödel)
set theory          — membership, union, intersection, power set (Cantor, Zermelo)
number theory       — natural numbers, successor, induction (Peano)
```

### Structures
```
functions           — injection, surjection, bijection, composition
relations           — binary relations, equivalence, ordering
cardinality         — countable, uncountable, diagonalization (Cantor)
graph theory        — adjacency, connectivity, paths, cycles (Euler)
combinatorics       — pigeonhole principle, counting
```

### Computation Theory
```
lambda calculus     — function abstraction + application (Church)
finite automata     — DFA, NFA, regular languages (Kleene)
regular expressions — pattern matching, Myhill-Nerode theorem
context-free grammars — pushdown automata, parsing (Chomsky)
Turing machines     — universal computation, tape model (Turing)
computability       — decidability, recognizability, halting problem
self-reference      — diagonalization, quines, fixed points (Gödel)
```

### Complexity
```
complexity classes  — P, NP, NP-complete, reductions (Cook, Karp)
verifiers           — polynomial-time verification
category theory     — composition, morphisms, functors (Mac Lane)
```

**Below this line is philosophy. Above it is mathematics.**

---

## Level -2: Hardware (the physical contract)
The machine beneath the language. Compilers translate Level -1 into this. We never touch it, but we acknowledge it exists.

```
registers    — store/retrieve bits
arithmetic   — add, subtract, compare bits
addressing   — locate a position in memory
branching    — jump to a different instruction
clock        — sequential execution tick
I/O          — read/write to the outside world
```

**Below this line is physics. Above it is logic.**

---

## Level -1: Substrate (the runtime contract)
What uncode.it expects to exist but does not build. These are the host language's responsibility. If your target language provides these, uncode.it can run on it.

```
function-call   — invoke a function with arguments
assignment      — bind a value to a name
reference       — retrieve a value by name
scope           — lexical variable containment
recursion       — a function can call itself
evaluation      — expressions produce values
memory          — values persist within scope lifetime
exception       — throw/catch mechanism (for try-catch to wrap)
concurrency     — async/await or equivalent (for race, defer, debounce)
collection      — ordered iterable structure (for map, filter, reduce)
```

**Below this line is your language's problem. Above it is ours.**

---

## Level 0: Primitives (the axioms)
The irreducible atoms. You cannot decompose these further. Everything else is built from combinations of these.

### Functions & Composition
```
identity    — x → x (the zero of composition)
constant    — x → () → x (fixed value factory)
compose     — (f, g) → x → g(f(x)) (the fundamental combinator)
apply       — (f, x) → f(x) (function application made explicit)
partial     — (f, ...args) → f with some args fixed (manual)
curry       — f(a,b,c) → a → b → c → result (structural auto-currying)
flip        — f(a,b) → f(b,a) (argument reordering)
noop        — (...args) → void (the zero of side effects)
```

### Data
```
pair        — (a, b) → Pair (simplest container, atom of data structures)
nothing     — the absence value (terminates lists, represents optional)
clone       — value → deep copy (referential isolation)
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

### Types
```
is-type     — value → type name (runtime type inspection)
```

These 17 are the foundation. {NOT, AND, OR} = complete boolean algebra. compose + apply + partial = complete function manipulation. pair + nothing = complete data construction. is-type = runtime dispatch.

## Level 1: Molecules (built from Level 0)

### Flow Control
```
if-then     — conditional branching (compose + not/and/or)
select      — pattern matching/selection (if-then applied N times)
guard       — input validation/preconditions (and + equals + error collection)
loop        — iteration (if-then + recursive apply)
pipe        — left-to-right composition (syntactic sugar for compose chain)
```

### Error Handling
```
try-catch   — structured error capture + recovery
fallback    — try alternatives in order until one succeeds
```

### Collection Operations
```
map         — transform each element in a collection
filter      — keep elements matching a predicate
reduce      — accumulate a collection into a single value
merge       — combine two or more values into one
```

### Side Effects & Caching
```
tap         — observe/log without altering data flow
memo        — cache results for same inputs
```

### Timing & Async
```
retry       — repeat on failure with backoff
timeout     — time-bounded execution
debounce    — delay until input settles
throttle    — limit execution frequency
defer       — schedule for later execution
race        — first of N concurrent to complete wins
```

### Fan-out / Fan-in
```
split       — send one input to multiple functions (broadcast)
join        — combine multiple results into one (merge point)
```

**Total: 21 molecules** (7 original + 14 new)

## Level 2: Proteins (combine 2-3 molecules)

### Data Types
```
option          — value | nothing (nullable without null)
result          — ok(value) | error(message) (explicit error handling)
list            — immutable linked list (pair + nothing)
iterator        — lazy pull-based sequences (infinite-safe)
stream          — async push-based data flow (observable)
```

### Patterns
```
validator       — multi-rule validation, collects all errors
transformer     — composable ETL pipeline (map + filter + reduce)
fetcher         — resilient async calls (retry + timeout + fallback)
matcher         — pattern matching on values (when/otherwise)
emitter         — publish-subscribe event system
```

### Infrastructure
```
circuit-breaker — fail fast after N failures (closed/open/half-open)
pool            — limit concurrent execution (resource management)
batch           — process collections in bounded chunks
scheduler       — priority queue with rate limiting and timing
lens            — composable getter/setter for immutable deep updates
```

**Total: 15 proteins** across 3 categories

## Level 3: Cells (combine proteins)
```
api-client, state-machine, pipeline, queue, cache
```

## Level 4: Organs (combine cells into systems)
```
auth-system, data-pipeline, event-bus, api-gateway
```

## Level 5: Organisms (full applications)
Built entirely from locked lower levels.
No new code — only composition + configuration.

---

Each level is the minimum set needed to build the next.
No level can reference anything from above it.
Optimization at Level 0 cascades through everything.
