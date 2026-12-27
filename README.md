# uncode.it

Imagine it is three in the morning and a program you wrote is awake. It reads a request, decides
an invoice should be paid, and pays it. Then the machine restarts, the program wakes up again,
reads the same request, and pays it a second time.

In the morning you have three questions. Who said it could do that? Did it happen once or twice?
And can anyone find out without taking the program's word for it?

Here is the uncomfortable part. Most software cannot answer any of the three. The program was
tested, and it passed. The tests never asked.

This repository is an attempt to ask first. It holds 98 small pieces of software, called bricks.
For each one, the rules were written down before the code: what must always be true, what must
never happen. Then a machine checked that the rules hold together, the code was tested against
them in five languages, and every mistake found on the way, and there were many, went on a list
that anyone can read.

If you are a person, read on in order; it is a short story with a few tables at the end. If you
are an AI agent, or you are building one, section 6 is written for you.

## 1. The idea: the rule comes before the code

Think of a ledger where every line is sealed with wax, and each seal is pressed from the line
above it. Scratch out one old line and its seal no longer fits, nor does any seal below it. You
cannot change the past quietly.

That is the brick called chain. Its rule is one sentence: a chain that verifies has not been
edited. The sentence was written first, in the brick's specification. Then it was proved. Only then
was the code built.

Every brick is made that way, once as a rule and then in six forms:

- TypeScript, Python and Go, which are working code;
- Rust and a small checked language called lunna, which are models of the rules: files, clocks and
  the network are handed to them as values;
- a pattern in plain language, for a person or a model to think with.

Small bricks are stacked into larger ones. That is the whole method. The rest of this page is about
how far it holds.

## 2. What "proved" means here, exactly

How does a mathematician know a proof is right? For centuries the answer was: other mathematicians
read it and could not find a hole. That works until the proof is too long for anyone to hold in
their head. So some of them now do something stricter. They write the proof in a language a
machine can check, line by line, and the machine refuses anything that does not follow. Lean is
such a language. A wrong proof in Lean does not compile.

This project borrows that habit for software. But it would be easy to overclaim here, so slowly:

- **What is proved:** the rules of all bricks but one, in Lean, on small models written by hand from the specs. `proofs/lean` holds 1586 theorems. Signature is the one brick not proved; it is checked against official test vectors. The code is tested against the rules, not proved. [catalog/what-proved-means.md](catalog/what-proved-means.md) is exact about the difference.
- **What is compared:** for 95 bricks the Lean definition itself is run beside the code on random cases in five languages, and all must agree (56 scripts in the test suite; one of them, `scripts/pure_diff.py`, covers 42 plain functions of levels 0 to 2). The other 3 are not compared with Lean: three (hash, record, signature) are compared between the languages. Agreement on random cases is a test, not a proof.

In plain words: the machine has checked the rules. It has not read the code. The code is held to
the rules by tests, and by running it side by side with the proved definition and
demanding the same answer.

One more caveat, about the wax seals. The proofs assume a seal that never comes out the same for
two different lines. The real seal, SHA-256, is not that; it is only believed that nobody can find
two inputs that collide. So read every sentence here about a log that cannot be changed unnoticed
as "unless a collision was found".

That gives three strengths of claim, and each sentence on this page uses the one it has earned:
proved in Lean on a model, compared with the Lean definition on random cases, or tested by hand.

## 3. What went wrong on the way

Here is the number that makes the case for the method, and it is not a flattering one.

- **What the review found:** 863 faults listed in `BUGS.md`: 421 failed the spec as it stood, 319 were choices where the spec was silent, 55 were wrong statements in the specs, 68 were missing parts. What still waits is in `CHANGELOG.md` under "Not in this release".

Look at where they were. About one fault in twenty was in the rules themselves: a sentence in a
specification that was simply false, and some of those only came to light when a proof would not go
through. Many of the rest were places where two languages had quietly made different choices, and
nobody had noticed, because each passed its own tests.

Every one of those programs had passed. That is the point. Each row in `BUGS.md` says what was
wrong, in which languages, what kind of fault it was and how it was found.

## 4. Where it leads: a program that can answer the three questions

Nine of the bricks stand in one column: hash, valid-text, chain, signature, record, gate, keeper,
toolbox, kept-machine. Stacked, they give a program that acts on its own a way to answer the
morning's questions. An action is allowed by a rule. Where the rule says so, a person other than
the asker approves it. The start is noted before the act, and by default a request found started
after a crash is never acted on again: a person looks at it. And all of it is written to a log
that anyone can check again without trusting the machine that wrote it.

Four situations where that is useful today:

**1. An agent that pays, sends or publishes.**
An agent decides at three in the morning to pay an invoice. With the toolbox, the payment tool runs
only if its rule allows it, and where the rule says so, only after a person other than the asker has
approved. The start is noted before the payment is tried. If the machine dies in between, the agent
does not pay again by itself: a person looks at it.
The quickest way in is the broker, which one command installs (section 5): it keeps the password, so
the agent can only ask. To build it into a program of your own, start from `examples/agent-harness/`. Stops at: the log records what was asked, allowed and noted,
not what happened at the bank; who asked is proved only under a rule that lists a key for each
asker (signed requests, 13 Dec 2026), and otherwise it is a typed name. [Use case 1](catalog/use-cases.md#1-every-tool-call-goes-through-a-gate).

**2. A job of several steps that is killed halfway.**
A release bot has built and tested a version and is killed before it publishes. With kept-machine
the only state is the log, so a new process finds the job at the step where the last one left it,
and a step that already had an effect is not repeated by itself.
Start from `examples/release-bot/`, whose test kills the bot at random moments and runs two bots on
one log. Stops at: one writer at a time, on one machine, no server.
[Use case 2](catalog/use-cases.md#2-a-workflow-that-is-where-it-was-after-a-restart).

**3. An auditor who does not trust your program.**
You hand over two files, the log and the rules, and one stamp. `verify/verify.sh` checks the log
again with three separate programs (Python, TypeScript, Go) that must agree, with no access to your
machine, your keys or your code. A changed, removed or reordered entry shows.
Stops at: it checks the records, not the outside world; it rests on nobody finding two records with
the same SHA-256 stamp; the stamp must reach the auditor by a route you do not control, and so
must the rules file, unless its rules are stamped (24 Dec 2026: each request then names the rule
it was asked under). Even then the name of the log you promised must reach the auditor by such a
route, and be the name in the rules (25 Dec 2026): a copy of the start of a log, handed over with
that log's own rules, checks out. [Use case 3](catalog/use-cases.md#3-a-log-someone-else-can-check-without-trusting-you).

**4. A call to a model or an API that times out.**
A model call fails or is rate limited. retry, timeout, fallback and circuit-breaker give stated
answers: how many attempts, which error comes out, how long is waited in total, the same in
TypeScript, Python and Go. One import, no log, no keys: the cheapest case to adopt.
Stops at: in the proofs time is a number, not a clock.
[Use case 4](catalog/use-cases.md#4-calls-to-models-and-tools-that-fail-in-known-ways).

[catalog/use-cases.md](catalog/use-cases.md) gives each case with what is proved, what is only
tested and where it stops, and the order to adopt them in.

## 5. Try it

Suppose the program that woke at three in the morning had not held the password at all. It could
still have decided to pay. But it would have had to ask, and you were asleep, so the invoice would
have waited.

That is the broker: a small program that holds the password, the rules and the log, while your agent
holds none of them. One command puts it on a Linux or macOS machine:

```bash
git clone https://github.com/jmartinmatias/uncode.it.git && cd uncode.it && sudo sh broker/install.sh
```

Now play both parts, first the agent and then yourself:

```bash
uncode ask hello first-try     # the agent asks, and nothing happens yet
sudo uncode approve            # you read the request, and type yes
uncode ask hello first-try     # the same key again: it is done, once
```

`hello` only writes a line into a file. [broker/CASES.md](broker/CASES.md) has five tools that are worth a
yes, ready to copy: change a live database, delete a server, send a mail, give money back, merge to
main. [broker/README.md](broker/README.md) says how to hand it to your agent, and what it does not stop.

This is version 0.2.0-rc.1, one to try before you rely on it. It is tested on both systems, and nobody has
used it for real work yet.

The rest of this section is for building with the bricks themselves. Nothing here is on npm or PyPI, so
you start from the same copy of the repository.

```bash
python3 -B examples/errand-runner/test_errands.py
```

That runs a small program on the keeper from the checkout, with no install: requests dropped in a
folder, an approval signed with a key, no request acted on a second time after a restart.

```bash
bash examples/first-payment/run.sh
```

That is the whole job of section 4 in the smallest form, in Python, TypeScript and Go, one command at
a time: an agent asks to pay, a person approves with a key, it is paid once, and the log is checked.
Its three agents are 30 to 50 lines each; copy the one in your language.

To build and install the Python package (levels 0 to 5):

```bash
python3 scripts/build_python_package.py
```

```bash
pip install packages/python/uncode-0.1.1-py3-none-any.whl
```

```python
from uncode import keeper
from uncode.toolbox import toolbox
```

That takes seconds. With `--verify` the build also installs the package in a new environment and runs
the bricks' tests against it; that takes some minutes and needs `pip install pytest pytest-asyncio`.

To check a log that some keeper wrote, with nothing but the log and its rules:

```bash
verify/verify.sh <log.json> <rules.json> --head <the last stamp you expect>
```

`<rules.json>` is the rules table your program uses, written as JSON. The last stamp is the text under
`head` at the end of the log file. Whoever checks must have it from somewhere the program cannot
write: read from the log on the day of the check, it shows nothing about records cut off.
`python3 verify/keep.py` keeps the stamps for you; see [verify/README.md](verify/README.md).

## 6. If you are an AI agent, or you are building one

This section is written to you, the agent, in the order you will need it.

**What this is.** A library of 98 small parts with written rules. The parts that concern you most
put a checkpoint between your decision to act and the act itself, and keep a log of both that a
third party can check.

**When to reach for it.**

| You are about to | Use | Why |
|---|---|---|
| call a tool that changes something outside (pay, send, publish, delete) | toolbox | the call runs only if a rule allows it, and is not repeated by itself after a crash |
| run a job of several steps that may be killed | kept-machine | you find your place again from the log |
| show someone later what you did | `verify/verify.sh` | they check the log without your code or your word |
| call a model or an API that may fail | retry, timeout, fallback, circuit-breaker | stated behaviour, no log needed |

**How to use the toolbox.** Wrap each tool once. Then never call the tool directly; call it through
the box. Keep the rules in a file: the person who approves and whoever checks the log need them too.

`rules.json`:

```json
{
  "free":  {"approval": false},
  "money": {"approval": true, "approvers": ["person:ana"]}
}
```

```python
import json
from uncode import keeper
from uncode.toolbox import toolbox

def read_rate(args):
    return 1.1

def send_money(args):  # the call to your bank goes here
    return f"sent {args['amount']} to {args['to']}"

with open("rules.json") as f:
    rules = json.load(f)
keeper.open_log("log.json")  # makes the log if there is none, and goes on with it after a restart
box = toolbox("log.json", rules, "agent:a", {
    "read_rate":  {"fn": read_rate,  "rule": "free"},
    "send_money": {"fn": send_money, "rule": "money"},
})

rate = box.call("read_rate", {}, key="rate-for-invoice-17")
paid = box.call("send_money", {"to": "bob", "amount": 10}, key="pay-invoice-17")
print(rate["status"], paid["status"], paid["result"])  # done waiting None
```

A tool is a function of one argument, the `args`, which must be plain data. A call gives back a
dictionary. Read its `status` before you go on:

| `status` | What happened | What you do |
|---|---|---|
| `done` | the tool ran; what it gave is in `result` | go on; the same call again runs nothing |
| `waiting` | a person has to approve | stop and say so; asking again changes nothing until they answer, and then the same call runs the tool |
| `denied` | a person said no; `denied_by` has the name | stop; do not ask again under another key |
| `failed` | the tool raised an error; `reason` has it | a payment that failed may still have gone out: hand it to a person, and do not ask again under another key |
| `started` | it began and no end was written: the program died, or it is still running | do not run it again; `box.stuck()` lists the ones left behind, for a person |

The `key` names the thing to be done, not the try: after a restart, make the same call with the
same key and you get the same request back, not a second one. Take the key from the work, such as
the invoice number. An id that is new at every try, such as the one a model gives each tool call,
makes every try a new request, and then a payment can go out twice.

**What the person does,** outside you, with the same two files. First look:

```python
import json
from uncode import keeper

with open("rules.json") as f:
    rules = json.load(f)
for request in keeper.pending("log.json", rules):
    print(request["id"], request["status"], request["who"], request["data"])
```

Then answer one request, by its id:

```python
keeper.answer("log.json", rules, "approve", request_id, "person:ana")  # or "deny"
```

Or, for a call left `started`, look at the bank and say how it ended. The asker cannot do this:

```python
keeper.resolve("log.json", rules, request_id, "person:ana", done="seen at the bank")  # or failed="never left"
```

**How to answer the three questions,** from the log and the rules, without the tools:

```python
import json
from uncode import keeper
from uncode.toolbox import history

with open("rules.json") as f:
    rules = json.load(f)
print(keeper.audit("log.json", rules)["ok"])  # the stamps fit together and every step followed the rules
for call in history("log.json", rules):
    print(call["key"], call["tool"], call["args"], call["status"],
          "approved by", call["approved_by"], "denied by", call["denied_by"], "resolved by", call["resolved_by"],
          "started", call["started_at"], "ended", call["ended_at"])
with open("log.json") as f:
    print(json.load(f)["head"])  # the last stamp: give it to whoever checks, by another route
```

Who allowed it is `approved_by`; it is empty where the rule asks for nobody. That it was tried once
is one line for the key. What happened at the bank is on the bank's receipt, not in the log. And
someone else can check with `verify/verify.sh log.json rules.json --head <that stamp>`.

Without the installed package, load a brick from the checkout:
`sys.path.insert(0, "<checkout>/implementations/python")`, then `from bricks import brick` and
`brick(5, "toolbox")`. [catalog/using.md](catalog/using.md) has TypeScript, Go and the others.

**What you must not do.**

- Do not approve your own request, and do not hold an approver's secret key. With `keys` in a rule,
  approvals are signed and the log shows who gave them; without keys an approver's name is only a
  name.
- Do not give a tool several tries or declare it repeatable unless a second run is harmless. Reading
  a rate is. Sending money is not.
- Do not say the action happened once in the world because the log says `done`. The log records
  what was asked, allowed and noted. The bank's receipt says what happened at the bank.
- Do not say the code is proved. The rules are proved on models; the code is tested against them.

**What it cannot stop, and what can.** If you hold the credentials for a tool, nothing in the library
physically prevents you from calling it around the box. The log would not show that call. The
[broker](broker/README.md) closes that gap, on Linux and macOS: a program of its own holds the
credentials, the rules and the log, and you can only ask it, with `uncode ask` from a shell or through
`uncode mcp` as an MCP tool server. If your person has installed it, use that and not the library.

**If you change this repository.** A fix comes with a test that shows the fault in every language
that has it, and a row in `BUGS.md`. Run `scripts/test_all.sh` and read its last lines: a group
marked SKIP did not run. Each brick has a sheet in `catalog/bricks/` with its interface and rules,
and a plain-language pattern in `implementations/reasoning/` that you can read as a prompt.

## 7. The whole shelf

The column of nine is the part with the most use. The shelf it stands on is larger.

Each level is built on the ones below it. Below level 0 there is no library code, only what the
code stands on; `specs/LEVELS.md` describes all of it.

| Level | Bricks | What is there |
|---|---|---|
| −3 to −1 | none | the maths the laws rest on, the storage rules (a save survives a crash), the contracts with the runtime (clock, hashing, signatures, effects) |
| 0 | 20 | functions and values: identity, constant, compose, curry, equals, compare, clone, hash, valid-text and others |
| 1 | 23 | control flow: pipe, guard, retry, timeout, map, filter, reduce, memo, debounce, chain, signature and others |
| 2 | 16 | patterns: result, option, stream, emitter, circuit-breaker, scheduler, pool, lens, batch, record and others |
| 3 | 11 | units: api-client, cache, middleware, monitor, pipeline, queue, router, state-machine, store, worker, gate |
| 4 | 8 | components: api-gateway, auth-system, bug-detector, data-pipeline, event-bus, notification-system, task-engine, keeper |
| 5 | 5 | programs: web-service, cli-tool, agent, toolbox, kept-machine |
| 6 | 3 | council, factory, evolver: bricks that score and build bricks |
| 7 | 3 | registry, federation, genesis: several factories together |
| 8 | 3 | observer, discoverer, governor: watching use and proposing changes |
| 9 | 3 | philosopher, synthesizer, transcender: questioning the model |
| 10 | 3 | mirror, empathy, narrative: a model of the system, its users and its story |

Levels 0 to 5 are the library. Levels 6 to 10 are an experiment: what would it take for a system to
describe and change itself? They are specified, built, proved on models and compared like the rest,
and used by nobody yet.

| Metric | Value |
|--------|-------|
| **Unique primitives** | 98 |
| **Total implementations** | 588 |

| Language | L0 | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 | L9 | L10 | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **TypeScript** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Python** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Go** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Reasoning** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Rust** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **lunna** | 20 | 23 | 16 | 11 | 8 | 5 | 3 | 3 | 3 | 3 | 3 | **98** |
| **Total** | 120 | 138 | 96 | 66 | 48 | 30 | 18 | 18 | 18 | 18 | 18 | **588** |

TypeScript, Python and Go are working code. Rust and lunna are models of the rules: handlers,
files, clocks and the network are handed to them as values, and lunna has no clock and no side
effects. Reasoning is each brick as a pattern in plain language, for a person or a model to think
with (`implementations/reasoning/`). nolo (`implementations/nolo/`) is a small agent language
whose every effect goes through the gate.

## 8. The catalog

Every brick has a numbered sheet in [`catalog/`](catalog/README.md): what it does, when it was
introduced, the rules proved about it with the theorem names, the forms it exists in, whether it is
compared with its Lean definition, what it is built from and what is built on it, and the faults
found in it. Nobody types those sheets. `scripts/build_catalog.py` writes them from the repository,
so they cannot drift from the code without the suite failing.

| Page | What it answers |
|---|---|
| [index.md](catalog/index.md) | every brick on one line, by number |
| [by-level.md](catalog/by-level.md), [by-family.md](catalog/by-family.md), [by-date.md](catalog/by-date.md) | the same bricks by level, by what they are for, by when they came |
| [lineage.md](catalog/lineage.md) | what each brick imports and what imports it |
| [use-cases.md](catalog/use-cases.md) | what to build with it, agentic systems first |
| [improving.md](catalog/improving.md), [gaps.md](catalog/gaps.md) | the open work, in order of worth, and the lists a program can work out |
| [cross-pollination.md](catalog/cross-pollination.md) | ideas that moved from one brick to others, and moves not yet made |
| [contributing.md](catalog/contributing.md) | how to fix a fault, add a brick or add a language |
| [using.md](catalog/using.md) | import a brick from each language |
| [what-proved-means.md](catalog/what-proved-means.md) | exactly what is and is not shown |

## 9. How it is checked, every time

A claim on this page is only worth something if it is still true next month. So the numbers above
are not typed in and hoped for: the test suite counts the files and fails when this page disagrees
with them.

```bash
npm ci
```

```bash
pip install pytest pytest-asyncio ruff
```

```bash
npm test
```

```bash
scripts/test_all.sh python go
```

`npm test` runs ten groups: typescript, python, go, rust, lunna, nolo, readme, package, verify,
lean. Each language runs its static check first (tsc, ruff, gofmt and go vet, clippy); Go tests run
under the race detector. A group whose tool is not installed is listed as SKIP, so read the last
lines before trusting a run: without Lean on the PATH the proofs and the comparisons do not run.

The lean group fails on a skipped proof, an added axiom, a theorem that rests on anything but
Lean's three standard axioms, or a count in the documents that differs from the files. The readme
group holds the numbers on this page to the files and the catalog to the repository.

## 10. Who has used it

Not many, and it is better to say so. The gate runs in one of the author's own projects and under every tool call of a nolo agent. Nobody has used the broker for real work yet. Three programs were written on the library by outside users, AI agents new to it: `examples/errand-runner/`, `examples/agent-harness/` and `examples/release-bot/`. Levels 6 to 10 have no user outside this repository.

As of 7 Dec 2026 you can use 98 bricks from a checkout. The TypeScript package holds levels 0 and 1, the Python package levels 0 to 5; both are built locally. Nothing is on npm, PyPI or a Go proxy. [catalog/using.md](catalog/using.md) has the steps per language.

## 11. What is not done

A page that lists only what works would be the kind of page this project exists to distrust. The
five gaps that matter most to a user, from [catalog/improving.md](catalog/improving.md):

1. It cannot be installed from a registry.
2. 3 bricks have no comparison with their Lean definition (hash, record and signature, compared between the languages only), and no proof reads the code of any. The comparisons run on random cases, and what a model leaves out (the network, a crash, two threads at the same instant) is held by tests written by hand.
3. A keeper log continues in a new file only when a limit is set, and the limit is off by default. Without it the log is one file that grows.
4. Measured on one machine (`reports/measurements/`): a keeper request takes about 0.2 to 0.4 s at 10 000 records and 2 to 5 s at 100 000, because every call loads, checks and rewrites the whole log. Nothing is measured on a second machine or beyond 100 000 records.
5. Levels 6 to 10 have no user outside this repository.

Where it goes from here is in [MOONSHOT.md](MOONSHOT.md): three steps, each with the number at which it
stops. The first is not more code. It is ten people who are not the owner.

## Contributing

[catalog/contributing.md](catalog/contributing.md) has the steps. In short: a fix comes with the
test that shows the fault in every language that has it, a row in `BUGS.md` with its class and how
it was found, and a list of any existing test whose expectation changed. A new brick is added when
two bricks already do the same thing by hand and have disagreed, or when a program written on the
library had to write it twice. Merging into `main`, publishing and the licence are the owner's.

## Repository layout

```
specs/level-N/name/           SPEC.md and SCENARIOS.md per brick; level-neg1, -neg2, -neg3 below
implementations/              typescript, python, go, rust, lunna, reasoning, nolo
proofs/lean/                  the Lean library (Uncode), LIBRARY.md lists every theorem
catalog/                      one sheet per brick, indexes, use cases, open work, how to contribute
docs/                         three pages to open in a browser, no server needed: index.html (the patterns),
                              compose.html (a recipe from them), taxonomy.html (a map of the project)
examples/                     first-payment (start here), errand-runner, agent-harness, release-bot,
                              catalog-on-registry, from-each-language
verify/                       three separate checkers of a gate log
broker/                       a program that holds an agent's tools and passwords, so that it can only ask:
                              install.sh puts it on Linux or macOS, CASES.md has five tools to copy
scripts/test_all.sh           every test, by group
scripts/*_diff.py             the comparisons of code with the Lean definitions
scripts/build_*.py            the packages, the changelog, the Lean index, the catalog
BUGS.md                       every fault found, with its class and how it was found
CHANGELOG.md                  the releases, and what waits
LEAN-FOR-AGENTS.md            the idea behind the gate: an agent proposes, a small checker decides
MOONSHOT.md                   where this is going, in three steps, and what would stop each one
council/, council-scores/     the criteria and scores of an AI review panel used while building
```

## License

Apache License 2.0. The text is in [LICENSE](LICENSE). Copyright 2026 José Luis Martin Matias, stated in [NOTICE](NOTICE).
