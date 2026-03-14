package nothing

import "testing"

func TestIsNothing(t *testing.T) {
	tests := []struct {
		name  string
		input any
		want  bool
	}{
		{"S1: isNothing(nothing) → true", Nothing, true},
		{"S2: isNothing(0) → false", 0, false},
		{"S3: isNothing(\"\") → false", "", false},
		{"S4: isNothing(false) → false", false, false},
		{"S5: isNothing({}) → false", map[string]any{}, false},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := IsNothing(tt.input)
			if got != tt.want {
				t.Errorf("IsNothing(%v) = %v, want %v", tt.input, got, tt.want)
			}
		})
	}
}

func TestWithDefault(t *testing.T) {
	t.Run("S6: withDefault(nothing, 42) → 42", func(t *testing.T) {
		got := WithDefault(Nothing, 42)
		if got != 42 {
			t.Errorf("WithDefault(Nothing, 42) = %v, want 42", got)
		}
	})

	t.Run("S7: withDefault(5, 42) → 5", func(t *testing.T) {
		got := WithDefault(5, 42)
		if got != 5 {
			t.Errorf("WithDefault(5, 42) = %v, want 5", got)
		}
	})

	t.Run("S8: withDefault(false, true) → false (false is a value)", func(t *testing.T) {
		got := WithDefault(false, true)
		if got != false {
			t.Errorf("WithDefault(false, true) = %v, want false", got)
		}
	})
}

func TestNothingEquality(t *testing.T) {
	t.Run("S9: Equality — nothing equals nothing", func(t *testing.T) {
		// In Go, two nothing values of the same type are equal
		if Nothing != Nothing {
			t.Errorf("Nothing != Nothing, they should be equal")
		}
		n1 := nothingType{}
		n2 := nothingType{}
		if n1 != n2 {
			t.Errorf("Two nothing values should be equal")
		}
	})
}

func TestNothingIdempotent(t *testing.T) {
	t.Run("S11: Nothing is idempotent", func(t *testing.T) {
		// withDefault(withDefault(nothing, nothing), 42) → 42
		inner := WithDefault(Nothing, Nothing)
		outer := WithDefault(inner, 42)
		if outer != 42 {
			t.Errorf("withDefault(withDefault(nothing, nothing), 42) = %v, want 42", outer)
		}
	})
}

func TestWithDefaultTyped(t *testing.T) {
	t.Run("nil pointer returns fallback", func(t *testing.T) {
		got := WithDefaultTyped[int](nil, 42)
		if got != 42 {
			t.Errorf("WithDefaultTyped(nil, 42) = %d, want 42", got)
		}
	})
	t.Run("non-nil pointer returns value", func(t *testing.T) {
		v := 5
		got := WithDefaultTyped(&v, 42)
		if got != 5 {
			t.Errorf("WithDefaultTyped(&5, 42) = %d, want 5", got)
		}
	})
	t.Run("string variant", func(t *testing.T) {
		got := WithDefaultTyped[string](nil, "default")
		if got != "default" {
			t.Errorf("WithDefaultTyped(nil, \"default\") = %q, want \"default\"", got)
		}
	})
}

func TestNothingWithPair(t *testing.T) {
	t.Run("S10: Pair with nothing", func(t *testing.T) {
		// We simulate pair(1, nothing)
		type pair struct{ First, Second any }
		p := pair{1, Nothing}
		if IsNothing(p.Second) != true {
			t.Errorf("isNothing(second(pair(1, nothing))) = false, want true")
		}
		if p.First != 1 {
			t.Errorf("First(pair(1, nothing)) = %v, want 1", p.First)
		}
	})
}
