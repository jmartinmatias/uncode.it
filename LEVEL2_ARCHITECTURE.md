# Level 2: Iteration & Advanced Primitives — Architecture

*Building on Level 0 (axioms) + Level 1 (control flow) to enable real-world software.*

## Philosophy

Level 2 introduces **data structures** and **composition patterns** that transform primitives into practical tools. Every primitive:
- Builds ONLY from Level 0 + Level 1
- Is composable with all others
- Solves a real gap in typical software
- Passes holdout scenarios

## Core 8 (Foundation)

### Data Types

#### 1. **option** — Null-safe values
```
Some(x) or None → eliminates null pointer exceptions
Built from: pair (Level 0) + if-then (Level 1)
Scenarios: unwrap, map, flatMap, getOrElse, filter
```

#### 2. **result** — Error handling without exceptions
```
Ok(x) or Err(e) → errors as values, not exceptions
Built from: pair (Level 0) + if-then (Level 1)
Scenarios: map, flatMap, mapErr, getOrElse, catch
```

#### 3. **list** — Functional list type
```
[ ] or [head | tail] → structural immutability
Built from: pair (Level 0) + recursion (Level 1 recursion patterns)
Scenarios: cons, head, tail, append, length, fold, isEmpty
```

### Iteration

#### 4. **iterator** — Generic iteration protocol
```
Protocol: hasNext() / next() / reset()
Built from: loop (Level 1) + state abstraction
Scenarios: iterate any collection, compose with map/filter
```

### Composition Patterns

#### 5. **validator** — Composable validation chains
```
Rule: value → result<value, error>
Built from: result + pipe (Level 1)
Scenarios: compose validators, short-circuit on first error, collect all errors
```

#### 6. **transformer** — Data transformation pipelines
```
Fn: a → b, composable via pipe
Built from: pipe (Level 1) + map (Level 1)
Scenarios: chaining transformations, error propagation
```

#### 7. **matcher** — Pattern matching / case expressions
```
match(value) { case(pattern) => handler, default => fallback }
Built from: select (Level 1) + guards
Scenarios: sum types, exhaustiveness checking, readable branching
```

### Real-World

#### 8. **fetcher** — Resilient async data fetching
```
fetch(url) → result<data, error>
Built from: result + retry (Level 1) + timeout (Level 1)
Scenarios: API calls with retry logic, error recovery
```

## Recommended Add-ons (2-3)

#### 9. **stream** — Lazy infinite sequences
```
Built from: iterator + defer (Level 1) + lazy evaluation
Scenarios: infinite streams, take/drop operations, composable pipelines
```

#### 10. **emitter** — Event emission patterns
```
on(event, handler) / emit(event, data)
Built from: tap (Level 1) + functional callbacks
Scenarios: pub/sub, event-driven architecture
```

## Specialized & Optional (5)

#### 11. **circuit-breaker** — Fault tolerance
```
state: closed | open | half-open
Built from: result + state machine pattern (Level 1 select + loop)
Scenarios: fail fast, recover gradually, threshold-based tripping
```

#### 12. **scheduler** — Task scheduling
```
schedule(task, delay) / scheduleRepeating(task, interval)
Built from: Level 1 defer + timeout
Scenarios: delayed execution, periodic tasks, priority queues
```

#### 13. **pool** — Resource pooling (connection, thread, etc)
```
acquire() → resource or wait, release(resource)
Built from: result + iterator (semaphore pattern)
Scenarios: connection pooling, concurrency limits, resource reuse
```

#### 14. **lens** — Functional optics (deeply composable getters/setters)
```
lens.get(obj) / lens.set(obj, newVal) / lens.modify(obj, fn)
Built from: function composition (Level 0) + immutability patterns
Scenarios: deeply nested data updates, composable property access
```

#### 15. **batch** — Batching/chunking operations
```
batch(items, batchSize) → list<list>
Built from: list + transformer
Scenarios: process in chunks, batch API calls, memory-efficient streaming
```

## Build Order — All 15 Primitives

**Phase 1 (Core Foundation) — 2-3 days**
- option, result, list, iterator

**Phase 2 (Composition Patterns) — 1-2 days**
- validator, transformer, matcher

**Phase 3 (Real-world Integration) — 1 day**
- fetcher

**Phase 4 (Advanced Sequences) — 1-2 days**
- stream, emitter

**Phase 5 (Fault Tolerance & Advanced) — 1-2 days**
- circuit-breaker, scheduler, pool

**Phase 6 (Advanced FP & Optimization) — 1 day**
- lens, batch

**Total:** ~7-10 days for complete Level 2 (all languages)

**Parallelization:** Can build TypeScript + Python simultaneously. TypeScript first (validation), Python/Rust/Go follow from same specs.

## Holdout Principle

Each Level 2 primitive gets:
- **Spec** — Language-agnostic behavioral contract
- **Scenarios** — Holdout set covering edge cases
- **Implementations** — TypeScript first, then Python/Rust/Go
- **Council review** — 5 specialist agents validate

## Integration

Level 2 primitives compose freely:
```
// API client using option + result + validator + fetcher
const getUserAPI = pipe(
  fetcher(url),                    // fetcher: built from Level 1 retry/timeout
  map(validateUserSchema),         // validator: composition pattern
  flatMap(enrichUserData),         // result: error handling
  getOrElse(defaultUser)           // option: null safety
)
```

This is where the factory proves its value: **one spec, native implementations in every language**.

---

*Level 2 is not a collection of utilities. It's a type system for building reliable software without exceptions.*
