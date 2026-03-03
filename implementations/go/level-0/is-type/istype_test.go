package istype

import "testing"

func TestIsType(t *testing.T) {
	tests := []struct {
		name  string
		input any
		want  string
	}{
		{"S1: Number int", 42, "number"},
		{"S1: Number float", 3.14, "number"},
		{"S2: String", "hello", "string"},
		{"S3: Boolean true", true, "boolean"},
		{"S3: Boolean false", false, "boolean"},
		{"S5: Nothing", NothingValue, "nothing"},
		{"S6: Pair", Pair{1, 2}, "pair"},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := IsType(tt.input)
			if got != tt.want {
				t.Errorf("IsType(%v) = %q, want %q", tt.input, got, tt.want)
			}
		})
	}
}

func TestIsTypeFunctions(t *testing.T) {
	t.Run("S4: Function", func(t *testing.T) {
		fn := func(x int) int { return x }
		if got := IsType(fn); got != "function" {
			t.Errorf("IsType(func) = %q, want \"function\"", got)
		}
	})
}

func TestIsNumber(t *testing.T) {
	t.Run("S1: isNumber(42) → true", func(t *testing.T) {
		if !IsNumber(42) {
			t.Errorf("IsNumber(42) = false, want true")
		}
	})
	t.Run("S1: isNumber(\"42\") → false", func(t *testing.T) {
		if IsNumber("42") {
			t.Errorf("IsNumber(\"42\") = true, want false")
		}
	})
	t.Run("S10: isNumber(0) → true", func(t *testing.T) {
		if !IsNumber(0) {
			t.Errorf("IsNumber(0) = false, want true (zero is a number)")
		}
	})
}

func TestIsString(t *testing.T) {
	t.Run("S2: isString(\"hello\") → true", func(t *testing.T) {
		if !IsString("hello") {
			t.Errorf("IsString(\"hello\") = false, want true")
		}
	})
	t.Run("S2: isString(42) → false", func(t *testing.T) {
		if IsString(42) {
			t.Errorf("IsString(42) = true, want false")
		}
	})
	t.Run("S9: isString(\"\") → true (empty string is still a string)", func(t *testing.T) {
		if !IsString("") {
			t.Errorf("IsString(\"\") = false, want true")
		}
	})
}

func TestIsBool(t *testing.T) {
	t.Run("S3: isBool(false) → true", func(t *testing.T) {
		if !IsBool(false) {
			t.Errorf("IsBool(false) = false, want true")
		}
	})
	t.Run("S3: isBool(0) → false", func(t *testing.T) {
		if IsBool(0) {
			t.Errorf("IsBool(0) = true, want false")
		}
	})
}

func TestIsFunction(t *testing.T) {
	t.Run("S4: isFunction(fn) → true", func(t *testing.T) {
		fn := func(x any) any { return x }
		if !IsFunction(fn) {
			t.Errorf("IsFunction(fn) = false, want true")
		}
	})
	t.Run("S4: isFunction(42) → false", func(t *testing.T) {
		if IsFunction(42) {
			t.Errorf("IsFunction(42) = true, want false")
		}
	})
}

func TestIsNothingType(t *testing.T) {
	t.Run("S5: isNothingType(nothing) → true", func(t *testing.T) {
		if !IsNothingType(NothingValue) {
			t.Errorf("IsNothingType(NothingValue) = false, want true")
		}
	})
	t.Run("S5: isNothingType(0) → false", func(t *testing.T) {
		if IsNothingType(0) {
			t.Errorf("IsNothingType(0) = true, want false")
		}
	})
}

func TestIsPair(t *testing.T) {
	t.Run("S6: isPair(Pair{1,2}) → true", func(t *testing.T) {
		if !IsPair(Pair{1, 2}) {
			t.Errorf("IsPair(Pair{1,2}) = false, want true")
		}
	})
	t.Run("S6: isPair([1,2]) → false", func(t *testing.T) {
		if IsPair([]int{1, 2}) {
			t.Errorf("IsPair([1,2]) = true, want false")
		}
	})
}
