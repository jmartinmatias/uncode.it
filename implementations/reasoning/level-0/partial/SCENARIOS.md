# Partial — Scenarios

Behavioral scenarios that any implementation of partial must satisfy.

---

## S1: partial(f, a)(b) ≡ f(a, b)
Pre-filling one argument and then supplying the second produces the same result as calling f with both.

## S2: partial(f, a, b)(c) ≡ f(a, b, c)
Multiple arguments can be pre-filled; the returned function receives only the remaining arguments.

## S3: partial does not call f — it returns a function
At the time partial is called, f is not invoked; invocation is deferred to the returned function.

## S4: The returned function accepts the remaining arguments in order
Arguments passed to the returned function are appended after the pre-filled arguments in left-to-right order.

## S5: partial(f) with no pre-filled args ≡ f
Calling partial with only the function and no additional arguments returns an equivalent of the original function.
