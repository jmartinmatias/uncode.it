package istype

import "reflect"

// PairLike is an interface that any pair type can implement for detection.
type PairLike interface {
	IsPair() bool
}

// NothingLike is an interface that any nothing type can implement for detection.
type NothingLike interface {
	IsNothing() bool
}

// nothingType is the internal singleton type for the nothing value.
type nothingType struct{}

func (nothingType) IsNothing() bool { return true }

// NothingValue is the singleton nothing value used for type detection.
var NothingValue = nothingType{}

// Pair is the pair type used for isPair detection.
type Pair struct {
	First  any
	Second any
}

func (Pair) IsPair() bool { return true }

// IsType returns a string type identifier for the given value.
// Returns: "number", "string", "boolean", "function", "pair", "list", "nothing", "object"
//
// complex64 and complex128 are classified as "number" because Go treats them
// as built-in numeric types (they support arithmetic operators). This follows
// Go's own type taxonomy where complex types are in the numeric category.
//
// The default path uses reflect.ValueOf().Kind() for func/slice/array detection
// because Go's type switch cannot match all possible function or slice signatures.
// This is unavoidable: there is no finite set of concrete function types to enumerate.
func IsType(val any) string {
	if val == nil {
		return "nothing"
	}
	switch val.(type) {
	case nothingType:
		return "nothing"
	case Pair:
		return "pair"
	case bool:
		return "boolean"
	case int, int8, int16, int32, int64,
		uint, uint8, uint16, uint32, uint64,
		float32, float64, complex64, complex128:
		return "number"
	case string:
		return "string"
	default:
		// Check interfaces for cross-module compatibility
		if _, ok := val.(NothingLike); ok {
			return "nothing"
		}
		if _, ok := val.(PairLike); ok {
			return "pair"
		}
		// reflect is unavoidable here: Go's type switch cannot enumerate
		// all possible function signatures or slice element types.
		rv := reflect.ValueOf(val)
		switch rv.Kind() {
		case reflect.Func:
			return "function"
		case reflect.Slice, reflect.Array:
			return "list"
		default:
			return "object"
		}
	}
}

// IsNumber returns true if val is any numeric type.
func IsNumber(val any) bool {
	switch val.(type) {
	case int, int8, int16, int32, int64,
		uint, uint8, uint16, uint32, uint64,
		float32, float64, complex64, complex128:
		return true
	default:
		return false
	}
}

// IsString returns true if val is a string.
func IsString(val any) bool {
	_, ok := val.(string)
	return ok
}

// IsBool returns true if val is a boolean.
func IsBool(val any) bool {
	_, ok := val.(bool)
	return ok
}

// IsFunction returns true if val is a function.
// Uses reflect because Go's type switch cannot match all function signatures.
func IsFunction(val any) bool {
	if val == nil {
		return false
	}
	return reflect.TypeOf(val).Kind() == reflect.Func
}

// IsList returns true if val is a slice or array.
// Uses reflect because Go's type switch cannot match all slice/array element types.
func IsList(val any) bool {
	if val == nil {
		return false
	}
	k := reflect.TypeOf(val).Kind()
	return k == reflect.Slice || k == reflect.Array
}

// IsPair returns true if val is a Pair or implements PairLike.
func IsPair(val any) bool {
	if _, ok := val.(Pair); ok {
		return true
	}
	if p, ok := val.(PairLike); ok {
		return p.IsPair()
	}
	return false
}

// IsNothingType returns true if val is the nothing singleton or implements NothingLike.
func IsNothingType(val any) bool {
	if val == nil {
		return true
	}
	if _, ok := val.(nothingType); ok {
		return true
	}
	if n, ok := val.(NothingLike); ok {
		return n.IsNothing()
	}
	return false
}
