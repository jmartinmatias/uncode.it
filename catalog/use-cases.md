# Use cases for agentic systems

Suppose you have a program that acts on its own: an agent that calls tools, a bot that ships a
release, a worker that runs jobs. Sooner or later someone asks what it did while nobody was
looking, and "it passed its tests" is not an answer. This page is about what the bricks give you
today for that question.

The cases are ordered by value for the effort, with the order to adopt them in at the end. Each
case says what you get, what is proved, what is only tested, and where it stops. That last part is
not small print. It is the part you will want before you depend on anything.

The strongest part of the library is one column of nine bricks, the audit trail: hash, valid-text,
chain, signature, record, gate, keeper, toolbox, kept-machine. Cases 1 to 3 are that column. It is
the part with outside users, the most review, and the most rules.

## 1. Every tool call goes through a gate

**The problem.** An agent decides to run a tool. Nothing between the decision and the effect checks
whether it was allowed, whether someone approved it, or whether it already ran.

**What you use.** [toolbox](bricks/097-toolbox.md) on a [keeper](bricks/095-keeper.md) log, which
holds a [gate](bricks/094-gate.md).

**What you get.**
- A tool runs only when its rule allows it. A rule can demand an approval from someone other than the asker.
- By default a tool is tried once for a request, across crashes, restarts and several processes on one log. A call cut off by a crash is not run again by itself; a person resolves it. A tool declared repeatable, or a call given several tries, may run more than once: that is the caller's promise that a second run is safe.
- Every request, approval, denial and outcome is a record in a log that shows any later edit.

**Proved, on a model.** The gate's rules (an action is allowed only by its rule, an approval is real,
an action completes once) and the toolbox's whole call (one request for a key, a retry only after a
failure, nothing tried while refused or waiting). See the sheets for the theorem names.

**Tested, not proved.** The code in each language, against those rules, and compared with the Lean
definitions on random cases in five languages.

**Ready made.** The [broker](../broker/README.md) is this case as a program that one command installs, on
Linux and macOS. It holds the tools and their passwords, so an agent cannot go around the gate.
[broker/CASES.md](../broker/CASES.md) has five tools to copy: a live database, a server, a mail, a refund, a merge.

**Start from,** to build it into a program of your own. `examples/first-payment/`: one tool, one approval, one restart and the check of the
log, in Python, TypeScript and Go, 30 to 50 lines each. Then `examples/agent-harness/`: a supervised agent written against the installed Python
package by an outside user, with a list of what it still had to write itself.

**Where it stops.** One writer at a time on a log, held by a lock file. The log is written on
one machine; its lock is not meant for a folder shared over a network, and there is no server.
Other machines write slips, which a rule that lists `askers` does not take. Who asked is proved only under a
rule that lists a key for each asker: the asker then signs every request, and no holder of the
asker's key can approve it (13 Dec 2026). Without that list the asker is a typed name. The start
and the end of an action are not signed.

## 2. A workflow that is where it was after a restart

**The problem.** A multi-step job dies halfway. On restart it either repeats a step that already had
an effect, or loses its place. Neither is what you wanted.

**What you use.** [kept-machine](bricks/096-kept-machine.md), with the toolbox for the steps that
act on the outside world.

**What you get.** A state machine whose only state is the log. A new process that opens the same log
finds the machine where the last one left it. Tools can be bound to a stage, and a tool's outcome
is recorded as a single move of the workflow.

**Start from.** `examples/release-bot/`: a bot that ships a version, with a publish that needs a
signed approval. Its test kills it at random moments and runs two bots on one log.

**Where it stops.** A long log can continue in a new file, but only when a limit is set: the limit
is off by default. One writer at a time on a log.

## 3. A log someone else can check without trusting you

**The problem.** You say your agent only did what it was allowed to. The other side has no way to
check that except by trusting your program, which is the very thing in question.

**What you use.** [record](bricks/093-record.md) on [chain](bricks/091-chain.md) with
[signature](bricks/092-signature.md), and `verify/verify.sh`.

**What you get.** `verify/verify.sh <log.json> <rules.json> --head <stamp>` checks a gate log again
with three separate programs (Python, TypeScript, Go) that must agree. It needs no access to the machine that wrote the log, no secret key, and none of that machine's code. Whoever holds the head of a
log holds its whole history: a changed entry, a removed entry or a reordered one shows.

**Where it stops.** The proofs assume the hash does not collide. Signature is checked against the
official test vectors; it is not proved. `verify/README.md` says exactly what "verified" means.

## 4. Calls to models and tools that fail in known ways

**The problem.** A call to a model or an API times out, fails, or is rate limited, and each caller
handles that by hand, each a little differently.

**What you use.** [retry](bricks/032-retry.md), [timeout](bricks/037-timeout.md),
[fallback](bricks/020-fallback.md), [circuit-breaker](bricks/040-circuit-breaker.md),
[throttle](bricks/036-throttle.md), and [fetcher](bricks/042-fetcher.md) or
[api-client](bricks/054-api-client.md), which combine them.

**What you get.** Small functions with stated edge behaviour: how many attempts are made, which error
comes out, how long is waited in total. The same behaviour in TypeScript, Python and Go, with one
trap: in Python the circuit-breaker and the fetcher take seconds where TypeScript takes milliseconds.

**Where it stops.** In the proofs time is a number, not a clock. The Rust and lunna versions of the
timing bricks are that model, not a working timer.

**Why it is here.** It is the cheapest case to adopt: one import, no log, no keys.

## 5. The same ideas as prompts

Not everything here is code.

**What you use.** `implementations/reasoning/level-N/<name>/pattern.md`: each brick written as a
pattern for a person or a model to think with. `examples/system-prompt/` shows a set of them as a
system prompt.

**Where it stops.** This is prose. Nothing checks that a model follows it.

## 6. Agents written in a language where a tool call cannot skip the gate

Case 1 leaves it to you to send every tool through the gate. This one takes the choice away.

**What you use.** nolo, `implementations/nolo/`, described in `specs/nolo/`. Every tool call of a
nolo program goes through the gate; there is no other way to call one.

**Where it stops.** A language of its own, with one runner, written in Python.

## The order to adopt them in

You do not have to take all of it, and the first case on this page is not the first one to try.
Start where the cost is an import and work up.

| Step | Case | Cost | What it gives |
|---|---|---|---|
| 1 | 4, failure handling | an import | fewer hand-written retry loops; a first look at how the bricks read |
| 2 | 1, the gate under one tool | a log file and a rule table | the riskiest tool is approved, logged and run once |
| 3 | 1, every tool | the toolbox | one place where the agent's actions are decided |
| 4 | 2, the workflow | the kept-machine | restarts repeat nothing |
| 5 | 3, the outside check | keys and `verify.sh` | someone else can check the log |

Each step leaves the earlier ones as they are. Stop where the value stops for you.

## What does not scale yet

Better to read this here than to find it out with a real log.

- **Throughput.** The keeper lets one writer in at a time and rewrites the log file on a save. It is
  built for approvals and effects, not for request traffic. A first measurement is in `reports/measurements/`: a request grows with the length of the log.
- **Size.** Without a limit a log is one file and every write reads it whole; with a limit it goes on
  in new files. See case 2.
- **Reach.** Nothing is on npm, PyPI or a Go proxy. You start from a checkout or a built package file.
- **Levels 6 to 10.** They have code, specs, proved rules and tests, and no user. Their scores and
  similarity measures are heuristics, and their specs say so. Treat them as designs to try, not as
  parts to depend on.
