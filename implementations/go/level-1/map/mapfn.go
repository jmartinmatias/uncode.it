package mapfn

// Map applies fn(element, index) to each element and returns a new slice.
// Does not mutate the original collection.
// If fn panics on any element, the panic propagates — no partial results.
func Map[T, U any](fn func(T, int) U) func([]T) []U {
	return func(col []T) []U {
		result := make([]U, len(col))
		for i, v := range col {
			result[i] = fn(v, i)
		}
		return result
	}
}

// MapSimple is a convenience wrapper where fn only takes the element (no index).
func MapSimple[T, U any](fn func(T) U) func([]T) []U {
	return Map(func(v T, _ int) U { return fn(v) })
}
