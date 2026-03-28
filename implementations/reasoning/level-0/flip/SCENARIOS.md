# Flip — Scenarios

Behavioral scenarios that any implementation of flip must satisfy.

---

## S1: flip(f)(a, b) ≡ f(b, a)
flip swaps the first two arguments before passing them to f.

## S2: flip(flip(f)) ≡ f
Applying flip twice restores the original argument order; flip is its own inverse.

## S3: flip only swaps the first two arguments; remaining args are unchanged
For functions with more than two parameters, only positions 0 and 1 are swapped; subsequent arguments remain in their original order.

## S4: flip(f)(a)(b) ≡ f(b)(a) for curried functions
When f is curried, flip produces a curried function where the first two application steps are reversed.

## S5: flip preserves return value — only argument order changes
The result of flip(f)(a, b) is identical to f(b, a); no transformation is applied to the return value.
