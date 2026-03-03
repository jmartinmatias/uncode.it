package ifthen

// IfThen returns a function that evaluates pred(input).
// If true, calls thenBranch(input) and returns (result, true).
// If false and an elseBranch is provided, calls elseBranch(input) and returns (result, true).
// If false and no elseBranch, returns (zero, false).
// Pure: no side effects, no mutation of input.
func IfThen[T, R any](pred func(T) bool, thenBranch func(T) R, elseBranch ...func(T) R) func(T) (R, bool) {
	return func(input T) (R, bool) {
		if pred(input) {
			return thenBranch(input), true
		}
		if len(elseBranch) > 0 {
			return elseBranch[0](input), true
		}
		var zero R
		return zero, false
	}
}
