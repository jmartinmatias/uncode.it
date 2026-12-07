# SPEC: valid-text

## Purpose
Says whether a text is valid Unicode, and repairs a text that is not, in one way that is the same in every language. A JSON escape such as `"\ud800"` gives a lone surrogate: half of a pair, which is not a character and has no UTF-8 form. A Go string can hold bytes that are not UTF-8. A brick that hashes, stores or compares text has to decide what such text is. Until 7 Dec 2026 three bricks decided it each in their own code (level 0 `hash`, level 2 `record`, level 4 `keeper`), and those three copies gave three recorded faults (BUGS.md, 29 Nov, 30 Nov and 6 Dec 2026). This brick is that decision, written once and proved.

## Composed From
Nothing. It is a level 0 brick. `hash` (level 0), `record` (level 2) and `keeper` (level 4) are built on it.

## Interface (pseudocode)
```
valid(text)        -> boolean     // true exactly when the text is valid Unicode
repaired(text)     -> text        // the text, with what is not valid read as U+FFFD
validValue(value)  -> boolean     // true exactly when every text in the value is valid
```

Names follow each language: `valid`, `repaired`, `valid_value` in Python (folder `valid_text`) and lunna; `valid`, `repaired`, `validValue` in TypeScript; `Valid`, `Repaired`, `ValidValue` in Go (package `validtext`). In lunna `repaired` gives the code points of the repaired text, because lunna cannot make a text out of code points; `valid_points` and `repaired_points` are the same two on a list of code points. Rust text is always valid, so Rust has no brick to call: `valid_text.rs` holds the model the theorems are about (`valid`, `repaired`, `encoded` on code points) and Go's rule on bytes (`valid_bytes`, `repaired_bytes`).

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

### validValue
- A text is valid as `valid` says. A list is valid when every item is. An object is valid when every key and every value is. Anything else (nothing, a number, a boolean, a function) holds no text and is valid.
- Python also looks into a tuple, and into a key that is a tuple. lunna also looks into a pair. TypeScript looks into the own enumerable fields of any object. Go looks into `[]any` and `map[string]any` and nothing else.
- A value that holds itself ends. Python and TypeScript remember the lists and objects they have entered and enter each once. Go looks 1000 levels down and takes what lies deeper as valid.

## Limits
- Go's `ValidValue` does not look at text nested more than 1000 levels deep (`MaxDepth`). Python and TypeScript have no such limit; Python stops with a RecursionError near its own recursion limit, which is about 500 levels of lists. So a value 1001 levels deep with text at the bottom that is not valid is accepted in Go and refused in TypeScript. `record` had this limit before this brick and still has it.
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
| `valid_text_value_limit_accepts_valid` | A check with a depth limit never refuses a valid value. |
| `valid_text_value_limit_can_miss` | A check with a depth limit can accept text that is not valid when it lies deeper than the limit. |

Not proved: that the code in each language is this model. That is what `scripts/valid_text_diff.py` checks: it runs the Lean definitions next to Python, lunna, TypeScript, Go and Rust on random texts, and Go, Rust and a reference on random bytes.
