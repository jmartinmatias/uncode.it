package pipe

// Pipe chains functions left-to-right: output of fn[n] is input of fn[n+1].
// Returns an identity function when called with no arguments.
// Does not execute until the returned function is called.
// If any function panics, subsequent functions do not execute.
//
// Pipe uses func(any) any because Go generics cannot express a chain of
// heterogeneous type transformations (A->B->C) in a single variadic call.
// For same-type pipelines with compile-time type safety, use PipeTyped.
func Pipe(fns ...func(any) any) func(any) any {
	return func(input any) any {
		result := input
		for _, fn := range fns {
			result = fn(result)
		}
		return result
	}
}

// PipeTyped chains same-type functions left-to-right.
func PipeTyped[T any](fns ...func(T) T) func(T) T {
	return func(input T) T {
		result := input
		for _, fn := range fns {
			result = fn(result)
		}
		return result
	}
}
