package flip

import "testing"

func TestFlip(t *testing.T) {
	subtract := func(a, b int) int { return a - b }
	prepend := func(prefix, str string) string { return prefix + str }

	t.Run("S1: Basic flip", func(t *testing.T) {
		// subtract(10, 3) = 7
		// flip(subtract)(10, 3) = subtract(3, 10) = -7
		flippedSubtract := Flip(subtract)
		if got := flippedSubtract(10, 3); got != -7 {
			t.Errorf("Flip(subtract)(10, 3) = %d, want -7", got)
		}
	})

	t.Run("S2: Double flip = identity", func(t *testing.T) {
		// flip(flip(subtract))(10, 3) = subtract(10, 3) = 7
		doubleFlip := Flip(Flip(subtract))
		if got := doubleFlip(10, 3); got != 7 {
			t.Errorf("Flip(Flip(subtract))(10, 3) = %d, want 7", got)
		}
	})

	t.Run("S3: String operation", func(t *testing.T) {
		// prepend("hello ", "world") = "hello world"
		// flip(prepend)("world", "hello ") = prepend("hello ", "world") = "hello world"
		flippedPrepend := Flip(prepend)
		if got := flippedPrepend("world", "hello "); got != "hello world" {
			t.Errorf("Flip(prepend)(\"world\", \"hello \") = %q, want \"hello world\"", got)
		}
	})

	t.Run("S4: With curried subtract (simulate)", func(t *testing.T) {
		// flip(curry(subtract))(3)(10) → 7 (10-3, args flipped)
		// We simulate with our generic Flip
		// curry(subtract)(a)(b) = subtract(a, b)
		// flip of a curried fn flips first two args
		// In Go we test the direct 2-arg version:
		// flip(subtract)(3, 10) = subtract(10, 3) = 7
		flippedSubtract := Flip(subtract)
		if got := flippedSubtract(3, 10); got != 7 {
			t.Errorf("Flip(subtract)(3, 10) = %d, want 7", got)
		}
	})

	t.Run("S5: Flip comparison", func(t *testing.T) {
		compare := func(a, b int) int {
			if a < b {
				return -1
			}
			if a > b {
				return 1
			}
			return 0
		}
		// compare(1, 2) = -1
		// flip(compare)(1, 2) = compare(2, 1) = 1
		flippedCompare := Flip(compare)
		if got := flippedCompare(1, 2); got != 1 {
			t.Errorf("Flip(compare)(1, 2) = %d, want 1", got)
		}
	})
}
