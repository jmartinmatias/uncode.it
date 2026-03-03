package filter

// Filter returns a function that keeps only the elements satisfying pred.
// pred receives (element, index). Does not mutate the original slice.
// Curried: Filter(pred) returns a function waiting for the collection.
func Filter[T any](pred func(T, int) bool) func([]T) []T {
	return func(col []T) []T {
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
