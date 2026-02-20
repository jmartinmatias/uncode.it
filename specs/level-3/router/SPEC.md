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
