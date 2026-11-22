// Package converge gives one input to two functions and combines their answers.
package converge

// Converge returns a function x → combine(f(x), g(x)).
// With identity and constant it is the third of the I, K, S combinators:
// Converge(combine, identity, g) is S.
func Converge[A, B, C, D any](combine func(B, C) D, f func(A) B, g func(A) C) func(A) D {
	return func(a A) D {
		return combine(f(a), g(a))
	}
}
