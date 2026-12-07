# 098 · valid-text

Level 0 (Axioms) · family: Audit trail · introduced 2026-12-07

## What it is

Says whether a text is valid Unicode, and repairs a text that is not, in one way that is the same in every language. A JSON escape such as `"\ud800"` gives a lone surrogate: half of a pair, which is not a character and has no UTF-8 form. A Go string can hold bytes that are not UTF-8. A brick that hashes, stores or compares text has to decide what such text is. Until 7 Dec 2026 three bricks decided it each in their own code (level 0 `hash`, level 2 `record`, level 4 `keeper`), and those three copies gave three recorded faults (BUGS.md, 29 Nov, 30 Nov and 6 Dec 2026). This brick is that decision, written once and proved.

## Interface

```
valid(text)        -> boolean     // true exactly when the text is valid Unicode
repaired(text)     -> text        // the text, with what is not valid read as U+FFFD
tooDeep(value, limit?)    -> boolean   // true when more than `limit` lists and objects lie one inside the other
validValue(value, limit?) -> boolean   // true exactly when the value is not too deep and every text in it is valid
MAX_DEPTH = 200                        // the limit when none is given
```

Names follow each language: `valid`, `repaired`, `too_deep`, `valid_value`, `MAX_DEPTH` in Python (folder `valid_text`); the same in lunna, where the limit is given to `too_deep_within` and `valid_value_within` and the constant is `max_depth`; `valid`, `repaired`, `tooDeep`, `validValue`, `MAX_DEPTH` in TypeScript; `Valid`, `Repaired`, `TooDeep(value, limit)`, `ValidValue(value)`, `ValidValueWithin(value, limit)`, `MaxDepth` in Go (package `validtext`). In lunna `repaired` gives the code points of the repaired text, because lunna cannot make a text out of code points; `valid_points` and `repaired_points` are the same two on a list of code points. Rust text is always valid, so Rust has no text to check: `valid_text.rs` holds the model the theorems are about (`valid`, `repaired`, `encoded` on code points; `depth`, `fits`, `value_valid`, `value_checked` on a value), Go's rule on bytes (`valid_bytes`, `repaired_bytes`), and `too_deep(value, limit)` with `MAX_DEPTH`, which the Rust `hash` and `record` use.

## Built from

Imports no other brick.

## Used by

[record](093-record.md) (level 2).

A change here reaches 5 bricks in all. Beyond the ones above, through them: [gate](094-gate.md) (level 3), [keeper](095-keeper.md) (level 4), [kept-machine](096-kept-machine.md) (level 5), [toolbox](097-toolbox.md) (level 5).

## Rules proved

36 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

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
- `valid_text_fits_iff_depth`: The count the code keeps is the depth: a value fits a limit exactly when it is no deeper.
- `valid_text_value_checked_cannot_miss`: The check with the rule cannot miss: a value it accepts holds no text that is not valid, at any depth and with any limit.
- `valid_text_value_checked_exact_within`: Within the limit the check is exact: the value is accepted exactly when every text in it is valid.
- `valid_text_value_too_deep_refused`: Beyond the limit the value is refused, whatever its texts are.
- `valid_text_value_accepted_fits_and_is_valid`: With the limit of every language: a value that is accepted is no deeper than 200 and holds no text that is not valid.
- `valid_text_value_checked_closes_the_hole`: The value the old check let through (limit 1, a lone surrogate two lists down) is refused.
- `valid_text_value_limit_exact_within`: Within its limit the old check was exact too: it missed only below it.
- `valid_text_fits_greater_limit`: A value that fits a limit fits every greater one: what `record` takes with its smaller limit, `hash` takes with the whole one.
- `valid_text_wrapped_twice_fits`: A value put into a list, or into an object, is one level deeper and no more.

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

3 rows in `BUGS.md`: 1 failed the spec as it stood, 1 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 655, 658, 660.

## Limits and open points

**Limits**

- The limit is on lists and objects, not on size: a list of a million texts is 1 deep.
- `hash` (level 0) refuses a value more than `MAX_DEPTH` deep with its own error ("hash: a value nested deeper than 200 lists and objects has no canonical encoding"). `record` (level 2) refuses detail more than `MAX_DEPTH − 2` = 198 deep, because a record is sealed with two levels around its detail (`valid_text_wrapped_twice_fits`).
- Python's `hash` still recurses, 200 levels at most now, and needs about 410 calls of Python's 1000 for a value at the limit. A caller that is itself more than about 580 calls deep when it hashes such a value still gets a RecursionError. Nothing in this library is.
- A Rust value is freed level by level by Rust itself, with a call for each level, so the Rust tests of plain values stay at 1,001 levels. The model of a value in `valid_text.rs` is freed without recursion and is tested at 100,000.
- lunna's functions recurse, 200 levels at most; the lunna runner gives them the stack for it. lunna's built-in `hash` refuses a value deeper than 200 and the lunna `record` detail deeper than 198, as the others do.
- The brick does not make a text canonical in any other sense: it does not normalise (NFC, NFD), and it keeps U+0000, unassigned code points and noncharacters such as U+FFFF.
- A lone surrogate cannot reach Go or Rust code from JSON: Go's reader has repaired it, and Rust's text cannot hold it. What `valid` answers there is about bytes.
- lunna's built-in `hash` and `canonical` live in the lunna runner, not in a brick file, and keep their own two lines that do this repair; `scripts/valid_text_diff.py` checks them against this brick.

## Spec

`specs/level-0/valid-text/SPEC.md`, `specs/level-0/valid-text/SCENARIOS.md`
