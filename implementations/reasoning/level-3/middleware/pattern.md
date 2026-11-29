---
reviewed: 2026-03-27
---

# Middleware — Reasoning Pattern

## Pattern
Intercepting and enriching information before and after processing — wrapping core reasoning with cross-cutting concerns.

## Structure
```
Given: Core reasoning that needs to be augmented with logging, validation, authentication, or transformation
Apply: Wrap the core in layers that can modify input before and output after, or short-circuit entirely
Yield: Clean separation between what you're reasoning about and the cross-cutting concerns around it
```

## When to Use
- When multiple reasoning processes need the same pre/post-processing (logging, validation, auth)
- When you want to add concerns without modifying the core logic
- When some inputs should be rejected before reaching the core (short-circuiting)
- When the output needs enrichment or transformation after the core produces it

## How It Works
1. Define the core handler: the actual reasoning you want to do
2. Wrap it in middleware layers, each receiving the input and a `next` function
3. Each layer can: modify the input, call next() to pass control inward, modify the output, or skip next() entirely to short-circuit
4. Layers compose like an onion: outermost runs first (on the way in) and last (on the way out)
5. Errors in any layer stop the chain and propagate outward

## Example
You're a manager processing project proposals. Your core logic is "evaluate the proposal on its merits."

**Middleware layers (outermost to innermost):**

1. **Logging middleware:** Record that a proposal was received and when. Call next(). After next() returns, record the outcome. (Doesn't modify anything, just observes.)
2. **Auth middleware:** Is the proposer authorized to submit proposals? If not, short-circuit with rejection — never reaches the core evaluation.
3. **Validation middleware:** Does the proposal have all required sections (budget, timeline, scope)? If not, reject with specific missing fields. Don't waste time evaluating an incomplete proposal.
4. **Enrichment middleware:** Attach historical data — has this team delivered past projects on time? Modify the input to include this context, then call next().
5. **Core handler:** Evaluate the now-validated, now-enriched proposal on its merits. Return a decision.
6. **On the way back out:** Logging middleware records the decision. Done.

Adding a new concern (say, conflict-of-interest checking) means inserting one new middleware layer. The core evaluation logic doesn't change at all.

## Failure Modes
- Middleware too thick: so much pre/post-processing that the "core" logic becomes trivial and hard to find
- Order sensitivity: middleware layers that depend on being in a specific order without documenting why
- Silent modification: middleware that changes input in non-obvious ways, making debugging impossible
- Short-circuit abuse: rejecting inputs in middleware that should have been evaluated by the core
- Performance death: too many layers adding latency to every request

## Composes With
- **Transformer** — Each middleware layer transforms input or output
- **Validator** — Validation middleware rejects invalid inputs early
- **Result** — Middleware chain returns Result; errors from any layer propagate
- **Emitter** — Middleware can emit events for cross-cutting observability
- **Router** — Apply different middleware chains to different routes

## Antidote
Middleware separates concerns but also hides them. When reasoning goes wrong, you have to trace through multiple invisible layers to find the issue. If the pre/post-processing is essential to understanding the core logic (not just a cross-cutting concern), it belongs in the core, not in a hidden wrapper. Middleware is for genuinely orthogonal concerns, not for decomposing tightly coupled logic.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level3.lean` (`middleware_*`) on a model; implementations are tested against them.
- **Layers are an onion:** in from the outside, out from the inside, each undoing or adding in reverse order.
- **A layer that answers by itself, or fails, ends the trip inward:** nothing beyond it runs.
- **A failure deep inside reaches the outside as a failure,** and no layer pretends it finished.
