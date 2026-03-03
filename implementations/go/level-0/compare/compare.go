package compare

// Compare returns -1 if a < b, 0 if a == b, 1 if a > b.
// Supports int, int8, int16, int32, int64, float32, float64, string, uint, uint8, uint16, uint32, uint64.
// For unsupported types, returns 0.
func Compare(a, b any) int {
	switch va := a.(type) {
	case int:
		vb := b.(int)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case int8:
		vb := b.(int8)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case int16:
		vb := b.(int16)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case int32:
		vb := b.(int32)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case int64:
		vb := b.(int64)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case uint:
		vb := b.(uint)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case uint8:
		vb := b.(uint8)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case uint16:
		vb := b.(uint16)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case uint32:
		vb := b.(uint32)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case uint64:
		vb := b.(uint64)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case float32:
		vb := b.(float32)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case float64:
		vb := b.(float64)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	case string:
		vb := b.(string)
		if va < vb {
			return -1
		}
		if va > vb {
			return 1
		}
		return 0
	default:
		return 0
	}
}

// CompareBy returns a comparator function that compares values by a derived key.
// compareBy(fn)(a, b) ≡ compare(fn(a), fn(b))
func CompareBy(fn func(any) any) func(any, any) int {
	return func(a, b any) int {
		return Compare(fn(a), fn(b))
	}
}

// ReverseCompare flips the ordering of a comparator.
// reverseCompare(cmp)(a, b) ≡ cmp(b, a)
func ReverseCompare(cmp func(any, any) int) func(any, any) int {
	return func(a, b any) int {
		return cmp(b, a)
	}
}
