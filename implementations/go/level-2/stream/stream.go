// Package stream implements lazy sequences with generator-based composition.
//
// The primary type is Stream[T], a pull-based lazy sequence backed by a
// stateful generator function. Streams can be finite or infinite and support
// composable operations: Map, Filter, Take, Skip, Reduce, Tap, Zip, and Merge.
//
// For cross-type mapping use the top-level MapTo function, since Go methods
// cannot introduce new type parameters.
package stream

// Stream[T] is a lazy pull-based sequence. It is a value: reading from it does
// not use it up. Every read (ToArray, Reduce, or a stream built on it) starts
// again from the first element, so taking three elements twice gives the same
// three twice. The zero value is an empty stream.
type Stream[T any] struct {
	start func() func() (T, bool)
}

func lazy[T any](start func() func() (T, bool)) *Stream[T] {
	return &Stream[T]{start: start}
}

// newStream wraps one stateful generator. Such a stream can be read once only;
// every stream this package builds uses lazy instead and can be read again.
func newStream[T any](gen func() (T, bool)) *Stream[T] {
	return lazy(func() func() (T, bool) { return gen })
}

// iter starts a fresh pass over the stream. Each call to the function it
// returns gives (value, hasMore).
func (s *Stream[T]) iter() func() (T, bool) {
	if s == nil || s.start == nil {
		return func() (T, bool) {
			var zero T
			return zero, false
		}
	}
	return s.start()
}

// Of creates a finite stream from variadic values.
func Of[T any](items ...T) *Stream[T] {
	return From(items)
}

// From creates a stream from a slice. Elements are yielded in order.
func From[T any](items []T) *Stream[T] {
	return lazy(func() func() (T, bool) {
		i := 0
		return func() (T, bool) {
			if i >= len(items) {
				var zero T
				return zero, false
			}
			v := items[i]
			i++
			return v, true
		}
	})
}

// Infinite creates an infinite stream starting at initial, advancing by nextFn
// on each subsequent pull.
func Infinite[T any](initial T, nextFn func(T) T) *Stream[T] {
	return lazy(func() func() (T, bool) {
		cur := initial
		started := false
		return func() (T, bool) {
			if !started {
				started = true
				return cur, true
			}
			cur = nextFn(cur)
			return cur, true
		}
	})
}

// Repeat creates a stream that yields value forever.
func Repeat[T any](value T) *Stream[T] {
	return lazy(func() func() (T, bool) {
		return func() (T, bool) {
			return value, true
		}
	})
}

// Generate creates an infinite stream from a seed and step function.
// The seed is the first value yielded; subsequent values are produced by
// applying step to the previous value.
func Generate[T any](seed T, step func(T) T) *Stream[T] {
	return Infinite(seed, step)
}

// Empty returns a stream that yields no elements.
func Empty[T any]() *Stream[T] {
	return lazy(func() func() (T, bool) {
		return func() (T, bool) {
			var zero T
			return zero, false
		}
	})
}

// ToArray consumes the stream and returns all values as a slice.
// WARNING: only call on finite streams.
func (s *Stream[T]) ToArray() []T {
	gen := s.iter()
	var out []T
	for {
		v, ok := gen()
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
	return lazy(func() func() (T, bool) {
		taken := 0
		sIt := s.iter()
		return func() (T, bool) {
			if taken >= n {
				var zero T
				return zero, false
			}
			v, ok := sIt()
			if !ok {
				var zero T
				return zero, false
			}
			taken++
			return v, true
		}
	})
}

// Skip returns a new stream that discards the first n elements, then yields
// the rest.
func (s *Stream[T]) Skip(n int) *Stream[T] {
	return lazy(func() func() (T, bool) {
		skipped := false
		sIt := s.iter()
		return func() (T, bool) {
			if !skipped {
				skipped = true
				for i := 0; i < n; i++ {
					if _, ok := sIt(); !ok {
						var zero T
						return zero, false
					}
				}
			}
			return sIt()
		}
	})
}

// Map applies fn lazily to each element (same type).
func (s *Stream[T]) Map(fn func(T) T) *Stream[T] {
	return lazy(func() func() (T, bool) {
		sIt := s.iter()
		return func() (T, bool) {
			v, ok := sIt()
			if !ok {
				var zero T
				return zero, false
			}
			return fn(v), true
		}
	})
}

// MapTo maps each element to a different type U. This is a top-level function
// because Go methods cannot introduce new type parameters.
func MapTo[T, U any](s *Stream[T], fn func(T) U) *Stream[U] {
	return lazy(func() func() (U, bool) {
		sIt := s.iter()
		return func() (U, bool) {
			v, ok := sIt()
			if !ok {
				var zero U
				return zero, false
			}
			return fn(v), true
		}
	})
}

// Filter returns a stream that yields only elements satisfying pred.
// For infinite streams, this is safe as long as some element eventually matches.
func (s *Stream[T]) Filter(pred func(T) bool) *Stream[T] {
	return lazy(func() func() (T, bool) {
		sIt := s.iter()
		return func() (T, bool) {
			for {
				v, ok := sIt()
				if !ok {
					var zero T
					return zero, false
				}
				if pred(v) {
					return v, true
				}
			}
		}
	})
}

// Reduce consumes the stream and reduces to a single value.
// WARNING: only call on finite streams.
func (s *Stream[T]) Reduce(initial T, fn func(T, T) T) T {
	gen := s.iter()
	acc := initial
	for {
		v, ok := gen()
		if !ok {
			return acc
		}
		acc = fn(acc, v)
	}
}

// ReduceTo reduces a stream to a different accumulator type.
func ReduceTo[T, U any](s *Stream[T], initial U, fn func(U, T) U) U {
	gen := s.iter()
	acc := initial
	for {
		v, ok := gen()
		if !ok {
			return acc
		}
		acc = fn(acc, v)
	}
}

// Tap applies fn to each element as a side effect, yielding elements unchanged.
func (s *Stream[T]) Tap(fn func(T)) *Stream[T] {
	return lazy(func() func() (T, bool) {
		sIt := s.iter()
		return func() (T, bool) {
			v, ok := sIt()
			if !ok {
				var zero T
				return zero, false
			}
			fn(v)
			return v, true
		}
	})
}

// TakeWhile yields elements while pred returns true, then stops.
func (s *Stream[T]) TakeWhile(pred func(T) bool) *Stream[T] {
	return lazy(func() func() (T, bool) {
		done := false
		sIt := s.iter()
		return func() (T, bool) {
			if done {
				var zero T
				return zero, false
			}
			v, ok := sIt()
			if !ok || !pred(v) {
				done = true
				var zero T
				return zero, false
			}
			return v, true
		}
	})
}

// DropWhile skips elements while pred returns true, then yields the rest.
func (s *Stream[T]) DropWhile(pred func(T) bool) *Stream[T] {
	return lazy(func() func() (T, bool) {
		dropping := true
		sIt := s.iter()
		return func() (T, bool) {
			for dropping {
				v, ok := sIt()
				if !ok {
					var zero T
					return zero, false
				}
				if !pred(v) {
					dropping = false
					return v, true
				}
			}
			return sIt()
		}
	})
}

// Zip pairs elements from two streams. Stops when either stream is exhausted.
// Neither stream is used up: both can be read again afterwards.
func Zip[T, U any](a *Stream[T], b *Stream[U]) *Stream[[2]any] {
	return lazy(func() func() ([2]any, bool) {
		aIt := a.iter()
		bIt := b.iter()
		return func() ([2]any, bool) {
			va, okA := aIt()
			vb, okB := bIt()
			if !okA || !okB {
				return [2]any{}, false
			}
			return [2]any{va, vb}, true
		}
	})
}

// Merge interleaves two streams element by element. When one is exhausted,
// the remaining elements of the other are yielded.
func (s *Stream[T]) Merge(other *Stream[T]) *Stream[T] {
	return lazy(func() func() (T, bool) {
		useFirst := true
		sDone, oDone := false, false
		sIt := s.iter()
		otherIt := other.iter()
		return func() (T, bool) {
			for {
				if sDone && oDone {
					var zero T
					return zero, false
				}
				if useFirst && !sDone {
					useFirst = false
					v, ok := sIt()
					if ok {
						return v, true
					}
					sDone = true
				}
				if !useFirst && !oDone {
					useFirst = true
					v, ok := otherIt()
					if ok {
						return v, true
					}
					oDone = true
				}
				// One side done; drain the other.
				if !sDone {
					v, ok := sIt()
					if !ok {
						sDone = true
						continue
					}
					return v, true
				}
				if !oDone {
					v, ok := otherIt()
					if !ok {
						oDone = true
						continue
					}
					return v, true
				}
			}
		}
	})
}

// Concat appends other after s is exhausted.
func (s *Stream[T]) Concat(other *Stream[T]) *Stream[T] {
	return lazy(func() func() (T, bool) {
		sDone := false
		sIt := s.iter()
		otherIt := other.iter()
		return func() (T, bool) {
			if !sDone {
				v, ok := sIt()
				if ok {
					return v, true
				}
				sDone = true
			}
			return otherIt()
		}
	})
}

// FlatMap maps each element to a stream and flattens the results.
func FlatMap[T, U any](s *Stream[T], fn func(T) *Stream[U]) *Stream[U] {
	return lazy(func() func() (U, bool) {
		var cur func() (U, bool)
		sIt := s.iter()
		return func() (U, bool) {
			for {
				if cur != nil {
					v, ok := cur()
					if ok {
						return v, true
					}
					cur = nil
				}
				next, ok := sIt()
				if !ok {
					var zero U
					return zero, false
				}
				cur = fn(next).iter()
			}
		}
	})
}
