# lunna

A small language for code that an AI writes and a person has to trust. Version 0.1, 22 Nov 2026.
Interpreter: `implementations/lunna/lunna.py` (one Python file, no dependencies).

lunna is not fast, has no type checker and no concurrency. What it has is the list below: each
item closes a trap that the other languages left open and that the Lean proofs or the level −1
probes found in uncode on 22 Nov 2026.

## What the language guarantees

| Trap found in uncode | In lunna |
|---|---|
| NaN is not equal to itself; sorting a list with NaN breaks | `nan == nan`; NaN sorts after every number |
| Python: `True == 1`; equals and deepEquals disagreed | one `==`, structural; a boolean is never a number; `1 == 1.0` |
| JavaScript loses whole numbers past 2^53; Go wraps at 2^63 | whole numbers are exact at any size |
| Text order differs (UTF-16 units, code points, bytes) | text compares by code point; `len` counts characters |
| Go lists map keys in random order | `keys` of a record are always sorted |
| Division by zero gives infinity or NaN silently | division by zero is an error |
| Hidden state and side effects (why tap and memoize left level 0) | every value is immutable, every function pure; there is no I/O |
| A law is tested on the few values someone thought of | `law` is a keyword: every law runs on built-in edge cases plus random ones |
| A proof and the code can drift apart | a law can cite its Lean theorem; the runner fails if that theorem does not exist |

## For agents

- **Safer to run, not safe without limits.** lunna code cannot read or write files, open the network
  or keep state between runs, and it cannot loop forever: every test and every law case has a step
  budget (`--max-steps`, default 2,000,000). Memory is not bounded: a few steps that each double a
  value can ask for more memory than the machine has. Run untrusted lunna code with a memory limit.
- **Machine-readable.** `--json` returns one object: totals, and for each failure its kind, name,
  line, message and, for a law, the counterexample as named values.
- **Deterministic.** The same file gives the same result on every run and every machine; random
  law cases are seeded by the law's name.
- **One call to try an idea.** `lunna.py eval '<expression>' --use file.lunna --json`.
- **Small enough to hold in a prompt.** The whole language is on `implementations/lunna/AGENTS.md`.
- Exit codes: 0 all passed, 1 a failure, 2 bad usage.

## Syntax in one screen

```
# comment
use compose                              # load compose.lunna: same folder, else a level folder beside it
let limit = 10
fn add(a, b) = a + b
fn compose(f, g) = x => g(f(x))          # lambdas: x => e, (a, b) => e, () => e
test "adds" = add(2, 3) == 5
law commutes(a: Int, b: Int) = add(a, b) == add(b, a)
law assoc(f: Fn, g: Fn, h: Fn, x: Num) = ... proved "compose_assoc"   # a theorem in proofs/lean
```

Expressions: numbers, `"text"` (with `\u{1F600}`), `true`, `false`, `nothing`, `nan`, `inf`,
lists `[1, 2]`, records `{a: 1}` with `r.a`, `if c then a else b`, `let x = e in e`, calls `f(x)`,
and the operators `|| && == != < <= > >= + - * / %`, unary `!` and `-`.

Built in: `len map filter fold all any range keys get has type compare show fail try pair first
second sort is_nan codepoints hash canonical verify_signature`.

Law parameter types: `Int Num Bool Str List Any Fn Fn2 Pred`. Each has a fixed pool of edge cases
(`Num` includes NaN, −0.0, infinities and 2^53 + 1; `Str` includes "" and "😀"; `Any` mixes all).

## Limits (29 Nov 2026)
Every evaluation has a step budget (2,000,000 by default, `--max-steps N`). Building a value also
costs steps by its size: joining two lists, one step per element; joining two strings, one per 8
characters; multiplying, adding or subtracting whole numbers, one per 64 bits; `range(n)`, n steps.
And no value may pass a fixed size: a string of 10,000,000 characters, a list of 1,000,000
elements, a whole number of 1,000,000 bits (about 300,000 digits). Until this day the budget
counted evaluations only, so a few dozen steps could exhaust the machine: doubling a string 40
times ran 17 s and ended in MemoryError, and `range(10^12)` tried to build its list.

Since 25 Dec 2026 the work inside `==`, `<`, `show`, `hash` and every other built-in costs steps
too: one for each pair of values compared, one for each call of a built-in, and for a built-in that
reads a whole value one for each value inside it and one per 8 characters. Dividing large whole
numbers costs steps by the product of their sizes. A check of a signature costs 2,000. Until then that work was free. A list that holds one part twice, 40 times over, is
built in 200 steps and has 2^40 ends, so one `==` of two such lists never ended. A value too large
to write out is named in a report ("a list too large to show").

A whole number past about 1.8e308 has no decimal form: adding a decimal number to it, or dividing it
with a rest, is an error like any other. `has(xs, x)` looks for an element of a list by `==`. Two
files may not use each other. (25 Dec 2026)

Names starting with `__` are kept for the interpreter (29 Nov 2026): until then `__parent__`, the
link from a scope to the one around it, could be read as a record of every name in reach and
rebound with `let`.

## Not there yet

Levels 1 to 8, except `chain`, `signature`, `tap`, `memo`, `timeout`, `retry`, `fallback`, `try_catch`, `race`, `map`, `filter`, `reduce`, `pipe`, `select`, `split`, `merge`, `join`, `if_then`, `guard`, `loop`, `debounce`, `throttle` and `defer` (level 1), `record`, `result`, `option`, `validator`, `circuit_breaker`, `fetcher`, `pool`, `scheduler`, `batch`, `stream`, `emitter`, `iterator`, `list`, `lens`, `matcher` and `transformer` (level 2) and `gate`, `state_machine`, `queue`, `worker`, `cache`, `store`, `middleware`, `pipeline`, `router`, `monitor` and `api_client` (level 3), the models under `keeper`, `task_engine`, `event_bus`, `auth_system`, `api_gateway`, `notification_system`, `data_pipeline` and `bug_detector` (level 4) and under `toolbox`, `kept_machine`, `agent`, `cli_tool` and `web_service` (level 5) and `council`, `factory` and `evolver` (level 6) and `registry`, `federation` and `genesis` (level 7) and `observer` and `governor` (level 8); concurrency and time (so no debounce, and `timeout`, `retry` and `race` are the decision rules only: which outcome comes out and how long the waits are, with nothing actually waiting); user-defined law types;
a type checker; modules beyond `use` of a file in this or a neighbouring level folder; speed (it is a tree-walking interpreter).
