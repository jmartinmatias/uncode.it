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
- a list used twice in one value is judged both times alike
- a list used twice at each of 60 levels is judged at once

## S5: bytes (Go; Rust for a second opinion)
- valid of `ff`, `61 80`, `c0 80`, `e2 82`, `ed a0 80`, `f4 90 80 80` is false
- repaired of `63 61 66 e9` is "caf" and one U+FFFD
- repaired of `e2 82` is two U+FFFD: one for each byte
- repaired of `ed a0 80` is three U+FFFD
- repaired of `f0 9f 98 80 f0 9f 98` is U+1F600 and three U+FFFD
- repaired(s) is what Go's JSON writer stores for s and what comes back when that is read

## S6: the same in every language
- `scripts/valid_text_diff.py` gives the same three answers (valid, the code points of the repair, its bytes) from the Lean definitions, Python, lunna, TypeScript, Go and Rust on 3000 random texts, and from Go, Rust and a reference on 3000 random byte texts
- it gives the same two answers (too deep, accepted) from the Lean definitions, Python, TypeScript, Go and Rust on values 0, 1, 198, 199, 200, 201, 202, 1001 and 20000 deep, of lists, of objects and of both, with a valid text, a text that is not valid, a number, an empty list or a key that is not valid at the bottom, and on 3000 random values with limits from 0 to 8; lunna answers those up to 12 deep

## S7: how deep (the limit is 200)
- tooDeep is false and validValue is true for a valid text under 0, 1, 199 and 200 lists, and under as many objects
- validValue is false for a text that is not valid under 0, 1, 199 and 200 lists or objects, and for a key that is not valid at the bottom of 199 lists
- tooDeep is true and validValue is false for anything under 201, 202, 1001 and 100000 lists or objects: a valid text, a text that is not valid, a number, nothing
- an empty list under 199 lists is not too deep; under 200 lists it is
- a value is too deep when one branch of it is, whatever lies beside that branch and on whichever side
- a list that holds itself is too deep and not valid; so is an object that holds itself
- with a limit of 2: a list in a list is not too deep, a list in a list in a list is
- a list reached first near the top of a value and again deeper down is counted at its deepest
