# 027 · memo

Level 1 (Molecules) · family: Observation · introduced 2026-03-03

## What it is

Cache results of expensive function calls. Given the same input, return the cached result instead of recomputing. The fundamental "remember" primitive.

## Interface

```
memo(fn, keyFn?) → function(input) → result

Where:
  fn: A → B
  keyFn: A → string (optional, defaults to JSON.stringify)
  result: B (from cache if available, from fn if not)
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

6 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `memo_answer_is_f`: The memoized answer is always `f a`, whatever is in an honest cache.
- `memo_keeps_cache_honest`: After a call the cache is still honest, so the next call is right too.
- `memo_remembers`: After a call the answer is in the cache, so asking again does not compute again.
- `memo_forgets_nothing`: A call forgets nothing that was already in the cache.
- `evict_keeps_cache_honest`: Evicting entries (the spec's maxSize) keeps a cache honest.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/memo` |
| Python | `implementations/python/level-1/memo` |
| Go | `implementations/go/level-1/memo` |
| Rust | `implementations/rust/level-1/src/memo.rs` |
| lunna | `implementations/lunna/level-1/memo.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/memo` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

No row of `BUGS.md` names this brick.

## Spec

`specs/level-1/memo/SPEC.md`, `specs/level-1/memo/SCENARIOS.md`
