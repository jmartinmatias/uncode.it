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
*Added: 2026-03-01 — from JL brainstorming session*