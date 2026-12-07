# uncode.it

*Strip code down to its universal essence.*

Universal behavioral primitives that produce optimized implementations in any programming language. From `identity(x) => x` to a self-evolving intelligence, through eleven tested levels of code (L0 to L10), on three levels of foundations below them (maths, hardware, substrate).

## Where it stands (24 Nov 2026)

- **What you can use today:** 97 bricks in TypeScript, Python and Go. [Using the bricks from your own code](#using-the-bricks-from-your-own-code) says how, per language. Levels 0 and 1 in TypeScript and levels 0 to 5 in Python build into one installable file each. Nothing is on npm, PyPI or a Go proxy yet.
- **What is proved:** the rules of 97 bricks, in Lean, on small models written by hand from the specs: all 20 at level 0, 22 of 23 at level 1, all 16 at level 2, all 11 at level 3, all 8 at level 4 (keeper, task-engine, event-bus, auth-system, api-gateway, notification-system, data-pipeline, bug-detector) and all 5 at level 5 (toolbox, kept-machine, agent, cli-tool, web-service) and all 3 at level 6 (council, factory, evolver), and all 3 at level 7 (registry, federation, genesis), and all 3 at level 8 (observer, discoverer, governor; for the governor the part the three languages share), and all 3 at level 9 (philosopher, synthesizer, transcender), and all 3 at level 10 (mirror, empathy, narrative). 1406 theorems. The code is tested against those rules, not proved. [What "proved" means here](#what-proved-means-here) is exact about it.
- **What the review found:** 660 faults listed in `BUGS.md`: 307 failed the spec as it stood, 276 were choices where the spec was silent, 32 were wrong statements in the specs, 45 were missing parts. The owner's decisions of 30 Nov 2026 are applied (rows 491 to 502), and so are the fixes from the deeper review of 6 Dec 2026 (rows 503 to 532, release 0.1.1); level 8 was finished on 7 Dec 2026 (rows 533 to 550, not yet released); what still waits is listed in `CHANGELOG.md`. `scripts/check_readme_counts.py` holds this line to `BUGS.md`.
- **Who has used it:** the gate runs in one of the author's own projects, and under every tool call of a nolo agent. One outside user so far, an AI agent that had never seen the library, built `examples/errand-runner/` with it, and a second one built `examples/agent-harness/` from the installed Python package. Levels 5 to 10 have code and tests, no proofs, and no user.

## What Is This?

An AI-driven software factory that builds software from the absolute bottom up:

1. **Axioms (L0)** — 19 irreducible primitives (identity, constant, converge, compose, equals, hash...)
2. **Molecules (L1)** — 23 control flow primitives built from axioms (map, filter, retry, pipe...)
3. **Proteins (L2)** — 16 composition patterns built from molecules (result, option, stream, pool...)
4. **Cells (L3)** — 11 functional units built from proteins (api-client, router, state-machine...)
5. **Organs (L4)** — 8 system components built from cells (api-gateway, auth-system, event-bus...)
6. **Organisms (L5)** — 3 complete applications built from organs (web-service, cli-tool, agent), the toolbox (an agent's tools behind the gate) and the kept-machine (a workflow that survives a restart)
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
- **Implemented** in TypeScript, Python, Go and as a Reasoning pattern; level 0 and the bricks whose rules are proved also in Rust and lunna

## The Inheritance Chain

```
Level 0: Axioms (20; 20 proved)   identity, constant, converge, compose, curry, partial, flip,
                                   noop, not, and, or, equals, compare, clone, is-type, pair,
                                   nothing, apply, hash, valid-text
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 1: Molecules (23; 22 proved)     if-then, pipe, guard, select, loop, retry, timeout, filter, map,
                                   reduce, merge, split, tap, fallback, race, join, memo, debounce,
                                   throttle, defer, try-catch, chain, signature
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 2: Proteins (16; 16 proved) option, result, list, iterator, validator, transformer, matcher,
                                   fetcher, stream, emitter, circuit-breaker, scheduler, pool, lens, batch, record
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 3: Cells (11; 11 proved)     api-client, cache, middleware, monitor, pipeline, queue, router,
                                   state-machine, store, worker, gate
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 4: Organs (8; 8 proved)     api-gateway, auth-system, bug-detector, data-pipeline, event-bus,
                                   notification-system, task-engine, keeper
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 5: Organisms (5; 5 proved)  web-service, cli-tool, agent, toolbox, kept-machine
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 6: Factory (3; 3 proved)     factory, council, evolver
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 7: Ecosystem (3; 3 proved)  federation, registry, genesis
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 8: Intelligence (3; 3 proved) observer, discoverer, governor
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 9: Wisdom (3; 3 proved)     philosopher, synthesizer, transcender
         |  5.0/5.0 LOCKED (TS + Python + Go + Reasoning)
Level 10: Self and others (3; 3 proved) mirror, empathy, narrative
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
| **Unique primitives** | 98 |
| **Languages** | 6 (TypeScript, Python, Go, Reasoning; Rust and lunna at level 0, plus the proved bricks of levels 1 to 10) |
| **Total implementations** | 588 |
| **Total tests** | 6,300+ |
| **Test pass rate** | 100% |
| **Council score** | 5.0/5.0 on all 5 dimensions for the 364 entries in `council-scores/scores.json`. Not yet before the council: converge, hash, valid-text, chain, signature, record, gate, keeper, and the Rust and lunna versions |
| **Levels** | 14 (L-3 to L10): 11 with code (L0 to L10), 3 of foundations below |

## Languages

One spec. Up to six idiomatic implementations. Each language on its own terms:

| Language | L0 | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | L9 | L10 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **TypeScript** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Python** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Go** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Reasoning** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Rust** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **lunna** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Total** | 120 | 138 | 96 | 66 | 48 | 30 | 18 | 18 | 18 | 18 | 18 | **588** |

Rust and lunna hold level 0 and, above it, the bricks whose rules are proved in Lean, plus signature, which is not proved but checked against official test vectors: chain, signature, tap, memo, timeout, retry, fallback, try-catch, race, map, filter, reduce, pipe, select, split, merge, join, if-then, guard, loop, debounce, throttle and defer (level 1), record, result, option, validator, circuit-breaker, fetcher, pool, scheduler, batch, stream, emitter, iterator, list, lens, matcher and transformer (level 2, all 16) and gate, state-machine, queue, worker, cache, store, middleware, pipeline, router, monitor and api-client (level 3), task-engine, event-bus, auth-system, api-gateway, notification-system, data-pipeline and bug-detector (level 4, all 8 with the keeper's model) and the council, the factory and the evolver (level 6, all 3), and the registry, the federation and the genesis (level 7, all 3), and the observer and the governor's cascade check (level 8). At level 5 they hold the agent's guardrails, the cli-tool's command line and the web-service's lifecycle, and at levels 4 and 5 the models the rules of the keeper, the toolbox and the kept-machine are proved on, not those bricks themselves, which read and write a file. lunna has no clock and no side effects, so its timeout, retry and race are the decision rules only: which outcome comes out and how long the waits are, not the waiting or the racing.

### What "proved" means here

Words matter, so here is exactly what is and is not shown (written 24 Nov 2026, after an audit of our own claims).

- **Proved** means: Lean accepted a theorem about a small model of the brick. The model is written by hand from the spec. `proofs/lean` holds 1406 theorems; some are the rules themselves and some are helper steps towards them, so a brick has fewer rules than theorems.
- **The code is not proved.** No proof reads the TypeScript, Python, Go or Rust code. The code is *tested against the rules*: each rule has tests in every language, and lunna laws are run on generated cases. For the gate, the keeper's acting, the state machine, the kept machine, the queue as a machine, the worker, the cache, the store's history, the middleware, the pipeline, the router, the monitor, the api-client, the task engine, the event bus, the auth system, the api gateway, the notification system, the data pipeline, the bug detector, the agent's guardrails, the cli-tool's command line, the web service's lifecycle, the council's scoring, the factory's build loop, the evolver's decisions, the toolbox's whole call, and the keeper's clock and slips from other machines it goes one step further: their Lean definitions themselves are run on random cases beside the Python, TypeScript and Go code and beside the Rust and lunna models, and all five agree with them on every event (Rust and lunna are models of the rules, so handlers, files, clocks and the network are handed to them as values) (`scripts/gate_diff.py`, `keeper_diff.py`, `machine_diff.py`, `toolbox_diff.py`, `slips_diff.py`, `clock_diff.py`, `queue_diff.py`, `worker_diff.py`, `cache_diff.py`, `store_diff.py`, `middleware_diff.py`, `pipeline_diff.py`, `router_diff.py`, `monitor_diff.py`, `api_client_diff.py`, `task_engine_diff.py`, `event_bus_diff.py`, `auth_diff.py`, `gateway_diff.py`, `notification_diff.py`, `data_pipeline_diff.py`, `bug_detector_diff.py`, `agent_diff.py`, `cli_diff.py`, `web_service_diff.py`, `council_diff.py`, `factory_diff.py`, `evolver_diff.py`, in the test suite).
- **Time, threads and clocks are outside the models.** For timeout, retry, race, debounce, throttle, defer and circuit-breaker the proof is about a machine where time is a number. The Rust and lunna versions of debounce, throttle, defer and circuit-breaker are that machine, not a working timer.
- **A brick counts as proved** when the rules added to its spec each have a theorem. Known gaps are listed in `proofs/lean/README.md`. Signature is not proved; it is checked against official test vectors.
- **Most levels' proofs stand alone.** The exceptions so far: fetcher and scheduler (level 2) are proved from level 1 theorems (retry and timeout; defer), one batch theorem ties its result to the result brick's `all`, matcher is proved from the level 1 select theorems, two transformer theorems are taken from the batch and iterator bricks, and ten level 1 bricks are proved to be level 0 bricks combined. Queue and worker (level 3) take their bounds on attempts from the level 1 retry theorems. The trust column is joined: nine level 3 theorems derive properties of the gate from the bricks below it. From the chain (level 1): whoever holds the head of a gate log holds its whole history, so a log that verifies against that head and shows an action as done proves the action was approved. With signatures: every approver of a done action signed their own approval. From the record (level 2): the same holds of a dated log kept in time order. Two things are assumed and cannot be proved here: a seal that never collides (SHA-256) and a signature nobody can forge (Ed25519). Signature itself is still checked against test vectors, not proved.
- **The proofs are a Lean library of their own**, `proofs/lean` (`Uncode`, no dependencies). `proofs/lean/LIBRARY.md` says how to import it and lists every definition and theorem.
- **The proofs are built on every push** (`scripts/test_all.sh lean`): a skipped proof, an added axiom, a theorem that rests on anything but Lean's three standard axioms, or a count or index in the documents that differs from the files fails the run.
- **What found the bugs** was a careful second review of each brick, done while writing its rules. Whether the same review without Lean would have found them has not been tested. `BUGS.md` lists every one, and says which failed the spec as it stood and which were our own choices. 140 of the 199 were found by reading the code, not by a rule or a test; `BUGS.md` sorts those by what could have caught them: 44 could have been a rule of the model, 70 are traps of one language, 16 are a spec contradicting itself, 8 are missing parts, 2 are the outside world.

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
# Each language group runs its static check first: tsc (types), ruff (pyflakes), gofmt and go vet, clippy.
# Go tests run under the race detector; Python's turn a coroutine never awaited or a file left open into a failure.
npm test

# One or two languages only
scripts/test_all.sh python go

# Python needs: pip install pytest pytest-asyncio ruff. TypeScript needs: npm ci.

# Compare what the languages answer on the same inputs
python3 scripts/cross_verify.py --all
```

## Lean, but for agents

Where this is going: an agent may propose any action; a small checker that trusts nobody decides. `LEAN-FOR-AGENTS.md` has the idea, the steps and how to tell when each is done. Step 1 exists: `verify/verify.sh <log.json> <rules.json> --head <stamp>` re-checks any gate log with three independent programs that must agree (`verify/README.md` says exactly what "verified" means).

## Using the bricks from your own code

Nothing is published to a package registry yet, so in every language you start from a checkout of this repository. `bash examples/from-each-language/run.sh` does exactly what this section says, from a folder outside the checkout, in each language that is installed; it was last run with all five passing. It is not part of the automatic tests.

| Language | How you get a brick today | What is in the way |
|---|---|---|
| TypeScript | levels 0 and 1 as one package file; any level by path | no package above level 1 |
| Python | levels 0 to 5 as one package file; any level with the loader `bricks.py` | not on PyPI; never put a level folder on the path |
| Go | `require` and `replace` to the brick's folder | every brick it builds on needs its own `replace` |
| Rust | a path dependency on the level's crate | holds only the bricks whose rules are proved |
| lunna | `use <brick>` in a file of your own, or one expression against a brick's file | it holds the rules only: no files, no clock |
| nolo | run a `.nolo` file with the runner | a language of its own, for agents; see `specs/nolo/` |
| Reasoning | read the brick's `pattern.md` | it is prose for a person or a model, not code |

The specs use neutral names (`maxRetries`, `deadLetter()`); each language uses its own (`max_retries` in Python, `MaxRetries` in Go). The real names are in the brick's source and its tests.

### From TypeScript

Levels 0 and 1 build into one package, `@uncode/core`, with one entry per brick:

```bash
python3 scripts/build_packages.py --verify
```

This writes `packages/typescript/core/uncode-core-0.1.1.tgz`, installs it in an empty folder and runs the 42 bricks' own tests against the installed copy. It is not on npm yet; until it is, install the file: `npm install ./uncode-core-0.1.1.tgz`.

```ts
import { compose } from '@uncode/core/compose';
import { pipe } from '@uncode/core/pipe';
```

Levels 2 and up are not in a package. Import the brick by its path and run with `npx tsx`. Every brick is `level-N/<name>/index`:

```ts
import { queue } from '<checkout>/implementations/typescript/level-3/queue/index';
```

### From Python

Levels 0 to 5 build into one package, `uncode`, with one module per brick:

```bash
python3 scripts/build_python_package.py --verify
pip install packages/python/uncode-0.1.1-py3-none-any.whl
```

```python
from uncode.queue import queue
from uncode.worker import worker
from uncode import keeper
```

The build installs the file in a new environment and, from an empty folder, imports all 83 bricks, runs a small program with keeper, worker, queue and retry, runs `examples/agent-harness/` and `examples/release-bot/`, and runs the bricks' own tests against the installed copy (2,627 tests of 78 bricks; keeper's, toolbox's and kept-machine's are not run there because they read fixture files from the checkout). It is not on PyPI; that needs an account and is the owner's call. A dash in a brick's name is an underscore in its module (`uncode.state_machine`, `uncode.circuit_breaker`), and three bricks are named after Python keywords, so their modules end in an underscore: `uncode.not_`, `uncode.and_`, `uncode.or_`.

Bricks that can refuse or fail hand back a result, `Ok(value)` or `Err(error)`. Test it with `is_ok` and `is_err` from `uncode.result`, or simply `if result:` (an `Ok` is a yes whatever it holds, an `Err` is a no), and read `.value` or `.error`.

Without installing, or for a level above 5, use the loader from a checkout:

```python
import sys
sys.path.insert(0, "<checkout>/implementations/python")   # this folder, never a level folder
from bricks import brick

keeper = brick(4, "keeper")
worker = brick(3, "worker")
retry = brick(1, "retry")
```

- **Never put a `level-N` folder on `sys.path`.** Level 3 holds a brick named `queue`; with it on the path the standard library's `queue` is gone, and thread pools and `asyncio.to_thread` fail. `bricks.py` loads each brick under a private name instead.
- **Each brick's real names are in its docstring:** `help(brick(3, "queue"))`. Options are dataclasses.
- **From a read-only checkout** run Python with `-B`, or it writes `__pycache__` folders into the checkout.

### From Go

Every brick is its own module. In your `go.mod`, require it and point it at its folder:

```
require github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper v0.0.0

replace (
	github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper => <checkout>/implementations/go/level-4/keeper
	github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate => <checkout>/implementations/go/level-3/gate
	github.com/jmartinmatias/uncode.it/implementations/go/level-2/record => <checkout>/implementations/go/level-2/record
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain => <checkout>/implementations/go/level-1/chain
	github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature => <checkout>/implementations/go/level-1/signature
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash => <checkout>/implementations/go/level-0/hash
)
```

- **A brick that builds on others needs a `replace` for each of them too.** Go does not read the `replace` lines of a module you depend on. The list is the `replace` lines of the brick's own `go.mod`, and of the bricks those name. Most bricks build on nothing and need one line.
- **A module's name is its path in the repository:** `github.com/jmartinmatias/uncode.it/implementations/go/level-N/<name>`.
- Then `GOFLAGS=-mod=mod go run .` once, so Go writes the indirect requirements.

### From Rust

One crate per level, with one module per brick. Rust holds level 0 and the bricks whose rules are proved; at level 4 it holds the keeper's models, not the keeper, and the task engine's, event bus's, auth system's and api gateway's models.

```toml
[dependencies]
uncode-level1 = { path = "<checkout>/implementations/rust/level-1" }
uncode-level3 = { path = "<checkout>/implementations/rust/level-3" }
```

```rust
use uncode_level1::retry::{retry_with_sleep, Options};
use uncode_level3::worker::{Event, Worker};
```

### From lunna

lunna has no files, no clock and no side effects: it holds each brick's rule, with its laws. Ask one expression against a brick's file:

```bash
python3 implementations/lunna/lunna.py eval 'retry_run(5, always, [failure("a"), success(2)]).attempts' \
    --use implementations/lunna/level-1/retry.lunna
```

A file of your own, anywhere, can say `use retry` and then test its own laws: a name not found beside the file is looked for among the bricks.

```bash
python3 <checkout>/implementations/lunna/lunna.py test mine.lunna
```

`implementations/lunna/AGENTS.md` is the whole language on one page.

### From nolo, and the reasoning patterns

nolo is a small language for agents whose every tool call goes through the gate: `python3 implementations/nolo/nolo.py test implementations/nolo/examples/median.nolo`; `specs/nolo/` describes it. The "Reasoning" column of the table above is not code: each brick has `implementations/reasoning/level-N/<name>/pattern.md`, the same idea written for a person or a model to think with.

### Three whole programs

`examples/errand-runner/` is a whole small program built this way, in Python: requests dropped in a folder, an approval signed with a key, work run two at a time, and every effect on the outside world done at most once across restarts. It was written by the library's first outside user, and `examples/errand-runner/README.md` lists what that user had to find out the hard way.

`examples/agent-harness/` is the second, written against the installed Python package: a supervised agent whose every tool call goes through the gate, with a state machine for its workflow, two calls at a time, and a restart that repeats nothing. Its README lists what an agent harness still has to write itself. That list is what two level 5 bricks were then written to do: the toolbox (`uncode.toolbox`: one request per key, the whole story of each call, "run everything allowed, two at a time") and the kept-machine (`uncode.kept_machine`: the workflow's state machine recorded in the same log, so a restart finds it where it was). The harness is now written on both, with 36% less code talking to the bricks.

`examples/release-bot/` is the third: a bot that ships a version (checks, version, a publish that needs a signed approval, an announcement), whose test kills it at random moments and runs two bots on one log. Its outside user's report led to tools that are safe to repeat after a kill (`repeatable`), tools bound to a stage of the workflow (`only_if`, with the kept-machine's `only_in`), a tool's outcome moving the workflow once (`send_outcome`), a safe start (`keeper.open_log`) and locks that say who left them (`keeper.clear_dead_lock`). On the rewritten bot, releases that ended failed under random kills went from 15 of 40 to 2, and both were kills inside the publish itself, where a person must look.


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
| **discoverer** | Finds pairs of primitives often composed together with no primitive dedicated to them, makes one proposal for each, and has a council decide | L8 observer, L7 registry, L6 council |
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
  rust/, lunna/                 level 0 and the bricks whose rules are proved (levels 1 to 4)
  nolo/                         the agent language
  python/bricks.py              loads a Python brick from a checkout

proofs/lean/                    the Lean library: Uncode/Level{Neg3,0,1,2,3,4}.lean, LIBRARY.md
examples/                       errand-runner and agent-harness (whole programs), from-each-language (one brick per language)
packages/                       generated: the TypeScript and Python package files (not committed)
verify/                         three independent checkers of a gate log
BUGS.md                         every fault found, with its class and how it was found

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
  test_all.sh                   every test, by group
  build_packages.py             the TypeScript package, built and tried in an empty folder
  build_python_package.py       the Python package, the same
```

## License

MIT
