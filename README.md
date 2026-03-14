# uncode.it

*Strip code down to its universal essence.*

Universal behavioral primitives that produce optimized implementations in any programming language. From `identity(x) => x` to a self-building factory, through seven locked and tested layers.

## What Is This?

An AI-driven software factory that builds software from the absolute bottom up:

1. **Axioms (L0)** — 19 irreducible primitives (identity, compose, curry, equals...)
2. **Molecules (L1)** — 21 control flow primitives built from axioms (map, filter, retry, pipe...)
3. **Proteins (L2)** — 15 composition patterns built from molecules (result, option, stream, pool...)
4. **Cells (L3)** — 10 functional units built from proteins (api-client, router, state-machine...)
5. **Organs (L4)** — 7 system components built from cells (api-gateway, auth-system, event-bus...)
6. **Organisms (L5)** — 3 complete applications built from organs (web-service, cli-tool, agent)
7. **Factory (L6)** — 3 meta-primitives that build all other levels (factory, council, evolver)

Every primitive is:
- **Specified** in language-agnostic pseudocode
- **Built** independently per language with native idioms
- **Evaluated** by a council of 5 specialist agents (correctness, performance, security, elegance, composability)
- **Tested** against holdout scenarios the builder never saw
- **Scored** 5.0/5.0 across all dimensions before locking
- **Implemented** in TypeScript, Python, and Go

## The Inheritance Chain

```
Level 0: Axioms (19)              identity, compose, curry, partial, flip, tap, memoize, noop,
                                   not, and, or, equals, compare, clone, is-type, pair, nothing,
                                   constant, apply
         |  5.0/5.0 LOCKED (TS + Python + Go)
Level 1: Molecules (21)           if-then, pipe, guard, select, loop, retry, timeout, filter, map,
                                   reduce, merge, split, tap, fallback, race, join, memo, debounce,
                                   throttle, defer, try-catch
         |  5.0/5.0 LOCKED (TS + Python + Go)
Level 2: Proteins (15)            option, result, list, iterator, validator, transformer, matcher,
                                   fetcher, stream, emitter, circuit-breaker, scheduler, pool, lens, batch
         |  5.0/5.0 LOCKED (TS + Python + Go)
Level 3: Cells (10)               api-client, cache, middleware, monitor, pipeline, queue, router,
                                   state-machine, store, worker
         |  5.0/5.0 LOCKED (TS + Python + Go)
Level 4: Organs (7)               api-gateway, auth-system, bug-detector, data-pipeline, event-bus,
                                   notification-system, task-engine
         |  5.0/5.0 LOCKED (TS + Python + Go)
Level 5: Organisms (3)            web-service, cli-tool, agent
         |  5.0/5.0 LOCKED (TS + Python + Go)
Level 6: Factory (3)              factory, council, evolver
         |  5.0/5.0 LOCKED (TS + Python + Go)
```

The ouroboros: Level 6 composes all lower levels to *build* all lower levels. The factory is itself a primitive.

Each level inherits from the one below. Never rewrites. Optimization at Level 0 cascades upward through everything.

## Factory Stats

| Metric | Value |
|--------|-------|
| **Unique primitives** | 78 |
| **Languages** | 3 (TypeScript, Python, Go) |
| **Total implementations** | 234 |
| **Total tests** | 3,600+ |
| **Test pass rate** | 100% |
| **Council score** | 5.0/5.0 all dimensions |
| **Levels** | 7 (L0-L6) |

## Languages

One spec. Three idiomatic implementations. Each language on its own terms:

| Language | L0 | L1 | L2 | L3 | L4 | L5 | L6 | Total |
|----------|----|----|----|----|----|----|-----|-------|
| **TypeScript** | 19 | 21 | 15 | 10 | 7 | 3 | 3 | **78** |
| **Python** | 19 | 21 | 15 | 10 | 7 | 3 | 3 | **78** |
| **Go** | 19 | 21 | 15 | 10 | 7 | 3 | 3 | **78** |
| **Total** | 57 | 63 | 45 | 30 | 21 | 9 | 9 | **234** |

### Language-Native Patterns

- **TypeScript**: Discriminated unions, generics, async/await, typed event maps, strict mode
- **Python**: asyncio, context managers, dataclasses, Protocol types, `__all__` exports
- **Go**: Goroutines, channels, context.Context, functional options, `(T, error)` returns, generics 1.22+

## The Council

Five independent specialist agents evaluate every piece of code:

| Agent | Lens | Question |
|-------|------|----------|
| Correctness | Does it work? | Edge cases, off-by-ones, error handling |
| Performance | Is it fast? | Time/space complexity, unnecessary allocations |
| Security | Is it safe? | Injection, DoS, trust boundaries, timing attacks |
| Elegance | Is it simple? | Readability, idioms, minimal surface area |
| Composability | Does it compose? | Pure functions, generic types, pipe-friendly |

All five must score 5.0/5.0. Language-specific council criteria ensure each language is evaluated on its own terms.

## Dark Factory Infrastructure

Six autonomous systems for unsupervised code production:

| Script | Purpose |
|--------|---------|
| `scripts/orchestrator.py` | DAG-based level progression with approval gates |
| `scripts/cross_verify.py` | Cross-language equivalence verification |
| `scripts/escalation.py` | Failure detection + GitHub issue creation |
| `scripts/metrics.py` | Unified metrics store + factory dashboard |
| `scripts/planner.py` | AI-driven spec generation from level context |
| `scripts/publish.py` | npm/PyPI/Go publishing artifact preparation |

Run the full factory: `python3 scripts/orchestrator.py build --auto`

## Running Tests

```bash
# TypeScript — all levels
for dir in implementations/typescript/level-*/*/; do npx tsx "$dir"*.test.ts; done

# Python — all levels
python3 -m pytest implementations/python/ -q

# Go — all levels
find implementations/go -name "go.mod" -execdir go test ./... \;

# Cross-language verification
python3 scripts/cross_verify.py --all
```

## L6: The Self-Building Factory

Level 6 is the ouroboros — three meta-primitives that build everything below:

| Primitive | Purpose | Composes |
|-----------|---------|----------|
| **factory** | Autonomous build runtime: spec → code → evaluate → lock | L5 agent, L4 task-engine, event-bus, data-pipeline |
| **council** | 5-agent evaluation engine as a composable primitive | L5 agent (×5 specialized lenses), L4 task-engine |
| **evolver** | Self-improvement via A/B testing build strategies | L5 agent, L4 data-pipeline, bug-detector |

The factory reads a spec, invokes a builder agent, evaluates the output via council, retries on failure, locks on success, and progresses to the next level. The evolver optimizes the factory's own strategies by running controlled experiments and selecting winners.

## Repository Structure

```
specs/                          Universal truth (language-agnostic)
  level-{0-5}/{primitive}/      SPEC.md + SCENARIOS.md per primitive

implementations/                Idiomatic projections
  typescript/level-{0-5}/       TypeScript implementations
  python/level-{0-5}/           Python implementations
  go/level-{0-5}/               Go implementations

council/                        Evaluation criteria
  {typescript,python,go}/       Language-specific council rules

scripts/                        Dark factory automation
  orchestrator.py               Build orchestration
  council_runner.py             Council evaluation via API
  cross_verify.py               Cross-language verification
  metrics.py                    Factory metrics + dashboard
  escalation.py                 Failure escalation
  planner.py                    Spec generation
  publish.py                    Publishing pipeline
```

## License

MIT
