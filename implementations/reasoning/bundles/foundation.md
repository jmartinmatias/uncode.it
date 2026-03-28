# Reasoning Bundle: Foundation
**Patterns:** 23 | **Token cost:** ~1787 | **Use when:** Mathematical foundations + pure primitives. No I/O, no side effects.
**Invoke syntax:** `<pattern-id>(param=value, ...)` — returns Ok(result) | Err(reason)
---

## REASONING PRIMITIVE: boolean-algebra [L-3, math]
**Invoke:** `boolean-algebra(one or more claims, each evaluable as true or false)`
**Contract:** combine with AND (both must hold), OR (at least one must hold), NOT (invert) → a derived claim that is true or false based on the logical c.
**Composes:** set-theory, guard, filter, and / or / not. **Antidote:** result.
---

## REASONING PRIMITIVE: category-theory [L-3, math]
**Invoke:** `category-theory(a collection of objects + relationships between them (morphisms))`
**Contract:** reason about composition of relationships, equivalences, and structure-preservin → structural insights that apply universally — independent of .
**Composes:** lambda-calculus, set-theory, compose, identity. **Antidote:** set-theory.
---

## REASONING PRIMITIVE: lambda-calculus [L-3, math]
**Invoke:** `lambda-calculus(a computation to express)`
**Contract:** define it as a function (λ input. body); apply functions to arguments; substitut → a reduced expression — the result of applying all functions .
**Composes:** compose, curry / partial, identity, set-theory. **Antidote:** category-theory.
---

## REASONING PRIMITIVE: set-theory [L-3, math]
**Invoke:** `set-theory(a domain of elements + classification criteria)`
**Contract:** group elements into sets by shared properties; reason about their relationships → membership decisions, overlaps (intersection), unions, and e.
**Composes:** boolean-algebra, filter, identity, lambda-calculus. **Antidote:** category-theory.
---

## REASONING PRIMITIVE: and [L0, primitive]
**Invoke:** `and(two or more conditions, criteria, or claims)`
**Contract:** check that ALL are true together → acceptance only if every condition is satisfied; rejection i.
**Composes:** or, not, guard, select. **Antidote:** or.
---

## REASONING PRIMITIVE: apply [L0, primitive]
**Invoke:** `apply(a framework/model and a specific situation)`
**Contract:** use the framework on the situation → a concrete insight or conclusion.
**Composes:** curry/partial, map, identity. **Antidote:** constant.
---

## REASONING PRIMITIVE: clone [L0, primitive]
**Invoke:** `clone(an established line of reasoning, plan, or mental model)`
**Contract:** duplicate it into an independent copy → two independent versions — the original preserved, the copy .
**Composes:** not, compare, split. **Antidote:** reduce.
---

## REASONING PRIMITIVE: compare [L0, primitive]
**Invoke:** `compare(two items to evaluate)`
**Contract:** determine which ranks higher on a defined criterion → an ordering: first is better, they are equal, or second is b.
**Composes:** reduce, sort (via map), select. **Antidote:** merge.
---

## REASONING PRIMITIVE: compose [L0, primitive]
**Invoke:** `compose(two reasoning operations, A and B)`
**Contract:** feed the result of A into B → a single combined reasoning operation that does both.
**Composes:** identity, pipe, partial. **Antidote:** split.
---

## REASONING PRIMITIVE: constant [L0, primitive]
**Invoke:** `constant(a fixed value, principle, or non-negotiable)`
**Contract:** present any input, context, or argument → the same fixed value — unchanged by the input.
**Composes:** if-then, fallback, guard. **Antidote:** apply.
---

## REASONING PRIMITIVE: curry [L0, primitive]
**Invoke:** `curry(a decision requiring multiple inputs/factors)`
**Contract:** restructure so each factor is considered independently, in sequence → a chain of simpler decisions, each building on the last.
**Composes:** partial, compose, apply. **Antidote:** split.
---

## REASONING PRIMITIVE: equals [L0, primitive]
**Invoke:** `equals(two claims, models, plans, or values)`
**Contract:** test for structural equivalence → true if they are the same in substance; false if they differ.
**Composes:** not, compare, guard. **Antidote:** compare.
---

## REASONING PRIMITIVE: flip [L0, primitive]
**Invoke:** `flip(a two-factor relationship where A is prioritized over B)`
**Contract:** swap their positions — prioritize B over A → the same decision from an inverted perspective.
**Composes:** partial, compose, not. **Antidote:** constant.
---

## REASONING PRIMITIVE: identity [L0, primitive]
**Invoke:** `identity(any claim, observation, or input)`
**Contract:** receive it without distortion → the same claim, observation, or input — unchanged.
**Composes:** compose, tap, guard. **Antidote:** not.
---

## REASONING PRIMITIVE: is-type [L0, primitive]
**Invoke:** `is-type(an input whose nature is uncertain)`
**Contract:** determine its category or type → a classification that dictates appropriate handling.
**Composes:** select, guard, filter. **Antidote:** merge.
---

## REASONING PRIMITIVE: memoize [L0, primitive]
**Invoke:** `memoize(a question or problem you have solved before)`
**Contract:** recall the previous answer instead of re-solving → the cached conclusion, at zero additional reasoning cost.
**Composes:** equals, compose, guard. **Antidote:** retry.
---

## REASONING PRIMITIVE: noop [L0, primitive]
**Invoke:** `noop(a situation where action is expected or possible)`
**Contract:** consciously decide to do nothing → nothing — no output, no side effect, no change.
**Composes:** tap, identity, if-then. **Antidote:** apply.
---

## REASONING PRIMITIVE: not [L0, primitive]
**Invoke:** `not(a claim, belief, or predicate)`
**Contract:** negate it — consider the opposite → the inverted claim, opening new lines of inquiry.
**Composes:** and/or, guard, filter. **Antidote:** identity.
---

## REASONING PRIMITIVE: nothing [L0, primitive]
**Invoke:** `nothing(a question, query, or expectation)`
**Contract:** recognize that no answer, evidence, or value exists → an explicit marker of absence — not zero, not false, but gen.
**Composes:** guard, fallback, pair. **Antidote:** constant.
---

## REASONING PRIMITIVE: or [L0, primitive]
**Invoke:** `or(two or more conditions, criteria, or alternative explanations)`
**Contract:** check if ANY is true → acceptance if at least one condition is satisfied; rejection.
**Composes:** and, not, fallback, select. **Antidote:** and.
---

## REASONING PRIMITIVE: pair [L0, primitive]
**Invoke:** `pair(two related values, concepts, or observations)`
**Contract:** link them as an explicit pair → a single unit containing both, with their relationship prese.
**Composes:** map, filter, nothing, split. **Antidote:** reduce.
---

## REASONING PRIMITIVE: partial [L0, primitive]
**Invoke:** `partial(a multi-factor decision + some factors already known)`
**Contract:** lock in the known factors → a simpler decision that only requires the remaining unknowns.
**Composes:** curry, compose, constant. **Antidote:** flip.
---

## REASONING PRIMITIVE: tap [L0, primitive]
**Invoke:** `tap(a thought or conclusion moving through a reasoning chain)`
**Contract:** observe, note, or record it — without changing it → the original thought, unchanged, continuing downstream.
**Composes:** pipe, identity, compose. **Antidote:** not.
---
