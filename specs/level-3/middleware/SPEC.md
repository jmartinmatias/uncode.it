# SPEC: middleware

## Purpose
Composable request/response interceptor chain. The "onion" cell — each layer wraps the next, can modify input before and output after. Express/Koa-style but functional.

## Composed From (Level 2)
- `transformer` — input/output transformation
- `result` — pass/fail/short-circuit
- `validator` — request validation
- `emitter` — middleware lifecycle events

## Interface (pseudocode)
```
middleware(fn) → Middleware

Where fn: (input, next) → Promise<output>
  next: (input?) → Promise<output>  (call next middleware in chain)

middleware.compose(m1, m2, ..., mN) → Middleware  (left-to-right wrapping)
middleware.use(fn)                  → Middleware   (append to chain)
middleware.run(input)               → Promise<Result<output, Error>>
```

## Behavior
- Each middleware receives input and a `next` function
- Calling next() passes control to the next middleware
- NOT calling next() short-circuits (e.g., auth rejection)
- Middleware can modify input before next: next(modifiedInput)
- Middleware can modify output after next: const out = await next(); return transform(out)
- Compose order: m1 wraps m2 wraps m3 (m1 is outermost)
- Errors in any middleware propagate as error Result
- If middleware throws, chain stops, error captured
- Final handler (innermost): the actual business logic
- Composable: middleware chains are themselves middleware
- Immutable: .use() returns new middleware chain
