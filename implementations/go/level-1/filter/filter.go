// Package filter provides the "keep matching elements" collection primitive.
package filter

// Filter returns a function that keeps only elements satisfying pred.
// pred receives (element, index). Does not mutate the original slice.
// Curried: Filter(pred) returns a function waiting for the collection.
func Filter[T any](pred func(T, int) bool) func([]T) []T {
	return func(col []T) []T {
		// The predicate is called exactly once per element, in order. An earlier version called it
		// twice (once to count, once to collect), so a predicate that remembers what it has seen,
		// such as "keep the first of each value", kept nothing.
		result := make([]T, 0, len(col))
		for i, v := range col {
			if pred(v, i) {
				result = append(result, v)
			}
		}
		return result
	}
}

// FilterSimple is a convenience wrapper where the predicate only takes the element.
func FilterSimple[T any](pred func(T) bool) func([]T) []T {
	return Filter(func(v T, _ int) bool { return pred(v) })
}
