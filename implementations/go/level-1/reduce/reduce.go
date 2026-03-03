package reduce

import "errors"

// ErrEmptyCollection is returned by ReduceNoInit when the collection is empty.
var ErrEmptyCollection = errors.New("reduce of empty collection with no initial value")

// Reduce folds a slice into a single value using reducer(accumulator, element, index).
// Uses a provided initial value.
// Does not mutate the input slice.
// Curried: Reduce(reducer, initial) returns a function waiting for the collection.
func Reduce[T, U any](reducer func(U, T, int) U, initial U) func([]T) U {
	return func(col []T) U {
		acc := initial
		for i, v := range col {
			acc = reducer(acc, v, i)
		}
		return acc
	}
}

// ReduceNoInit folds a slice without an initial value.
// Uses first element as accumulator (T must equal U).
// Panics on empty collection (mirrors JS Array.prototype.reduce behavior).
// For type safety, T == U constraint is expressed at the call site.
func ReduceNoInit[T any](reducer func(T, T, int) T) func([]T) (T, error) {
	return func(col []T) (T, error) {
		if len(col) == 0 {
			var zero T
			return zero, ErrEmptyCollection
		}
		if len(col) == 1 {
			return col[0], nil
		}
		acc := col[0]
		for i := 1; i < len(col); i++ {
			acc = reducer(acc, col[i], i)
		}
		return acc, nil
	}
}

// ReduceRight folds from right to left with an initial value.
func ReduceRight[T, U any](reducer func(U, T, int) U, initial U) func([]T) U {
	return func(col []T) U {
		acc := initial
		for i := len(col) - 1; i >= 0; i-- {
			acc = reducer(acc, col[i], i)
		}
		return acc
	}
}
