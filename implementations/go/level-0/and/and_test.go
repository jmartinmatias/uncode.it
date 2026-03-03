package and

import "testing"

func TestAnd(t *testing.T) {
	tests := []struct {
		name string
		a, b bool
		want bool
	}{
		{"S1: Both true", true, true, true},
		{"S2: First false", false, true, false},
		{"S3: Second false", true, false, false},
		{"S4: Both false", false, false, false},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := And(tt.a, tt.b)
			if got != tt.want {
				t.Errorf("And(%v, %v) = %v, want %v", tt.a, tt.b, got, tt.want)
			}
		})
	}
}

func TestAndShortCircuit(t *testing.T) {
	t.Run("S5: Short-circuit — second not called when first is false", func(t *testing.T) {
		called := false
		p1 := func(x any) bool { return false }
		p2 := func(x any) bool { called = true; return true }
		AndFn(p1, p2)(5)
		if called {
			t.Errorf("p2 should not be called when p1 returns false")
		}
	})
}

func TestAndFn(t *testing.T) {
	isPositive := func(x any) bool { return x.(int) > 0 }
	isSmall := func(x any) bool { return x.(int) < 10 }

	t.Run("S6: andFn basic — in range", func(t *testing.T) {
		inRange := AndFn(isPositive, isSmall)
		if !inRange(5) {
			t.Errorf("AndFn(isPositive, isSmall)(5) = false, want true")
		}
		if inRange(15) {
			t.Errorf("AndFn(isPositive, isSmall)(15) = true, want false")
		}
	})
}

func TestAndAll(t *testing.T) {
	isPositive := func(x any) bool { return x.(int) > 0 }
	isSmall := func(x any) bool { return x.(int) < 100 }
	isEven := func(x any) bool { return x.(int)%2 == 0 }

	t.Run("S7: andAll — all true", func(t *testing.T) {
		all := AndAll(isPositive, isSmall, isEven)
		if !all(42) {
			t.Errorf("AndAll all predicates true for 42: got false, want true")
		}
	})

	t.Run("S8: andAll — one false", func(t *testing.T) {
		isReallySmall := func(x any) bool { return x.(int) < 10 }
		all := AndAll(isPositive, isReallySmall, isEven)
		if all(42) {
			t.Errorf("AndAll one predicate false for 42: got true, want false")
		}
	})

	t.Run("S9: andAll — empty → true (vacuous truth)", func(t *testing.T) {
		all := AndAll()
		if !all(42) {
			t.Errorf("AndAll() with no predicates should return true (vacuous truth)")
		}
	})

	t.Run("S10: andAll — short-circuits", func(t *testing.T) {
		called := false
		alwaysFalse := func(x any) bool { return false }
		sideEffect := func(x any) bool { called = true; return true }
		AndAll(alwaysFalse, sideEffect)(5)
		if called {
			t.Errorf("sideEffect should not be called when first predicate returns false")
		}
	})
}
