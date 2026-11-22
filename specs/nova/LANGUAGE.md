# nova

A language where the model is part of the language, and nothing it writes is trusted unchecked.
Version 0.1, 22 Nov 2026. Working name. Interpreter: `implementations/nova/nova.py` (one Python
file, no dependencies, on top of clai's interpreter).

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

## What is checked, and what is not

| Construct | Guarantee |
|---|---|
| `intent` | the frozen body passed every example and every law naming it. It is tested, not proved: a law covers the edge cases and seeded random cases clai generates, not every input |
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

Agents (a loop of ask and tools), tools and their permissions, memory, human approval steps,
confidence on answers, streaming, cost in tokens instead of calls, intents that produce more than
pure functions, anything with files, network or time. Levels of uncode are not written in nova.
