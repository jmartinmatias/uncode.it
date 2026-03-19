// Package iterator provides a lazy, pull-based iterator with composable
// operations: Map, Filter, Take, Skip, Reduce, Zip, and more.
//
// For cross-type mapping use the top-level MapTo function, since Go methods
// cannot introduce new type parameters.
package iterator

// IterResult represents a single step from an iterator.
type IterResult[T any] struct {
	Value T
	Done  bool
}

// Iterator[T] is a lazy pull-based iterator backed by a pull function.
type Iterator[T any] struct {
	pull func() IterResult[T]
}

func newIterator[T any](pull func() IterResult[T]) *Iterator[T] {
	return &Iterator[T]{pull: pull}
}

// Next pulls the next value from the iterator.
func (it *Iterator[T]) Next() IterResult[T] { return it.pull() }

// ToArray consumes the iterator and returns all values as a slice.
func (it *Iterator[T]) ToArray() []T {
	var out []T
	for {
		r := it.pull()
		if r.Done {
			break
		}
		out = append(out, r.Value)
	}
	if out == nil {
		return []T{}
	}
	return out
}

// Reduce consumes the iterator, reducing to a single value of the same type.
func (it *Iterator[T]) Reduce(initial T, fn func(T, T) T) T {
	acc := initial
	for {
		r := it.pull()
		if r.Done {
			return acc
		}
		acc = fn(acc, r.Value)
	}
}

// ReduceU reduces the iterator with a different accumulator type.
func ReduceU[T, U any](it *Iterator[T], initial U, fn func(U, T) U) U {
	acc := initial
	for {
		r := it.pull()
		if r.Done {
			return acc
		}
		acc = fn(acc, r.Value)
	}
}

// Map returns a new Iterator that lazily applies fn to each element.
func (it *Iterator[T]) Map(fn func(T) T) *Iterator[T] {
	return newIterator(func() IterResult[T] {
		r := it.pull()
		if r.Done {
			return r
		}
		return IterResult[T]{Value: fn(r.Value)}
	})
}

// MapTo maps an Iterator[T] to an Iterator[U].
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
			if r.Done || pred(r.Value) {
				return r
			}
		}
	})
}

// Take returns a new Iterator that yields at most n elements.
func (it *Iterator[T]) Take(n int) *Iterator[T] {
	taken := 0
	return newIterator(func() IterResult[T] {
		if taken >= n {
			return IterResult[T]{Done: true}
		}
		r := it.pull()
		if !r.Done {
			taken++
		}
		return r
	})
}

// TakeWhile yields elements while pred is true, then stops.
func (it *Iterator[T]) TakeWhile(pred func(T) bool) *Iterator[T] {
	done := false
	return newIterator(func() IterResult[T] {
		if done {
			return IterResult[T]{Done: true}
		}
		r := it.pull()
		if r.Done || !pred(r.Value) {
			done = true
			return IterResult[T]{Done: true}
		}
		return r
	})
}

// Skip returns a new Iterator that discards the first n elements.
func (it *Iterator[T]) Skip(n int) *Iterator[T] {
	skipped := false
	return newIterator(func() IterResult[T] {
		if !skipped {
			skipped = true
			for i := 0; i < n; i++ {
				if r := it.pull(); r.Done {
					return r
				}
			}
		}
		return it.pull()
	})
}

// Zip pairs elements from two iterators.
func Zip[T, U any](a *Iterator[T], b *Iterator[U]) *Iterator[[2]any] {
	return newIterator(func() IterResult[[2]any] {
		ra := a.pull()
		rb := b.pull()
		if ra.Done || rb.Done {
			return IterResult[[2]any]{Done: true}
		}
		return IterResult[[2]any]{Value: [2]any{ra.Value, rb.Value}}
	})
}

// Concat chains two iterators: all of a, then all of b.
func Concat[T any](a, b *Iterator[T]) *Iterator[T] {
	aDone := false
	return newIterator(func() IterResult[T] {
		if !aDone {
			r := a.pull()
			if !r.Done {
				return r
			}
			aDone = true
		}
		return b.pull()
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

// Range creates an Iterator over [start, end) with an optional step (default 1).
func Range(start, end int, step ...int) *Iterator[int] {
	s := 1
	if len(step) > 0 && step[0] != 0 {
		s = step[0]
	}
	cur := start
	return newIterator(func() IterResult[int] {
		if (s > 0 && cur >= end) || (s < 0 && cur <= end) {
			return IterResult[int]{Done: true}
		}
		v := cur
		cur += s
		return IterResult[int]{Value: v}
	})
}

// Repeat creates an infinite Iterator that always yields value.
func Repeat[T any](value T) *Iterator[T] {
	return newIterator(func() IterResult[T] {
		return IterResult[T]{Value: value}
	})
}

// Generate creates an infinite Iterator starting at initial, then applying fn
// to produce each subsequent value.
func Generate[S any](initial S, fn func(S) S) *Iterator[S] {
	cur := initial
	first := true
	return newIterator(func() IterResult[S] {
		if first {
			first = false
			return IterResult[S]{Value: cur}
		}
		cur = fn(cur)
		return IterResult[S]{Value: cur}
	})
}

// Empty returns an iterator that yields no elements.
func Empty[T any]() *Iterator[T] {
	return newIterator(func() IterResult[T] {
		return IterResult[T]{Done: true}
	})
}
