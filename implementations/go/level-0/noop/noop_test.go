package noop

import "testing"

func TestNoop(t *testing.T) {
	t.Run("S1: Returns nothing (void)", func(t *testing.T) {
		// Noop returns nothing (void). Just calling it should not panic.
		Noop()
	})

	t.Run("S2: Accepts arguments, returns nothing", func(t *testing.T) {
		Noop(1, 2, 3)
		// No return value to check — just verifying no panic
	})

	t.Run("S3: Accepts any type", func(t *testing.T) {
		Noop("hello", map[string]any{"a": 1}, []int{1, 2}, nil)
	})

	t.Run("S4: No side effects — argument expressions evaluated", func(t *testing.T) {
		x := 0
		Noop(x)
		// x itself is unchanged by noop
		if x != 0 {
			t.Errorf("x = %d after Noop, want 0", x)
		}
	})

	t.Run("S5: Usable as callback — forEach pattern", func(t *testing.T) {
		items := []int{1, 2, 3}
		for _, item := range items {
			Noop(item) // no panic, no effect
		}
	})

	t.Run("S7: tap(noop) is identity", func(t *testing.T) {
		// Simulate tap: apply side-effect fn then return value unchanged
		tapNoop := func(x int) int {
			Noop(x)
			return x
		}
		if got := tapNoop(42); got != 42 {
			t.Errorf("tap(Noop)(42) = %d, want 42", got)
		}
	})

	t.Run("S8: Is a function", func(t *testing.T) {
		// In Go, functions are first-class citizens. We verify Noop is callable.
		fn := Noop
		fn(1, 2, 3) // callable without panic
	})
}
