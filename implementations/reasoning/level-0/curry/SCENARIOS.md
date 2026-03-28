# Curry — Scenarios

Behavioral scenarios that any implementation of curry must satisfy.

---

## S1: curry(f)(a)(b) ≡ f(a, b) for a two-argument function
Applying a curried binary function one argument at a time produces the same result as calling f with both arguments directly.

## S2: curry(f)(a) returns a function (not a value) when f takes 2+ args
Partial application of a curried function yields an intermediate function, not an immediate result.

## S3: curry(f)(a)(b)(c) ≡ f(a, b, c) for a three-argument function
Currying works correctly for functions of arity three and higher.

## S4: curry(f) with all args provided returns the same result as f(...args)
Supplying all arguments at once to the curried form is equivalent to calling the original function.

## S5: arity preserved — curry(f).length equals the remaining argument count
The length property of each partially applied function reflects how many arguments remain to be supplied.
