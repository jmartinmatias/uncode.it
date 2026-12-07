# SCENARIOS: valid-text
# HOLDOUT

Texts are written as code points in hex. `D83D DE00` is the pair that stands for U+1F600. In Go the texts of S1 to S3 arrive as JSON text, already repaired; S5 is Go's own.

## S1: valid
- valid of the empty text, `41`, `D7FF E000`, `FFFD`, `0`, `10000 10FFFF` is true
- valid of `D800`, `DFFF`, `41 DC00 42`, `DE00 D83D` is false
- valid of `D83D DE00` held as two code points is false in Python and lunna; in TypeScript those two units are the character U+1F600 and the text is valid
- valid of `D83D D83D DE00` and of `D83D DE00 DE00` is false in every language

## S2: repaired
- repaired of `41 D800` is `41 FFFD`; of `DC00` is `FFFD`; of `D800 41 DC00` is `FFFD 41 FFFD`; of `DE00 D83D` is `FFFD FFFD`
- repaired of `D83D DE00` is `1F600`; of `D800 DC00` is `10000`; of `DBFF DFFF` is `10FFFF`
- repaired of `D800 D83D DE00` is `FFFD 1F600`; of `D83D DE00 DE00` is `1F600 FFFD`
- repaired of a valid text is that text

## S3: the rules
- valid(repaired(t)) for every t
- valid(t) exactly when repaired(t) is t
- repaired(repaired(t)) is repaired(t)
- repaired(t) is never longer than t
- `D800` and `DC00` are two texts with one repair
- repaired(`D83D DE00`) is not repaired(`D83D`) followed by repaired(`DE00`)
- two valid texts with the same UTF-8 bytes are the same text

## S4: a value
- validValue of nothing, 1.5, true, "a", an empty list, and {k: ["a", ["b", {c: "😀"}]], n: 1} is true
- validValue is false for a text that is not valid on its own, as an item two lists down, as a key of an object inside an object, and as a value there
- a list that holds itself is valid when its other items are, and not valid when one of them is not
- a list used twice in one value is judged both times alike
- Go: text 1000 levels down is looked at; text 1001 levels down is not

## S5: bytes (Go; Rust for a second opinion)
- valid of `ff`, `61 80`, `c0 80`, `e2 82`, `ed a0 80`, `f4 90 80 80` is false
- repaired of `63 61 66 e9` is "caf" and one U+FFFD
- repaired of `e2 82` is two U+FFFD: one for each byte
- repaired of `ed a0 80` is three U+FFFD
- repaired of `f0 9f 98 80 f0 9f 98` is U+1F600 and three U+FFFD
- repaired(s) is what Go's JSON writer stores for s and what comes back when that is read

## S6: the same in every language
- `scripts/valid_text_diff.py` gives the same three answers (valid, the code points of the repair, its bytes) from the Lean definitions, Python, lunna, TypeScript, Go and Rust on 3000 random texts, and from Go, Rust and a reference on 3000 random byte texts
