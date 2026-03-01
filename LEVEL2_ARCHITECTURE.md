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

## Deferred (Specialized)

- **circuit-breaker** — Fault tolerance (domain-specific, can be built from Level 2 patterns)
- **scheduler** — Task scheduling (domain-specific)
- **pool** — Resource pooling (optimization concern)
- **lens** — Functional optics (advanced FP, not essential)
- **batch** — Batching/chunking (composable from Level 2)

## Build Order

**Phase 1 (Core):** option, result, list, iterator (2-3 days)
**Phase 2 (Composition):** validator, transformer, matcher (1-2 days)
**Phase 3 (Real-world):** fetcher (1 day)
**Phase 4 (If needed):** stream, emitter (1-2 days)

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
