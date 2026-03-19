// Package join provides the fan-in primitive: combine multiple values
// (typically from a split) into one result using a joiner function.
package join

// Join takes a joiner function and returns a function that spreads a slice
// of values as arguments to the joiner.
//
//	sum := Join(func(args ...any) any {
//	    return args[0].(int) + args[1].(int)
//	})
//	sum([]any{3, 4}) // 7
func Join(joiner func(args ...any) any) func([]any) any {
	return func(values []any) any {
		return joiner(values...)
	}
}

// JoinTyped is a generic variant that joins a typed slice into a single result.
//
//	sum := JoinTyped(func(ns []int) int {
//	    s := 0; for _, n := range ns { s += n }; return s
//	})
func JoinTyped[T, R any](joiner func([]T) R) func([]T) R {
	return joiner
}

// Join2 combines exactly two values into a result using a typed joiner.
//
//	add := Join2(func(a, b int) int { return a + b })
func Join2[A, B, R any](joiner func(A, B) R) func(A, B) R {
	return joiner
}

// Join3 combines exactly three values into a result using a typed joiner.
func Join3[A, B, C, R any](joiner func(A, B, C) R) func(A, B, C) R {
	return joiner
}
