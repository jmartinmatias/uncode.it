# SPEC: router

## Purpose
Route inputs to handlers based on patterns. The "dispatcher" cell — matches incoming requests/messages/events to the right handler with parameter extraction.

## Composed From (Level 2)
- `matcher` — pattern matching
- `result` — route match/miss outcomes
- `validator` — parameter validation
- `transformer` — input normalization

## Interface (pseudocode)
```
router()
  .route(pattern, handler)
  .route(pattern, handler)
  .fallback(handler)
  .build() → Router

router.match(input)   → Result<{ handler, params }, NoMatch>
router.handle(input)  → Promise<Result<output, Error>>
```

## Behavior
- Patterns can be: exact strings, regex, predicates, or path patterns with params
- Path patterns: "/users/:id" extracts { id: "123" } from "/users/123"
- First matching route wins (order matters)
- Fallback handles unmatched inputs (like 404)
- No fallback + no match → error result
- Params extracted from pattern are passed to handler
- Handler receives (input, params) and returns result
- Immutable builder: .route() returns new router
- Composable: routers can be nested — mount sub-router at a prefix
- Route validation: params can have validators (e.g., id must be numeric)

## Rules proved (29 Nov 2026)
Proved in Lean (`router_*` in `proofs/lean/Uncode/Level3.lean`) on a model: a path is the list of
its segments after the first `/` (`/users/42` is `users`, `42`; `/` is one empty segment); a path
pattern is literals and parameters, a parameter fitting one segment that is not empty and passes
its check; a route is a pattern with a handler, or a router mounted at a prefix. Regex and
predicate routes are outside the model. The code is tested against these rules.
- **The first route that fits wins,** whatever comes after it; **one that does not fit is passed over.**
- **When no route fits, the fallback answers with no parameters;** with no fallback, nothing does (an error).
- **A pattern of literals only fits exactly its own path.**
- **The parameters are the pattern's, in order,** each a segment of the input that is not empty and passed its check.
- **A mounted router answers for its prefix,** given the rest of the path (the prefix itself as `/`);
  **an input outside the prefix never reaches it;** **a mounted router with a fallback keeps
  everything under its prefix,** so later routes never see those inputs.

### The code against the definition itself (29 Nov 2026)
`scripts/router_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/RouterDiff.lean`), beside the router in Python, TypeScript and Go, with up to
five routes (path routes, some parameters checked to be digits, and mounted routers with or without
their own fallback), a fallback or none, and paths with empty segments and trailing slashes. Which
handler answers, and with which parameters, must agree. In the test suite: 1000 cases, all three
agree. Five faults planted in the Python router were caught: the last route wins (19 of 1000
disagreed), checks ignored (24), an empty segment fitting a parameter (29), a mounted router that
answers nothing ending the search (2), the prefix left on (5).

### Fixed (29 Nov 2026, reproduced before the fix)
- **TypeScript: a `*` in a path pattern was not escaped,** so `/a*/:id` was read as a regex.
- **Go: a handler or predicate that panicked took the panic up to the caller of `Handle`.**
- **Python and TypeScript: no `mount`.** Added, as Go had it.
- **No parameter checks in any language.** Added: Python `route(pattern, handler, params={'id': check})`,
  TypeScript `route(pattern, handler, { id: check })`, Go `PathWith` and `RegexWith`.

### Choices made where this spec was silent (29 Nov 2026)
- **A path pattern matches the text exactly:** `/users/42/` does not fit `/users/:id` (Go matched loosely).
- **A parameter's name is letters, digits and `_`;** what follows is text: `/files/:name.json`.
- **Regex groups: named ones by name, the others as `_<position>`, unused ones left out.**
- **`match` gives the fallback** when no route fits, in Go too.
- **A parameter that fails its check, or whose check throws, means the route does not fit;** the next is tried.
- **A mounted router's answer, its fallback included, is the answer;** when it answers nothing the routes after it are tried.
- **Go only: a predicate under a mounted router sees the whole input,** since Go inputs are not always strings; in Python and TypeScript it sees the rest of the path.

