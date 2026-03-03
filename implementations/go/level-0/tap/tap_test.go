package tap

import "testing"

func TestTap(t *testing.T) {
	t.Run("S1: Returns original value", func(t *testing.T) {
		noop := func(_ int) {}
		tapped := Tap(noop)
		if got := tapped(42); got != 42 {
			t.Errorf("Tap(noop)(42) = %d, want 42", got)
		}
	})

	t.Run("S2: Side effect executes", func(t *testing.T) {
		log := []int{}
		tapped := Tap(func(x int) { log = append(log, x) })
		result := tapped(42)
		if result != 42 {
			t.Errorf("Tap returned %d, want 42", result)
		}
		if len(log) != 1 || log[0] != 42 {
			t.Errorf("log = %v, want [42]", log)
		}
	})

	t.Run("S3: Ignores fn return value", func(t *testing.T) {
		// fn returns x*100 but tap should return x unchanged
		// Note: Tap[T any](fn func(T)) — fn returns nothing, so we use a void function
		sideEffectFn := func(_ int) {}
		tapped := Tap(sideEffectFn)
		if got := tapped(42); got != 42 {
			t.Errorf("Tap should return original value 42, got %d", got)
		}
	})

	t.Run("S4: In a pipeline", func(t *testing.T) {
		log := []int{}
		addOne := func(x int) int { return x + 1 }
		double := func(x int) int { return x * 2 }
		record := Tap(func(x int) { log = append(log, x) })

		// pipe: addOne → record → double
		result := double(record(addOne(5)))
		if result != 12 {
			t.Errorf("pipeline result = %d, want 12", result)
		}
		if len(log) != 1 || log[0] != 6 {
			t.Errorf("log = %v, want [6]", log)
		}
	})

	t.Run("S5: Multiple taps", func(t *testing.T) {
		log1 := []int{}
		log2 := []int{}
		addOne := func(x int) int { return x + 1 }
		record1 := Tap(func(x int) { log1 = append(log1, x) })
		record2 := Tap(func(x int) { log2 = append(log2, x) })

		// pipe: record1 → addOne → record2
		_ = record2(addOne(record1(5)))
		if len(log1) != 1 || log1[0] != 5 {
			t.Errorf("log1 = %v, want [5]", log1)
		}
		if len(log2) != 1 || log2[0] != 6 {
			t.Errorf("log2 = %v, want [6]", log2)
		}
	})

	t.Run("S6: tap(identity) is no-op", func(t *testing.T) {
		identity := func(_ int) {}
		tapped := Tap(identity)
		if got := tapped(42); got != 42 {
			t.Errorf("Tap(identity)(42) = %d, want 42", got)
		}
	})

	t.Run("S7: Error propagation", func(t *testing.T) {
		defer func() {
			if r := recover(); r == nil {
				t.Errorf("Expected panic/error from tap when fn panics")
			}
		}()
		boom := func(_ int) { panic("boom") }
		tapped := Tap(boom)
		_ = tapped(42) // should propagate the panic
	})
}
