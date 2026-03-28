# Reasoning Bundle: Core
**Patterns:** 54 | **Token cost:** ~4282 | **Use when:** Working toolkit for decisions, transforms, error handling.
**Invoke syntax:** `<pattern-id>(param=value, ...)` — returns Ok(result) | Err(reason)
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

## REASONING PRIMITIVE: debounce [L1, transform]
**Invoke:** `debounce(a stream of rapidly changing inputs + a waiting period)`
**Contract:** reset the timer with each new input; only process the last one after silence → a response to the final, settled input — not to every fluctu.
**Composes:** throttle, timeout, tap, pipe. **Antidote:** throttle.
---

## REASONING PRIMITIVE: defer [L1, transform]
**Invoke:** `defer(a question or decision + a reason to delay)`
**Contract:** schedule it for later rather than resolving now → a commitment to address it in the future, with the option to.
**Composes:** timeout, pipe, guard, memo. **Antidote:** timeout.
---

## REASONING PRIMITIVE: fallback [L1, transform]
**Invoke:** `fallback(an input + an ordered list of approaches)`
**Contract:** try approach 1; if it fails, try approach 2; continue until one succeeds → the result of the first approach that succeeds.
**Composes:** retry, try-catch, constant, guard. **Antidote:** retry.
---

## REASONING PRIMITIVE: filter [L1, transform]
**Invoke:** `filter(a collection of items + a criterion for inclusion)`
**Contract:** test each item against the criterion → a smaller collection containing only items that passed.
**Composes:** not, map, reduce, guard. **Antidote:** merge.
---

## REASONING PRIMITIVE: guard [L1, transform]
**Invoke:** `guard(an input + a list of conditions it must satisfy)`
**Contract:** check ALL conditions, collecting any failures → either the validated input (if all pass) or a complete list .
**Composes:** pipe, and, if-then, try-catch. **Antidote:** fallback.
---

## REASONING PRIMITIVE: if-then [L1, transform]
**Invoke:** `if-then(an input + a condition + two reasoning paths)`
**Contract:** evaluate the condition; follow the matching path → the result of whichever path was taken.
**Composes:** guard, pipe, select, constant. **Antidote:** select.
---

## REASONING PRIMITIVE: join [L1, transform]
**Invoke:** `join(multiple results (typically from a split) + a combining function)`
**Contract:** feed all results into the combiner → a single synthesized output.
**Composes:** split, reduce, pipe, guard. **Antidote:** split.
---

## REASONING PRIMITIVE: loop [L1, transform]
**Invoke:** `loop(an initial state + a step function + a done condition)`
**Contract:** repeatedly apply the step to evolve the state until done → the final state when the termination condition is met.
**Composes:** guard, tap, timeout, reduce. **Antidote:** pipe.
---

## REASONING PRIMITIVE: map [L1, transform]
**Invoke:** `map(a collection of items + a transformation)`
**Contract:** the transformation to each item independently → a new collection of the same size and structure, with every .
**Composes:** filter, reduce, pipe, compose. **Antidote:** reduce.
---

## REASONING PRIMITIVE: memo [L1, transform]
**Invoke:** `memo(a question you may encounter repeatedly + an analysis function)`
**Contract:** on first encounter, analyze and store the result; on repeat, retrieve from stora → the result — whether freshly computed or recalled from cache.
**Composes:** equals, pipe, guard, timeout. **Antidote:** loop.
---

## REASONING PRIMITIVE: merge [L1, transform]
**Invoke:** `merge(two or more bodies of information)`
**Contract:** integrate them, resolving conflicts where they overlap → a unified body that incorporates the best of all inputs.
**Composes:** reduce, split, clone, compare. **Antidote:** filter.
---

## REASONING PRIMITIVE: pipe [L1, transform]
**Invoke:** `pipe(an initial input + a sequence of reasoning steps)`
**Contract:** feed the input through each step left-to-right → the final output after all steps have been applied.
**Composes:** tap, guard, try-catch, compose. **Antidote:** split.
---

## REASONING PRIMITIVE: race [L1, transform]
**Invoke:** `race(an input + multiple approaches that can run concurrently)`
**Contract:** start all approaches at once → the result of whichever approach finishes first.
**Composes:** timeout, fallback, split, retry. **Antidote:** reduce.
---

## REASONING PRIMITIVE: reduce [L1, transform]
**Invoke:** `reduce(a collection of items + a combining operation + an optional starting point)`
**Contract:** combine items one by one into an accumulating result → a single synthesized conclusion.
**Composes:** map, filter, pair, identity. **Antidote:** split.
---

## REASONING PRIMITIVE: retry [L1, transform]
**Invoke:** `retry(an approach that failed + a belief that the failure may be temporary)`
**Contract:** attempt the same approach again, possibly after waiting or adjusting effort → either success on a subsequent attempt, or confirmed failure.
**Composes:** fallback, timeout, tap, guard. **Antidote:** fallback.
---

## REASONING PRIMITIVE: select [L1, transform]
**Invoke:** `select(an input + an ordered list of (condition, response) pairs + optional default)`
**Contract:** test conditions in order; execute the first match → the result of the matched handler.
**Composes:** is-type, guard, pipe, if-then. **Antidote:** reduce.
---

## REASONING PRIMITIVE: split [L1, transform]
**Invoke:** `split(one input + multiple analysis functions)`
**Contract:** feed the same input to every function independently → a collection of results — one per analysis, preserving order.
**Composes:** join, map, reduce, pipe. **Antidote:** pipe.
---

## REASONING PRIMITIVE: throttle [L1, transform]
**Invoke:** `throttle(a stream of inputs + a minimum interval between responses)`
**Contract:** respond to the first input; ignore subsequent inputs until the interval passes → regularly spaced responses, never exceeding the defined rate.
**Composes:** debounce, filter, guard, timeout. **Antidote:** debounce.
---

## REASONING PRIMITIVE: timeout [L1, transform]
**Invoke:** `timeout(a reasoning task + a time/effort limit)`
**Contract:** pursue the task; if the limit is reached, stop → either a conclusion (if reached in time) or an explicit time.
**Composes:** retry, fallback, defer, pipe. **Antidote:** defer.
---

## REASONING PRIMITIVE: try-catch [L1, transform]
**Invoke:** `try-catch(a reasoning approach that might fail + a recovery strategy)`
**Contract:** attempt the approach; if it fails, apply the recovery strategy to the failure → either the successful result or the recovered alternative.
**Composes:** pipe, fallback, guard, tap. **Antidote:** guard.
---

## REASONING PRIMITIVE: batch [L2, type]
**Invoke:** `batch(Many similar items or problems that need the same type of processing)`
**Contract:** Group them into right-sized batches and process each batch as a unit → Efficient throughput by amortizing setup costs and enabling .
**Composes:** stream, pool, map, scheduler.
---

## REASONING PRIMITIVE: circuit-breaker [L2, type]
**Invoke:** `circuit-breaker(A reasoning approach that has failed repeatedly)`
**Contract:** Track failures; after a threshold, stop trying and fail fast; periodically test  → Protection from endlessly repeating a broken strategy, with .
**Composes:** retry, fallback, result, timeout.
---

## REASONING PRIMITIVE: emitter [L2, type]
**Invoke:** `emitter(A conclusion, observation, or state change that multiple downstream processes care about)`
**Contract:** Emit the event to all registered listeners without knowing or caring what they d → Decoupled communication where the source of insight doesn't .
**Composes:** stream, filter, circuit breaker, batch.
---

## REASONING PRIMITIVE: fetcher [L2, type]
**Invoke:** `fetcher(Information you need but don't currently have, from an external source)`
**Contract:** Attempt to retrieve it with planned resilience — retries, timeouts, and fallback → Either the information or a clear account of why it couldn't.
**Composes:** result, circuit breaker, timeout, cache.
---

## REASONING PRIMITIVE: iterator [L2, type]
**Invoke:** `iterator(A collection of items that need to be examined or processed in order)`
**Contract:** Maintain a cursor that advances one item at a time, with the ability to check if → Complete, orderly traversal without losing your place or mis.
**Composes:** filter, map, reduce, stream.
---

## REASONING PRIMITIVE: lens [L2, type]
**Invoke:** `lens(A complex, multi-layered situation or structure)`
**Contract:** Define a precise focus (getter) and a way to update that focus without disturbin → Targeted insight or modification of one aspect while preserv.
**Composes:** map, pipe, option, store.
---

## REASONING PRIMITIVE: list [L2, type]
**Invoke:** `list(A growing set of related observations, arguments, or items)`
**Contract:** Build an immutable ordered collection by prepending new items, preserving histor → A complete, ordered record where nothing is lost and structu.
**Composes:** map, filter, reduce/fold, option.
---

## REASONING PRIMITIVE: matcher [L2, type]
**Invoke:** `matcher(An observation, input, or situation that could fall into several categories)`
**Contract:** Match it against a series of patterns; the first match determines the response → A clear, exhaustive classification with a specific action fo.
**Composes:** result, option, router, guard.
---

## REASONING PRIMITIVE: option [L2, type]
**Invoke:** `option(A question or lookup where the answer may or may not exist)`
**Contract:** Represent the outcome as either Something or Nothing — never as a guess → A conclusion that honestly encodes presence or absence.
**Composes:** result, filter, map, pipe.
---

## REASONING PRIMITIVE: pool [L2, type]
**Invoke:** `pool(A limited set of expensive resources (attention, expertise, working memory slots))`
**Contract:** Pre-allocate a fixed pool; acquire before use, release after use; queue when exh → Efficient utilization of scarce resources without overcommit.
**Composes:** circuit breaker, scheduler, timeout, batch.
---

## REASONING PRIMITIVE: result [L2, type]
**Invoke:** `result(An attempt to derive, validate, or compute something that can fail)`
**Contract:** Represent the outcome as either Ok(conclusion) or Err(reason) — never silently d → A conclusion that carries either the answer or an explicit e.
**Composes:** option, pipe, try-catch, validator.
---

## REASONING PRIMITIVE: scheduler [L2, type]
**Invoke:** `scheduler(Tasks or considerations that need attention at specific times or intervals)`
**Contract:** Schedule when to engage each task — now, later, or repeatedly at intervals → Properly timed reasoning that respects urgency, dependencies.
**Composes:** timeout, circuit breaker, pool, emitter.
---

## REASONING PRIMITIVE: stream [L2, type]
**Invoke:** `stream(A potentially unbounded sequence of observations, facts, or inputs)`
**Contract:** Process each element as it arrives, transforming or filtering without materializ → Conclusions drawn incrementally, consuming only what's neede.
**Composes:** filter, map, reduce, take/batch.
---

## REASONING PRIMITIVE: transformer [L2, type]
**Invoke:** `transformer(Information in one form that needs to be in a different form)`
**Contract:** Define a transformation that converts the shape without losing essential content → The same underlying information in a new, more useful repres.
**Composes:** pipe, map, result, validator.
---

## REASONING PRIMITIVE: validator [L2, type]
**Invoke:** `validator(An input, claim, or conclusion that needs to be verified before proceeding)`
**Contract:** Run it through a chain of validators, each checking one specific criterion → Either a validated input (safe to act on) or specific reason.
**Composes:** result, pipe, and/or, option.
---
