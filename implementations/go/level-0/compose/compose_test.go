package compose

import (
	"fmt"
	"testing"
)

func TestCompose(t *testing.T) {
	t.Run("S1: Basic left-to-right", func(t *testing.T) {
		addOne := func(x int) int { return x + 1 }
		double := func(x int) int { return x * 2 }
		// compose(addOne, double)(5) = double(addOne(5)) = double(6) = 12
		composed := Compose(addOne, double)
		if got := composed(5); got != 12 {
			t.Errorf("Compose(addOne, double)(5) = %d, want 12", got)
		}
	})

	t.Run("S2: Basic right-to-left", func(t *testing.T) {
		addOne := func(x int) int { return x + 1 }
		double := func(x int) int { return x * 2 }
		// composeRight(addOne, double)(5) = addOne(double(5)) = addOne(10) = 11
		composed := ComposeRight(addOne, double)
		if got := composed(5); got != 11 {
			t.Errorf("ComposeRight(addOne, double)(5) = %d, want 11", got)
		}
	})

	t.Run("S3: Type transformation", func(t *testing.T) {
		toString := func(n int) string { return fmt.Sprintf("%d", n) }
		strLen := func(s string) int { return len(s) }
		// compose(toString, strLen)(42) = strLen("42") = 2
		composed := Compose(toString, strLen)
		if got := composed(42); got != 2 {
			t.Errorf("Compose(toString, strLen)(42) = %d, want 2", got)
		}
	})

	t.Run("S4: Left identity — compose(identity, f) ≡ f", func(t *testing.T) {
		identity := func(x int) int { return x }
		f := func(x int) int { return x * 2 }
		composed := Compose(identity, f)
		for _, x := range []int{1, 5, 10, -3} {
			if composed(x) != f(x) {
				t.Errorf("compose(identity, f)(%d) = %d, want %d", x, composed(x), f(x))
			}
		}
	})

	t.Run("S5: Right identity — compose(f, identity) ≡ f", func(t *testing.T) {
		identity := func(x int) int { return x }
		f := func(x int) int { return x * 2 }
		composed := Compose(f, identity)
		for _, x := range []int{1, 5, 10, -3} {
			if composed(x) != f(x) {
				t.Errorf("compose(f, identity)(%d) = %d, want %d", x, composed(x), f(x))
			}
		}
	})

	t.Run("S6: Associativity", func(t *testing.T) {
		addOne := func(x int) int { return x + 1 }
		double := func(x int) int { return x * 2 }
		subThree := func(x int) int { return x - 3 }

		// compose(compose(f, g), h) ≡ compose(f, compose(g, h))
		lhs := Compose(Compose(addOne, double), subThree)
		rhs := Compose(addOne, Compose(double, subThree))
		for _, x := range []int{1, 5, 10} {
			if lhs(x) != rhs(x) {
				t.Errorf("Associativity fails at x=%d: lhs=%d, rhs=%d", x, lhs(x), rhs(x))
			}
		}
	})
}

func TestComposeAll(t *testing.T) {
	addOne := func(x any) any { return x.(int) + 1 }
	double := func(x any) any { return x.(int) * 2 }
	subThree := func(x any) any { return x.(int) - 3 }

	t.Run("S7: composeAll — multiple functions", func(t *testing.T) {
		// composeAll(addOne, double, subThree)(5) = subThree(double(addOne(5))) = subThree(double(6)) = subThree(12) = 9
		composed := ComposeAll(addOne, double, subThree)
		if got := composed(5); got != 9 {
			t.Errorf("ComposeAll(addOne, double, subThree)(5) = %v, want 9", got)
		}
	})

	t.Run("S8: composeAll — empty (identity)", func(t *testing.T) {
		composed := ComposeAll()
		if got := composed(42); got != 42 {
			t.Errorf("ComposeAll()(42) = %v, want 42", got)
		}
	})

	t.Run("S9: composeAll — single function", func(t *testing.T) {
		composed := ComposeAll(addOne)
		if got := composed(5); got != 6 {
			t.Errorf("ComposeAll(addOne)(5) = %v, want 6", got)
		}
	})

	t.Run("S10: Lazy — does not execute eagerly", func(t *testing.T) {
		executed := false
		sideEffect := func(x any) any { executed = true; return x }
		_ = ComposeAll(sideEffect, sideEffect) // creates composition without executing
		if executed {
			t.Errorf("ComposeAll should be lazy — should not execute until called")
		}
	})
}
