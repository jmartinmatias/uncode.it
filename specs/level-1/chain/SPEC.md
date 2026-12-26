# SPEC: chain

## Purpose
A log you can only add to, where any later change to a past entry can be found. The fundamental
"this is what happened, in this order, and nobody edited it" primitive: the base for audit trails,
decision records and approvals.

## Interface (pseudocode)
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

## Behavior
- A link is good when its `prev` equals the seal before it and its `seal` equals `hash([prev, entry])`.
- `verify` is true when every link is good; the empty chain verifies.
- A value that is not a list of links does not verify, and `first_broken` gives position 0 for it. Neither raises an error. (Go takes only a list of links, by its types.)
- A chain made with `append` or `build` always verifies, and `entries` gives back what was put in.
- Change one entry and leave the rest: `verify` is false and `first_broken` is that position.
- **`first_broken(chain, known)`** (Python, TypeScript and Go, 25 Dec 2026) takes how many links at the
  start the caller has checked already, 0 when not said. They are not hashed again; the link after them
  must still follow from the last of them. Whoever says a number that is not true is not told. It is
  for a caller that made those links itself: the keeper works out the first record of a file, which can
  be megabytes.
- Change one entry and recompute its seal: the next link's `prev` no longer matches, so that link breaks.
- Remove or swap links other than cutting the tail: `verify` is false. Proved in Lean on a model
  (25 Dec 2026, `chain_only_the_tail_can_go`): a chain that verifies and is made only of links of
  another that verifies is that other one, whole or with its tail cut. So links taken out, moved
  or repeated show without a kept head.
- An entry is compared by content, as level 0 `hash` does: `1` for `1.0`, or the same keys in another order, is not a change.
- An entry can be any value `hash` accepts, nested at most 199 lists deep: a seal is taken over a list that holds the entry, one level deeper, and `hash` stops at 200. A function has no hash, so appending one is an error.
- The same entries in the same order give the same head in every language.

## What it does not do
- **A cut tail.** Dropping the newest links leaves a chain that verifies. Only the head shows it,
  so keep the head somewhere the log's keeper cannot change (another system, a signed receipt).
  A head kept earlier still serves when the chain has gone on: a chain that verifies and holds that
  seal anywhere starts with the links there were when it was kept
  (`chain_kept_stamp_pins_the_log_before_it`). It says nothing about the links after it.
- **A full rewrite.** Someone who can replace every link from a point onward, and the head you
  kept, has a valid chain. The chain shows edits; it does not stop them or say who made them.
  Who wrote an entry is the job of signing (level −1, contract 12) and of the levels above.
- **Time.** An entry carries a time only if the caller puts one in it.

## Proofs
`proofs/lean/Uncode/Level1.lean`: `chain_build_valid`, `chain_entries_build`, `chain_valid_is_build`,
`chain_tamper_needs_collision` (an edit that still verifies means two different entries with the
same seal, with no assumption about the hash), `chain_tamper_breaks`, `chain_head_injective`,
`chain_only_the_tail_can_go` (links taken out, moved or repeated show; 25 Dec 2026),
`chain_kept_stamp_pins_the_log_before_it` (25 Dec 2026).
The last four assume a seal that never gives the same value for two different inputs (`hinj`).
That is an ideal no real hash meets: SHA-256 has colliding inputs, and the working assumption
is only that nobody can find them. Read those four as "a changed chain is detected unless a
collision was found", which is what `chain_tamper_needs_collision` proves outright. None of
them is a statement about SHA-256 itself.

## Why It Exists
Level 0 `hash` gives one value a fingerprint. `chain` gives a history a fingerprint: each seal
covers its entry and everything before it. Levels above use it to record what an agent did,
which rule allowed it and who approved it, in a form a third party can check.
