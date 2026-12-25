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
The machine beneath the language. Compilers translate Level -1 into this. We never touch it, but we acknowledge it exists. One line below is a contract since 7 Dec 2026: I/O, for storage only. specs/level-neg2/STORAGE.md states what the keeper's save relies on when the machine stops at any moment, proofs/lean/Uncode/LevelNeg2.lean proves it on a model, and the keeper is tested against it in Python, TypeScript and Go. The other five lines (registers, arithmetic, addressing, branching, clock) are named assumptions: nothing here specifies or tests them, because the hardware facts that matter there (number formats) reach uncode through Level -1, where they are tested. The rest of I/O is a named assumption too.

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
key order       — maps list their keys in some order (random in Go)
numbers         — integer range, float rounding, NaN, -0, int and float equality
text            — strings compare in a fixed order (differs: UTF-16 units in JavaScript, code points in Python, bytes in Go)
clock           — a monotonic clock and wall time in UTC
hashing         — SHA-256 and HMAC-SHA-256 (not in Rust's standard library)
```

Specified and probed since 22 Nov 2026: specs/level-neg1/SUBSTRATE.md, with a probe test per language
in implementations/<lang>/level-neg1/substrate/ that checks what uncode relies on and records where
the languages differ.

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
converge    — (combine, f, g) → x → combine(f(x), g(x)) (the S combinator; with identity and constant, a complete base)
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
hash        — value → 64 hex characters (the same for equal values, the same in every language)
compare     — (a, b) → -1 | 0 | 1 (ordering)
```

### Types
```
is-type     — value → type name (runtime type inspection)
valid-text  — text → bool, or the text repaired (is this Unicode that can be written as UTF-8?)
```

These 20 are the foundation (valid-text added 7 Dec 2026: hash, record and the keeper each had their own check of text that is not valid Unicode, and now share this one). The first 19 are the foundation (converge added 22 Nov 2026: with identity and constant it completes the I, K, S base; tap and memoize live in level 1, since level 0 allows no side effects and no hidden state). {NOT, AND, OR} = complete boolean algebra. compose + apply + partial = complete function manipulation. pair + nothing = complete data construction. is-type = runtime dispatch.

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

### Records
```
chain       — append-only log sealed by hashes; a changed past entry is found (hash + reduce)
signature   — sign a value with a secret key, check it with the public key (hash + Ed25519)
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

**Total: 23 molecules** (7 original + 14 new + chain + signature)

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

### Records
```
record      — decision record in a chain: who, what, which rule, when (chain + guard)
```

**Total: 16 proteins** across 4 categories

## Level 3: Cells (combine 2-3 proteins)

### Services
```
api-client      — resilient HTTP client (fetcher + result + circuit-breaker + transformer)
worker          — background task processor (stream + result + emitter + circuit-breaker)
gate            — an action runs only when its rule allows it, with approval by someone else (record + validator)
pipeline        — multi-stage processing with rollback (transformer + result + emitter + validator)
```

### State & Storage
```
state-machine   — explicit state transitions with guards (matcher + result + emitter + validator)
store           — immutable state container with undo (lens + emitter + option + stream)
cache           — key-value with TTL and LRU eviction (option + result + scheduler + emitter)
queue           — async message queue with dead-letter (list + scheduler + result + emitter)
```

### Integration
```
router          — pattern-based input dispatcher (matcher + result + validator + transformer)
middleware      — composable interceptor chain (transformer + result + validator + emitter)
monitor         — threshold-based watchdog with alerts (stream + validator + emitter + circuit-breaker)
```

**Total: 11 cells** across 3 categories

## Level 4: Organs (combine 2-3 cells into systems)

### External Interface
```
api-gateway          — HTTP service layer (router + middleware + cache + monitor + state-machine)
auth-system          — authentication + authorization (store + middleware + cache + api-client + state-machine)
notification-system  — multi-channel delivery (router + queue + cache + worker + store)
```

### Internal Systems
```
data-pipeline        — ETL orchestration (pipeline + queue + worker + monitor + cache)
event-bus            — application event system (queue + router + store + worker + monitor)
task-engine          — workflow orchestration (state-machine + pipeline + queue + worker + store + monitor)
keeper               — a gate's log kept in a file: one writer at a time, and acting at most once (gate + store)
bug-detector         — watches a running process and alerts when it goes wrong; it does not fix it (monitor + pipeline + state-machine)
```

**Total: 8 organs** across 2 categories

## Level 5: Organisms (full applications)
Built on the lower levels.

```
web-service     — complete web application (api-gateway + auth + data-pipeline + event-bus + task-engine + notifications)
cli-tool        — command-line application (router + task-engine + data-pipeline + notification-system)
agent           — autonomous AI agent (task-engine + event-bus + data-pipeline + api-gateway + notification-system)
toolbox         — an agent's tools, reachable only through the gate (keeper)
kept-machine    — a state machine whose only state is the log, so a restart finds it where it was (keeper + state-machine)
```

**Total: 5 organisms**

The `agent` is the meta-layer: the organism that reads specs and builds all other organisms. Level 5 building Levels 0-4. The dark factory's soul.

---

Levels 6 to 10 are an experiment: what would it take for a system to describe and change itself? They are specified, built, proved on models and compared like the rest, and no program outside this repository uses them.

## Level 6: Bricks that score and build bricks
```
council         — five lenses read one brick and give one weighted score
factory         — reads specs, builds, has the council score, tries again, locks what passes
evolver         — tries a changed way of building beside the present one, and keeps the better
```

## Level 7: Several factories together
```
registry        — every locked brick with what it is composed of, searchable
federation      — a pool of factories; a request goes to the one that fits
genesis         — a factory for one domain, made from a description of the domain
```

## Level 8: Watching use and proposing changes
```
observer        — finds patterns of use, and bricks to merge or retire
discoverer      — finds two bricks often used together with no brick for the pair
governor        — keeps rules the bricks must respect, and what a change would reach
```

## Level 9: Questioning the model
```
philosopher     — questions a system's structure and shows what a change would do
synthesizer     — maps the bricks of one domain to those of another
transcender     — puts the concepts of any domain into layers
```

## Level 10: A model of the system, its users and its story
```
mirror          — keeps each decision with its reasons, and looks for bias and blind spots
empathy         — a model of each user, from what the user was seen to do and nothing else
narrative       — the system's events in chapters
```

---

## Summary

| Level | Name | Count | What |
|-------|------|-------|------|
| -3 | Mathematics | 5 | Theoretical foundations: 5 law files checked in Lean (20 topics listed above) |
| -2 | Hardware | 6 | Physical primitives: storage proved on a model, the other five named only |
| -1 | Substrate | 15 | Runtime contract, probed in each language |
| 0 | Axioms | 20 | Irreducible primitives |
| 1 | Molecules | 23 | Single-purpose compositions |
| 2 | Proteins | 16 | Functional building blocks |
| 3 | Cells | 11 | Standalone services |
| 4 | Organs | 8 | Multi-cell systems |
| 5 | Organisms | 5 | Complete applications |
| 6 | | 3 | Bricks that score and build bricks |
| 7 | | 3 | Several factories together |
| 8 | | 3 | Watching use and proposing changes |
| 9 | | 3 | Questioning the model |
| 10 | | 3 | A model of the system, its users and its story |
| **0 to 10** | | **98** | **The bricks** |

Each level is the minimum set needed to build the next.
No level can reference anything from above it.
Optimization at Level 0 cascades through everything.
