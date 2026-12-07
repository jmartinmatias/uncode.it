# 098 · valid-text

Level 0 (Axioms) · family: Audit trail · introduced 2026-12-07

## What it is

Says whether a text is valid Unicode, and repairs a text that is not, in one way that is the same in every language. A JSON escape such as `"\ud800"` gives a lone surrogate: half of a pair, which is not a character and has no UTF-8 form. A Go string can hold bytes that are not UTF-8. A brick that hashes, stores or compares text has to decide what such text is. Until 7 Dec 2026 three bricks decided it each in their own code (level 0 `hash`, level 2 `record`, level 4 `keeper`), and those three copies gave three recorded faults (BUGS.md, 29 Nov, 30 Nov and 6 Dec 2026). This brick is that decision, written once and proved.

## Interface

```
valid(text)        -> boolean     // true exactly when the text is valid Unicode
repaired(text)     -> text        // the text, with what is not valid read as U+FFFD
validValue(value)  -> boolean     // true exactly when every text in the value is valid
```

Names follow each language: `valid`, `repaired`, `valid_value` in Python (folder `valid_text`) and lunna; `valid`, `repaired`, `validValue` in TypeScript; `Valid`, `Repaired`, `ValidValue` in Go (package `validtext`). In lunna `repaired` gives the code points of the repaired text, because lunna cannot make a text out of code points; `valid_points` and `repaired_points` are the same two on a list of code points. Rust text is always valid, so Rust has no brick to call: `valid_text.rs` holds the model the theorems are about (`valid`, `repaired`, `encoded` on code points) and Go's rule on bytes (`valid_bytes`, `repaired_bytes`).

## Built from

Imports no other brick.

## Used by

[record](093-record.md) (level 2).

## Rules proved

25 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `valid_text_repaired_is_valid`: Repaired text is valid.
- `valid_text_repaired_of_valid`: Repairing valid text changes nothing.
- `valid_text_repaired_twice`: Repairing twice is repairing once.
- `valid_text_valid_iff_unchanged`: A text is valid exactly when repairing it changes nothing.
- `valid_text_repaired_not_longer`: Repairing never makes a text longer (a joined pair makes it shorter).
- `valid_text_valid_append`: Two valid texts side by side are valid, and a valid text cut in two gives two valid texts.
- `valid_text_repair_is_not_piecewise`: Repair is of the whole text, not of its pieces: a pair cut in two is two U+FFFD, the pair in one piece is one character.
- `valid_text_repair_collides`: Two different texts can repair to the same text, and then they have the same bytes.
- `valid_text_encoded_of_repaired`: The bytes of a text are the bytes of its repair: hash cannot tell a text from its repair.
- `valid_text_invalid_has_a_twin`: Every text that is not valid has a twin: another text, its repair, with the same bytes.
- `valid_text_valid_never_collide`: Two valid texts that repair alike are the same text: valid keys never collide.
- `valid_text_utf8_one_to_one`: The UTF-8 of a code point, with anything after it, gives back the code point and the rest: no code point's bytes are the start of another's.
- `valid_text_same_bytes_same_text`: Two valid texts with the same bytes are the same text.
- `valid_text_join_range`: A pair stands for a character outside the sixteen-bit range, never a surrogate.
- `valid_text_join_one_to_one`: Two different pairs stand for two different characters.
- `valid_text_value_valid_iff`: A value is valid exactly when every text in it, keys included, is valid.
- `valid_text_value_limit_accepts_valid`: The check with a depth limit never refuses a value that is valid.
- `valid_text_value_limit_can_miss`: A check with a depth limit can let text through that is not valid, when it lies deeper than the limit: here limit 1, and a lone surrogate two lists down.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-0/valid-text` |
| Python | `implementations/python/level-0/valid_text` |
| Go | `implementations/go/level-0/valid-text` |
| Rust | `implementations/rust/level-0/src/valid_text.rs` |
| lunna | `implementations/lunna/level-0/valid_text.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/valid-text` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/valid_text_diff.py`, 3000 cases.

## Faults found

No row of `BUGS.md` names this brick.

## Limits and open points

**Limits**

- Go's `ValidValue` does not look at text nested more than 1000 levels deep (`MaxDepth`). Python and TypeScript have no such limit; Python stops with a RecursionError near its own recursion limit, which is about 500 levels of lists. So a value 1001 levels deep with text at the bottom that is not valid is accepted in Go and refused in TypeScript. `record` had this limit before this brick and still has it.
- The brick does not make a text canonical in any other sense: it does not normalise (NFC, NFD), and it keeps U+0000, unassigned code points and noncharacters such as U+FFFF.
- A lone surrogate cannot reach Go or Rust code from JSON: Go's reader has repaired it, and Rust's text cannot hold it. What `valid` answers there is about bytes.
- lunna's built-in `hash` and `canonical` live in the lunna runner, not in a brick file, and keep their own two lines that do this repair; `scripts/valid_text_diff.py` checks them against this brick.

## Spec

`specs/level-0/valid-text/SPEC.md`, `specs/level-0/valid-text/SCENARIOS.md`
