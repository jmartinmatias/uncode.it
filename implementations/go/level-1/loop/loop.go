// Package loop provides composable iteration primitives: map, filter,
// reduce, and iterate-until patterns, all curried for pipe compatibility.
package loop

const defaultMaxIter = 10000

// MapOver applies fn(element, index) to each element and returns a new slice.
// Does not mutate the input.
func MapOver[T, U any](fn func(T, int) U) func([]T) []U {
	return func(items []T) []U {
		out := make([]U, len(items))
		for i, v := range items {
			out[i] = fn(v, i)
		}
		return out
	}
}

// FilterBy keeps elements where pred(element, index) returns true.
// Does not mutate the input. Returns a non-nil empty slice when nothing matches.
func FilterBy[T any](pred func(T, int) bool) func([]T) []T {
	return func(items []T) []T {
		out := make([]T, 0, len(items))
		for i, v := range items {
			if pred(v, i) {
				out = append(out, v)
			}
		}
		return out
	}
}

// ReduceInto folds a slice into a single value using reducer(accumulator, element, index).
// Does not mutate the input.
func ReduceInto[T, U any](reducer func(U, T, int) U, initial U) func([]T) U {
	return func(items []T) U {
		acc := initial
		for i, v := range items {
			acc = reducer(acc, v, i)
		}
		return acc
	}
}

// IterateUntil repeatedly applies step to state until done(state) is true
// or maxIter is reached. maxIter defaults to 10000 if not provided.
//
//	collatz := IterateUntil(
//	    func(n int) int { if n%2 == 0 { return n/2 }; return 3*n+1 },
//	    func(n int) bool { return n == 1 },
//	)
func IterateUntil[T any](step func(T) T, done func(T) bool, maxIter ...int) func(T) T {
	limit := defaultMaxIter
	if len(maxIter) > 0 && maxIter[0] > 0 {
		limit = maxIter[0]
	}
	return func(state T) T {
		for range limit {
			if done(state) {
				return state
			}
			state = step(state)
		}
		return state
	}
}

// Report says how an iteration ended. Done is false exactly when the limit stopped it.
type Report[T any] struct {
	State T
	Done  bool
	Steps int
}

// IterateUntilReport is IterateUntil that also says how it ended: IterateUntil alone cannot
// tell "finished" from "gave up at the limit". maxIter defaults to 10000 if not given or not positive.
func IterateUntilReport[T any](step func(T) T, done func(T) bool, maxIter ...int) func(T) Report[T] {
	limit := defaultMaxIter
	if len(maxIter) > 0 && maxIter[0] > 0 {
		limit = maxIter[0]
	}
	return func(state T) Report[T] {
		steps := 0
		for steps < limit && !done(state) {
			state = step(state)
			steps++
		}
		return Report[T]{State: state, Done: done(state), Steps: steps}
	}
}

