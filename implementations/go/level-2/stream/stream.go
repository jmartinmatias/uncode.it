// Package stream implements lazy sequences with generator-based composition.
//
// The primary type is Stream[T], a pull-based lazy sequence backed by a
// stateful generator function. Streams can be finite or infinite and support
// composable operations: Map, Filter, Take, Skip, Reduce, Tap, Zip, and Merge.
//
// For cross-type mapping use the top-level MapTo function, since Go methods
// cannot introduce new type parameters.
package stream

// Stream[T] is a lazy pull-based sequence backed by a stateful generator.
// Each call to the generator returns (value, hasMore). The zero value is
// an empty stream.
type Stream[T any] struct {
	gen func() (T, bool)
}

func newStream[T any](gen func() (T, bool)) *Stream[T] {
	return &Stream[T]{gen: gen}
}

// Of creates a finite stream from variadic values.
func Of[T any](items ...T) *Stream[T] {
	return From(items)
}

// From creates a stream from a slice. Elements are yielded in order.
func From[T any](items []T) *Stream[T] {
	i := 0
	return newStream(func() (T, bool) {
		if i >= len(items) {
			var zero T
			return zero, false
		}
		v := items[i]
		i++
		return v, true
	})
}

// Infinite creates an infinite stream starting at initial, advancing by nextFn
// on each subsequent pull.
func Infinite[T any](initial T, nextFn func(T) T) *Stream[T] {
	cur := initial
	started := false
	return newStream(func() (T, bool) {
		if !started {
			started = true
			return cur, true
		}
		cur = nextFn(cur)
		return cur, true
	})
}

// Repeat creates a stream that yields value forever.
func Repeat[T any](value T) *Stream[T] {
	return newStream(func() (T, bool) { return value, true })
}

// Generate creates an infinite stream from a seed and step function.
// The seed is the first value yielded; subsequent values are produced by
// applying step to the previous value.
func Generate[T any](seed T, step func(T) T) *Stream[T] {
	return Infinite(seed, step)
}

// Empty returns a stream that yields no elements.
func Empty[T any]() *Stream[T] {
	return newStream(func() (T, bool) {
		var zero T
		return zero, false
	})
}

// ToArray consumes the stream and returns all values as a slice.
// WARNING: only call on finite streams.
func (s *Stream[T]) ToArray() []T {
	var out []T
	for {
		v, ok := s.gen()
		if !ok {
			break
		}
		out = append(out, v)
	}
	if out == nil {
		return []T{}
	}
	return out
}

// Take returns a new stream limited to the first n elements.
func (s *Stream[T]) Take(n int) *Stream[T] {
	taken := 0
	return newStream(func() (T, bool) {
		if taken >= n {
			var zero T
			return zero, false
		}
		v, ok := s.gen()
		if !ok {
			var zero T
			return zero, false
		}
		taken++
		return v, true
	})
}

// Skip returns a new stream that discards the first n elements, then yields
// the rest.
func (s *Stream[T]) Skip(n int) *Stream[T] {
	skipped := false
	return newStream(func() (T, bool) {
		if !skipped {
			skipped = true
			for i := 0; i < n; i++ {
				if _, ok := s.gen(); !ok {
					var zero T
					return zero, false
				}
			}
		}
		return s.gen()
	})
}

// Map applies fn lazily to each element (same type).
func (s *Stream[T]) Map(fn func(T) T) *Stream[T] {
	return newStream(func() (T, bool) {
		v, ok := s.gen()
		if !ok {
			var zero T
			return zero, false
		}
		return fn(v), true
	})
}

// MapTo maps each element to a different type U. This is a top-level function
// because Go methods cannot introduce new type parameters.
func MapTo[T, U any](s *Stream[T], fn func(T) U) *Stream[U] {
	return newStream(func() (U, bool) {
		v, ok := s.gen()
		if !ok {
			var zero U
			return zero, false
		}
		return fn(v), true
	})
}

// Filter returns a stream that yields only elements satisfying pred.
// For infinite streams, this is safe as long as some element eventually matches.
func (s *Stream[T]) Filter(pred func(T) bool) *Stream[T] {
	return newStream(func() (T, bool) {
		for {
			v, ok := s.gen()
			if !ok {
				var zero T
				return zero, false
			}
			if pred(v) {
				return v, true
			}
		}
	})
}

// Reduce consumes the stream and reduces to a single value.
// WARNING: only call on finite streams.
func (s *Stream[T]) Reduce(initial T, fn func(T, T) T) T {
	acc := initial
	for {
		v, ok := s.gen()
		if !ok {
			return acc
		}
		acc = fn(acc, v)
	}
}

// ReduceTo reduces a stream to a different accumulator type.
func ReduceTo[T, U any](s *Stream[T], initial U, fn func(U, T) U) U {
	acc := initial
	for {
		v, ok := s.gen()
		if !ok {
			return acc
		}
		acc = fn(acc, v)
	}
}

// Tap applies fn to each element as a side effect, yielding elements unchanged.
func (s *Stream[T]) Tap(fn func(T)) *Stream[T] {
	return newStream(func() (T, bool) {
		v, ok := s.gen()
		if !ok {
			var zero T
			return zero, false
		}
		fn(v)
		return v, true
	})
}

// TakeWhile yields elements while pred returns true, then stops.
func (s *Stream[T]) TakeWhile(pred func(T) bool) *Stream[T] {
	done := false
	return newStream(func() (T, bool) {
		if done {
			var zero T
			return zero, false
		}
		v, ok := s.gen()
		if !ok || !pred(v) {
			done = true
			var zero T
			return zero, false
		}
		return v, true
	})
}

// DropWhile skips elements while pred returns true, then yields the rest.
func (s *Stream[T]) DropWhile(pred func(T) bool) *Stream[T] {
	dropping := true
	return newStream(func() (T, bool) {
		for dropping {
			v, ok := s.gen()
			if !ok {
				var zero T
				return zero, false
			}
			if !pred(v) {
				dropping = false
				return v, true
			}
		}
		return s.gen()
	})
}

// Zip pairs elements from two streams. Stops when either stream is exhausted.
func Zip[T, U any](a *Stream[T], b *Stream[U]) *Stream[[2]any] {
	return newStream(func() ([2]any, bool) {
		va, okA := a.gen()
		vb, okB := b.gen()
		if !okA || !okB {
			return [2]any{}, false
		}
		return [2]any{va, vb}, true
	})
}

// Merge interleaves two streams element by element. When one is exhausted,
// the remaining elements of the other are yielded.
func (s *Stream[T]) Merge(other *Stream[T]) *Stream[T] {
	useFirst := true
	sDone, oDone := false, false
	return newStream(func() (T, bool) {
		for {
			if sDone && oDone {
				var zero T
				return zero, false
			}
			if useFirst && !sDone {
				useFirst = false
				v, ok := s.gen()
				if ok {
					return v, true
				}
				sDone = true
			}
			if !useFirst && !oDone {
				useFirst = true
				v, ok := other.gen()
				if ok {
					return v, true
				}
				oDone = true
			}
			// One side done; drain the other.
			if !sDone {
				v, ok := s.gen()
				if !ok {
					sDone = true
					continue
				}
				return v, true
			}
			if !oDone {
				v, ok := other.gen()
				if !ok {
					oDone = true
					continue
				}
				return v, true
			}
		}
	})
}

// Concat appends other after s is exhausted.
func (s *Stream[T]) Concat(other *Stream[T]) *Stream[T] {
	sDone := false
	return newStream(func() (T, bool) {
		if !sDone {
			v, ok := s.gen()
			if ok {
				return v, true
			}
			sDone = true
		}
		return other.gen()
	})
}

// FlatMap maps each element to a stream and flattens the results.
func FlatMap[T, U any](s *Stream[T], fn func(T) *Stream[U]) *Stream[U] {
	var cur *Stream[U]
	return newStream(func() (U, bool) {
		for {
			if cur != nil {
				v, ok := cur.gen()
				if ok {
					return v, true
				}
				cur = nil
			}
			next, ok := s.gen()
			if !ok {
				var zero U
				return zero, false
			}
			cur = fn(next)
		}
	})
}
