package result

import (
	"fmt"
	"reflect"
)

// Laws proved in Lean (result section of proofs/lean/Uncode/Level2.lean): the functor and
// monad laws for Map and FlatMap, the same for MapErr and OrElse, an error passes through
// untouched and nothing after it is called, Fold loses nothing, and All is a success with
// every value in order exactly when every result is a success, otherwise the first error.

// UnwrapError is what Unwrap panics with. It carries the original error value, and if that
// value is an error, errors.Is and errors.As see through to it.
type UnwrapError struct {
	Value any
}

func (u *UnwrapError) Error() string { return fmt.Sprintf("Called Unwrap on Err: %v", u.Value) }

// Unwrap returns the original error, if the Err held one.
func (u *UnwrapError) Unwrap() error {
	err, _ := u.Value.(error)
	return err
}

// Result[T, E] represents either a success Ok(T) or a failure Err(E).
type Result[T, E any] struct {
	value T
	err   E
	isOk  bool
}

// Ok creates a successful Result containing value.
func Ok[T, E any](value T) Result[T, E] {
	return Result[T, E]{value: value, isOk: true}
}

// Err creates a failed Result containing err.
func Err[T, E any](err E) Result[T, E] {
	return Result[T, E]{err: err, isOk: false}
}

// IsOk returns true if the result is Ok.
func IsOk[T, E any](r Result[T, E]) bool {
	return r.isOk
}

// IsErr returns true if the result is Err.
func IsErr[T, E any](r Result[T, E]) bool {
	return !r.isOk
}

// Unwrap extracts the Ok value. Panics if Err.
func Unwrap[T, E any](r Result[T, E]) T {
	if !r.isOk {
		panic(&UnwrapError{Value: r.err})
	}
	return r.value
}

// UnwrapOr extracts the Ok value or returns defaultValue if Err.
func UnwrapOr[T, E any](r Result[T, E], defaultValue T) T {
	if r.isOk {
		return r.value
	}
	return defaultValue
}

// UnwrapErr extracts the Err value. Panics if Ok.
func UnwrapErr[T, E any](r Result[T, E]) E {
	if r.isOk {
		panic("Called unwrapErr on Ok")
	}
	return r.err
}

// Map applies fn to the Ok value, passing through Err unchanged.
func Map[T, U, E any](r Result[T, E], fn func(T) U) Result[U, E] {
	if r.isOk {
		return Ok[U, E](fn(r.value))
	}
	return Err[U, E](r.err)
}

// MapErr applies fn to the Err value, passing through Ok unchanged.
func MapErr[T, E, F any](r Result[T, E], fn func(E) F) Result[T, F] {
	if r.isOk {
		return Ok[T, F](r.value)
	}
	return Err[T, F](fn(r.err))
}

// FlatMap applies fn (which returns a Result) to the Ok value and flattens.
func FlatMap[T, U, E any](r Result[T, E], fn func(T) Result[U, E]) Result[U, E] {
	if r.isOk {
		return fn(r.value)
	}
	return Err[U, E](r.err)
}

// FlatMapErr applies fn (which returns a Result) to the Err value and flattens.
func FlatMapErr[T, E, F any](r Result[T, E], fn func(E) Result[T, F]) Result[T, F] {
	if !r.isOk {
		return fn(r.err)
	}
	return Ok[T, F](r.value)
}

// AndThen is an alias for FlatMap (sequential composition).
func AndThen[T, U, E any](r Result[T, E], fn func(T) Result[U, E]) Result[U, E] {
	return FlatMap(r, fn)
}

// OrElse applies fn to the Err value if Err, else returns the Ok unchanged.
func OrElse[T, E any](r Result[T, E], fn func(E) Result[T, E]) Result[T, E] {
	if !r.isOk {
		return fn(r.err)
	}
	return r
}

// Fold extracts value using whenErr for Err and whenOk for Ok.
func Fold[T, E, U any](r Result[T, E], whenErr func(E) U, whenOk func(T) U) U {
	if r.isOk {
		return whenOk(r.value)
	}
	return whenErr(r.err)
}

// TryCatch wraps a function that may return an error into a Result.
// A panic inside fn is caught too and comes back as an Err: nothing escapes.
func TryCatch[T any](fn func() (T, error)) (res Result[T, error]) {
	defer func() {
		if p := recover(); p != nil {
			if e, ok := p.(error); ok {
				res = Err[T, error](fmt.Errorf("panic: %w", e))
			} else {
				res = Err[T, error](fmt.Errorf("panic: %v", p))
			}
		}
	}()
	val, err := fn()
	if err != nil {
		return Err[T, error](err)
	}
	return Ok[T, error](val)
}

// All combines multiple Results; succeeds if all Ok, fails on first Err.
func All[T, E any](results []Result[T, E]) Result[[]T, E] {
	values := make([]T, 0, len(results))
	for _, r := range results {
		if !r.isOk {
			return Err[[]T, E](r.err)
		}
		values = append(values, r.value)
	}
	return Ok[[]T, E](values)
}

// Equals compares two Results with comparable value and error types.
// A result always equals itself, also when it holds NaN. Values that cannot be compared
// with == at run time (a slice or map inside an any) are compared by content, not by panic.
func Equals[T, E comparable](r1, r2 Result[T, E]) bool {
	if r1.isOk != r2.isOk {
		return false
	}
	if r1.isOk {
		return same(r1.value, r2.value)
	}
	return same(r1.err, r2.err)
}

func same[A comparable](a, b A) (eq bool) {
	defer func() {
		if recover() != nil {
			eq = reflect.DeepEqual(a, b)
		}
	}()
	return a == b || (a != a && b != b)
}

// EqualsFunc compares two Results using custom equality functions.
func EqualsFunc[T, E any](r1, r2 Result[T, E], eqOk func(T, T) bool, eqErr func(E, E) bool) bool {
	if r1.isOk != r2.isOk {
		return false
	}
	if r1.isOk {
		return eqOk(r1.value, r2.value)
	}
	return eqErr(r1.err, r2.err)
}
