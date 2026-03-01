# uncode.it as a Language — Brainstorm Ideas

## The Vision
Transform uncode.it from "library factory" to "composable programming language"

## Current State
- SPEC.md pseudocode = informal language syntax
- Factory = compiler (spec → TypeScript/Python/Rust/Go)
- Primitives = language constructs
- Inheritance chain = type hierarchy
- Holdout scenarios = formal verification

## Potential Evolution
1. **Executable spec language** — make SPEC.md syntax actually runnable
2. **Direct compilation** — `uncode compile pipeline.uc --target=typescript`
3. **Multi-target output** — write once, run everywhere
4. **Self-improving compiler** — factory optimizes the language itself

## Inspiration
- **APL/J/K** — array primitives as complete language (financial sector still uses)
- **Forth** — stack primitives compose into anything
- **Haskell** — type-theoretic primitives all the way up

## Questions to Explore
- Syntax design for the spec language?
- Type system beyond current TypeScript generics?
- Runtime environment vs. compilation-only?
- Standard library beyond current primitives?
- IDE/tooling support?
- Package/module system?

## Use Case Validation
Fund analytics pipeline example shows natural composition:
```
pipe(
  timeout(fetch, 5000),
  retry({attempts: 3}),
  guard([isValid]),
  filter(isEquity),
  map(addReturn),
  reduce(groupBy, {})
)
```

This reads like a DSL already.

---

## The Dark Factory Model — LLM Fine-Tuning Vision

**JL insight (2026-03-01):** The factory output is the perfect training corpus for a specialized LLM.

### The Dataset We're Building
- **Universal specs** — language-agnostic behavioral contracts (the logical form)
- **Idiomatic implementations** — TypeScript, Python, Rust, Go (each in its native paradigm)
- **Cross-language mappings** — how `memoize` → `lru_cache` (Python) → `RefCell<HashMap>` (Rust)
- **Verified correctness** — every primitive passes holdout scenarios
- **Language philosophy** embedded — when `all()` beats a loop, when traits beat interfaces

### What the Model Would Learn
- The **native logical form** underneath all programming
- How behavioral specs → idiomatic implementations in ANY language
- Cross-paradigm translation (functional ↔ OOP ↔ procedural ↔ systems)
- Architecture-agnostic reasoning about computation

### The Vision
Input: `"Build a retry primitive with exponential backoff"`
Output:
- Python: `@functools.wraps` + `time.sleep(delay * (2 ** attempt))`
- Rust: `tokio::time::sleep(Duration::from_millis(...))`
- TypeScript: `Promise<T>` with `setTimeout`

Each natively idiomatic — not translated, not ported. **Thought in the target language.**

### Why This Is Unique
By the time we have 4 languages × 100+ primitives across all levels, we have the richest computational abstraction dataset ever built. A model trained on this doesn't just code — it thinks in universal computational patterns and expresses them in any paradigm natively.

**That's not a coding assistant. That's a computational intelligence.**

---
*Added: 2026-03-01 — from JL brainstorming session*