# nolo

A language where the model is part of the language, and nothing it writes is trusted unchecked.
Version 0.1, 22 Nov 2026. Interpreter: `implementations/nolo/nolo.py` (one Python
file, no dependencies, on top of lunna's interpreter).

nolo runs every lunna file as it is: the lunna files of levels 0 to 10 and of levels −1 and −2 in
`implementations/lunna` pass under `nolo test`, and CI checks that. (Until 7 Dec 2026 this said
"the 18 level 0 bricks and the level −1 probe", which was the state on 22 Nov 2026.)

## The idea

In every other language a person or an AI writes the body of a function, and tests come after.
In nolo you write what the function is for and what must hold; the model writes the body, and the
language decides whether to keep it.

```
needs model

intent median(xs) = "The middle value of a list of numbers once sorted. ..."
example median([3, 1, 2]) == 2
law order_does_not_matter(a: Int, b: Int, c: Int) = median([a, b, c]) == median([c, a, b])
```

`nolo build` asks the model for a body, runs every example and every law that mentions the
function (laws run on lunna's built-in edge cases), and sends failures back to the model with the
counterexample, up to 4 attempts. A body that passes is frozen in `<file>.lock` with the rejected
attempts beside it. `nolo test` runs the frozen body: no model, same result every time. Change the
intent's text or its examples and the frozen body is no longer valid until built again.

A file may hold several intents. They are built in the order they are written. An example, a test or
a law that needs an intent not built yet, by name or through a function of the file, waits for it;
once the last one is built, all of them have run. Give each intent an example or a law that needs no
later one: a wrong body that only a waiting law can show is frozen first, and the failure is then
put to the model as a fault of the later body. (Until 25 Dec 2026 they were run too early, and a
file with two intents could not be built.)

A body may bring helper functions of its own. It may not define a name that already means something
in the program: a built-in, a tool, an agent, another intent, or a function of an earlier body. Such
a reply goes back to the model, and `nolo test` refuses a frozen body that does it. (Until 25 Dec
2026 a reply that also defined `all` as "always true" passed every law that says `all(...)`.)

The second AI-native construct is a model call at run time, typed and bounded:

```
needs model
budget 2
fn urgency(message) = ask("How urgent is this support message? " + message, ["low", "medium", "high"])
```

`ask(question, type)` returns a value of the stated type (`"Num"`, `"Str"`, `"Bool"` or a list of
allowed answers) or fails; an answer of another shape never enters the program. Answers are
recorded in the lock file, so tests replay without a model; `--live` allows new calls, up to the
file's `budget`.

## Agents and tools

```
tool order_status = "The status of an order, by its id"          # exposes the fn order_status
fn allowed(order_id, complaint, answer) = answer != "refund" || order_status(order_id) != "unknown"
agent decide(order_id, complaint) = "Decide what to do with a complaint ..." uses order_status returns ["refund", "wait", "escalate"] steps 6 check allowed
```

An agent is a model working in steps. Each step it either calls one of its tools or gives an
answer. nolo runs the loop and holds four limits the model cannot talk its way past:

| Limit | How it is held |
|---|---|
| What it can touch | only the tools named after `uses`; a tool is a pure function of the file, so no files, no network, no changes |
| What it can answer | the type after `returns`; anything else is refused and sent back |
| What must be true of the answer | `check f`: f(inputs..., answer) must be true, or the answer is refused and sent back with the reason |
| How long it can go on | `steps` (default 6) and the file's `budget` of model calls |

Every run is recorded in the lock file: the model's replies, the log of tool calls and refusals,
and the answer. `nolo test` replays a recorded run without a model and executes the tool calls
again, so a change to a tool or to the rule shows up as a failing test.

`examples/support.nolo` was run on 22 Nov 2026 with `claude -p --model claude-haiku-5-5`: three
complaints, 7 model calls, three accepted answers. With a scripted model that tried a forbidden
refund, a tool that does not exist, an answer outside the list and a reply that was not JSON, each
was refused and the run still ended on an allowed answer.

## The gate: every tool call asks first

```
rule "lookups" free
rule "refunds-over-50" approval by "person:ana", "person:ben"
rule "delete-account" approval                                  # anyone other than the agent
rule "wires-over-10000" approval by "person:ana", "person:ben", "person:cho" needs 2   # two different people
tool refund_large = "Refund an order over 50, by its id" under "refunds-over-50"
```

This is uncode's level 3 `gate` (specs/level-3/gate/SPEC.md), built into the agent loop. When a
file declares rules, every tool an agent uses must be `under` one. Then, for each tool call:

1. nolo writes a request to the run's log: who (`agent:<name>`), what (the call), which rule, when.
2. If the rule is free, the tool runs and nolo writes "done".
3. If the rule needs approval, the run stops. `nolo pending <file>` lists what is waiting,
   with control characters in what the model wrote shown as `\u{..}`.
   `nolo approve <file> <id> --as <who>` or `nolo deny ...` writes the answer into the same log;
   the gate refuses the agent itself and anyone the rule does not list. `nolo test --live` then
   continues the run from where it stopped. A denial goes back to the model as a refusal, and it
   has to answer without that tool.

**Signed answers.** Declare the approvers' public keys and an answer counts only when signed:

```
key "person:ana" = "20900c0f...f4a196"
```

`nolo keygen <keyfile> --as person:ana` makes a key pair: the secret goes into the file (readable
by its owner only) and nolo prints the `key` line to add. A key file that exists is never
overwritten. Before anything else, `keygen` removes what a killed `keygen` left in the key file's
folder: files named `<key file>.new.<pid>.<8 hex>.<tag>`, each holding a secret key or part of
one. A file goes only when its tag says it was made on this host and in this pid namespace and
that process is gone; the file of a `keygen` still running, one made on another machine, one
named without a tag and anything that is not a regular file are left alone, and no such file is
opened or read. This also happens when the `keygen` is then refused because the key file exists.
The keeper (level 4) names and removes its own leftovers by the same rule, so either removes what
the other left. `nolo approve <file> <id> --as person:ana
--key <keyfile>` signs the decision, the request id, the name and the time (Ed25519, uncode's level
1 `signature`). Refused: no key file, a key that is not the one declared for that name, a person
not on the rule's list. `nolo audit` checks every signature again. nolo never prints a secret key.

**Several approvers.** With `needs 2` the run stays stopped until two different people have
answered yes; `nolo pending` shows "1 of 2 approvals given". The same person cannot count twice,
and one denial ends it. `examples/wires.nolo` was run on 23 Nov 2026 with Claude Haiku: the wire
waited through ana's signature and went out after cho's.

The log is a level 1 chain of level 2 records, kept in the lock file with its head.

| Command | What it checks |
|---|---|
| `nolo test` | rebuilds each run's log from the recorded replies and fails if its head differs from the recorded one |
| `nolo audit <files>` | replays each recorded log against the rules as they are now: an edited record, a cut log, an approval the rules no longer allow |

`examples/refunds.nolo` was run on 22 Nov 2026 with `claude -p --model claude-haiku-5-5`: a small
refund went straight through, a large one waited and ran after ana's approval, another was denied
by ben and the agent escalated. The approval and the denial were signed with keys made for the run; the secret halves were deleted
afterwards. `gate_selftest.py` repeats that with a scripted model and its own keys, then tampers
with the lock file four ways, including a rewritten log with a forged approval; CI runs it.

Limits: the time comes from the machine's clock on a live run and from the lock file on a replay.
Without `key` lines, `--as` is a name typed by whoever runs the command. With them, an answer is
as trustworthy as the secrecy of the key file and the protection of the program file, where the
public keys are declared: whoever can edit the program can declare their own key. Whoever can
rewrite the whole lock file can still cut a log short or drop a run, so keep the heads somewhere
else; what they can no longer do is add an approval. A `tool` is a pure function; an `effect` acts on the outside world and is described below.

## Effects: tools that act on the outside world

```
needs effects
fn refund(id) = if order(id) == nothing then fail("no such order") else {amount: order(id).paid, order: id}
effect refund = "Refund a lost order in full, by its id" under "refunds" runs "python3 effects/outbox.py" timeout 20
```

An effect has two halves, and the model controls neither.

| Half | What it is | Who decides |
|---|---|---|
| the pure function of the same name | takes the model's arguments, returns exactly what will be sent, or refuses with `fail` | you; it is ordinary nolo code, with tests and laws |
| the command after `runs` | carries the payload out; reads `{"effect", "payload", "request"}` as JSON on stdin, prints its result | you; the model never sees or changes it |

The model chooses the arguments. Every effect is `under` a rule, so each call goes through the
gate, in this order:

1. the pure half runs; a refusal goes back to the model and nothing is recorded;
2. the request is written to the log, with the payload; if the rule wants approvals the run stops for them;
3. "start" is written and the lock file is saved to disk;
4. the command runs, with a time limit (`timeout`, 30 s by default);
5. "done" with the result is written, or "fail" with the reason (exit code, or "no answer within N s: outcome unknown").

| Guarantee | How it is held |
|---|---|
| nothing acts without being asked | an effect runs only under `nolo test --live --allow-effects`; the file must say `needs effects` |
| a replay never acts | `nolo test` reads the recorded result instead of running the command |
| at most once | "start" is on disk before the command runs, the gate refuses a second start (proved in Lean), and a run that finds "start" with no outcome stops and never runs the command again |
| a change to the program does not act again | a recorded "start" must turn up again, record for record, when the log of its run is rebuilt; when the program or the rules changed so that it no longer does, the run fails, the record is kept and no command runs. To act anew, delete the run from the lock file. What came before the change stays as recorded, and a request that was not started is asked anew. (Until 25 Dec 2026 the changed request counted as a new one: the effect ran a second time and the first record was lost) |
| two commands at once lose nothing | a save reads the lock file again and keeps what another `nolo` wrote since, such as an approval given while a run is busy. When both changed the same run the later one writes nothing and says so, so of two runs started after one approval only one carries the effect out. The two take turns through a lock of the system on the folder; where a folder cannot be locked (Windows, some network disks) two saves in the same instant are not kept apart |
| a person closes the gap | `nolo resolve <file> <id> --as <who> --done '<result>'` or `--failed '<reason>'` records what they found; `nolo pending` lists such runs |

The request id is passed to the command so that the receiving system can refuse duplicates too.

`examples/notify.nolo` was run on 23 Nov 2026 with Claude Haiku against `effects/outbox.py`, which
appends each effect to a file: one message and one refund (after ana's signature) were written,
once each, and replays added nothing. `effects_selftest.py` repeats that with a scripted model and
adds a failing command, a hanging command and nolo being killed right after the command did its
work; CI runs it.

Limits. At most once is not exactly once: after a crash nolo knows only that it must not try
again. The command runs with the permissions of whoever runs nolo, so what it can reach is decided
outside nolo. A failed effect is not retried; the model may ask again, which is a new request and,
where the rule says so, a new approval. The result of an effect is whatever the command printed:
nolo records it, it does not verify it.

## What is checked, and what is not

| Construct | Guarantee |
|---|---|
| `intent` | the frozen body passed every example and every law naming it. It is tested, not proved: a law covers the edge cases and seeded random cases lunna generates, not every input |
| `agent` | the answer has the stated type and passes its `check` rule; only declared tools ran; with rules declared, every tool call was requested, allowed and recorded; steps and budget held. Whether it was the best answer is the model's judgement |
| `ask` | the answer has the stated type, the file declared `needs model`, the budget was not exceeded. Whether the answer is right is not checked: that is the model's judgement |
| everything else | lunna: pure, immutable, one equality, one order (specs/lunna/LANGUAGE.md) |

## Text and structure: one program, two views

Text is the source of truth: it is what is stored, reviewed and versioned. For agents the same
program is also a tree, and changes are operations.

| Command | What it does |
|---|---|
| `nolo format <files> [--check]` | rewrites a file in the one standard layout (one declaration per line, fixed spacing, fewest brackets, record keys sorted), so one program has one text. It refuses to write if the result would parse differently. Works on `.lunna` files too |
| `nolo ast <file>` | the program as JSON: each declaration with its kind, name, standard text and expression tree |
| `nolo edit <file> '<operations>' [--verify]` | `add`, `replace`, `remove`, `rename`, `set_budget`. Every piece is parsed before anything is written and all operations apply or none does, so an edit cannot leave broken syntax. `--verify` runs the tests and puts the file back if one fails |

A comment on its own line stays where it is. A comment at the end of a code line moves to the
line above that declaration.

## The model

Any command that reads a prompt on stdin and prints the answer, given with `--model-cmd` or
`NOLO_MODEL_CMD` (for example `claude -p`). `--model-script replies.json` gives scripted replies
for tests. On 22 Nov 2026 `examples/median.nolo` was built with `claude -p --model
claude-haiku-5-5` (accepted on the first attempt) and `examples/triage.nolo` answered live; both
lock files are committed, which is why CI needs no model.

## Not there yet

Built-in effects (today an effect is a command you provide), automatic retries, undoing an effect,
agents calling agents, memory between runs, approver roles (one from finance, one from legal), key expiry and revocation, confidence on answers, streaming, cost in tokens instead of calls, intents that produce more than
pure functions, anything with files, network or time. Levels of uncode are not written in nolo.
