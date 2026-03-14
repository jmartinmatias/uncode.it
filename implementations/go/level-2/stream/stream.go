// Package stream implements lazy sequences with generator-based composition.
//
// The primary type is Stream[T], a pull-based lazy sequence backed by a
// stateful generator function. Streams can be finite or infinite and support
// composable operations: Map, Filter, Take, Skip, Reduce, Tap, and Merge.
//
// For cross-type mapping (e.g., int -> string), use the top-level MapTo function
// since Go methods cannot introduce new type parameters.
package stream

// Stream[T] is a lazy pull-based sequence backed by a stateful generator.
// Each call to the generator returns (value, hasMore).
type Stream[T any] struct {
	gen func() (T, bool)
}

func newStream[T any](gen func() (T, bool)) *Stream[T] {
	return &Stream[T]{gen: gen}
}

// Of creates a finite stream from variadic values.
func Of[T any](items ...T) *Stream[T] {
	pos := 0
	return newStream(func() (T, bool) {
		if pos >= len(items) {
			var zero T
			return zero, false
		}
		v := items[pos]
		pos++
		return v, true
	})
}

// From creates a stream from a slice.
func From[T any](items []T) *Stream[T] {
	return Of(items...)
}

// Infinite creates an infinite stream starting at initial, advancing by nextFn.
func Infinite[T any](initial T, nextFn func(T) T) *Stream[T] {
	curr := initial
	started := false
	return newStream(func() (T, bool) {
		if !started {
			started = true
			return curr, true
		}
		curr = nextFn(curr)
		return curr, true
	})
}

// Repeat creates a stream that repeats value infinitely.
func Repeat[T any](value T) *Stream[T] {
	return newStream(func() (T, bool) {
		return value, true
	})
}

// ToArray consumes the stream and returns all values as a slice.
// WARNING: only call on finite streams.
func (s *Stream[T]) ToArray() []T {
	var result []T
	for {
		v, ok := s.gen()
		if !ok {
			break
		}
		result = append(result, v)
	}
	return result
}

// Take returns a new stream limited to n elements.
func (s *Stream[T]) Take(n int) *Stream[T] {
	count := 0
	return newStream(func() (T, bool) {
		if count >= n {
			var zero T
			return zero, false
		}
		v, ok := s.gen()
		if !ok {
			var zero T
			return zero, false
		}
		count++
		return v, ok
	})
}

// Skip returns a new stream that skips the first n elements.
func (s *Stream[T]) Skip(n int) *Stream[T] {
	skipped := false
	return newStream(func() (T, bool) {
		if !skipped {
			skipped = true
			for i := 0; i < n; i++ {
				_, ok := s.gen()
				if !ok {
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

// Filter applies pred lazily, skipping non-matching elements.
// For infinite streams this is safe as long as some element eventually matches.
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
			break
		}
		acc = fn(acc, v)
	}
	return acc
}

// Tap applies fn to each element as a side effect, returning the element unchanged.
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

// Merge interleaves two finite streams into one.
func (s *Stream[T]) Merge(other *Stream[T]) *Stream[T] {
	useFirst := true
	sDone := false
	oDone := false
	return newStream(func() (T, bool) {
		for {
			if sDone && oDone {
				var zero T
				return zero, false
			}
			if useFirst && !sDone {
				v, ok := s.gen()
				useFirst = false
				if ok {
					return v, true
				}
				sDone = true
				continue
			}
			if !useFirst && !oDone {
				v, ok := other.gen()
				useFirst = true
				if ok {
					return v, true
				}
				oDone = true
				continue
			}
			// One side done, drain the other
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
			var zero T
			return zero, false
		}
	})
}
