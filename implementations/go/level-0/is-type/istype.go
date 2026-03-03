package istype

import "reflect"

// nothingType is the internal singleton type for the nothing value.
type nothingType struct{}

// NothingValue is the singleton nothing value used for type detection.
var NothingValue = nothingType{}

// Pair is the pair type used for isPair detection.
type Pair struct {
	First  any
	Second any
}

// IsType returns a string type identifier for the given value.
// Returns: "number", "string", "boolean", "function", "pair", "list", "nothing", "object"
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
	return IsType(val) == "number"
}

// IsString returns true if val is a string.
func IsString(val any) bool {
	return IsType(val) == "string"
}

// IsBool returns true if val is a boolean.
func IsBool(val any) bool {
	return IsType(val) == "boolean"
}

// IsFunction returns true if val is a function.
func IsFunction(val any) bool {
	return IsType(val) == "function"
}

// IsList returns true if val is a slice or array.
func IsList(val any) bool {
	return IsType(val) == "list"
}

// IsPair returns true if val is a Pair.
func IsPair(val any) bool {
	return IsType(val) == "pair"
}

// IsNothingType returns true if val is the nothing singleton.
func IsNothingType(val any) bool {
	return IsType(val) == "nothing"
}
