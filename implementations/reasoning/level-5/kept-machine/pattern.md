# kept-machine

## Pattern
Keep your place in a book that outlives you. Every time you move on to the next stage, write the stage down, with what you need to remember, before you do anything else. Whoever picks the work up reads the last line.

## Structure
- **A map of stages** and the moves allowed between them (the state machine).
- **One book** (the keeper's log). A move that is allowed is written down, with the stage reached and the few things to remember. A move that is not allowed is not written.
- **Nothing in your head.** Where you are is the last line of the book, never what you remember.
- **A number on each report.** If you are told "step 7 worked" twice, the second telling changes nothing.

## When to Use
- A piece of work with stages that may be interrupted and resumed, by you or by someone else.
- Several workers who must agree on where the work stands.
- You want to show afterwards the order in which things happened.

## Composition
The map is the state-machine (level 3); the book is the keeper (level 4). With the toolbox beside it, the tool calls and the stages are in the same book, in order.

## Failure Modes
- **Writing your whole notebook into the book.** Everything remembered is copied at every move; keep it to a counter and a few facts.
- **Doing something to the world as part of "moving on".** If you are interrupted after doing it and before writing the move down, the next person does it again. Do such things through the clerk who does things once.
- **Changing the map so that the last line names a stage that no longer exists.** The book is refused until the map knows that stage again.

## Rules Proved (25 Nov 2026)
Proved in `proofs/lean/Uncode/Level5.lean` (`kept_*`) on a model; the implementation is tested against them.
- **The last line is where you are.**
- **A move that is refused leaves no line.**
- **Stop anywhere, resume, and the book reads the same as if you had not stopped.**
- **The same report twice is one line.**

## Antidotes
If the stages never need to outlive the program, a plain state machine is enough; the book only earns its keep when someone else, or a later you, must find the place.
