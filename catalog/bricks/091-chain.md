# 091 · chain

Level 1 (Molecules) · family: Audit trail · introduced 2026-11-22

## What it is

A log you can only add to, where any later change to a past entry can be found. The fundamental "this is what happened, in this order, and nobody edited it" primitive: the base for audit trails, decision records and approvals.

## Interface

```
GENESIS                       → "000…0" (64 zeros)
empty()                       → chain
append(chain, entry)          → chain            (a new chain; the old one is unchanged)
build(entries)                → chain            (append each entry, starting from empty)
head(chain)                   → text             (the seal of the last link, or GENESIS)
entries(chain)                → list of entries  (oldest first)
verify(chain)                 → boolean
first_broken(chain)           → position of the first bad link, or -1 (none)

Where:
  link:  { entry, prev, seal }
  chain: list of links, oldest first
  seal = hash([prev, entry])                     (the level 0 hash of a two-item list)
  prev = the seal of the link before, or GENESIS for the first link
```

## Built from

Imports, in the TypeScript code: [hash](090-hash.md) (level 0).

## Used by

[record](093-record.md) (level 2), [gate](094-gate.md) (level 3), [keeper](095-keeper.md) (level 4), [kept-machine](096-kept-machine.md) (level 5), [toolbox](097-toolbox.md) (level 5).

## Rules proved

11 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `chain_valid_is_build`: A valid chain holds nothing beyond its entries: it is the chain built from them.
- `chain_tamper_needs_collision`: The honest statement, with no assumption about the hash: if a chain was valid, one entry was changed to a different value, and the chain still verifies, then the tamperer holds two different entries with the same seal: a hash collision.
- `chain_tamper_breaks`: So when the seal never gives two entries the same value, a changed entry always breaks the chain.
- `chain_head_injective`: The head pins down the whole history: two lists of entries with the same head are the same list, when the seal never repeats (`hinj`) and never lands back on genesis (`hg`).
- `chain_link_stands_after_its_prev`: A link of a chain says where it stands: its `prev` is the head of the entries before it.
- `chain_only_the_tail_can_go`: (25 Dec 2026) Links taken out of a chain, moved or repeated break it: a chain that verifies and is made only of links of another that verifies is that other one with its tail cut, or whole.
- `chain_kept_stamp_pins_the_log_before_it`: A stamp kept earlier pins the log up to it: a chain that verifies and holds, anywhere, the head that the log `es` once had starts with that log, link for link.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/chain` |
| Python | `implementations/python/level-1/chain` |
| Go | `implementations/go/level-1/chain` |
| Rust | `implementations/rust/level-1/src/chain.rs` |
| lunna | `implementations/lunna/level-1/chain.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/chain` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/chain_diff.py`, 300 cases.

## Faults found

5 rows in `BUGS.md`: 2 failed the spec as it stood, 1 were choices where the spec was silent, 0 were missing parts, 2 were wrong statements in the spec. Rows 661, 692, 778 to 780.

## Limits and open points

**What it does not do**

- **A cut tail.** Dropping the newest links leaves a chain that verifies. Only the head shows it,
  so keep the head somewhere the log's keeper cannot change (another system, a signed receipt).
  A head kept earlier still serves when the chain has gone on: a chain that verifies and holds that
  seal anywhere starts with the links there were when it was kept
  (`chain_kept_stamp_pins_the_log_before_it`). It says nothing about the links after it.
- **A full rewrite.** Someone who can replace every link from a point onward, and the head you
  kept, has a valid chain. The chain shows edits; it does not stop them or say who made them.
  Who wrote an entry is the job of signing (level −1, contract 12) and of the levels above.
- **Time.** An entry carries a time only if the caller puts one in it.

- Still open: Chain (level 1): `append` copies the log, so building a log of n entries still costs time growing with n squared, though row 522 removed the larger cost above it.

## Spec

`specs/level-1/chain/SPEC.md`, `specs/level-1/chain/SCENARIOS.md`
