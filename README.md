# uncode.it

*Strip code down to its universal essence.*

Universal behavioral primitives that produce optimized implementations in any programming language. From `identity(x) => x` to a self-evolving intelligence, through eleven tested levels of code (L0 to L10), on three levels of foundations below them (maths, hardware, substrate).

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
10. **Wisdom (L9)** — 3 primitives that question and extend the model (philosopher, synthesizer, transcender)
11. **Self and others (L10)** — 3 primitives that model the system, its users and its story (mirror, empathy, narrative)

Below level 0 there is no library code, only what the code stands on: **L-3 maths** (Lean proofs in `proofs/lean`), **L-2 hardware** (notes) and **L-1 substrate** (the contracts with the runtime: clock, hashing, signatures, effects, each with a probe test per language). `specs/LEVELS.md` describes them.

Every primitive is:
- **Specified** in language-agnostic pseudocode
- **Built** independently per language with native idioms
- **Evaluated** by a council of 5 specialist agents (correctness, performance, security, elegance, composability)
- **Tested** against holdout scenarios the builder never saw
- **Scored** 5.0/5.0 across all dimensions before locking
- **Implemented** in TypeScript, Python, Go and as a Reasoning pattern; level 0 and the trust bricks also in Rust and lunna

## The Inheritance Chain

```
Level 0: Axioms (19)              identity, constant, converge, compose, curry, partial, flip,
                                   noop, not, and, or, equals, compare, clone, is-type, pair,
                                   nothing, apply, hash
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 1: Molecules (23; 22 proved)     if-then, pipe, guard, select, loop, retry, timeout, filter, map,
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
Level 9: Wisdom (3)               philosopher, synthesizer, transcender
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 10: Self and others (3)     mirror, empathy, narrative
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
```

The ouroboros: Level 6 composes all lower levels to *build* all lower levels. Level 7 goes horizontal: an ecosystem of cooperating factories.

**What "inherits" means today, measured on 24 Nov 2026.** Each level *may* use the one below. That is the aim; it is not yet how most of it is built.
- **In the code**, a level 1 brick rarely uses level 0: in TypeScript 2 of 24 level 1 folders import anything from level 0, and both import only `hash` (chain and signature). Python and Go are the same. Retry, timeout, map, debounce and the rest are written from scratch in each language. So a change at level 0 does not cascade through level 1 today.
- **In the proofs**, ten level 1 bricks are now *proved* to be level 0 bricks combined: tap (converge, pair, identity), pipe (composeAll, compose), map (identity, compose), filter (and, not), select (constant), split (converge), join (apply), if-then (not, and, or), guard (andAll) and loop (composeAll). The other level 1 bricks stand alone, and nothing is gained by forcing them onto level 0.
- **Where composition is real it is shown**: `proofs/lean/library.json` lists every link between bricks as Lean reports it, and the library page draws them.

## Factory Stats

| Metric | Value |
|--------|-------|
| **Unique primitives** | 95 |
| **Languages** | 6 (TypeScript, Python, Go, Reasoning; Rust and lunna at level 0, plus the proved bricks of levels 1 to 3) |
| **Total implementations** | 506 |
| **Total tests** | 6,300+ |
| **Test pass rate** | 100% |
| **Council score** | 5.0/5.0 on all 5 dimensions for the 364 entries in `council-scores/scores.json`. Not yet before the council: converge, hash, chain, signature, record, gate, keeper, and the Rust and lunna versions |
| **Levels** | 14 (L-3 to L10): 11 with code (L0 to L10), 3 of foundations below |

## Languages

One spec. Up to six idiomatic implementations. Each language on its own terms:

| Language | L0 | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | L9 | L10 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **TypeScript** | 19 | 23 | 16 | 11 | 8 | 3 | 3 | 3 | 3 | 3 | 3 | **95** |
| **Python** | 19 | 23 | 16 | 11 | 8 | 3 | 3 | 3 | 3 | 3 | 3 | **95** |
| **Go** | 19 | 23 | 16 | 11 | 8 | 3 | 3 | 3 | 3 | 3 | 3 | **95** |
| **Reasoning** | 19 | 23 | 16 | 11 | 8 | 3 | 3 | 3 | 3 | 3 | 3 | **95** |
| **Rust** | 19 | 23 | 16 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | **63** |
| **lunna** | 19 | 23 | 16 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | **63** |
| **Total** | 114 | 138 | 96 | 52 | 34 | 12 | 12 | 12 | 12 | 12 | 12 | **506** |

Rust and lunna hold level 0 and, above it, the bricks whose rules are proved in Lean, plus signature, which is not proved but checked against official test vectors: chain, signature, tap, memo, timeout, retry, fallback, try-catch, race, map, filter, reduce, pipe, select, split, merge, join, if-then, guard, loop, debounce, throttle and defer (level 1), record, result, option, validator, circuit-breaker, fetcher, pool, scheduler, batch, stream, emitter, iterator, list, lens, matcher and transformer (level 2, all 16) and gate, state-machine, queue and worker (level 3). At level 4 they hold the models the keeper's rules are proved on, not the keeper itself, which reads and writes a file. lunna has no clock and no side effects, so its timeout, retry and race are the decision rules only: which outcome comes out and how long the waits are, not the waiting or the racing.

### What "proved" means here

Words matter, so here is exactly what is and is not shown (written 24 Nov 2026, after an audit of our own claims).

- **Proved** means: Lean accepted a theorem about a small model of the brick. The model is written by hand from the spec. `proofs/lean` holds 705 theorems; some are the rules themselves and some are helper steps towards them, so a brick has fewer rules than theorems.
- **The code is not proved.** No proof reads the TypeScript, Python, Go or Rust code. The code is *tested against the rules*: each rule has tests in every language, and lunna laws are run on generated cases.
- **Time, threads and clocks are outside the models.** For timeout, retry, race, debounce, throttle, defer and circuit-breaker the proof is about a machine where time is a number. The Rust and lunna versions of debounce, throttle, defer and circuit-breaker are that machine, not a working timer.
- **A brick counts as proved** when the rules added to its spec each have a theorem. Known gaps are listed in `proofs/lean/README.md`. Signature is not proved; it is checked against official test vectors.
- **Most levels' proofs stand alone.** The exceptions so far: fetcher and scheduler (level 2) are proved from level 1 theorems (retry and timeout; defer), one batch theorem ties its result to the result brick's `all`, matcher is proved from the level 1 select theorems, two transformer theorems are taken from the batch and iterator bricks, and ten level 1 bricks are proved to be level 0 bricks combined. The trust column is joined: nine level 3 theorems derive properties of the gate from the bricks below it. From the chain (level 1): whoever holds the head of a gate log holds its whole history, so a log that verifies against that head and shows an action as done proves the action was approved. With signatures: every approver of a done action signed their own approval. From the record (level 2): the same holds of a dated log kept in time order. Two things are assumed and cannot be proved here: a seal that never collides (SHA-256) and a signature nobody can forge (Ed25519). Signature itself is still checked against test vectors, not proved.
- **The proofs are a Lean library of their own**, `proofs/lean` (`Uncode`, no dependencies). `proofs/lean/LIBRARY.md` says how to import it and lists every definition and theorem.
- **The proofs are built on every push** (`scripts/test_all.sh lean`): a skipped proof, an added axiom, a theorem that rests on anything but Lean's three standard axioms, or a count or index in the documents that differs from the files fails the run.
- **What found the bugs** was a careful second review of each brick, done while writing its rules. Whether the same review without Lean would have found them has not been tested. `BUGS.md` lists every one, and says which failed the spec as it stood and which were our own choices.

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
# Everything: TypeScript, Python, Go, Rust, lunna, nolo, the README count check and the Lean proofs.
# A language whose toolchain is not installed is skipped and listed as SKIP.
npm test

# One or two languages only
scripts/test_all.sh python go

# Python needs: pip install pytest pytest-asyncio. TypeScript needs: npm ci.
```

## Lean, but for agents

Where this is going: an agent may propose any action; a small checker that trusts nobody decides. `LEAN-FOR-AGENTS.md` has the idea, the steps and how to tell when each is done. Step 1 exists: `verify/verify.sh <log.json> <rules.json> --head <stamp>` re-checks any gate log with three independent programs that must agree (`verify/README.md` says exactly what "verified" means).

## Using the bricks from your own code

Levels 0 and 1 in TypeScript build into one package, `@uncode/core`, with one entry per brick:

```bash
python3 scripts/build_packages.py --verify
```

This writes `packages/typescript/core/uncode-core-0.0.1.tgz`, installs it in an empty folder and runs the 42 bricks' own tests against the installed copy. It is not on npm yet; until it is, install the file: `npm install ./uncode-core-0.0.1.tgz`.

```ts
import { compose } from '@uncode/core/compose';
import { pipe } from '@uncode/core/pipe';
```

### From Python

There is no Python package yet. Until there is, use the bricks in place, from a checkout:

```python
import sys
sys.path.insert(0, "<checkout>/implementations/python")   # this folder, never a level folder
from bricks import brick

keeper = brick(4, "keeper")
worker = brick(3, "worker")
retry = brick(1, "retry")
```

- **Never put a `level-N` folder on `sys.path`.** Level 3 holds a brick named `queue`; with it on the path the standard library's `queue` is gone, and thread pools and `asyncio.to_thread` fail. `bricks.py` loads each brick under a private name instead.
- **The specs use neutral names; Python uses its own.** `maxRetries` is `max_retries`, `deadLetter()` is `dead_letter()`, options are dataclasses. Each brick's real names are in its docstring: `help(brick(3, "queue"))`.
- **From a read-only checkout** run Python with `-B`, or it writes `__pycache__` folders into the checkout.

`examples/errand-runner/` is a whole small program built this way: requests dropped in a folder, an approval signed with a key, work run two at a time, and every effect on the outside world done at most once across restarts. It was written by the library's first outside user, and `examples/errand-runner/README.md` lists what that user had to find out the hard way.

```bash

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
  level-{0-10}/{primitive}/     SPEC.md + SCENARIOS.md per primitive
  level-neg1/, level-neg3/      the substrate contracts and the maths map

implementations/                Idiomatic projections
  typescript/level-{0-10}/      TypeScript implementations
  python/level-{0-10}/          Python implementations
  go/level-{0-10}/              Go implementations
  reasoning/level-{0-10}/       Reasoning patterns
  rust/, lunna/                 level 0 and the trust bricks (chain, signature, record, gate)
  nolo/                         the agent language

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
