package partial

// Partial fixes the first N arguments of a variadic function, returning a new function
// that accepts the remaining arguments.
func Partial(fn func(args ...any) any, fixedArgs ...any) func(args ...any) any {
	return func(remainingArgs ...any) any {
		allArgs := make([]any, 0, len(fixedArgs)+len(remainingArgs))
		allArgs = append(allArgs, fixedArgs...)
		allArgs = append(allArgs, remainingArgs...)
		return fn(allArgs...)
	}
}
