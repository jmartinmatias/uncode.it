// Package pipe provides left-to-right function composition where the output
// of each function becomes the input of the next.
package pipe

// Pipe chains functions left-to-right: output of fn[n] is input of fn[n+1].
// Returns identity when called with no arguments.
// If any function panics, subsequent functions do not execute.
//
// Uses func(any) any because Go generics cannot express a chain of
// heterogeneous type transformations in a single variadic call.
// For same-type pipelines, use PipeTyped.
func Pipe(fns ...func(any) any) func(any) any {
	if len(fns) == 0 {
		return func(x any) any { return x }
	}
	if len(fns) == 1 {
		return fns[0]
	}
	return func(input any) any {
		r := input
		for _, fn := range fns {
			r = fn(r)
		}
		return r
	}
}

// PipeTyped chains same-type functions left-to-right with compile-time type safety.
func PipeTyped[T any](fns ...func(T) T) func(T) T {
	if len(fns) == 0 {
		return func(x T) T { return x }
	}
	if len(fns) == 1 {
		return fns[0]
	}
	return func(input T) T {
		r := input
		for _, fn := range fns {
			r = fn(r)
		}
		return r
	}
}

// TryPipe chains same-type steps that can fail, left to right. The first error
// comes out, beside the zero value, and no later step runs. An empty pipe
// changes nothing; a pipe of one step is that step.
func TryPipe[T any](fns ...func(T) (T, error)) func(T) (T, error) {
	if len(fns) == 1 {
		return fns[0]
	}
	steps := append([]func(T) (T, error){}, fns...) // the caller's slice can change later
	return func(input T) (T, error) {
		r := input
		for _, fn := range steps {
			next, err := fn(r)
			if err != nil {
				var zero T
				return zero, err
			}
			r = next
		}
		return r, nil
	}
}

// Pipe2 chains two heterogeneous functions with full type safety.
//
//	pipeline := Pipe2(parseInt, double)
func Pipe2[A, B, C any](f func(A) B, g func(B) C) func(A) C {
	return func(x A) C {
		return g(f(x))
	}
}

// Pipe3 chains three heterogeneous functions with full type safety.
func Pipe3[A, B, C, D any](f func(A) B, g func(B) C, h func(C) D) func(A) D {
	return func(x A) D {
		return h(g(f(x)))
	}
}
