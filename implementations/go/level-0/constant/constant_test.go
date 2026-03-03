package constant

import "testing"

func TestConstant(t *testing.T) {
	t.Run("S1: Returns value, no argument", func(t *testing.T) {
		fn := Constant(42)
		if got := fn(nil); got != 42 {
			t.Errorf("Constant(42)(nil) = %v, want 42", got)
		}
	})

	t.Run("S2a: Ignores string argument", func(t *testing.T) {
		fn := Constant(42)
		if got := fn("anything"); got != 42 {
			t.Errorf("Constant(42)(\"anything\") = %v, want 42", got)
		}
	})

	t.Run("S2b: Ignores int argument", func(t *testing.T) {
		fn := Constant(42)
		if got := fn(999); got != 42 {
			t.Errorf("Constant(42)(999) = %v, want 42", got)
		}
	})

	t.Run("S3: String value", func(t *testing.T) {
		fn := Constant("fixed")
		if got := fn(nil); got != "fixed" {
			t.Errorf("Constant(\"fixed\")(nil) = %q, want \"fixed\"", got)
		}
	})

	t.Run("S4: Null value", func(t *testing.T) {
		fn := Constant[any](nil)
		if got := fn("input"); got != nil {
			t.Errorf("Constant(nil)(\"input\") = %v, want nil", got)
		}
	})

	t.Run("S5: Object — same reference", func(t *testing.T) {
		obj := map[string]int{"a": 1}
		fn := Constant(obj)
		result := fn(nil)
		// Verify same reference
		result["b"] = 2
		if obj["b"] != 2 {
			t.Errorf("Constant(obj)() should return same reference")
		}
	})

	t.Run("S6: Function as value", func(t *testing.T) {
		f := func(x int) int { return x + 1 }
		fn := Constant(f)
		result := fn(nil)
		if result(5) != 6 {
			t.Errorf("Constant(f)(nil)(5) = %d, want 6", result(5))
		}
	})

	t.Run("S7: Called multiple times, same result", func(t *testing.T) {
		fn := Constant(42)
		for i := 0; i < 3; i++ {
			if got := fn(nil); got != 42 {
				t.Errorf("Constant(42)(nil) call %d = %v, want 42", i+1, got)
			}
		}
	})

	t.Run("S8: Composable", func(t *testing.T) {
		// compose(constant(42), identity)(something)
		// constant(42) returns a func(any) int
		// identity just returns what's given
		// We simulate the composition:
		constant42 := Constant(42)
		identity := func(x any) any { return x }
		// compose(constant(42), identity)(something):
		// identity(constant(42)(something)) = identity(42) = 42
		composed := func(x any) any { return identity(constant42(x)) }
		if got := composed("input"); got != 42 {
			t.Errorf("compose(constant(42), identity)(\"input\") = %v, want 42", got)
		}
	})
}
