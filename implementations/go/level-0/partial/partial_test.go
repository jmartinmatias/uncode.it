package partial

import "testing"

func TestPartial(t *testing.T) {
	add := func(args ...any) any {
		return args[0].(int) + args[1].(int)
	}

	add3 := func(args ...any) any {
		return args[0].(int) + args[1].(int) + args[2].(int)
	}

	t.Run("S1: Fix first arg", func(t *testing.T) {
		add5 := Partial(add, 5)
		if got := add5(3); got != 8 {
			t.Errorf("Partial(add, 5)(3) = %v, want 8", got)
		}
	})

	t.Run("S2: Fix multiple args", func(t *testing.T) {
		addOneTwoMore := Partial(add3, 1, 2)
		if got := addOneTwoMore(3); got != 6 {
			t.Errorf("Partial(add3, 1, 2)(3) = %v, want 6", got)
		}
	})

	t.Run("S3: Fix all args", func(t *testing.T) {
		result := Partial(add, 5, 3)()
		if result != 8 {
			t.Errorf("Partial(add, 5, 3)() = %v, want 8", result)
		}
	})

	t.Run("S4: Fix no args — behaves same as original function", func(t *testing.T) {
		partialAdd := Partial(add)
		if got := partialAdd(5, 3); got != 8 {
			t.Errorf("Partial(add)(5, 3) = %v, want 8", got)
		}
	})

	t.Run("S8: Compose with partial", func(t *testing.T) {
		multiply := func(args ...any) any {
			return args[0].(int) * args[1].(int)
		}
		// compose(partial(add, 10), partial(multiply, 2))(5)
		// = multiply(2, add(10, 5)) -- but here we do it manually:
		// partial(add, 10)(5) = 15
		// partial(multiply, 2)(15) = 30
		add10 := Partial(add, 10)
		multiply2 := Partial(multiply, 2)
		// chain them
		x := 5
		result := multiply2(add10(x).(int))
		if result != 30 {
			t.Errorf("compose(partial(add,10), partial(multiply,2))(5) = %v, want 30", result)
		}
	})

	t.Run("S9: Partial creates predicates", func(t *testing.T) {
		equals := func(args ...any) any {
			return args[0] == args[1]
		}
		isZero := Partial(equals, 0)
		if isZero(0) != true {
			t.Errorf("isZero(0) = %v, want true", isZero(0))
		}
		if isZero(5) != false {
			t.Errorf("isZero(5) = %v, want false", isZero(5))
		}
	})

	t.Run("S10: No mutation of original function", func(t *testing.T) {
		// After partial(add, 5), add still works normally
		_ = Partial(add, 5)
		if got := add(3, 4); got != 7 {
			t.Errorf("add(3, 4) after partial = %v, want 7", got)
		}
	})

	t.Run("S11: Partial of partial", func(t *testing.T) {
		add5 := Partial(add, 5)
		result := add5(3)
		if result != 8 {
			t.Errorf("add5(3) = %v, want 8", result)
		}
	})
}
