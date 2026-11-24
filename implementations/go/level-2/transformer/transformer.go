// Package transformer provides composable data transformation pipelines for slices,
// plus standalone Transform, Pipe, PipeValues, and Batch utilities.
package transformer

// stepKind identifies the type of transformation step.
type stepKind int

const (
	stepMap stepKind = iota
	stepFilter
	stepReduce
	stepTap
)

// reduceFnHolder holds the state for a reduce step.
type reduceFnHolder[T any] struct {
	initial T
	fn      func(T, T) T
}

// step holds one transformation operation.
type step struct {
	kind stepKind
	fn   any
}

// Transformer[T] is an immutable builder for data transformation pipelines.
// Each mutation method returns a new Transformer, leaving the original unchanged.
type Transformer[T any] struct {
	steps []step
}

// New creates an empty Transformer (identity pipeline).
func New[T any]() *Transformer[T] { return &Transformer[T]{} }

// withStep returns a new Transformer with an additional step appended.
func (t *Transformer[T]) withStep(s step) *Transformer[T] {
	ns := make([]step, len(t.steps)+1)
	copy(ns, t.steps)
	ns[len(t.steps)] = s
	return &Transformer[T]{steps: ns}
}

// Map adds a mapping step that applies fn to each element.
func (t *Transformer[T]) Map(fn func(T) T) *Transformer[T] {
	return t.withStep(step{kind: stepMap, fn: fn})
}

// Filter adds a filter step that keeps elements satisfying pred.
func (t *Transformer[T]) Filter(pred func(T) bool) *Transformer[T] {
	return t.withStep(step{kind: stepFilter, fn: pred})
}

// Reduce adds a reduce step that collapses the slice to a single value
// (wrapped in a one-element slice).
func (t *Transformer[T]) Reduce(initial T, fn func(T, T) T) *Transformer[T] {
	return t.withStep(step{kind: stepReduce, fn: reduceFnHolder[T]{initial, fn}})
}

// Tap adds a side-effect step that receives the current slice without modifying it.
func (t *Transformer[T]) Tap(fn func([]T)) *Transformer[T] {
	return t.withStep(step{kind: stepTap, fn: fn})
}

// Build returns a function that applies the complete pipeline to a slice.
func (t *Transformer[T]) Build() func([]T) []T {
	steps := t.steps
	return func(input []T) []T {
		cur := make([]T, len(input))
		copy(cur, input)

		for _, s := range steps {
			switch s.kind {
			case stepMap:
				fn := s.fn.(func(T) T)
				for i, v := range cur {
					cur[i] = fn(v)
				}

			case stepFilter:
				pred := s.fn.(func(T) bool)
				n := 0
				for _, v := range cur {
					if pred(v) {
						cur[n] = v
						n++
					}
				}
				cur = cur[:n]

			case stepReduce:
				rf := s.fn.(reduceFnHolder[T])
				acc := rf.initial
				for _, v := range cur {
					acc = rf.fn(acc, v)
				}
				cur = []T{acc}

			case stepTap:
				// A tap looks; it must not be able to change what flows on. It gets a copy.
				seen := make([]T, len(cur))
				copy(seen, cur)
				s.fn.(func([]T))(seen)
			}
		}
		return cur
	}
}

// Transform applies fn to input and returns the result or error.
func Transform[T, U any](input T, fn func(T) (U, error)) (U, error) {
	return fn(input)
}

// Pipe composes fallible transformers left-to-right, short-circuiting on error.
func Pipe[T any](fns ...func(T) (T, error)) func(T) (T, error) {
	return func(input T) (T, error) {
		v := input
		for _, fn := range fns {
			var err error
			v, err = fn(v)
			if err != nil {
				return v, err
			}
		}
		return v, nil
	}
}

// PipeValues composes pure (infallible) transformers left-to-right.
func PipeValues[T any](value T, fns ...func(T) T) T {
	for _, fn := range fns {
		value = fn(value)
	}
	return value
}

// Batch splits data into chunks of size, applies fn to each, and concatenates.
// Processing stops on the first error.
func Batch[T, U any](data []T, size int, fn func([]T) ([]U, error)) ([]U, error) {
	if size <= 0 {
		size = 1
	}
	var out []U
	for i := 0; i < len(data); i += size {
		end := i + size
		if end > len(data) {
			end = len(data)
		}
		// A copy, so that a batch function that appends to its chunk cannot overwrite the
		// caller's data or the next chunk.
		chunk := make([]T, end-i)
		copy(chunk, data[i:end])
		r, err := fn(chunk)
		if err != nil {
			return out, err
		}
		out = append(out, r...)
	}
	return out, nil
}
