# nova

A language where the model is part of the language, and nothing it writes is trusted unchecked.
Version 0.1, 22 Nov 2026. Working name. Interpreter: `implementations/nova/nova.py` (one Python
file, no dependencies, on top of clai's interpreter).

nova runs every clai file as it is: the 18 level 0 bricks and the level −1 probe in
`implementations/clai` pass under `nova test`, and CI checks that.

## The idea

In every other language a person or an AI writes the body of a function, and tests come after.
In nova you write what the function is for and what must hold; the model writes the body, and the
language decides whether to keep it.

```
needs model

intent median(xs) = "The middle value of a list of numbers once sorted. ..."
example median([3, 1, 2]) == 2
law order_does_not_matter(a: Int, b: Int, c: Int) = median([a, b, c]) == median([c, a, b])
```

`nova build` asks the model for a body, runs every example and every law that mentions the
function (laws run on clai's built-in edge cases), and sends failures back to the model with the
counterexample, up to 4 attempts. A body that passes is frozen in `<file>.lock` with the rejected
attempts beside it. `nova test` runs the frozen body: no model, same result every time. Change the
intent's text or its examples and the frozen body is no longer valid until built again.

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
answer. nova runs the loop and holds four limits the model cannot talk its way past:

| Limit | How it is held |
|---|---|
| What it can touch | only the tools named after `uses`; a tool is a pure function of the file, so no files, no network, no changes |
| What it can answer | the type after `returns`; anything else is refused and sent back |
| What must be true of the answer | `check f`: f(inputs..., answer) must be true, or the answer is refused and sent back with the reason |
| How long it can go on | `steps` (default 6) and the file's `budget` of model calls |

Every run is recorded in the lock file: the model's replies, the log of tool calls and refusals,
and the answer. `nova test` replays a recorded run without a model and executes the tool calls
again, so a change to a tool or to the rule shows up as a failing test.

`examples/support.nova` was run on 22 Nov 2026 with `claude -p --model claude-haiku-5-5`: three
complaints, 7 model calls, three accepted answers. With a scripted model that tried a forbidden
refund, a tool that does not exist, an answer outside the list and a reply that was not JSON, each
was refused and the run still ended on an allowed answer.

## What is checked, and what is not

| Construct | Guarantee |
|---|---|
| `intent` | the frozen body passed every example and every law naming it. It is tested, not proved: a law covers the edge cases and seeded random cases clai generates, not every input |
| `agent` | the answer has the stated type and passes its `check` rule; only declared tools ran; steps and budget held. Whether it was the best answer is the model's judgement |
| `ask` | the answer has the stated type, the file declared `needs model`, the budget was not exceeded. Whether the answer is right is not checked: that is the model's judgement |
| everything else | clai: pure, immutable, one equality, one order (specs/clai/LANGUAGE.md) |

## Text and structure: one program, two views

Text is the source of truth: it is what is stored, reviewed and versioned. For agents the same
program is also a tree, and changes are operations.

| Command | What it does |
|---|---|
| `nova format <files> [--check]` | rewrites a file in the one standard layout (one declaration per line, fixed spacing, fewest brackets, record keys sorted), so one program has one text. It refuses to write if the result would parse differently. Works on `.clai` files too |
| `nova ast <file>` | the program as JSON: each declaration with its kind, name, standard text and expression tree |
| `nova edit <file> '<operations>' [--verify]` | `add`, `replace`, `remove`, `rename`, `set_budget`. Every piece is parsed before anything is written and all operations apply or none does, so an edit cannot leave broken syntax. `--verify` runs the tests and puts the file back if one fails |

A comment on its own line stays where it is. A comment at the end of a code line moves to the
line above that declaration.

## The model

Any command that reads a prompt on stdin and prints the answer, given with `--model-cmd` or
`NOVA_MODEL_CMD` (for example `claude -p`). `--model-script replies.json` gives scripted replies
for tests. On 22 Nov 2026 `examples/median.nova` was built with `claude -p --model
claude-haiku-5-5` (accepted on the first attempt) and `examples/triage.nova` answered live; both
lock files are committed, which is why CI needs no model.

## Not there yet

Tools that act on the world (files, network, messages) and the permissions they would need,
agents calling agents, memory between runs, human approval steps, confidence on answers, streaming, cost in tokens instead of calls, intents that produce more than
pure functions, anything with files, network or time. Levels of uncode are not written in nova.
