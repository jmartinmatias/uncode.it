package or

import "testing"

func TestOr(t *testing.T) {
	tests := []struct {
		name string
		a, b bool
		want bool
	}{
		{"S1: Both true", true, true, true},
		{"S2: First true", true, false, true},
		{"S3: Second true", false, true, true},
		{"S4: Both false", false, false, false},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := Or(tt.a, tt.b)
			if got != tt.want {
				t.Errorf("Or(%v, %v) = %v, want %v", tt.a, tt.b, got, tt.want)
			}
		})
	}
}

func TestOrShortCircuit(t *testing.T) {
	t.Run("S5: Short-circuit — second not called when first is true", func(t *testing.T) {
		called := false
		p1 := func(x any) bool { return true }
		p2 := func(x any) bool { called = true; return false }
		OrFn(p1, p2)(5)
		if called {
			t.Errorf("p2 should not be called when p1 returns true")
		}
	})
}

func TestOrFn(t *testing.T) {
	isBig := func(x any) bool { return x.(int) > 10 }
	isNegative := func(x any) bool { return x.(int) < 0 }

	t.Run("S6: orFn basic", func(t *testing.T) {
		bigOrNeg := OrFn(isBig, isNegative)
		if !bigOrNeg(15) {
			t.Errorf("OrFn(isBig, isNegative)(15) = false, want true")
		}
		if bigOrNeg(5) {
			t.Errorf("OrFn(isBig, isNegative)(5) = true, want false")
		}
	})
}

func TestOrAll(t *testing.T) {
	isBig := func(x any) bool { return x.(int) > 100 }
	isNegative := func(x any) bool { return x.(int) < 0 }
	isFive := func(x any) bool { return x.(int) == 5 }

	t.Run("S7: orAll — one true", func(t *testing.T) {
		any := OrAll(isBig, isNegative, isFive)
		if !any(5) {
			t.Errorf("OrAll with one matching predicate for 5: got false, want true")
		}
	})

	t.Run("S8: orAll — none true", func(t *testing.T) {
		anyPred := OrAll(isBig, isNegative)
		if anyPred(5) {
			t.Errorf("OrAll with no matching predicate for 5: got true, want false")
		}
	})

	t.Run("S9: orAll — empty → false", func(t *testing.T) {
		anyPred := OrAll()
		if anyPred(42) {
			t.Errorf("OrAll() with no predicates should return false")
		}
	})

	t.Run("S10: orAll — short-circuits", func(t *testing.T) {
		called := false
		alwaysTrue := func(x any) bool { return true }
		sideEffect := func(x any) bool { called = true; return false }
		OrAll(alwaysTrue, sideEffect)(5)
		if called {
			t.Errorf("sideEffect should not be called when first predicate returns true")
		}
	})
}

func TestOrDeMorgan(t *testing.T) {
	t.Run("S11: DeMorgan's law", func(t *testing.T) {
		isPositive := func(x any) bool { return x.(int) > 0 }
		isSmall := func(x any) bool { return x.(int) < 10 }
		notFn := func(pred func(any) bool) func(any) bool {
			return func(x any) bool { return !pred(x) }
		}
		andFn := func(p1, p2 func(any) bool) func(any) bool {
			return func(x any) bool { return p1(x) && p2(x) }
		}

		// not(and(p1, p2))(x) ≡ or(not(p1), not(p2))(x)
		lhs := notFn(andFn(isPositive, isSmall))
		rhs := OrFn(notFn(isPositive), notFn(isSmall))

		for _, x := range []int{-5, 0, 5, 15} {
			if lhs(x) != rhs(x) {
				t.Errorf("DeMorgan's law fails for x=%d: lhs=%v, rhs=%v", x, lhs(x), rhs(x))
			}
		}
	})
}
