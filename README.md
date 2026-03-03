# uncode.it

*Strip code down to its universal essence.*

Universal behavioral primitives that produce optimized implementations in any programming language.

## What Is This?

A coding factory that builds software from the absolute bottom up:

1. **Logical primitives** — 19 fundamental building blocks (functions, logic, comparison, data types)
2. **Control primitives** — built from logical primitives (`if-then`, `select`, `guard`, `pipe`)
3. **Iteration primitives** — built from control primitives (`loop`, `retry`, `timeout`)
4. **Data primitives** — built from all above (`pair`, `option`, `result`, `list`)
5. **Composition patterns** — combine lower levels (`validator`, `fetcher`, `transformer`)
6. **Functional units** — full components (`api-client`, `state-machine`, `pipeline`)
7. **And up.** Each level inherits from the one below. Never rewrites.

Every primitive is:
- **Specified** in language-agnostic pseudocode
- **Built** by AI agents
- **Evaluated** by a council of 5 specialist agents (correctness, performance, security, elegance, composability)
- **Tested** against holdout scenarios the builder never saw
- **Locked** when all council scores ≥ 4/5 and all scenarios pass
- **Implemented** in multiple languages from the same spec

## The Inheritance Chain

```
Level -3: Mathematical Proofs       Lambda calculus, set theory, boolean algebra, category theory (TS)
            │ ✅ COMPLETE
Level 0: Logical Primitives (19)    Functions: identity, constant, compose, apply, partial, flip, tap, memoize, curry, noop
                                    Logic: not, and, or  |  Comparison: equals, compare, clone, is-type
                                    Data: pair, nothing
            │ ✅ LOCKED (TS + Python + Go)
Level 1: Control Primitives (21)    if-then, pipe, guard, select, loop, retry, timeout, filter, map, reduce,
                                    merge, split, tap, fallback, race, join, memo, debounce, throttle, defer, try-catch
            │ ✅ LOCKED (TS + Python + Go)
Level 2: Composition Primitives (15) option, result, list, iterator, validator, transformer, matcher,
                                     fetcher, stream, emitter, circuit-breaker, scheduler, pool, lens, batch
            │ ✅ LOCKED (TS + Python + Go)
Level 3: Functional Units (10)      api-client, cache, middleware, monitor, pipeline, queue, router,
                                    state-machine, store, worker
            │ ✅ COMPLETE (TS + Python)
Level 4+: Systems & Apps            Built entirely from locked lower levels
            │ ⏳ Planned
```

Each level is locked before the next begins. Optimization at Level 0 cascades upward through everything.

## The Council

No single reviewer. Five independent specialist agents evaluate every piece of code:

| Agent | Lens | Question |
|-------|------|----------|
| 🔍 Correctness | Does it work? | Edge cases, off-by-ones, error handling |
| ⚡ Performance | Is it fast? | Time/space complexity, unnecessary allocations |
| 🛡️ Security | Is it safe? | Injection, DoS, trust boundaries |
| 📐 Elegance | Is it simple? | Readability, idioms, minimal surface area |
| 🧬 Composability | Does it compose? | Pure functions, generic types, pipe-friendly |

All five must score ≥ 4/5. Then scenarios (holdout set) validate behavior the builder never saw.

## The Holdout Principle

Scenarios live **outside** the codebase. The builder agent never sees them during development. This prevents "teaching to the test" — the same problem as overfitting in ML.

The builder builds to the **spec**. The scenario runner tests against **scenarios**. If it passes both, the code actually works.

## Running Tests

**TypeScript / Python** — custom holdout scenario runner via `tsx` / `pytest`:

```bash
# TypeScript — single primitive
npx tsx implementations/typescript/level-0/curry/curry.test.ts

# Python — single primitive
pytest implementations/python/level-0/curry/

# Python — all levels
pytest implementations/python/
```

**Go** — each primitive is an independent module:

```bash
# Single primitive
cd implementations/go/level-0/curry && go test ./...

# All Go primitives
find implementations/go -name "go.mod" -exec dirname {} \; | \
  xargs -I{} sh -c 'cd {} && go test ./...'
```

## Languages

One spec. Many implementations. Currently shipping:

| Language | L0 (19) | L1 (21) | L2 (15) | L3 (10) | Total |
|----------|---------|---------|---------|---------|-------|
| **TypeScript** | ✅ 19/19 | ✅ 21/21 | ✅ 15/15 | ✅ 10/10 | **65** |
| **Python** | ✅ 19/19 | ✅ 21/21 | ✅ 15/15 | ✅ 10/10 | **65** |
| **Go** | ✅ 19/19 | ✅ 21/21 | ✅ 15/15 | ⏳ | **55** |
| **Rust** | ⏳ planned | | | | |
| **Total** | **57** | **63** | **45** | **20** | **185** |

All 55 Go primitives pass `go test ./...` (each module independently verified, 2026-03-03).

**Factory total: 185 primitives across 3 languages — L0–L2 council-locked at 5.0/5.0, L3 complete in TS + Python**

## Multi-Language Design

The uncode.it factory demonstrates **true polyglot code generation at scale**:

1. **Single Spec** — `specs/level-{X}/{primitive}/SPEC.md` is the source of truth
2. **Language-Specific Builders** — Each language gets idiomatic implementations (not translations):
   - TypeScript: discriminated unions, generics, functional composition
   - Python: dataclasses, pattern matching, type hints, `functools`
   - Go: generics (1.21+), goroutine-safe operations, stdlib only
3. **Independent Test Suites** — every primitive has its own holdout scenarios
4. **Composable Results** — independently testable, composable within each language

**Example:** The `option` primitive implements the same spec idiomatically:
- **TypeScript:** Discriminated union `{ kind: 'some', value: T } | { kind: 'none' }` with monad methods
- **Python:** `@dataclass` with `map()`, `flat_map()`, `get_or()`
- **Go:** Generic `Option[T]` with interface methods, goroutine-safe

Same spec. Different optimal implementations.

## Status

### ✅ Level -3: Mathematical Proofs (TypeScript)

Foundation proofs validating the logical basis of every primitive:

| Domain | Theorems | Status |
|--------|----------|--------|
| Lambda calculus | 156 | ✅ |
| Set theory | 136 | ✅ |
| Boolean algebra | 74 | ✅ |
| Category theory | 72 | ✅ |
| Composition-identity | 1 | ✅ |
| **Total** | **439** | **✅** |

---

### ✅ Level 0: Logical Primitives — COMPLETE (19/19 × 3 languages)

| Primitive | TS | PY | GO |
|-----------|----|----|-----|
| identity | ✅ | ✅ | ✅ |
| constant | ✅ | ✅ | ✅ |
| compose | ✅ | ✅ | ✅ |
| apply | ✅ | ✅ | ✅ |
| partial | ✅ | ✅ | ✅ |
| flip | ✅ | ✅ | ✅ |
| tap | ✅ | ✅ | ✅ |
| memoize | ✅ | ✅ | ✅ |
| curry | ✅ | ✅ | ✅ |
| noop | ✅ | ✅ | ✅ |
| not | ✅ | ✅ | ✅ |
| and | ✅ | ✅ | ✅ |
| or | ✅ | ✅ | ✅ |
| equals | ✅ | ✅ | ✅ |
| compare | ✅ | ✅ | ✅ |
| clone | ✅ | ✅ | ✅ |
| is-type | ✅ | ✅ | ✅ |
| pair | ✅ | ✅ | ✅ |
| nothing | ✅ | ✅ | ✅ |

---

### ✅ Level 1: Control Primitives — COMPLETE (21/21 × 3 languages)

| Primitive | TS | PY | GO |
|-----------|----|----|-----|
| if-then | ✅ | ✅ | ✅ |
| pipe | ✅ | ✅ | ✅ |
| guard | ✅ | ✅ | ✅ |
| select | ✅ | ✅ | ✅ |
| loop | ✅ | ✅ | ✅ |
| retry | ✅ | ✅ | ✅ |
| timeout | ✅ | ✅ | ✅ |
| filter | ✅ | ✅ | ✅ |
| map | ✅ | ✅ | ✅ |
| reduce | ✅ | ✅ | ✅ |
| merge | ✅ | ✅ | ✅ |
| split | ✅ | ✅ | ✅ |
| tap | ✅ | ✅ | ✅ |
| fallback | ✅ | ✅ | ✅ |
| race | ✅ | ✅ | ✅ |
| join | ✅ | ✅ | ✅ |
| memo | ✅ | ✅ | ✅ |
| debounce | ✅ | ✅ | ✅ |
| throttle | ✅ | ✅ | ✅ |
| defer | ✅ | ✅ | ✅ |
| try-catch | ✅ | ✅ | ✅ |

---

### ✅ Level 2: Composition Primitives — COMPLETE (15/15 × 3 languages)

| Primitive | TS | PY | GO |
|-----------|----|----|-----|
| option | ✅ | ✅ | ✅ |
| result | ✅ | ✅ | ✅ |
| list | ✅ | ✅ | ✅ |
| iterator | ✅ | ✅ | ✅ |
| validator | ✅ | ✅ | ✅ |
| transformer | ✅ | ✅ | ✅ |
| matcher | ✅ | ✅ | ✅ |
| fetcher | ✅ | ✅ | ✅ |
| stream | ✅ | ✅ | ✅ |
| emitter | ✅ | ✅ | ✅ |
| circuit-breaker | ✅ | ✅ | ✅ |
| scheduler | ✅ | ✅ | ✅ |
| pool | ✅ | ✅ | ✅ |
| lens | ✅ | ✅ | ✅ |
| batch | ✅ | ✅ | ✅ |

---

### ✅ Level 3: Functional Units — COMPLETE (10/10 × TS + Python)

| Primitive | TS | PY | GO |
|-----------|----|----|-----|
| api-client | ✅ | ✅ | ⏳ |
| cache | ✅ | ✅ | ⏳ |
| middleware | ✅ | ✅ | ⏳ |
| monitor | ✅ | ✅ | ⏳ |
| pipeline | ✅ | ✅ | ⏳ |
| queue | ✅ | ✅ | ⏳ |
| router | ✅ | ✅ | ⏳ |
| state-machine | ✅ | ✅ | ⏳ |
| store | ✅ | ✅ | ⏳ |
| worker | ✅ | ✅ | ⏳ |

---

### ⏳ Level 4+: Systems & Apps — PLANNED

Each level inherits from locked lower levels without reimplementation.

## License

MIT
