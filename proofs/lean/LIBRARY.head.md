# Uncode: a Lean library of small, proved models of software bricks

`Uncode` is a Lean 4 library. It holds {DEFINITIONS} definitions and {THEOREMS} theorems: small models of common building blocks (compose, retry, timeout, a tamper-evident log, an approval gate, result, option, a circuit breaker and so on) and the rules proved about them. It needs nothing but Lean itself: no Mathlib, no other package.

## What it is for

- **To build on.** Import a model and prove something about your own design with its theorems. The fetcher section does exactly this: it is proved from the retry and timeout theorems of the level below.
- **To check code against.** Each theorem is a rule in plain words plus an exact statement. The TypeScript, Python, Go, Rust and lunna code in this repository is tested against these rules.
- **To read.** Every theorem has one plain sentence above it saying what it means. The index below lists them all.

## What it is not

- **It does not prove any code.** These are theorems about hand-written models. No proof here reads TypeScript, Python, Go or Rust. Whether code follows a rule is shown by tests, elsewhere in the repository.
- **Time, threads and networks are outside the models.** Where a brick depends on them, time is a number that only goes up and one thing happens at a time. Each section says so at its top.
- **Not every brick's every corner is covered.** Known gaps are listed in `README.md` in this folder.
- **Cryptography is assumed, not proved.** The hash is "any function"; a signature is "a check that passes".

## Use it

Lean version: the one in `lean-toolchain` (4.33.0). In your project's `lakefile.toml`:

```toml
[[require]]
name = "uncode"
git = "https://github.com/jmartinmatias/uncode.it"
rev = "main"
subDir = "proofs/lean"
```

Then:

```lean
import Uncode

open Uncode.L1 in
/-- Our policy is three attempts. Whatever the work does, it is never tried a fourth time. -/
theorem three_attempts_at_most {α ε : Type} (outs : Nat → Except ε α) :
    (retryRun 3 (fun _ _ => true) outs).2 ≤ 3 :=
  (retry_attempts_bounds 3 _ outs).2 (by decide)
```

`examples/using-uncode` is a complete small project that does this, with the library required by path. It is built on every push, so the library is known to be importable from outside.

The repository is private today, so the `git` line works only for people with access; that form has not been tried from a machine outside. A copy of the `proofs/lean` folder works the same with `path = "..."` in place of `git`, `rev` and `subDir`.

## How it is kept honest

On every push, `scripts/test_all.sh lean` runs these checks and fails if any does:

1. **It builds, with no warning.**
2. **No proof is skipped**: no `sorry`, no `admit`, no `native_decide`, no added axiom in the source.
3. **The axiom audit** (`Audit.lean`): Lean itself is asked what every theorem in the library depends on. Only Lean's three standard axioms are allowed (`propext`, `Classical.choice`, `Quot.sound`). A skipped proof would show up here as `sorryAx` even if the text search missed it.
4. **The documents agree with the files**: the theorem counts in `README.md`, and this index.
5. **The example project builds** against the library.

## Layout

- `Uncode.lean`: imports everything.
- `Uncode/LevelNeg3.lean`, `Level0.lean` … `Level3.lean`: one file per level. Inside a file, one section per brick, each opening with a note on what the model covers.
- Namespaces: `Uncode.LNeg3`, `Uncode.L0`, `Uncode.L1`, `Uncode.L2`, `Uncode.L3`.
- Theorem names start with the brick's name: `retry_…`, `timeout_…`, `chain_…`, `result_…`, `option_…`, `validator_…`, `breaker_…`, `fetcher_…`. Older level 0 names are shorter.
- A theorem with no sentence above it is a helper step towards a named rule, or an early one stated without a sentence.

## Naming and stability

This is version 0.1.0. Names may still change; the plain-language rules are meant to stay.
