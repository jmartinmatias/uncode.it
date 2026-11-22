// Package compare provides ordering comparison primitives.
package compare

import (
	"cmp"
	"fmt"
)

// order compares two values of an ordered type, putting NaN after every number.
// cmp.Compare puts NaN first; the spec puts it last (see specs/level-0/compare/SPEC.md),
// so a NaN is checked for here before the ordinary comparison. A value is NaN
// exactly when it is not equal to itself, which only floats can be.
func order[T cmp.Ordered](a, b T) int {
	aNaN, bNaN := a != a, b != b
	switch {
	case aNaN && bNaN:
		return 0
	case aNaN:
		return 1
	case bNaN:
		return -1
	}
	return cmp.Compare(a, b)
}

// Comparator compares two values and returns -1, 0, or 1.
type Comparator = func(any, any) int

// Ordered compares two values of the same ordered type.
// Returns -1 if a < b, 0 if a == b, 1 if a > b.
func Ordered[T cmp.Ordered](a, b T) int {
	return order(a, b)
}

// By returns a typed comparator that extracts a key and compares by it.
//
//	byAge := By(func(p Person) int { return p.Age })
func By[T any, K cmp.Ordered](key func(T) K) func(T, T) int {
	return func(a, b T) int {
		return order(key(a), key(b))
	}
}

// Reverse flips the ordering of a typed comparator.
func Reverse[T any](c func(T, T) int) func(T, T) int {
	return func(a, b T) int {
		return c(b, a)
	}
}

// Compare returns -1 if a < b, 0 if a == b, 1 if a > b.
// Supports all integer, float, and string types via a type switch.
// Returns 0 for unsupported or mismatched types.
func Compare(a, b any) int {
	r, _ := CompareAny(a, b)
	return r
}

// CompareAny is a safe variant of Compare that returns an error on type mismatch.
func CompareAny(a, b any) (int, error) {
	switch va := a.(type) {
	case int:
		if vb, ok := b.(int); ok {
			return order(va, vb), nil
		}
	case int8:
		if vb, ok := b.(int8); ok {
			return order(va, vb), nil
		}
	case int16:
		if vb, ok := b.(int16); ok {
			return order(va, vb), nil
		}
	case int32:
		if vb, ok := b.(int32); ok {
			return order(va, vb), nil
		}
	case int64:
		if vb, ok := b.(int64); ok {
			return order(va, vb), nil
		}
	case uint:
		if vb, ok := b.(uint); ok {
			return order(va, vb), nil
		}
	case uint8:
		if vb, ok := b.(uint8); ok {
			return order(va, vb), nil
		}
	case uint16:
		if vb, ok := b.(uint16); ok {
			return order(va, vb), nil
		}
	case uint32:
		if vb, ok := b.(uint32); ok {
			return order(va, vb), nil
		}
	case uint64:
		if vb, ok := b.(uint64); ok {
			return order(va, vb), nil
		}
	case float32:
		if vb, ok := b.(float32); ok {
			return order(va, vb), nil
		}
	case float64:
		if vb, ok := b.(float64); ok {
			return order(va, vb), nil
		}
	case string:
		if vb, ok := b.(string); ok {
			return order(va, vb), nil
		}
	}
	return 0, &TypeMismatchError{A: a, B: b}
}

// TypeMismatchError is returned when compared values have incompatible types.
type TypeMismatchError struct {
	A, B any
}

func (e *TypeMismatchError) Error() string {
	return fmt.Sprintf("compare: cannot compare %T with %T", e.A, e.B)
}

// CompareBy returns a comparator that compares values by a derived key.
//
//	byAge := CompareBy(func(x any) any { return x.(Person).Age })
func CompareBy(fn func(any) any) Comparator {
	return func(a, b any) int {
		return Compare(fn(a), fn(b))
	}
}

// ReverseCompare flips the ordering of a comparator.
func ReverseCompare(c Comparator) Comparator {
	return func(a, b any) int {
		return c(b, a)
	}
}
