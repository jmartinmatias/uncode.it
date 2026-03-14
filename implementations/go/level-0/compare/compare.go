package compare

import "cmp"

// Ordered compares two values of the same ordered type.
// Returns -1 if a < b, 0 if a == b, 1 if a > b.
// This is the preferred type-safe entry point.
func Ordered[T cmp.Ordered](a, b T) int {
	return cmp.Compare(a, b)
}

// Compare returns -1 if a < b, 0 if a == b, 1 if a > b.
// Supports all integer, float, and string types via a type switch.
// For unsupported or mismatched types, returns 0.
// This is the any-typed variant kept for backward compatibility.
func Compare(a, b any) int {
	result, _ := CompareAny(a, b)
	return result
}

// CompareAny is a safe variant of Compare that returns an error on type mismatch
// instead of panicking. Returns (0, error) when types don't match or are unsupported.
func CompareAny(a, b any) (int, error) {
	switch va := a.(type) {
	case int:
		vb, ok := b.(int)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case int8:
		vb, ok := b.(int8)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case int16:
		vb, ok := b.(int16)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case int32:
		vb, ok := b.(int32)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case int64:
		vb, ok := b.(int64)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case uint:
		vb, ok := b.(uint)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case uint8:
		vb, ok := b.(uint8)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case uint16:
		vb, ok := b.(uint16)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case uint32:
		vb, ok := b.(uint32)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case uint64:
		vb, ok := b.(uint64)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case float32:
		vb, ok := b.(float32)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case float64:
		vb, ok := b.(float64)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	case string:
		vb, ok := b.(string)
		if !ok {
			return 0, &TypeMismatchError{A: a, B: b}
		}
		return cmp.Compare(va, vb), nil
	default:
		return 0, &TypeMismatchError{A: a, B: b}
	}
}

// TypeMismatchError is returned by CompareAny when the two values have
// incompatible or unsupported types.
type TypeMismatchError struct {
	A, B any
}

func (e *TypeMismatchError) Error() string {
	return "compare: type mismatch or unsupported types"
}

// CompareBy returns a comparator function that compares values by a derived key.
// compareBy(fn)(a, b) == compare(fn(a), fn(b))
func CompareBy(fn func(any) any) func(any, any) int {
	return func(a, b any) int {
		return Compare(fn(a), fn(b))
	}
}

// ReverseCompare flips the ordering of a comparator.
// reverseCompare(cmp)(a, b) == cmp(b, a)
func ReverseCompare(cmp func(any, any) int) func(any, any) int {
	return func(a, b any) int {
		return cmp(b, a)
	}
}
