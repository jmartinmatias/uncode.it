// Package transformer provides a composable builder-pattern ETL pipeline for slices.
package transformer

// stepKind identifies the type of transformation step.
type stepKind int

const (
	stepMap    stepKind = iota
	stepFilter stepKind = iota
	stepReduce stepKind = iota
	stepTap    stepKind = iota
)

// reduceFnHolder holds the state for a reduce step.
// Defined at package level to avoid "types from different scopes" panic on type assertion.
type reduceFnHolder[T any] struct {
	initial T
	fn      func(T, T) T
}

// step holds one transformation operation.
// We use any for the function to allow flexibility.
type step struct {
	kind stepKind
	fn   any
}

// Transformer[T] is an immutable builder for data transformation pipelines.
// The type parameter T is the element type.
type Transformer[T any] struct {
	steps []step
}

// New creates an empty Transformer (identity pipeline).
func New[T any]() *Transformer[T] {
	return &Transformer[T]{}
}

// withStep returns a new Transformer with an additional step (immutable).
func (t *Transformer[T]) withStep(s step) *Transformer[T] {
	newSteps := make([]step, len(t.steps)+1)
	copy(newSteps, t.steps)
	newSteps[len(t.steps)] = s
	return &Transformer[T]{steps: newSteps}
}

// Map adds a map step that applies fn to each element.
func (t *Transformer[T]) Map(fn func(T) T) *Transformer[T] {
	return t.withStep(step{kind: stepMap, fn: fn})
}

// Filter adds a filter step that keeps elements matching pred.
func (t *Transformer[T]) Filter(pred func(T) bool) *Transformer[T] {
	return t.withStep(step{kind: stepFilter, fn: pred})
}

// Reduce adds a reduce step that collapses the slice to a single value.
// After reduce, the result is wrapped in a single-element slice.
// NOTE: The type of the accumulator must match T for this single-type builder.
func (t *Transformer[T]) Reduce(initial T, fn func(T, T) T) *Transformer[T] {
	return t.withStep(step{kind: stepReduce, fn: reduceFnHolder[T]{initial, fn}})
}

// Tap adds a tap step that applies fn for side effects without modifying elements.
func (t *Transformer[T]) Tap(fn func([]T)) *Transformer[T] {
	return t.withStep(step{kind: stepTap, fn: fn})
}

// Build returns a function that applies the pipeline to a slice.
func (t *Transformer[T]) Build() func([]T) []T {
	steps := t.steps
	return func(input []T) []T {
		current := make([]T, len(input))
		copy(current, input)

		for _, s := range steps {
			switch s.kind {
			case stepMap:
				fn := s.fn.(func(T) T)
				mapped := make([]T, len(current))
				for i, v := range current {
					mapped[i] = fn(v)
				}
				current = mapped

			case stepFilter:
				pred := s.fn.(func(T) bool)
				filtered := current[:0:0]
				for _, v := range current {
					if pred(v) {
						filtered = append(filtered, v)
					}
				}
				current = filtered

			case stepReduce:
				rf := s.fn.(reduceFnHolder[T])
				acc := rf.initial
				for _, v := range current {
					acc = rf.fn(acc, v)
				}
				current = []T{acc}

			case stepTap:
				fn := s.fn.(func([]T))
				fn(current)
			}
		}
		return current
	}
}

// Transform applies fn to input and returns the result or error.
func Transform[T, U any](input T, fn func(T) (U, error)) (U, error) {
	return fn(input)
}

// Pipe applies transformers sequentially (first->last), short-circuiting on error.
func Pipe[T any](fns ...func(T) (T, error)) func(T) (T, error) {
	return func(input T) (T, error) {
		result := input
		for _, fn := range fns {
			var err error
			result, err = fn(result)
			if err != nil {
				return result, err
			}
		}
		return result, nil
	}
}

// PipeValues applies pure functions sequentially.
func PipeValues[T any](value T, fns ...func(T) T) T {
	result := value
	for _, fn := range fns {
		result = fn(result)
	}
	return result
}

// Batch splits data into batches of size, applies fn to each, and concatenates results.
func Batch[T, U any](data []T, size int, fn func([]T) ([]U, error)) ([]U, error) {
	var result []U
	for i := 0; i < len(data); i += size {
		end := i + size
		if end > len(data) {
			end = len(data)
		}
		batch := data[i:end]
		processed, err := fn(batch)
		if err != nil {
			return result, err
		}
		result = append(result, processed...)
	}
	return result, nil
}
