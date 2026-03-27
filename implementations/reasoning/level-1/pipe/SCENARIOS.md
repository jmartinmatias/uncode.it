# Pipe — Scenarios

Behavioral scenarios that any implementation of pipe must satisfy.

---

## S1: pipe(f, g, h)(x) ≡ h(g(f(x)))
Functions are applied left-to-right; the output of each becomes the input of the next.

## S2: pipe(f)(x) ≡ f(x) — single function pipe works
A pipe of one function behaves identically to calling that function directly.

## S3: pipe() (empty) ≡ identity
An empty pipe returns the input unchanged; it acts as the identity function.

## S4: Left-to-right order — first function applied first
pipe is left-to-right composition; this distinguishes it from compose, which is right-to-left.

## S5: Type flows — output type of each function must match input type of the next
Implementations should document or enforce that intermediate types are compatible; a type mismatch is a usage error.

## S6: pipe does not call functions — it returns a composed function
pipe returns a new function; no argument functions are invoked until the composed function is called.
