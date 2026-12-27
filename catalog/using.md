# Using the bricks from your own code

You have read enough to want to try one brick in a program of your own. The first thing you will
reach for is `npm install` or `pip install`, and it will not work. Nothing is published to a package registry yet, so in every language you start from a checkout of this repository.

That is less painful than it sounds, and you do not have to take this page's word for it. `bash examples/from-each-language/run.sh` does exactly what this section says, from a folder outside the checkout, in each language that is installed; the test suite runs each language's part of it with that language's group.

| Language | How you get a brick today | What is in the way |
|---|---|---|
| TypeScript | levels 0 and 1 as one package file; any level by path | no package above level 1 |
| Python | levels 0 to 5 as one package file; any level with the loader `bricks.py` | not on PyPI; never put a level folder on the path |
| Go | `require` and `replace` to the brick's folder | every brick it builds on needs its own `replace` |
| Rust | a path dependency on the level's crate | holds all 98 bricks; those that touch files, clocks or the network are models of their rules |
| lunna | `use <brick>` in a file of your own, or one expression against a brick's file | it holds the rules only: no files, no clock |
| nolo | run a `.nolo` file with the runner | a language of its own, for agents; see `specs/nolo/` |
| Reasoning | read the brick's `pattern.md` | it is prose for a person or a model, not code |

One thing to know before you search for a name. The specs use neutral names (`maxRetries`, `deadLetter()`); each language uses its own (`max_retries` in Python, `MaxRetries` in Go). The real names are in the brick's source and its tests.

## From TypeScript

Levels 0 and 1 build into one package, `@uncode/core`, with one entry per brick:

```bash
python3 scripts/build_packages.py --verify
```

This writes `packages/typescript/core/uncode-core-0.1.1.tgz`, installs it in an empty folder and runs the 43 bricks' own tests against the installed copy. It is not on npm yet; until it is, install the file: `npm install ./uncode-core-0.1.1.tgz`.

```ts
import { compose } from '@uncode/core/compose';
import { pipe } from '@uncode/core/pipe';
```

Levels 2 and up are not in a package. Import the brick by its path and run with `npx tsx`. Every brick is `level-N/<name>/index`:

```ts
import { queue } from '<checkout>/implementations/typescript/level-3/queue/index';
```

## From Python

Python has the largest package. Levels 0 to 5 build into one package, `uncode`, with one module per brick:

```bash
python3 scripts/build_python_package.py            # seconds; --verify adds what is described below, takes minutes and needs pytest and pytest-asyncio
pip install packages/python/uncode-0.2.0rc1-py3-none-any.whl
```

```python
from uncode.queue import queue
from uncode.worker import worker
from uncode import keeper
```

With `--verify` the build installs the file in a new environment and, from an empty folder, imports all 83 bricks, runs a small program with keeper, worker, queue and retry, runs `examples/agent-harness/` and `examples/release-bot/`, and runs the bricks' own tests against the installed copy (2,937 tests of 80 bricks; keeper's, toolbox's and kept-machine's are not run there because they read fixture files from the checkout). It is not on PyPI; that needs an account and is the owner's call. A dash in a brick's name is an underscore in its module (`uncode.state_machine`, `uncode.circuit_breaker`), and three bricks are named after Python keywords, so their modules end in an underscore: `uncode.not_`, `uncode.and_`, `uncode.or_`.

Bricks that can refuse or fail hand back a result, `Ok(value)` or `Err(error)`. Test it with `is_ok` and `is_err` from `uncode.result`, or simply `if result:` (an `Ok` is a yes whatever it holds, an `Err` is a no), and read `.value` or `.error`.

The keeper is also a command. This is how a person sees what waits, approves it and checks the log, without writing a program:

```bash
python -m uncode.keeper log.json rules.json pending
python -m uncode.keeper log.json rules.json approve <request id> --as person:ana --key ana.key
python -m uncode.keeper log.json rules.json audit
```

`rules.json` is the rules table written as JSON. `python -m uncode.keeper` alone lists every command, `keygen` among them, which makes the key.

Without installing, or for a level above 5, use the loader from a checkout:

```python
import sys
sys.path.insert(0, "<checkout>/implementations/python")   # this folder, never a level folder
from bricks import brick

keeper = brick(4, "keeper")
worker = brick(3, "worker")
retry = brick(1, "retry")
```

That comment in the second line is there for a reason, and it is the first of four things worth knowing:

- **Never put a `level-N` folder on `sys.path`.** Level 3 holds a brick named `queue`; with it on the path the standard library's `queue` is gone, and thread pools and `asyncio.to_thread` fail. `bricks.py` loads each brick under a private name instead.
- **Each brick's real names are in its docstring:** `help(brick(3, "queue"))`. Options are dataclasses.
- **Five bricks count in seconds in Python only:** circuit-breaker (`timeout`, `failure_timeout`), fetcher (`timeout`, `total_timeout`, `base_delay`, `max_delay`), pool (`timeout`, `max_idle_time`), pipeline (`timeout` of a stage) and event-bus (`timeout` of `request`). TypeScript takes milliseconds under the same name, and so do the specs. Most other times name their unit (`delay_ms`, `ttl_ms`, `timeout_ms`, `session_ttl_s`).
- **From a read-only checkout** run Python with `-B`, or it writes `__pycache__` folders into the checkout.

## From Go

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
	github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext => <checkout>/implementations/go/level-0/valid-text
)
```

Seven `replace` lines for one brick looks like a lot. Here is why the keeper needs them:

- **A brick that builds on others needs a `replace` for each of them too.** Go does not read the `replace` lines of a module you depend on. The list is the `replace` lines of the brick's own `go.mod`, and of the bricks those name. Most bricks build on nothing and need one line.
- **When a line is missing,** Go looks for the module on the network and stops with "unknown revision" and the module's name. That name is the line to add.
- **A module's name is its path in the repository:** `github.com/jmartinmatias/uncode.it/implementations/go/level-N/<name>`. Two names differ from their folder: `level-0/validtext` is in `valid-text`, and `level-0/istype` is in `is-type`.
- **For the toolbox,** `require` `level-5/toolbox` and add its own `replace` line to the seven. The kept-machine also needs one for `level-3/state-machine`.
- Then `GOFLAGS=-mod=mod go run .` once, so Go writes the indirect requirements.

## From Rust

One crate per level, with one module per brick. Rust holds all 98 bricks. Those that touch files, clocks or the network are models of their rules: at level 4, for example, it holds the keeper's models, not the keeper.

```toml
[dependencies]
uncode-level1 = { path = "<checkout>/implementations/rust/level-1" }
uncode-level3 = { path = "<checkout>/implementations/rust/level-3" }
```

```rust
use uncode_level1::retry::{retry_with_sleep, Options};
use uncode_level3::worker::{Event, Worker};
```

## From lunna

lunna has no files, no clock and no side effects: it holds each brick's rule, with its laws. So you do not call a lunna brick so much as ask it a question. Ask one expression against a brick's file:

```bash
python3 implementations/lunna/lunna.py eval 'retry_run(5, always, [failure("a"), success(2)]).attempts' \
    --use implementations/lunna/level-1/retry.lunna
```

A file of your own, anywhere, can say `use retry` and then test its own laws: a name not found beside the file is looked for among the bricks.

```bash
python3 <checkout>/implementations/lunna/lunna.py test mine.lunna
```

`implementations/lunna/AGENTS.md` is the whole language on one page.

## From nolo, and the reasoning patterns

nolo is a small language for agents whose every tool call goes through the gate: `python3 implementations/nolo/nolo.py test implementations/nolo/examples/median.nolo`; `specs/nolo/` describes it. The "Reasoning" column of the table above is not code: each brick has `implementations/reasoning/level-N/<name>/pattern.md`, the same idea written for a person or a model to think with.

## The smallest whole program

`bash examples/first-payment/run.sh` does one job from the first question to the check by someone else, with an agent of 30 to 50 lines in Python, in TypeScript and in Go. Copy the one in your language; its `go/go.mod` has every `replace` line the toolbox needs.

## Three whole programs

An import line tells you a brick loads. It does not tell you what it is like to build something on it. For that there are three programs, each written by an outside user who then listed what was missing.

`examples/errand-runner/` is a whole small program built this way, in Python: requests dropped in a folder, an approval signed with a key, work run two at a time, and no request acted on a second time after a restart. It was written by the library's first outside user, and `examples/errand-runner/README.md` lists what that user had to find out the hard way.

`examples/agent-harness/` is the second, written against the installed Python package: a supervised agent whose every tool call goes through the gate, with a state machine for its workflow, two calls at a time, and a restart that repeats nothing. Its README lists what an agent harness still has to write itself. That list is what two level 5 bricks were then written to do: the toolbox (`uncode.toolbox`: one request per key, the whole story of each call, "run everything allowed, two at a time") and the kept-machine (`uncode.kept_machine`: the workflow's state machine recorded in the same log, so a restart finds it where it was). The harness is now written on both, with 36% less code talking to the bricks.

`examples/release-bot/` is the third: a bot that ships a version (checks, version, a publish that needs a signed approval, an announcement), whose test kills it at random moments and runs two bots on one log. Its outside user's report led to tools that are safe to repeat after a kill (`repeatable`), tools bound to a stage of the workflow (`only_if`, with the kept-machine's `only_in`), a tool's outcome moving the workflow once (`send_outcome`), a safe start (`keeper.open_log`) and locks that say who left them (`keeper.clear_dead_lock`). On the rewritten bot, releases that ended failed under random kills went from 15 of 40 to 2, and both were kills inside the publish itself, where a person must look.
