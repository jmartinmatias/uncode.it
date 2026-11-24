// Package batch provides utilities for splitting slices into chunks and
// processing them in batches with error handling.
package batch

// Batch splits items into consecutive chunks of at most size elements.
// Returns a non-nil empty slice when items is empty. A size below 1 counts as 1.
// Each chunk is a copy: appending to a chunk, or writing into it, never changes
// items or another chunk.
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
		chunk := make([]T, end-i)
		copy(chunk, items[i:end])
		chunks = append(chunks, chunk)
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
// items all of them are returned. Returns a non-nil empty slice for n <= 0.
// The result is a copy: appending to it never changes items.
func Take[T any](items []T, n int) []T {
	if n <= 0 {
		return []T{}
	}
	if n > len(items) {
		n = len(items)
	}
	out := make([]T, n)
	copy(out, items[:n])
	return out
}
