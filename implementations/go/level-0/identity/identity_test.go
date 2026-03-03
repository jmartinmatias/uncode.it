package identity

import "testing"

func TestIdentity(t *testing.T) {
	tests := []struct {
		name  string
		input any
		want  any
	}{
		{"S1: Number", 42, 42},
		{"S2: String", "hello", "hello"},
		{"S3: Boolean", true, true},
		{"S4: Null/nil", nil, nil},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := Identity(tt.input)
			if got != tt.want {
				t.Errorf("Identity(%v) = %v, want %v", tt.input, got, tt.want)
			}
		})
	}
}

func TestIdentityObjectReference(t *testing.T) {
	t.Run("S5: Object/struct — same reference", func(t *testing.T) {
		type obj struct{ a, b int }
		original := &obj{1, 2}
		got := Identity(original)
		if got != original {
			t.Errorf("Identity(obj) should return same reference")
		}
	})
}

func TestIdentitySliceReference(t *testing.T) {
	t.Run("S6: Array/list — same reference", func(t *testing.T) {
		original := []int{1, 2, 3}
		got := Identity(original)
		// Check same underlying array by pointer comparison on first element
		if &got[0] != &original[0] {
			t.Errorf("Identity(slice) should return same reference")
		}
	})
}

func TestIdentityFunction(t *testing.T) {
	t.Run("S7: Function", func(t *testing.T) {
		addOne := func(x int) int { return x + 1 }
		got := Identity(addOne)
		if got(5) != 6 {
			t.Errorf("Identity(fn) should return same function")
		}
	})
}

func TestIdentityCompositionLeft(t *testing.T) {
	t.Run("S9: Composition left-identity", func(t *testing.T) {
		f := func(x int) int { return x * 2 }
		// compose(identity, f)(x) should equal f(x)
		composeIdentityF := func(x int) int { return f(Identity(x)) }
		for _, x := range []int{1, 5, 10, -3} {
			if composeIdentityF(x) != f(x) {
				t.Errorf("compose(identity, f)(%d) = %d, want %d", x, composeIdentityF(x), f(x))
			}
		}
	})
}

func TestIdentityCompositionRight(t *testing.T) {
	t.Run("S10: Composition right-identity", func(t *testing.T) {
		f := func(x int) int { return x * 2 }
		// compose(f, identity)(x) should equal f(x)
		composeFIdentity := func(x int) int { return Identity(f(x)) }
		for _, x := range []int{1, 5, 10, -3} {
			if composeFIdentity(x) != f(x) {
				t.Errorf("compose(f, identity)(%d) = %d, want %d", x, composeFIdentity(x), f(x))
			}
		}
	})
}
