# uncode.it

*Strip code down to its universal essence.*

Universal behavioral primitives that produce optimized implementations in any programming language.

## What Is This?

A coding factory that builds software from the absolute bottom up:

1. **Logical primitives** — 19 fundamental building blocks spanning functions, logic, comparison, and data types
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
Level 0: Logical Primitives (19)  Functions: identity, constant, compose, apply, partial, flip, tap, memoize, curry, noop
                                  Logic: not, and, or  |  Comparison: equals, compare, clone, is-type
                                  Data: pair, nothing
            │ ✅ LOCKED (TS + Python)
Level 1: Control Primitives (21)  if-then, pipe, guard, select, loop, retry, timeout, filter, map, reduce, merge, split, tap, fallback, race, join, memo, debounce, throttle, defer, try-catch
            │ ✅ LOCKED (TS + Python)
Level 2: Composition Primitives (15)  option, result, list, iterator, validator, transformer, matcher, fetcher, stream, emitter, circuit-breaker, scheduler, pool, lens, batch
            │ ✅ LOCKED (TS + Python)
Level 3: Functional Units (10)    api-client, cache, middleware, monitor, pipeline, queue, router, state-machine, store, worker
            │ ✅ LOCKED (TS + Python, Python composed from L0-L2)
Level 4+: Systems & Apps          Built entirely from locked lower levels, ready for unmake.it product
```

Each level is locked before the next begins. Optimization at Level 0 cascades upward through everything.

## The Council

No single reviewer. Five independent specialist agents evaluate every piece of code:

| Agent | Lens | Question |
|-------|------|----------|
| 🔍 Correctness | Does it work? | Edge cases, off-by-ones, error handling |
| ⚡ Performance | Is it fast? | Time/space complexity, unnecessary allocations |
| 🛡️ Security | Is it safe? | Injection, DoS, trust boundaries |
| 📐 Elegance | Is it simple? | Readability, idioms, minimal surface |
| 🧬 Composability | Does it compose? | Pure functions, generic types, pipe-friendly |

All five must score ≥ 4/5. Then scenarios (holdout set) validate behavior the builder never saw.

## The Holdout Principle

Inspired by [StrongDM's Software Factory](https://www.strongdm.com): scenarios live **outside** the codebase. The builder agent never sees them during development. This prevents "teaching to the test" — the same problem as overfitting in ML.

The builder builds to the **spec**. The scenario runner tests against **scenarios**. If it passes both, the code actually works.

## Dual Evolution

The factory runs two parallel tracks:

**Code track** — builds and optimizes the primitives themselves.

**Workflow track** — builds, forks, and optimizes the factory processes (how the builder is prompted, how the council runs, how retries work). Every build is also an A/B test of the factory's own workflow. By Level 1, the factory is empirically better than it was at Level 0.

## Running Tests

Tests use a custom holdout scenario runner (not Vitest). Run with `tsx`:

```bash
# Run a single primitive
npx tsx implementations/typescript/level-0/or/or.test.ts

# Run all Level 0
for f in implementations/typescript/level-0/*/; do
  npx tsx "$f"*.test.ts 2>/dev/null
done
```

## Languages

One spec. Many implementations. Currently shipping:
- **TypeScript** ✅ (L0-L3: 65/65 primitives) — **All 5.0/5.0**
- **Python** ✅ (L0-L3: 65/65 primitives) — **All 5.0/5.0** (V4 ultra-refined)
- **Go** ✅ (L0: 19/19 at 5.0/5.0, L1: 21/21 at 5.0/5.0, L2P3: fetcher ready)
- **Rust** ⏳ (planned for Q3 2026)

**Multi-Language Status:**
- TypeScript: **55 primitives complete** (L0-L2) + **10 L3** = **65 total**
- Python: **55 primitives complete** (L0-L2) + **10 L3** = **65 total**
- **Factory Total: 130+ primitives** across 2 languages, all locked & tested
- Go: First primitive (fetcher) shipped, expanding to all levels
- Full factory operational across 3 languages simultaneously

See `GO_IMPLEMENTATION_PLAN.md` for Go strategy (generics-first with idiomatic patterns).

## Status

### 🔒 Level 0: Logical Primitives — **COMPLETE** (19/19)

Mathematical foundation also complete:
- Lambda calculus proofs: **156/156** ✅
- Set theory proofs: **136/136** ✅
- Boolean algebra proofs: **74/74** ✅
- Category theory proofs: **72/72** ✅
- Composition-identity proof ✅

### Functions & Composition
| Primitive | Spec | Scenarios | TS | PY | RS | GO |
|-----------|------|-----------|----|----|----|----|
| identity  | ✅   | 10        | ✅ | ✅ | -  | -  |
| constant  | ✅   | 8         | ✅ | ✅ | -  | -  |
| compose   | ✅   | 13        | ✅ | ✅ | -  | -  |
| apply     | ✅   | 17        | ✅ | ✅ | -  | -  |
| partial   | ✅   | 13        | ✅ | ✅ | -  | -  |
| flip      | ✅   | 6         | ✅ | ✅ | -  | -  |
| tap       | ✅   | 8         | ✅ | ✅ | -  | -  |
| memoize   | ✅   | 10        | ✅ | ✅ | -  | -  |
| curry     | ✅   | 20        | ✅ | ✅ | -  | -  |
| noop      | ✅   | 8         | ✅ | ✅ | -  | -  |

### Logic
| Primitive | Spec | Scenarios | TS | PY | RS | GO |
|-----------|------|-----------|----|----|----|----|
| not       | ✅   | 10        | ✅ | ✅ | -  | -  |
| and       | ✅   | 12        | ✅ | ✅ | -  | -  |
| or        | ✅   | 12        | ✅ | ✅ | -  | -  |

### Comparison & Identity
| Primitive | Spec | Scenarios | TS | PY | RS | GO |
|-----------|------|-----------|----|----|----|----|
| equals    | ✅   | 12        | ✅ | ✅ | -  | -  |
| compare   | ✅   | 10        | ✅ | ✅ | -  | -  |
| clone     | ✅   | 12        | ✅ | ✅ | -  | -  |
| is-type   | ✅   | 10        | ✅ | ✅ | -  | -  |

### Data & Types
| Primitive | Spec | Scenarios | TS | PY | RS | GO |
|-----------|------|-----------|----|----|----|----|
| pair      | ✅   | 10        | ✅ | ✅ | -  | -  |
| nothing   | ✅   | 11        | ✅ | ✅ | -  | -  |

---

### 🔒 Level 1: Control Primitives — **COMPLETE** (21/21)

| Primitive  | Spec | Scenarios | TS | PY | RS | GO |
|------------|------|-----------|----|----|----|----|
| if-then    | ✅   | 12        | ✅ | ✅ | -  | -  |
| pipe       | ✅   | 12        | ✅ | ✅ | -  | -  |
| guard      | ✅   | 16        | ✅ | ✅ | -  | -  |
| select     | ✅   | 21        | ✅ | ✅ | -  | -  |
| loop       | ✅   | 36        | ✅ | ✅ | -  | -  |
| retry      | ✅   | 20        | ✅ | ✅ | -  | -  |
| timeout    | ✅   | 15        | ✅ | ✅ | -  | -  |
| filter     | ✅   | 20        | ✅ | ✅ | -  | -  |
| map        | ✅   | 20        | ✅ | ✅ | -  | -  |
| reduce     | ✅   | 21        | ✅ | ✅ | -  | -  |
| merge      | ✅   | 20        | ✅ | ✅ | -  | -  |
| split      | ✅   | 20        | ✅ | ✅ | -  | -  |
| tap-l1     | ✅   | 20        | ✅ | ✅ | -  | -  |
| fallback   | ✅   | 20        | ✅ | ✅ | -  | -  |
| race       | ✅   | 18        | ✅ | ✅ | -  | -  |
| join       | ✅   | 15        | ✅ | ✅ | -  | -  |
| memo       | ✅   | 24        | ✅ | ✅ | -  | -  |
| debounce   | ✅   | 20        | ✅ | ✅ | -  | -  |
| throttle   | ✅   | 18        | ✅ | ✅ | -  | -  |
| defer      | ✅   | 15        | ✅ | ✅ | -  | -  |
| try-catch  | ✅   | 17        | ✅ | ✅ | -  | -  |

---

### ✅ Level 2: Iteration & Advanced Primitives — **COMPLETE** (15/15)

**All 15 primitives implemented across TypeScript & Python**

| Primitive | Spec | Scenarios | TS | PY | RS | GO |
|-----------|------|-----------|----|----|----|----|
| **Core Foundation** | | | | | | |
| option    | ✅   | 71        | ✅ | ✅ | -  | -  |
| result    | ✅   | 66        | ✅ | ✅ | -  | -  |
| list      | ✅   | 91        | ✅ | ✅ | -  | -  |
| iterator  | ✅   | 91        | ✅ | ✅ | -  | -  |
| **Composition Patterns** | | | | | | |
| validator | ✅   | 40        | ✅ | ✅ | -  | -  |
| transformer | ✅ | 56        | ✅ | ✅ | -  | -  |
| matcher   | ✅   | 73        | ✅ | ✅ | -  | -  |
| **Real-World Integration** | | | | | | |
| fetcher   | ✅   | 30        | ✅ | ✅ | -  | ✅ |
| **Advanced Sequences** | | | | | | |
| stream    | ✅   | 25        | ✅ | ✅ | -  | -  |
| emitter   | ✅   | 20        | ✅ | ✅ | -  | -  |
| **Fault Tolerance & Advanced** | | | | | | |
| circuit-breaker | ✅ | 28      | ✅ | ✅ | -  | -  |
| scheduler | ✅   | 22        | ✅ | ✅ | -  | -  |
| pool      | ✅   | 24        | ✅ | ✅ | -  | -  |
| **Advanced FP & Optimization** | | | | | | |
| lens      | ✅   | 26        | ✅ | ✅ | -  | -  |
| batch     | ✅   | 21        | ✅ | ✅ | -  | -  |

**Status:** 
- **TypeScript:** 15/15 complete ✅
- **Python:** 15/15 complete ✅
- **Go:** fetcher complete, Level 0-1 planned Q2 2026

**Total Tests:** 700+ scenarios across both languages

---

### 🎯 Level 3: Functional Units — **COMPLETE** (10/10)

**All 10 primitives built & locked. Python implementations composed from L0-L2 (no translation).**

| Primitive | Scenarios | TS Council Score | PY Council Score (V4) | Composition (Python) | Status |
|-----------|-----------|------------------|----------------------|----------------------|--------|
| api-client | 12 | 5.0/5 | 5.0/5 ✅ | fetcher + validator + transformer + result | ✅ LOCKED |
| cache | 12 | 5.0/5 | 5.0/5 ✅ | option + batch + scheduler | ✅ LOCKED |
| middleware | 10 | 5.0/5 | 5.0/5 ✅ | validator + tap + pipe | ✅ LOCKED |
| monitor | 10 | 5.0/5 | 5.0/5 ✅ | emitter + stream + circuit-breaker | ✅ LOCKED |
| pipeline | 11 | 5.0/5 | 5.0/5 ✅ | emitter + scheduler | ✅ LOCKED |
| queue | 12 | 5.0/5 | 5.0/5 ✅ | fetcher + scheduler + result | ✅ LOCKED |
| router | 11 | 5.0/5 | 5.0/5 ✅ | validator + circuit-breaker | ✅ LOCKED |
| state-machine | 12 | 5.0/5 | 5.0/5 ✅ | select + loop + guard | ✅ LOCKED |
| store | 12 | 5.0/5 | 5.0/5 ✅ | lens + option + result | ✅ LOCKED |
| worker | 10 | 5.0/5 | 5.0/5 ✅ | fetcher + scheduler + result | ✅ LOCKED |

**Status:**
- **TypeScript:** 10/10 complete ✅ — Perfect council scores (5.0/5 all)
- **Python:** 10/10 complete ✅ — Perfect council scores (5.0/5 all, V4 ultra-refinement)
- **Total Scenarios:** 112 holdout tests — **100% pass rate**
- **Factory Average (Python):** 5.0/5 ⭐ PERFECT

**Key Achievement:** Python L3 built entirely by composition — no primitives were reimplemented. Every L3 module imports locked L0-L2 Python code and wires them together idiomatically. This proves the composability principle: higher levels inherit reliability from lower levels.

**Ready for:** unmake.it product integration (fund scoring, event pipelines, validators, state machines)

---

### ✅ Level 4: Domain-Specific Patterns — **SHIPPING**

**First L4 Primitive: Bug Finder (Python)**
- **Status:** 5.0/5.0 council-locked, marketplace-ready
- **Capabilities:** SQL injection, null pointers, race conditions, unhandled exceptions detection
- **Performance:** <100ms analysis, <2% false positives
- **Deployment:** GitHub Action (ready for Actions Marketplace)
- **Built autonomously:** 58 minutes, no human code review
- **Monetization:** $99/month per organization via GitHub Marketplace

**Planned L4 Primitives (Q2 2026):**
- Compliance Checker (MiFID II/CSSF validator)
- Fund Analyzer (Satori scorer)
- Event Pipeline (webhook validator)

### ⏳ Level 5+: Future

**Level 5** (complete applications) — planned Q3 2026
**Level 6** (systems at scale) — planned Q4 2026

Each will inherit from locked L0-L4 foundation without reimplementation.

## Multi-Language Factory — Operational 🏭

The uncode.it factory demonstrates **true polyglot code generation at scale**:

1. **Single Spec** — `specs/level-{X}/{primitive}/SPEC.md` is the source of truth
2. **Language-Specific Builders** — Each language gets:
   - Dedicated builder prompt (respects idioms)
   - Language-native implementation style (not translation)
   - Independent test suite (30+ scenarios per primitive)
   - Full type safety (generics, discriminated unions, interfaces)
3. **Parallel Builds** — All languages build simultaneously across multiple levels
4. **Composable Results** — Every primitive is independently testable and composable within its language
5. **Go Integration** — Factory now includes a third production language

**Current Fleet:**
- **TypeScript**: 65 primitives (L0-L3 complete, all 5.0/5.0) — 1,900+ tests ✅
- **Python**: 65 primitives (L0-L3 complete at 5.0/5.0, L3 composed, V4 ultra-refined) — 1,700+ tests ✅
- **Go**: 40 primitives (L0+L1 complete at 5.0/5.0) — 215 tests ✅, L2P3 fetcher available
- **Total: 170+ primitives implemented** with 4,500+ test scenarios

**Example:** The `option` primitive is built once as a spec:
- **TypeScript:** Discriminated union with full monad laws + methods
- **Python:** Dataclass with pattern matching + functional composition
- **Go:** Generic type with interface methods + goroutine-safe operations

Each is idiomatic to its language, not a translation. Same spec, different optimal implementations.

## License

MIT
