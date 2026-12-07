package option

import "reflect"

// Laws proved in Lean (option section of proofs/lean/Uncode/Level2.lean), about a model: the
// functor and monad laws for Map and FlatMap, nothing stays nothing and no later function is
// used, the filter laws, Fold loses nothing. This code is tested against them, not proved.

// Option[T] represents an optional value: either Some(value) or None.
type Option[T any] struct {
	value    T
	hasValue bool
}

// Some creates an Option containing a value.
func Some[T any](value T) Option[T] {
	return Option[T]{value: value, hasValue: true}
}

// None creates an empty Option.
func None[T any]() Option[T] {
	return Option[T]{}
}

// IsSome returns true if the option contains a value.
func IsSome[T any](opt Option[T]) bool {
	return opt.hasValue
}

// IsNone returns true if the option is empty.
func IsNone[T any](opt Option[T]) bool {
	return !opt.hasValue
}

// Unwrap extracts the value. Panics if None.
func Unwrap[T any](opt Option[T]) T {
	if !opt.hasValue {
		panic("Called unwrap on None")
	}
	return opt.value
}

// UnwrapOr extracts the value or returns a default if None.
func UnwrapOr[T any](opt Option[T], defaultValue T) T {
	if opt.hasValue {
		return opt.value
	}
	return defaultValue
}

// Map applies fn to the inner value if present, returning a new Option.
func Map[T, U any](opt Option[T], fn func(T) U) Option[U] {
	if opt.hasValue {
		return Some(fn(opt.value))
	}
	return None[U]()
}

// FlatMap applies fn (which returns an Option) to the inner value and flattens the result.
func FlatMap[T, U any](opt Option[T], fn func(T) Option[U]) Option[U] {
	if opt.hasValue {
		return fn(opt.value)
	}
	return None[U]()
}

// Filter keeps the value if pred returns true, otherwise returns None.
func Filter[T any](opt Option[T], pred func(T) bool) Option[T] {
	if opt.hasValue && pred(opt.value) {
		return opt
	}
	return None[T]()
}

// Fold extracts the value using whenNone for None and whenSome for Some.
func Fold[T, U any](opt Option[T], whenNone func() U, whenSome func(T) U) U {
	if opt.hasValue {
		return whenSome(opt.value)
	}
	return whenNone()
}

// Equals compares two options using the provided equality function.
// If no eqFn is provided, uses == for comparable types.
func Equals[T comparable](opt1, opt2 Option[T]) bool {
	if opt1.hasValue != opt2.hasValue {
		return false
	}
	if !opt1.hasValue {
		return true // both None
	}
	return same(opt1.value, opt2.value)
}

// same is ==, where a thing always equals itself (NaN included), and where values that ==
// cannot compare at run time (a slice or map inside an any) are compared by content
// instead of panicking.
func same[A comparable](a, b A) (eq bool) {
	defer func() {
		if recover() != nil {
			eq = reflect.DeepEqual(a, b)
		}
	}()
	return a == b || (a != a && b != b)
}

// EqualsFunc compares two options using a custom equality function.
func EqualsFunc[T any](opt1, opt2 Option[T], eqFn func(T, T) bool) bool {
	if opt1.hasValue != opt2.hasValue {
		return false
	}
	if !opt1.hasValue {
		return true // both None
	}
	return eqFn(opt1.value, opt2.value)
}

// FromNullable makes an option from a value that may be null. In Go that value is a
// pointer: nil gives None, any other pointer is wrapped as it is (not copied).
// Some(nil) stays a Some: this is the function that turns nil into None.
func FromNullable[T any](p *T) Option[*T] {
	if p == nil {
		return None[*T]()
	}
	return Some(p)
}

// ToNullable gives the pointer back: None and Some(nil) both give nil.
func ToNullable[T any](opt Option[*T]) *T {
	if !opt.hasValue {
		return nil
	}
	return opt.value
}
