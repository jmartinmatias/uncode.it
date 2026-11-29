---
reviewed: 2026-03-27
---

# Router — Reasoning Pattern

## Pattern
Directing different types of questions to different reasoning strategies — dispatching based on the shape of the problem.

## Structure
```
Given: An incoming question, request, or problem of unknown type
Apply: Match it against known patterns and dispatch to the appropriate specialized handler
Yield: The right reasoning strategy applied to the right problem, with parameter extraction
```

## When to Use
- When different types of problems require fundamentally different approaches
- When you need to extract parameters from the problem statement and pass them to the handler
- When a single general-purpose approach would be mediocre for all problem types
- When new problem types can be added without modifying existing handlers

## How It Works
1. Define routes: each route is a pattern paired with a specialized handler
2. Receive an input problem
3. Match against routes in order: first match wins
4. Extract parameters from the match (the specifics of this instance)
5. Dispatch to the matched handler with extracted parameters
6. If nothing matches, fall back to a default handler (or report no match)

## Example
You're a senior engineer and teammates bring you various problems throughout the day.

- **route("/performance/:component", performanceHandler):** "The checkout page is slow" matches. Extract { component: "checkout" }. Apply performance analysis: profiling, bottleneck identification, optimization.
- **route("/architecture/:system", architectureHandler):** "How should we structure the payment service?" matches. Extract { system: "payment" }. Apply architecture reasoning: trade-off analysis, pattern selection, diagram.
- **route("/debugging/:service/:symptom", debugHandler):** "Auth service is returning 500s" matches. Extract { service: "auth", symptom: "500s" }. Apply debugging reasoning: reproduce, isolate, root cause.
- **route("/career/:topic", mentorHandler):** "Should I become a tech lead?" matches. Apply mentoring reasoning: career trajectory, strengths assessment, honest feedback.
- **fallback:** "Something is weird." Not enough information to route. Ask clarifying questions.

Each handler is a specialist. The router ensures the right specialist handles each problem. Nested routing: the debugging handler might have sub-routes for different symptom types.

## Failure Modes
- Wrong route: matching a problem to the wrong handler because patterns overlap
- Missing route: no pattern covers this type of problem and there's no fallback
- Over-routing: so many specific routes that the system is brittle and hard to maintain
- Under-routing: too few routes forcing diverse problems into ill-fitting handlers
- Parameter extraction errors: matching the right route but extracting the wrong details

## Composes With
- **Matcher** — The engine inside the router: pattern matching determines which route wins
- **Result** — Routing returns Ok(handler, params) or Err(no match)
- **Validator** — Validate extracted parameters before passing to handler
- **Middleware** — Intercept and enrich inputs before routing
- **Pipeline** — Each handler may itself be a pipeline of reasoning stages

## Antidote
Routing assumes problems can be cleanly categorized. Some of the most important problems are cross-cutting — they don't fit any single route. "Our users are churning" could be a performance problem, a UX problem, a pricing problem, or a product-market fit problem. Routing to a single handler loses the multi-dimensional nature. For ambiguous problems, consider broadcasting (emitter) or parallel analysis rather than single-dispatch routing.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level3.lean` (`router_*`) on a model; implementations are tested against them.
- **The first rule that fits decides;** the ones after it are never consulted.
- **When none fits, the default answers; with no default, the answer is "nobody handles this".**
- **What a rule pulls out of the input is really in the input, and passed its check.**
- **A desk handed a whole area (a prefix) answers for all of it;** with a default of its own, nothing in that area goes past it.

