// Package batch provides utilities for splitting slices into chunks and
// processing them in batches.
package batch

// Batch splits items into consecutive sub-slices of at most batchSize elements.
// Returns an empty slice (not nil) when items is empty.
func Batch[T any](items []T, batchSize int) [][]T {
	if len(items) == 0 {
		return [][]T{}
	}
	if batchSize <= 0 {
		batchSize = 1
	}
	var result [][]T
	for i := 0; i < len(items); i += batchSize {
		end := i + batchSize
		if end > len(items) {
			end = len(items)
		}
		result = append(result, items[i:end])
	}
	return result
}

// BatchBy splits items into chunks of batchSize, applies processFn to each
// chunk in order, and concatenates the results.  If processFn returns an error
// processing halts and the error is returned.
func BatchBy[T, U any](items []T, batchSize int, processFn func([]T) ([]U, error)) ([]U, error) {
	batches := Batch(items, batchSize)
	var results []U
	for _, b := range batches {
		r, err := processFn(b)
		if err != nil {
			return nil, err
		}
		results = append(results, r...)
	}
	if results == nil {
		results = []U{}
	}
	return results, nil
}

// Take returns the first n elements of items.  If n exceeds the length of
// items the whole slice is returned unchanged.
func Take[T any](items []T, n int) []T {
	if n <= 0 {
		return []T{}
	}
	if n > len(items) {
		n = len(items)
	}
	return items[:n]
}
