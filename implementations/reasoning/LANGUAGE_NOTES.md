# Language Adaptation Notes

This document records where language implementations **deliberately diverge** from the reasoning spec. Each divergence is intentional and idiomatic — the spec defines behavioral contracts; each language expresses those contracts in its own native idiom.

---

## map

**Spec says**: Apply the same transformation to every item, preserving structure.

| Language | Divergence | Reason |
|----------|-----------|--------|
| Python | 11 variants: `map_to_int`, `map_attribute`, `map_method`, `map_safe`, `map_nested`, `chain_maps`, etc. | Python DX convention: provide type-specific helpers rather than requiring callers to write lambdas for common cases |
| TypeScript | `mapAsync` variant | Spec doesn't mention async — TS adds it because async transforms are common in browser/Node environments |
| Go | `MapSimple` (no index parameter) alongside `Map` (with index) | Go generics require explicit signatures; a convenience form without index avoids boilerplate in the common case |

**Spec gap**: Async/concurrent map not specified. See `map/pattern.md § Concurrent & Async Execution`.

---

## try-catch

**Spec says**: Capture failure and transform it into a recoverable outcome.

| Language | Divergence | Reason |
|----------|-----------|--------|
| Go | 4 variants: `TryCatch` (error tuple), `TryCatchPanic` (panic recovery), `TryCatchAny` (plain function + panic), `TryCatchErr` (handler returns error) | Go has no exceptions — "failure" is either an error return or a panic. Each variant maps to a different Go failure convention. All implement the same behavioral contract. |
| TypeScript | `tryCatchAsync` | Spec doesn't mention async — TS adds it for Promise-based operations |
| Python | `try_catch_async` | Same as TS: async operations need async-aware error capture |

**Spec gap**: Error model variations not specified. See `try-catch/pattern.md § Error Model Variations`.

---

## retry

**Spec says**: Retry with increasing patience; up to a maximum number of attempts.

| Language | Divergence | Reason |
|----------|-----------|--------|
| Go | `RetryWithContext` variant | Go's `context.Context` is the idiomatic cancellation mechanism. Retries without context support cannot be cleanly cancelled in Go programs. |
| Python | `retry_async`, `retry_with_exponential_backoff`, `retry_with_fixed_delay`, `retry_on_specific_errors`, `retry_with_logging` | DX convenience: named variants for common configurations rather than options structs |

**Spec gap**: Backoff formulas and cancellation not specified. See `retry/pattern.md § Backoff Strategies` and `§ Cancellation & Context`.

---

## result

**Spec says**: Ok(value) or Err(reason) — explicit success/failure with a reason.

| Language | Divergence | Reason |
|----------|-----------|--------|
| Go | No `Result` type — uses `(T, error)` error tuple pattern instead | Go's type system and convention use multiple return values for error signaling. A `Result` wrapper would be unidiomatic. The behavioral contract is identical: the caller must check for error before using the value. |
| TypeScript | Discriminated union `{ ok: true, value: T } \| { ok: false, error: E }` | TypeScript's type system naturally expresses Result as a discriminated union, giving exhaustive checking at compile time |
| Python | `@dataclass` with `ok: bool` and `value/error` fields | Python's dataclasses provide the cleanest idiomatic representation |

**Spec gap**: The equivalence of Go's error tuple to Result semantics not stated in spec. See `result/pattern.md § Relationship to Other Error Models`.

---

## debounce / throttle

**Spec says**: debounce — wait for input to settle; throttle — limit response rate.

| Language | Divergence | Reason |
|----------|-----------|--------|
| TypeScript | Both have async variants and configurable leading/trailing edge | Browser/Node environments require leading-edge debounce for UI events; trailing-edge for search inputs |
| Go | Uses `time.AfterFunc` and channels for timer management | Go's concurrency model (goroutines + channels) requires a different implementation shape |
| Python | Uses `asyncio` event loop for async variants | Python's async model requires event loop integration |

**Spec gap**: Leading vs trailing edge not specified in specs. See `debounce/pattern.md § Concurrent & Async Execution` and `throttle/pattern.md § Concurrent & Async Execution`.

---

## L6–L8 Patterns (factory, evolver, council, genesis, federation, registry, observer, discoverer, governor)

These patterns are implemented in all three languages as full agent-based systems. The implementations extend significantly beyond the reasoning specs because they involve I/O, state persistence, and inter-process communication — concerns that are outside a behavioral spec's scope.

The reasoning specs define **what these systems must do behaviorally**. The implementations add:
- File system I/O (reading specs, writing implementations)
- API calls (to language models for generation and evaluation)
- Process orchestration (subprocess management, parallel execution)
- State persistence (metrics, scores, council results)

None of these implementation concerns belong in the reasoning spec. The spec governs behavior; the implementations govern execution.

---

## level-neg3

**TypeScript only** currently has proof files for boolean-algebra, category-theory, lambda-calculus, and set-theory. Python and Go do not have level-neg3 implementations.

Reasoning now has `pattern.md` files for all four (added in `enhance/reasoning-patterns` branch). These mathematical foundations are the most natural home for reasoning specs — they describe pure structure, independent of any execution model.
