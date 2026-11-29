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

## Rules proved (29 Nov 2026)
Proved in Lean (`middleware_*` in `proofs/lean/Uncode/Level3.lean`) on a model: a chain is a list of
layers, outermost first, each of which passes on (changing the input on the way in and the output
on the way out), stops and answers by itself, fails before calling the next, or calls the next and
then fails; the innermost answer is the input itself. The code is tested against these rules.
- **The onion:** when every layer passes on, each is entered in order and left in the reverse
  order, and the answer is the input with every change on the way in and on the way out.
- **A layer that stops answers by itself:** nothing after it runs, and it changes nothing.
- **A layer that fails before calling the next:** nothing after it runs.
- **An error inside comes out as an error,** and the layers around it are not left normally.

### The code against the definition itself (29 Nov 2026)
`scripts/middleware_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/MiddlewareDiff.lean`), beside the middleware in Python, TypeScript and Go, with up
to six layers of the four kinds. The answer and the order in which layers were entered and left
must agree. In the test suite: 800 cases, all three agree. Three faults planted in the Python
middleware were caught: the next layer given the old input (149 of 800 cases disagreed), an error
turned into an empty success (the check stopped at once), the layers run innermost first (563).
Go's failures in the check are returned errors, as Go writes them.

### Fixed (29 Nov 2026, reproduced before the fix)
- **Go: a layer or handler that panicked took the panic up to the caller of `Run`,** instead of
  stopping the chain with an error. `Run` now gives `ErrPanicked`, as a throw comes back as an
  error in TypeScript and Python.

### Choices made where this spec was silent (written down 29 Nov 2026, not changed)
- **Calling `next` twice runs everything after it twice,** in the three languages (Koa refuses).
- **Python: `next(None)` passes the layer's own input on, not `None`;** TypeScript does the same with
  `next(undefined)`. A layer cannot hand the next one an empty input.

