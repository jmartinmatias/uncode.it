// Package stream implements lazy infinite sequences with generator-based composition.
package stream

// Stream[T] is a lazy pull-based infinite sequence.
// It advances by tracking the current value and a "next" function.
type Stream[T any] struct {
	current T
	next    func(T) T
}

// New creates a new Stream starting at initial and advancing by nextFn each step.
func New[T any](initial T, nextFn func(T) T) *Stream[T] {
	return &Stream[T]{current: initial, next: nextFn}
}

// Take consumes n elements from the stream without modifying it.
func Take[T any](s *Stream[T], n int) []T {
	result := make([]T, n)
	curr := s.current
	for i := 0; i < n; i++ {
		result[i] = curr
		curr = s.next(curr)
	}
	return result
}

// MapStream applies fn to each element of the stream lazily, returning a new Stream.
func MapStream[T, U any](s *Stream[T], fn func(T) U) *Stream[U] {
	return &Stream[U]{
		current: fn(s.current),
		next: func(u U) U {
			// We need to track the original T to advance the source stream.
			// This is tricky with pure value-based streams.
			// Use a closure-captured approach instead.
			panic("use MapStreamFn instead")
		},
	}
}

// mappedStream is an internal type for a mapped lazy stream.
type mappedStream[T, U any] struct {
	sourceCurrent T
	sourceNext    func(T) T
	fn            func(T) U
}

// LazyStream is the interface for a lazy stream that can Take elements.
type LazyStream[T any] interface {
	takeLazy(n int) []T
}

// -- Functional stream API using closures --

// StreamF[T] is a lazy stream backed by a pull function.
// Each call to the pull function returns the next value and an updated pull function.
type StreamF[T any] struct {
	state T
	step  func(T) T
}

// NewStream creates a lazy infinite stream.
func NewStream[T any](initial T, nextFn func(T) T) *StreamF[T] {
	return &StreamF[T]{state: initial, step: nextFn}
}

// TakeF consumes n elements from the stream without mutating it.
func (s *StreamF[T]) Take(n int) []T {
	result := make([]T, n)
	curr := s.state
	for i := 0; i < n; i++ {
		result[i] = curr
		curr = s.step(curr)
	}
	return result
}

// Map returns a new lazy stream with fn applied to each element.
// Since T and U may differ, we use a wrapped stream approach.
func (s *StreamF[T]) Map(fn func(T) T) *StreamF[T] {
	// For same-type map, advance the source and apply fn.
	return &StreamF[T]{
		state: fn(s.state),
		step: func(curr T) T {
			// We need to track the source state to advance correctly.
			// This implementation uses the mapped value directly, which
			// only works if fn is a bijection. For a proper implementation,
			// we need to track both source and mapped state.
			// Use internalMap for correctness.
			panic("use MapStreamF instead")
		},
	}
}

// internalStream holds source state and mapper for correct lazy mapping.
type internalStream[S, T any] struct {
	srcState S
	srcStep  func(S) S
	mapper   func(S) T
}

func (is *internalStream[S, T]) take(n int) []T {
	result := make([]T, n)
	curr := is.srcState
	for i := 0; i < n; i++ {
		result[i] = is.mapper(curr)
		curr = is.srcStep(curr)
	}
	return result
}

// filteredStream holds source state and predicate for lazy filtering.
type filteredStream[S any] struct {
	srcState S
	srcStep  func(S) S
	pred     func(S) bool
}

func (fs *filteredStream[S]) take(n int) []S {
	result := make([]S, 0, n)
	curr := fs.srcState
	for len(result) < n {
		if fs.pred(curr) {
			result = append(result, curr)
		}
		curr = fs.srcStep(curr)
	}
	return result
}

// --- Public API using a cleaner design ---

// S[T] is the public stream type with full composable API.
type S[T any] struct {
	pull func() (T, func() *S[T]) // lazy pull: returns (value, rest)
}

// --- Simpler, practical implementation ---

// Stream2[T] is an imperative-friendly lazy stream backed by a state machine.
type Stream2[T any] struct {
	gen func() (T, bool) // returns (value, hasMore) -- stateful generator
}

func newStream2[T any](gen func() (T, bool)) *Stream2[T] {
	return &Stream2[T]{gen: gen}
}

// Of creates a finite stream from a slice.
func Of[T any](items ...T) *Stream2[T] {
	pos := 0
	return newStream2(func() (T, bool) {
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
func From[T any](items []T) *Stream2[T] {
	return Of(items...)
}

// Infinite creates an infinite stream starting at initial, advancing by nextFn.
func Infinite[T any](initial T, nextFn func(T) T) *Stream2[T] {
	curr := initial
	started := false
	return newStream2(func() (T, bool) {
		if !started {
			started = true
			return curr, true
		}
		curr = nextFn(curr)
		return curr, true
	})
}

// Repeat creates a stream that repeats value infinitely.
func Repeat[T any](value T) *Stream2[T] {
	return newStream2(func() (T, bool) {
		return value, true
	})
}

// ToArray consumes the stream and returns all values as a slice.
// WARNING: only call on finite streams.
func (s *Stream2[T]) ToArray() []T {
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
func (s *Stream2[T]) Take(n int) *Stream2[T] {
	count := 0
	return newStream2(func() (T, bool) {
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
func (s *Stream2[T]) Skip(n int) *Stream2[T] {
	skipped := false
	return newStream2(func() (T, bool) {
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

// Map applies fn lazily to each element.
func (s *Stream2[T]) Map(fn func(T) T) *Stream2[T] {
	return newStream2(func() (T, bool) {
		v, ok := s.gen()
		if !ok {
			var zero T
			return zero, false
		}
		return fn(v), true
	})
}

// MapTo maps to a different type U.
func MapTo[T, U any](s *Stream2[T], fn func(T) U) *Stream2[U] {
	return newStream2(func() (U, bool) {
		v, ok := s.gen()
		if !ok {
			var zero U
			return zero, false
		}
		return fn(v), true
	})
}

// Filter applies pred lazily, skipping non-matching elements.
// For infinite streams this is safe as long as some element matches.
func (s *Stream2[T]) Filter(pred func(T) bool) *Stream2[T] {
	return newStream2(func() (T, bool) {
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
func (s *Stream2[T]) Reduce(initial T, fn func(T, T) T) T {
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
func (s *Stream2[T]) Tap(fn func(T)) *Stream2[T] {
	return newStream2(func() (T, bool) {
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
func (s *Stream2[T]) Merge(other *Stream2[T]) *Stream2[T] {
	// Interleave: take one from each alternately until both exhausted
	useFirst := true
	sDone := false
	oDone := false
	return newStream2(func() (T, bool) {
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
