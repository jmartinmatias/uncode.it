# 093 · record

Level 2 (Compounds) · family: Audit trail · introduced 2026-11-22

## What it is

A decision record: who did what, under which rule, and when, kept in a level 1 chain. The log an auditor reads to answer "what did the agent do, what allowed it, and has anyone changed the answer since".

## Interface

```
make(who, what, rule, when, detail?)  → record            (error when badly formed)
is_record(x)                          → boolean
is_when(x)                            → boolean
add(log, record)                      → log               (a new log; error when refused)
check(log)                            → { ok, at, reason }
by(log, field, value)                 → list of records
receipt(log)                          → { count, head, from, to }   (and `records` when some entries are not records)

Where:
  record: { who, what, rule, when, detail }   exactly these five fields
  who, what, rule: text, not empty            (who acted, what they did, the id of the rule that allowed it)
  every text in a record, the keys and texts inside detail included, is valid Unicode
  when: UTC time as text, "2026-11-22T10:00:00Z"   (20 characters, this shape only)
  detail: any value level 0 hash accepts, nested at most 198 lists and objects deep; nothing when not given
  log: a level 1 chain whose entries are records
```

## Built from

Imports, in the TypeScript code: [hash](090-hash.md) (level 0), [valid-text](098-valid-text.md) (level 0), [chain](091-chain.md) (level 1).

## Used by

[gate](094-gate.md) (level 3), [keeper](095-keeper.md) (level 4).

A change here reaches 4 bricks in all. Beyond the ones above, through them: [kept-machine](096-kept-machine.md) (level 5), [toolbox](097-toolbox.md) (level 5).

## Rules proved

7 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `record_add_appends`: An accepted entry goes on as the newest (the head of the list, which keeps the newest first) and nothing before it changes.
- `record_add_keeps_good`: Adding to a good log gives a good log: the step by which every log made only with `add`, from a good start, stays good.
- `record_add_accepts`: A good record dated no earlier than the newest one always gets in, equal times included.
- `record_add_refuses`: Something that is not a good record never gets in.
- `record_add_refuses_the_past`: An entry dated before the newest one never gets in.
- `record_newest_is_latest`: In an ordered log the newest entry carries the latest time of all.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/record` |
| Python | `implementations/python/level-2/record` |
| Go | `implementations/go/level-2/record` |
| Rust | `implementations/rust/level-2/src/record.rs` |
| lunna | `implementations/lunna/level-2/record.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/record` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/record_diff.py`, 400 cases.

## Faults found

10 rows in `BUGS.md`: 5 failed the spec as it stood, 3 were choices where the spec was silent, 2 were missing parts, 0 were wrong statements in the spec. Rows 480 to 481, 522 to 524, 645, 655 to 658.

## Limits and open points

**What it does not do**

- **It does not read the clock.** The caller passes `when`, taken from the level −1 clock. This
  keeps the brick pure and lets lunna, which has no clock, run it. A caller can therefore lie
  about the time, except that it cannot date a record before the previous one.
- **It checks the shape of the time, not the calendar.** "2026-99-99T99:99:99Z" passes.
- **It does not check that `who` is who they say, or that `rule` exists or allowed the action.**
  Proving who wrote a record is signing (level −1, contract 12); checking the rule and requiring
  an approval are the next bricks up.
- **A cut tail** still checks out, as for any chain: keep the receipt elsewhere.

- Still open: Record, seen on 7 Dec 2026 and left by the owner's word: a surrogate pair held as two code points in a Python string is one character to hash and invalid to record. It is in the spec.

## Spec

`specs/level-2/record/SPEC.md`, `specs/level-2/record/SCENARIOS.md`
