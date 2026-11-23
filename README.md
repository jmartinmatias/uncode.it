# uncode.it

*Strip code down to its universal essence.*

Universal behavioral primitives that produce optimized implementations in any programming language. From `identity(x) => x` to a self-evolving intelligence, through nine locked and tested layers.

## What Is This?

An AI-driven software factory that builds software from the absolute bottom up:

1. **Axioms (L0)** — 19 irreducible primitives (identity, constant, converge, compose, equals, hash...)
2. **Molecules (L1)** — 23 control flow primitives built from axioms (map, filter, retry, pipe...)
3. **Proteins (L2)** — 16 composition patterns built from molecules (result, option, stream, pool...)
4. **Cells (L3)** — 11 functional units built from proteins (api-client, router, state-machine...)
5. **Organs (L4)** — 8 system components built from cells (api-gateway, auth-system, event-bus...)
6. **Organisms (L5)** — 3 complete applications built from organs (web-service, cli-tool, agent)
7. **Factory (L6)** — 3 meta-primitives that build all other levels (factory, council, evolver)
8. **Ecosystem (L7)** — 3 ecosystem primitives for multi-factory coordination (federation, registry, genesis)
9. **Intelligence (L8)** — 3 meta-cognitive primitives that evolve the system itself (observer, discoverer, governor)

Every primitive is:
- **Specified** in language-agnostic pseudocode
- **Built** independently per language with native idioms
- **Evaluated** by a council of 5 specialist agents (correctness, performance, security, elegance, composability)
- **Tested** against holdout scenarios the builder never saw
- **Scored** 5.0/5.0 across all dimensions before locking
- **Implemented** in TypeScript, Python, and Go

## The Inheritance Chain

```
Level 0: Axioms (19)              identity, constant, converge, compose, curry, partial, flip,
                                   noop, not, and, or, equals, compare, clone, is-type, pair,
                                   nothing, apply, hash
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 1: Molecules (23)           if-then, pipe, guard, select, loop, retry, timeout, filter, map,
                                   reduce, merge, split, tap, fallback, race, join, memo, debounce,
                                   throttle, defer, try-catch, chain, signature
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 2: Proteins (16)            option, result, list, iterator, validator, transformer, matcher,
                                   fetcher, stream, emitter, circuit-breaker, scheduler, pool, lens, batch, record
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 3: Cells (11)               api-client, cache, middleware, monitor, pipeline, queue, router,
                                   state-machine, store, worker, gate
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 4: Organs (8)               api-gateway, auth-system, bug-detector, data-pipeline, event-bus,
                                   notification-system, task-engine, keeper
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 5: Organisms (3)            web-service, cli-tool, agent
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 6: Factory (3)              factory, council, evolver
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 7: Ecosystem (3)            federation, registry, genesis
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 8: Intelligence (3)         observer, discoverer, governor
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
```

The ouroboros: Level 6 composes all lower levels to *build* all lower levels. Level 7 goes horizontal: an ecosystem of cooperating factories.

Each level inherits from the one below. Never rewrites. Optimization at Level 0 cascades upward through everything.

## Factory Stats

| Metric | Value |
|--------|-------|
| **Unique primitives** | 89 |
| **Languages** | 6 (TypeScript, Python, Go, Reasoning; Rust and lunna at level 0, plus chain, signature, record and gate at levels 1 to 3) |
| **Total implementations** | 402 |
| **Total tests** | 6,300+ |
| **Test pass rate** | 100% |
| **Council score** | 5.0/5.0 all 256 scored primitives, all 5 dimensions |
| **Levels** | 11 (L-3 to L10) |

## Languages

One spec. Three idiomatic implementations. Each language on its own terms:

| Language | L0 | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | Total |
|----------|----|----|----|----|----|----|-----|-----|-----|-------|
| **TypeScript** | 19 | 23 | 16 | 11 | 8 | 3 | 3 | 3 | 3 | **89** |
| **Python** | 19 | 23 | 16 | 11 | 8 | 3 | 3 | 3 | 3 | **89** |
| **Go** | 19 | 23 | 16 | 11 | 8 | 3 | 3 | 3 | 3 | **89** |
| **Reasoning** | 19 | 23 | 16 | 11 | 8 | 3 | 3 | 3 | 3 | **89** |
| **Rust** | 19 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | **23** |
| **lunna** | 19 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | **23** |
| **Total** | 114 | 96 | 66 | 46 | 32 | 12 | 12 | 12 | 12 | **402** |

### Language-Native Patterns

- **TypeScript**: Discriminated unions, generics, async/await, typed event maps, strict mode
- **Python**: asyncio, context managers, dataclasses, Protocol types, `__all__` exports
- **Go**: Goroutines, channels, context.Context, functional options, `(T, error)` returns, generics 1.22+
- **Reasoning**: Behavioral specification language — pattern.md files express Given/Apply/Yield contracts, composition rules, failure modes, and antidotes in plain language. Serves as the universal spec layer that all code implementations must satisfy.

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

### Council Remediation (March 2026)

A full council remediation pass improved 150 implementations across all three languages to achieve 5.0/5.0 on every dimension. Key improvements:

- **TypeScript**: Input validation, `ReadonlyArray` parameters, `.length` preservation on curried functions, `Symbol`-keyed handlers, JSDoc on all exports, `readonly` interface fields
- **Python**: List comprehensions over manual loops, `@dataclass(frozen=True, slots=True)`, `__slots__` on all classes, `inspect.iscoroutinefunction`, iterative algorithms replacing recursive ones
- **Go**: `Predicate`/`Comparator` type aliases, generic typed variants, `container/list` O(1) LRU, `context.Context` support, functional options pattern, `sync.Once` for safe double-call prevention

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

## L7: The Ecosystem

Level 7 is the horizontal composition layer — from one factory to a network of cooperating factories:

| Primitive | Purpose | Composes |
|-----------|---------|----------|
| **federation** | Multi-factory coordinator: routes builds, cascades updates | L6 factory (×N), L5 agent, L4 event-bus, task-engine |
| **registry** | Semantic primitive marketplace: search, lineage, breaking changes | L5 web-service, L4 data-pipeline, L3 store, cache, L2 matcher |
| **genesis** | Factory-of-factories: domain spec → specialized factory | L6 factory + council + evolver, L5 agent, L4 task-engine |

The federation manages a pool of factories with capability-based routing. The registry tracks all locked primitives with composition graphs and semantic search. Genesis takes a domain spec, decomposes it into subsystems, maps to existing primitives, and spawns a new factory to fill the gaps.

## L8: Intelligence

Level 8 is where the system transcends automation and becomes autonomous — it evolves its own rules, discovers what it should build, and governs itself:

| Primitive | Purpose | Composes |
|-----------|---------|----------|
| **observer** | Meta-analysis engine: detects composition patterns, merge/deprecation candidates, quality trends, anomalies | L7 registry, L6 council, L4 data-pipeline, L3 monitor |
| **discoverer** | Autonomous gap analysis: identifies missing primitives, generates spec proposals, submits to council | L7 genesis + registry, L6 factory + council, L5 agent |
| **governor** | Meta-governance: evolves evaluation rules, resolves cross-ecosystem conflicts, detects cascade breakage | L7 federation, L6 evolver + council, L5 agent |

The key difference: L6 builds code, L7 coordinates builders, L8 **evolves the rules of building** and **discovers what to build next**.

## Repository Structure

```
specs/                          Universal truth (language-agnostic)
  level-{0-7}/{primitive}/      SPEC.md + SCENARIOS.md per primitive

implementations/                Idiomatic projections
  typescript/level-{0-7}/       TypeScript implementations
  python/level-{0-7}/           Python implementations
  go/level-{0-7}/               Go implementations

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
