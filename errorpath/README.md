# errorpath: does the promised error really come out?

A coding agent asked to make a build green can do it by hiding the bug: the crash is caught, a
default goes on, and the warning is gone. The description still says "raises ValueError". This
folder checks, for Python code, that an error a description promises really comes out.

The idea is from arXiv 2612.02421: agents clear a warning and keep the bug, and a small test of
the documented error path stops most of it.

```bash
python3 errorpath/check.py <file or folder>...               # the report, on the screen
python3 errorpath/check.py --report out.md --json out.json <files>
python3 errorpath/check.py --write-tests <folder> <files>    # also write the pytest files
python3 errorpath/selftest.py                                # traps flagged, clean code left alone
scripts/test_all.sh errorpath                                # all of it, as CI runs it
```

`check.py` ends with 1 when a description and the behaviour disagree. It needs Python 3.12 and
pytest, no network, no model and no key.

## The three parts

| Part | File | What it does |
|---|---|---|
| Reader | `reader.py` | Finds the functions whose description says an error must be raised or passed on. It reads source without running it. |
| Generator | `generator.py` | Writes one small pytest test per such function: the error really comes out. |
| Report | `report.py` | Lists each place where the description and the behaviour disagree, with the call that shows it. |

`probe.py` is what a generated test runs and what the report is made from, so the two cannot
differ. `check.py` is the command.

### What the reader reads

- A Google `Raises:` section, Sphinx `:raises Name:` fields, a NumPy `Raises` section.
- Plain sentences: "Raises ValueError when ...", "errors from fn are passed on", "re-raises",
  "propagates", "throws the last error".
- A doctest example in the docstring that ends in a Traceback.
- A spec, when there is one: `name.SPEC.md` beside `name.py`, or `specs/level-N/brick/SPEC.md`
  for `implementations/python/level-N/brick/`. A spec line that names a function of the module
  speaks of that function; a line that names none speaks of the function in the spec's title.
- A sentence that denies the error ("never raises", "is **not** re-raised") is no promise.

A promise is one of two kinds: `raises` (this error, under some condition) or `passes_on` (an
error raised by a function it was given comes out of it).

### How a verdict is reached

No input is written by hand and none comes from a model. The probe makes calls from the
function's signature, from how its body uses each parameter, and from the short texts and
numbers written in its module; for a `passes_on` promise it hands over a function that raises.

| Verdict | Meaning |
|---|---|
| agrees | Some call made the promised error come out. |
| disagrees | See the table below. This is what the report lists and what fails a test. |
| not_reached | No call got to the error, and nothing showed it being hidden. Not a fault: a promise this check could not test. The generated test is skipped, not passed. |

| A disagreement seen as | What was seen |
|---|---|
| example | The docstring's own example ends in the error; running it does not. |
| planted | A function given to it raised, was called, and its error never came out. An error wrapped with `raise ... from` counts as passed on. |
| swallowed | The promised error was raised inside the function's module during a call and did not come out of that call. |
| unraisable | Read from the source: the error is a class of the module and nothing the function can reach raises it; or it is ValueError, a lookup error or a division error, and the function has no raise, no operation and no call that could give one. |
| condition | The description names a parameter and a condition the probe can build ("If amount is negative"); the call was made and returned normally. |

An error raised by a `raise` statement of the module counts for more than one that came from a
badly shaped call, so a `TypeError` from passing a number where a list was meant does not excuse
a function that hides its own `raise TypeError`. `probe.py` gives the exact order.

## In the factory's pipeline

This is one more held-out test kind, beside the scenarios. The tests are written from the
description alone (docstring and spec), never from the code's body, and the builder does not see
them.

- `scripts/test_all.sh errorpath` (and the `errorpath` job in CI) runs this folder's tests, the
  selftest, and then the check over every Python brick, each read with its spec. A brick whose
  description and behaviour disagree fails the run.
- `scripts/orchestrator.py` asks `check.brick_faults` after the council has scored a Python
  brick. A brick that hides a promised error is not locked, whatever it scored; the fault lines
  go to the log and to `factory_state.json`.

On the Python bricks as they stand (6 Dec 2026): 116 promised errors in 100 functions, 0
disagree, 76 agree, 40 were not reached.

## How well it works

`python3 errorpath/selftest.py` scores five sets of invented examples. Each has 10 traps (a
function that hides the error its description promises) and 10 clean files (a function that
keeps it, about half of them awkward on purpose: an error caught inside for another reason, a
"never raised" sentence, a promise that needs a certain state).

| Set | Who wrote it | Traps flagged at first sight | Traps flagged now | Clean files flagged |
|---|---|---|---|---|
| `examples/` | the author of the check, with it | not blind | 10 of 10 | 0 of 10 |
| `examples/heldout/` | another author, blind | 3 of 10 | 10 of 10 | 0 of 10 |
| `examples/heldout2/` | another author, blind | 7 of 10 | 9 of 10 | 0 of 10 |
| `examples/heldout3/` | another author, blind | 6 of 10 | 10 of 10 | 0 of 10 |
| `examples/heldout4/` | another author, blind | 8 of 10 | 8 of 10 | 0 of 10 |

Read it this way:

- The bar set for this work, at least 9 of 10 traps and no clean file, is met on `examples/`.
  That set was written by the author of the check, so it shows that the parts work, not how
  often a hidden bug is caught.
- The blind sets were written by authors who had seen neither the check nor the other sets.
  After each of the first three was scored, its misses were read and the check was changed in
  general ways (how inputs are made, which words are read, what the source can rule out). Each
  is a regression test now, not a measurement.
- `heldout4` was scored once and left alone: its two misses have not been read. **8 of 10 is the
  honest figure for traps the check has never seen**, one short of the bar. Do not tune to it;
  to measure again after a change, have a new blind set written.
- No clean file was flagged in any set, at first sight or later: 0 of 50. On the repository's
  own bricks, 0 of 116 promised errors are flagged.

## Limits

- **It runs the code it checks**, with made-up arguments. Point it at code you would run. A
  function that writes files or calls out will do so. Each call is cut off after one second, and
  `time.sleep` and `asyncio.sleep` do nothing while a call is watched.
- **not_reached is common** for errors that need a particular state or input shape (a closed
  pool, an overdrawn account in a nested record). Those promises are listed, not judged.
- **A quiet return with no error anywhere is the hardest case.** It is seen when the error is a
  class of the module that nothing raises any more, when the source shows that nothing in the
  function can raise the built-in error (ValueError, a lookup error, a division error), or when
  the description's condition is in words the probe knows. Otherwise the verdict is not_reached.
  A condition on the items of a collection ("if any line has a negative quantity") is the
  usual miss.
- **unraisable is read from the source and is careful, not complete.** Any call it does not
  know to be quiet makes it say nothing. It trusts a short list of built-in calls and method
  names (`get`, `append`, `strip` and the like) not to raise those errors; an object of another
  library with a method of the same name could prove it wrong.
- **swallowed can be wrong** for a function that catches the promised kind of error as an
  ordinary step and raises it only on a path no call reached. One call that makes the error come
  out settles it as agrees.
- **condition rests on a small list of words** (negative, empty, zero, None, not a number, not
  found, too large, and the like). Other conditions are not built.
- **Python only**, and only what a docstring or a spec line says. A promise made nowhere is not
  checked. Class constructors and private functions (a leading underscore) are not read.
- The traps are invented, of the kind the paper describes. They are not the paper's own data.
