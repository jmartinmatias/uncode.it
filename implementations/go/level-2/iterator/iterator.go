// Package iterator provides a lazy functional iterator with composable operations.
package iterator

// IterResult represents a single step result from an iterator.
type IterResult[T any] struct {
	Value T
	Done  bool
}

// Iterator[T] is a lazy pull-based iterator.
// It holds a generator function that produces the next value each time it's called.
type Iterator[T any] struct {
	pull func() IterResult[T]
}

// newIterator creates an Iterator from a pull function.
func newIterator[T any](pull func() IterResult[T]) *Iterator[T] {
	return &Iterator[T]{pull: pull}
}

// Next pulls the next value from the iterator.
func (it *Iterator[T]) Next() IterResult[T] {
	return it.pull()
}

// HasNext returns true if the iterator has more elements.
// NOTE: This is a "peek" - it advances and caches; simpler implementations may just use Next().
// For a stateless lazy iterator, HasNext is unreliable without a peek buffer.
// We implement it via a simple approach using Next.

// ToArray consumes the iterator and returns all values as a slice.
func (it *Iterator[T]) ToArray() []T {
	var result []T
	for {
		r := it.pull()
		if r.Done {
			break
		}
		result = append(result, r.Value)
	}
	return result
}

// Reduce consumes the iterator, reducing to a single value.
func (it *Iterator[T]) Reduce(initial T, fn func(T, T) T) T {
	acc := initial
	for {
		r := it.pull()
		if r.Done {
			break
		}
		acc = fn(acc, r.Value)
	}
	return acc
}

// ReduceU reduces the iterator with a different accumulator type.
func ReduceU[T, U any](it *Iterator[T], initial U, fn func(U, T) U) U {
	acc := initial
	for {
		r := it.pull()
		if r.Done {
			break
		}
		acc = fn(acc, r.Value)
	}
	return acc
}

// Map returns a new Iterator that applies fn to each element lazily.
func (it *Iterator[T]) Map(fn func(T) T) *Iterator[T] {
	return newIterator(func() IterResult[T] {
		r := it.pull()
		if r.Done {
			return IterResult[T]{Done: true}
		}
		return IterResult[T]{Value: fn(r.Value)}
	})
}

// MapTo maps an Iterator[T] to an Iterator[U] with a different type.
func MapTo[T, U any](it *Iterator[T], fn func(T) U) *Iterator[U] {
	return newIterator(func() IterResult[U] {
		r := it.pull()
		if r.Done {
			return IterResult[U]{Done: true}
		}
		return IterResult[U]{Value: fn(r.Value)}
	})
}

// Filter returns a new Iterator that only yields elements matching pred.
func (it *Iterator[T]) Filter(pred func(T) bool) *Iterator[T] {
	return newIterator(func() IterResult[T] {
		for {
			r := it.pull()
			if r.Done {
				return IterResult[T]{Done: true}
			}
			if pred(r.Value) {
				return r
			}
		}
	})
}

// Take returns a new Iterator that yields at most n elements.
func (it *Iterator[T]) Take(n int) *Iterator[T] {
	count := 0
	return newIterator(func() IterResult[T] {
		if count >= n {
			return IterResult[T]{Done: true}
		}
		r := it.pull()
		if r.Done {
			return IterResult[T]{Done: true}
		}
		count++
		return r
	})
}

// TakeWhile yields elements while pred is true.
func (it *Iterator[T]) TakeWhile(pred func(T) bool) *Iterator[T] {
	done := false
	return newIterator(func() IterResult[T] {
		if done {
			return IterResult[T]{Done: true}
		}
		r := it.pull()
		if r.Done {
			return IterResult[T]{Done: true}
		}
		if !pred(r.Value) {
			done = true
			return IterResult[T]{Done: true}
		}
		return r
	})
}

// Skip skips the first n elements and returns the rest.
func (it *Iterator[T]) Skip(n int) *Iterator[T] {
	skipped := false
	return newIterator(func() IterResult[T] {
		if !skipped {
			skipped = true
			for i := 0; i < n; i++ {
				r := it.pull()
				if r.Done {
					return IterResult[T]{Done: true}
				}
			}
		}
		return it.pull()
	})
}

// Zip pairs elements from two iterators into a slice of pairs.
func Zip[T, U any](it1 *Iterator[T], it2 *Iterator[U]) *Iterator[[2]any] {
	return newIterator(func() IterResult[[2]any] {
		r1 := it1.pull()
		r2 := it2.pull()
		if r1.Done || r2.Done {
			return IterResult[[2]any]{Done: true}
		}
		return IterResult[[2]any]{Value: [2]any{r1.Value, r2.Value}}
	})
}

// From creates an Iterator from a slice.
func From[T any](items []T) *Iterator[T] {
	pos := 0
	return newIterator(func() IterResult[T] {
		if pos >= len(items) {
			return IterResult[T]{Done: true}
		}
		v := items[pos]
		pos++
		return IterResult[T]{Value: v}
	})
}

// Range creates an Iterator over [start, end) with step 1.
// If step is provided, uses that step. Values are included while start+k*step < end.
func Range(start, end int, step ...int) *Iterator[int] {
	s := 1
	if len(step) > 0 {
		s = step[0]
	}
	curr := start
	return newIterator(func() IterResult[int] {
		if curr >= end {
			return IterResult[int]{Done: true}
		}
		v := curr
		curr += s
		return IterResult[int]{Value: v}
	})
}

// Repeat creates an infinite Iterator that always yields value.
func Repeat[T any](value T) *Iterator[T] {
	return newIterator(func() IterResult[T] {
		return IterResult[T]{Value: value}
	})
}

// Generate creates an Iterator using a generator function with initial state.
// Each call passes the current state and returns the next state.
type GenerateIterator[S any] struct {
	state S
	fn    func(S) S
	first bool
}

func Generate[S any](initial S, fn func(S) S) *Iterator[S] {
	curr := initial
	first := true
	return newIterator(func() IterResult[S] {
		if first {
			first = false
			return IterResult[S]{Value: curr}
		}
		curr = fn(curr)
		return IterResult[S]{Value: curr}
	})
}
