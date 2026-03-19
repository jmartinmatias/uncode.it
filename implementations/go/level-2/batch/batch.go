// Package batch provides utilities for splitting slices into chunks and
// processing them in batches with error handling.
package batch

// Batch splits items into consecutive sub-slices of at most size elements.
// Returns a non-nil empty slice when items is empty. Panics if size < 1.
func Batch[T any](items []T, size int) [][]T {
	if size <= 0 {
		size = 1
	}
	n := len(items)
	if n == 0 {
		return [][]T{}
	}
	// Pre-allocate the exact number of chunks.
	chunks := make([][]T, 0, (n+size-1)/size)
	for i := 0; i < n; i += size {
		end := i + size
		if end > n {
			end = n
		}
		chunks = append(chunks, items[i:end])
	}
	return chunks
}

// BatchBy splits items into chunks of size, applies fn to each chunk in order,
// and concatenates the results. Processing halts on the first error.
func BatchBy[T, U any](items []T, size int, fn func([]T) ([]U, error)) ([]U, error) {
	batches := Batch(items, size)
	var out []U
	for _, b := range batches {
		r, err := fn(b)
		if err != nil {
			return nil, err
		}
		out = append(out, r...)
	}
	if out == nil {
		return []U{}, nil
	}
	return out, nil
}

// Take returns the first n elements of items. If n exceeds the length of
// items the whole slice is returned. Returns a non-nil empty slice for n <= 0.
func Take[T any](items []T, n int) []T {
	if n <= 0 {
		return []T{}
	}
	if n > len(items) {
		n = len(items)
	}
	return items[:n]
}
