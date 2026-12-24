# Cross-pollination

Here is something that happened in this repository. Hash, record and the keeper each had to deal
with text that is not valid Unicode, and each had its own check. The three disagreed, and that
caused three recorded faults. What settled it was one small brick under all three.

A good idea in one corner of a project is usually a good idea in another, if somebody carries it
there. This page keeps track of the carrying: ideas that started in one part of the project and
were taken to another, with what each move found. Then the moves that have not been made and look
worth making. The first list is a record; the second is a list of invitations.

## Moves already made

### From the audit trail to every level: compare the code with the Lean definition

**Where it started.** The gate (level 3). Its Lean definition was run through Lean's interpreter
beside the code in three languages on random cases, and every answer had to agree.

**Where it went.** To the comparison scripts, which cover most bricks of levels 0 to 10 in five languages
([gaps.md](gaps.md) lists the rest). One of them, `scripts/pure_diff.py`, is a single driver with a table for 42 plain
functions of levels 0 to 2 (7 Dec 2026).

**What it found.** The comparison catches what a hand-written test does not think of: an order
that changes from run to run, a result that grows on a second call, a boundary off by one. When
Rust and lunna were added to the 37 scripts that lacked them, they found one fault (the lunna
record search, row 645) and showed two gaps in the scripts' own cases.

**The rule that came out of it.** After a comparison agrees, plant faults in the code one at a
time and check that each is caught. A comparison that catches no planted fault proves nothing.

### From three bricks to one: valid-text

This is the story the page opened with.

**Where it started.** Hash, record and the keeper each had their own check of text that is not
valid Unicode. The three disagreed, and that caused three recorded faults.

**Where it went.** One level 0 brick, [valid-text](bricks/098-valid-text.md), with its own proof,
under all three.

**What it found.** Putting the copies side by side showed two more differences in record,
and that the Python package builder skipped any brick with a dash in its name (row 648).

**The test it had to pass first.** A shared brick is worth it when the copies have already
disagreed. A window brick ("count events in the last N seconds") was considered the same week and
dropped: of its three supposed users one was a different rule, one had no recorded fault, and the
third alone did not justify a brick.

### From outside users to level 5: toolbox and kept-machine

**Where it started.** Two programs written by outside users on the keeper, `examples/errand-runner/`
and `examples/agent-harness/`. Each README lists what its author had to write by hand.

**Where it went.** Those lists became two bricks: [toolbox](bricks/097-toolbox.md) and
[kept-machine](bricks/096-kept-machine.md). A third program, `examples/release-bot/`, was then
written on them, and its report led to tools that are safe to repeat after a kill and tools bound
to a stage of the workflow.

**The rule that came out of it.** A level 5 brick is written from what a real program had to write
twice, not from what seems useful.

### From the keeper to the foundations: the storage contract

**Where it started.** The keeper's save: write a temporary file, sync it, rename it, sync the folder.
The code relied on it; nothing stated it.

**Where it went.** A model at level −2 with its own proof (`specs/level-neg2/STORAGE.md`), then
back out to every place that writes a file: it showed four writes near the save path that skipped
a step, in the keeper and in nolo.

### From Lean to a small language: laws that cite their proof

**Where it started.** The theorems in `proofs/lean`.

**Where it went.** lunna, where a law in a brick's file names the Lean theorem it restates
(`proved "name"`), is run on generated cases, and the suite checks that the named theorem exists.

### From code to prose: the reasoning patterns

Each brick is also written as a pattern for a person or a model to think with
(`implementations/reasoning/`). This move went one way only: nothing has yet come back from the
patterns to the code.

## Moves not made yet

Now the invitations. Each of these is a pattern that already shows in the records. The evidence is
given so that you can check the claim before you spend an afternoon on it.

### A rule for what is handed out

**The evidence.** The same fault was found brick after brick: the brick kept the caller's own
object, or handed out its own, so a later change by the caller changed the brick's answers. About 50
rows of `BUGS.md` speak of a copy, across more than 30 bricks from level 1 to level 10.

**The move.** One stated rule for every brick that keeps state: what comes in is copied, what goes
out is a copy or cannot be written to. Then a test of that rule that every such brick runs, in
place of one hand-written test per brick.

### A rule for asking twice

**The evidence.** Results that piled up across calls were found in the transcender, the synthesizer,
the philosopher and the mirror (rows 558, 563, 581, 606): a second call returned the first call's
answers again.

**The move.** One property, run on every query function of every brick: asking twice with nothing
changed in between gives the same answer. It is cheap to state and can be run by a generic harness.

### Ids that belong to an instance

**The evidence.** Ids from a counter shared by the whole process, or from the clock, were replaced by
ids numbered per instance in five bricks of levels 8 to 10 (discoverer, philosopher, empathy,
narrative, mirror).

**The move.** One small id helper at level 1 or 2 with that behaviour proved, under the bricks that
now each do it by hand. It must pass the same test as valid-text: only where the copies have
disagreed.

### The comparison for levels 0 to 2

**The evidence.** Until 7 Dec 2026, 55 bricks had no comparison against the Lean definitions, most
of them at levels 0 to 2, where the bricks are small and the method is cheapest.

**The move.** One generic driver for plain functions: a table gives each brick's Lean definition and
its call in each language, and the driver makes the cases and compares. This one has now been made:
`scripts/pure_diff.py` covers 42 bricks. [gaps.md](gaps.md) lists those still without a
comparison; five of them take time from a real clock and need another way.

### Composition in the code, not only in the specs

**The evidence.** [lineage.md](lineage.md) is read from imports. Most bricks of levels 1 and 2
import nothing: they are written from scratch, though their specs describe them as built from
lower bricks. Ten level 1 bricks are proved in Lean to be level 0 bricks combined; their code does
not use them.

**The move.** Either build the code from the lower bricks where the proof already says it can be,
or say in the specs that the levels are a reading order and not an import order. Both are honest;
the present state is neither.

### The gate outside agents

**The evidence.** The gate knows nothing about agents: it takes a request, a rule and approvals.

**The move.** The same log under other things that need "allowed, approved, once": a deploy step in
a pipeline, a change to a production setting, a payment run. `examples/release-bot/` is the nearest
existing case.

### The storage model under other writers

**The evidence.** Only the keeper and nolo write files durably. Any future brick that persists
state (a cache on disk, a queue that survives a restart) will need the same four steps.

**The move.** When a second brick needs it, lift the keeper's save into a brick with the level −2
proof under it. Not before: today it has one user.
