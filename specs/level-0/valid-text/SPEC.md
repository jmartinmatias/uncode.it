# SPEC: valid-text

## Purpose
Says whether a text is valid Unicode, and repairs a text that is not, in one way that is the same in every language. A JSON escape such as `"\ud800"` gives a lone surrogate: half of a pair, which is not a character and has no UTF-8 form. A Go string can hold bytes that are not UTF-8. A brick that hashes, stores or compares text has to decide what such text is. Until 7 Dec 2026 three bricks decided it each in their own code (level 0 `hash`, level 2 `record`, level 4 `keeper`), and those three copies gave three recorded faults (BUGS.md, 29 Nov, 30 Nov and 6 Dec 2026). This brick is that decision, written once and proved.

## Composed From
Nothing. It is a level 0 brick. `hash` (level 0), `record` (level 2) and `keeper` (level 4) are built on it.

## Interface (pseudocode)
```
valid(text)        -> boolean     // true exactly when the text is valid Unicode
repaired(text)     -> text        // the text, with what is not valid read as U+FFFD
tooDeep(value, limit?)    -> boolean   // true when more than `limit` lists and objects lie one inside the other
validValue(value, limit?) -> boolean   // true exactly when the value is not too deep and every text in it is valid
MAX_DEPTH = 200                        // the limit when none is given
```

Names follow each language: `valid`, `repaired`, `too_deep`, `valid_value`, `MAX_DEPTH` in Python (folder `valid_text`); the same in lunna, where the limit is given to `too_deep_within` and `valid_value_within` and the constant is `max_depth`; `valid`, `repaired`, `tooDeep`, `validValue`, `MAX_DEPTH` in TypeScript; `Valid`, `Repaired`, `TooDeep(value, limit)`, `ValidValue(value)`, `ValidValueWithin(value, limit)`, `MaxDepth` in Go (package `validtext`). In lunna `repaired` gives the code points of the repaired text, because lunna cannot make a text out of code points; `valid_points` and `repaired_points` are the same two on a list of code points. Rust text is always valid, so Rust has no text to check: `valid_text.rs` holds the model the theorems are about (`valid`, `repaired`, `encoded` on code points; `depth`, `fits`, `value_valid`, `value_checked` on a value), Go's rule on bytes (`valid_bytes`, `repaired_bytes`), and `too_deep(value, limit)` with `MAX_DEPTH`, which the Rust `hash` and `record` use.

## Behavior

### What a text is in each language
- Python, lunna: a list of code points. A code point from D800 to DFFF is a surrogate.
- TypeScript: a list of 16-bit units. A unit from D800 to DBFF (a high surrogate) followed by one from DC00 to DFFF (a low surrogate) is a pair and stands for one character above FFFF. Any other surrogate is a lone surrogate.
- Go: bytes.

### valid
- Python, lunna: valid exactly when the text holds no surrogate at all.
- TypeScript: valid exactly when the text holds no lone surrogate.
- Go: valid exactly when the bytes are valid UTF-8: no byte that starts nothing, no sequence cut short, no sequence longer than it need be, no surrogate written as three bytes, nothing above 10FFFF.
- The empty text is valid. U+FFFD itself is valid. U+0000, U+FFFF and U+10FFFF are valid.
- A high surrogate followed by a low one, held as two code points, is not valid in Python and lunna: Python holds the character itself as one code point, and a text read from JSON never has the two. In TypeScript the two units are the character, so the text is valid. This is the one place where the same numbers are judged differently, and it follows from what a text is in each language.

### repaired
- Valid text comes back as it is.
- Python, lunna: each high surrogate that is followed by a low one is joined with it into the one character the pair stands for (0x10000 + (high − 0xD800) × 0x400 + (low − 0xDC00)). Every other surrogate is read as U+FFFD, one U+FFFD for each.
- TypeScript: every lone surrogate is read as U+FFFD, one for each. A pair is kept. This is the same rule: the pair is already the character.
- Go: every byte that is not part of a valid UTF-8 sequence is read as U+FFFD, one U+FFFD for each such byte. So a three-byte character cut after two bytes gives two U+FFFD, and a surrogate written as three bytes gives three. This is what Go's JSON writer stores and what `string([]rune(s))` gives. It is not what Rust's `from_utf8_lossy` or Python's `errors="replace"` give: those read a sequence cut short as one U+FFFD.
- Repair is what the UTF-8 encoder of TypeScript does (`Buffer.from(text, 'utf8')`) and what Go's JSON reader does to a `\u` escape before any Go code sees the text. So the UTF-8 bytes of `repaired(text)` are the bytes every language hashes and stores for that text.

### tooDeep
- The depth of a value is how many lists and objects lie one inside the other in it. A text, a number, a boolean, nothing: 0. An empty list or object: 1. A list or object: one more than the deepest thing it holds. So a text under 200 lists is 200 deep, and an empty list under 200 lists is 201 deep.
- `tooDeep(value, limit)` is true exactly when the depth is more than the limit. The limit is `MAX_DEPTH`, 200, when none is given.
- It does not depend on the texts of the value, nor on the order in which a language walks an object.
- A value that holds itself is too deep: it never ends.
- What counts as a list or an object is what `validValue` looks into (next section). A Python tuple, a lunna pair and a Rust pair count as a list.

### validValue
- A text is valid as `valid` says. A list is valid when every item is. An object is valid when every key and every value is. Anything else (nothing, a number, a boolean, a function) holds no text and is valid.
- **A value that is too deep is not valid**, whatever its texts are. So `validValue` is true exactly when the value is not too deep and every text in it, at every depth, is valid. Nothing that is not valid is accepted because it lies deep.
- Python also looks into a tuple, and into a key that is a tuple. lunna also looks into a pair. TypeScript looks into the own enumerable fields of any object. Go looks into `[]any` and `map[string]any` and nothing else.
- A list or object used twice in one value is judged alike both times, and is not walked again when it has been walked at least as deep down before: a value with a list used twice at each of 60 levels has 2^60 paths to the bottom and is judged in 61 steps.
- No language recurses: each keeps its own count of the depth and its own list of what is left to look at. So none stops with a RecursionError or a stack overflow, however deep the value is (tested to 100,000 levels).

### The rule for deep values (7 Dec 2026)
A value nested deeper than the limit is refused, with an error that names the limit, in every language; a value within the limit is checked completely. Until this day there were two faults:
- Go's `ValidValue` looked 1000 levels down and took what lay deeper as valid, so `record.Make` accepted text that is not valid (`"\xff"`) under 1001 lists, where TypeScript refused it. Lean proved the hole: `valid_text_value_limit_can_miss`.
- Python's `valid_value` recursed, and so did its `hash`: `record.make` stopped with a bare RecursionError on a valid value about 490 lists deep.
A third came out while the limit was chosen: in Go, a value that holds itself passed `ValidValue`, and `hash` then ended the process with a stack overflow, which nothing can catch.

Why 200. The limit has to be one that the whole path of a record takes in every language with room to spare: the check here, then level 0 `hash` (the seal of the chain, `check`, `by`), then writing and reading a log as JSON. Measured on 7 Dec 2026, as the deepest value of nested lists each step took before the change (objects gave the same, within the noise of TypeScript's stack):

| Step | Python 3.13 | TypeScript (Node 22) | Go 1.24 |
|---|---|---|---|
| `validValue` | 496, then RecursionError | about 2,200 to 2,500, then a stack overflow (a RangeError) | any depth, but looked only 1000 down |
| `hash` | 494 (478 inside pytest) | about 2,300 | 50,000 and more (it takes time that grows with the square of the depth); a value that holds itself ends the process |
| `record.make`, then `add` (the seal) | 494, then 491 | about 2,200 to 2,600 | as `hash` |
| writing JSON | 9,998 (with an indent: more than 2,999) | 4,159 | no limit found |
| reading JSON | 9,998 | more than 400,000 | 10,000 ("exceeded max depth") |

The narrowest step is Python's `hash`, which uses two calls of Python for each level and has 1000 to spend. 200 leaves it more than twice the room it needs, and is far below every other number in the table. The keeper (level 4) already refuses a caller's data nested more than 100 deep and a stored record more than 110 deep, so 200 refuses nothing the keeper takes. A value in a record is a small object in practice.

## Limits
- The limit is on lists and objects, not on size: a list of a million texts is 1 deep.
- `hash` (level 0) refuses a value more than `MAX_DEPTH` deep with its own error ("hash: a value nested deeper than 200 lists and objects has no canonical encoding"). `record` (level 2) refuses detail more than `MAX_DEPTH − 2` = 198 deep, because a record is sealed with two levels around its detail (`valid_text_wrapped_twice_fits`).
- Python's `hash` still recurses, 200 levels at most now, and needs about 410 calls of Python's 1000 for a value at the limit. A caller that is itself more than about 580 calls deep when it hashes such a value still gets a RecursionError. Nothing in this library is.
- A Rust value is freed level by level by Rust itself, with a call for each level, so the Rust tests of plain values stay at 1,001 levels. The model of a value in `valid_text.rs` is freed without recursion and is tested at 100,000.
- lunna's functions recurse, 200 levels at most; the lunna runner gives them the stack for it. lunna's built-in `hash` refuses a value deeper than 200 and the lunna `record` detail deeper than 198, as the others do.
- The brick does not make a text canonical in any other sense: it does not normalise (NFC, NFD), and it keeps U+0000, unassigned code points and noncharacters such as U+FFFF.
- A lone surrogate cannot reach Go or Rust code from JSON: Go's reader has repaired it, and Rust's text cannot hold it. What `valid` answers there is about bytes.
- lunna's built-in `hash` and `canonical` live in the lunna runner, not in a brick file, and keep their own two lines that do this repair; `scripts/valid_text_diff.py` checks them against this brick.

## Rules proved
proofs/lean/Uncode/Level0.lean, section valid-text. The model is the Python and lunna form: a text is a list of code points given as numbers, `vtValid` is "no surrogate", `vtRepaired` joins pairs and reads every other surrogate as U+FFFD, `vtEncoded` is the UTF-8 bytes of the repair. TypeScript is the same model on texts whose pairs are already joined. Go's rule on bytes is not modelled: it is tested in Go and in Rust.

| Theorem | What it says |
|---|---|
| `valid_text_repaired_is_valid` | Repaired text is valid. |
| `valid_text_repaired_of_valid` | Repairing valid text changes nothing. |
| `valid_text_repaired_twice` | Repairing twice is repairing once. |
| `valid_text_valid_iff_unchanged` | A text is valid exactly when repairing it changes nothing. |
| `valid_text_repaired_not_longer` | Repair never makes a text longer. |
| `valid_text_valid_append` | Two texts side by side are valid exactly when both are. |
| `valid_text_repair_is_not_piecewise` | Repair is of the whole text: a pair cut in two repairs to two U+FFFD, the pair in one piece to one character. |
| `valid_text_repair_collides` | Two different texts can repair to the same text, and then have the same bytes. This is why `hash` refuses an object with two keys that repair alike, and why `record` refuses text that is not valid. |
| `valid_text_encoded_of_repaired` | A text and its repair have the same bytes: `hash` cannot tell them apart. |
| `valid_text_invalid_has_a_twin` | Every text that is not valid has another text, its repair, with the same bytes. |
| `valid_text_valid_never_collide` | Two valid texts that repair alike are the same text. |
| `valid_text_utf8_one_to_one` | The UTF-8 of a code point, with anything after it, gives back the code point and the rest. |
| `valid_text_same_bytes_same_text` | Two valid texts with the same bytes are the same text. This is what `hash` and `record` rely on. |
| `valid_text_join_range` | A pair stands for a character from 10000 to 10FFFF, never a surrogate. |
| `valid_text_join_one_to_one` | Two different pairs stand for two different characters. |
| `valid_text_value_valid_iff` | A value is valid exactly when every text in it, keys included, is valid. |
| `valid_text_value_limit_accepts_valid` | A check that stops looking below a depth never refuses a valid value. |
| `valid_text_value_limit_can_miss` | A check that stops looking below a depth can accept text that is not valid when it lies deeper. This is Go's check until 7 Dec 2026, and the reason for the rule. |
| `valid_text_fits_iff_depth` | The count the code keeps while it walks is the depth: a value fits a limit exactly when it is no deeper than the limit. |
| `valid_text_value_checked_cannot_miss` | The check with the rule cannot miss: a value it accepts holds no text that is not valid, at any depth, with any limit. |
| `valid_text_value_checked_exact_within` | Within the limit the check is exact: the value is accepted exactly when every text in it is valid. |
| `valid_text_value_too_deep_refused` | Beyond the limit the value is refused, whatever its texts are. |
| `valid_text_value_accepted_fits_and_is_valid` | With the limit of every language, an accepted value is no deeper than 200 and holds no text that is not valid. |
| `valid_text_value_checked_closes_the_hole` | The very value the old check let through is refused. |
| `valid_text_value_limit_exact_within` | Within its limit the old check was exact too: it missed only below it. So one walk that both counts and reads the texts is right. |
| `valid_text_fits_greater_limit` | A value that fits a limit fits every greater one: what `record` takes with 198, `hash` takes with 200. |
| `valid_text_wrapped_twice_fits` | A value put in an object that is put in a list is two levels deeper and no more: detail that fits 198 is sealed within 200. |

The model of a value has no value that holds itself (a Lean value is finite), so "a value that holds itself is too deep" is tested in Python, TypeScript and Go, not proved.

Not proved: that the code in each language is this model. That is what `scripts/valid_text_diff.py` checks: it runs the Lean definitions next to Python, lunna, TypeScript, Go and Rust on random texts, Go, Rust and a reference on random byte texts, and all of them on values nested at the limit, one short of it, one beyond it and far beyond it, with valid text and text that is not valid at the bottom.
