package curry

import "testing"

func TestCurry2(t *testing.T) {
	add := func(a, b int) int { return a + b }

	t.Run("S4: Two-arg function", func(t *testing.T) {
		curriedAdd := Curry2(add)
		if got := curriedAdd(1)(2); got != 3 {
			t.Errorf("Curry2(add)(1)(2) = %d, want 3", got)
		}
	})

	t.Run("S7: Intermediate steps are reusable", func(t *testing.T) {
		curriedAdd := Curry2(add)
		add10 := curriedAdd(10)
		if got := add10(5); got != 15 {
			t.Errorf("add10(5) = %d, want 15", got)
		}
		if got := add10(20); got != 30 {
			t.Errorf("add10(20) = %d, want 30", got)
		}
	})
}

func TestCurry3(t *testing.T) {
	add3 := func(a, b, c int) int { return a + b + c }

	t.Run("S1: Three args one at a time", func(t *testing.T) {
		curriedAdd3 := Curry3(add3)
		if got := curriedAdd3(1)(2)(3); got != 6 {
			t.Errorf("Curry3(add3)(1)(2)(3) = %d, want 6", got)
		}
	})
}

func TestCurryVariadic(t *testing.T) {
	addVariadic := func(args ...any) any {
		sum := 0
		for _, a := range args {
			sum += a.(int)
		}
		return sum
	}

	add3Variadic := func(args ...any) any {
		return args[0].(int) + args[1].(int) + args[2].(int)
	}

	multiplyVariadic := func(args ...any) any {
		return args[0].(int) * args[1].(int)
	}

	t.Run("S1: Basic — three args one at a time", func(t *testing.T) {
		curried := CurryVariadic(add3Variadic, 3)
		result := curried(1).(func(...any) any)(2).(func(...any) any)(3)
		if result != 6 {
			t.Errorf("CurryVariadic(add3)(1)(2)(3) = %v, want 6", result)
		}
	})

	t.Run("S2: Partial groups (1, 2 then 3)", func(t *testing.T) {
		curried := CurryVariadic(add3Variadic, 3)
		result := curried(1, 2).(func(...any) any)(3)
		if result != 6 {
			t.Errorf("CurryVariadic(add3)(1,2)(3) = %v, want 6", result)
		}
	})

	t.Run("S3: All at once", func(t *testing.T) {
		curried := CurryVariadic(add3Variadic, 3)
		result := curried(1, 2, 3)
		if result != 6 {
			t.Errorf("CurryVariadic(add3)(1,2,3) = %v, want 6", result)
		}
	})

	t.Run("S5: Unary — returns immediately (arity 1)", func(t *testing.T) {
		double := func(args ...any) any { return args[0].(int) * 2 }
		curried := CurryVariadic(double, 1)
		result := curried(5)
		if result != 10 {
			t.Errorf("CurryVariadic(double, 1)(5) = %v, want 10", result)
		}
	})

	t.Run("S6: Nullary — executes immediately (arity 0)", func(t *testing.T) {
		always42 := func(args ...any) any { return 42 }
		curried := CurryVariadic(always42, 0)
		result := curried()
		if result != 42 {
			t.Errorf("CurryVariadic(always42, 0)() = %v, want 42", result)
		}
	})

	t.Run("S7: Intermediate steps are reusable", func(t *testing.T) {
		curried := CurryVariadic(func(args ...any) any {
			return args[0].(int) + args[1].(int)
		}, 2)
		add10 := curried(10).(func(...any) any)
		if got := add10(5); got != 15 {
			t.Errorf("add10(5) = %v, want 15", got)
		}
		if got := add10(20); got != 30 {
			t.Errorf("add10(20) = %v, want 30", got)
		}
	})

	t.Run("S8: Works with map-like pattern", func(t *testing.T) {
		multiply := CurryVariadic(multiplyVariadic, 2)
		double := multiply(2).(func(...any) any)
		input := []int{1, 2, 3}
		results := make([]int, len(input))
		for i, v := range input {
			results[i] = double(v).(int)
		}
		want := []int{2, 4, 6}
		for i, r := range results {
			if r != want[i] {
				t.Errorf("results[%d] = %d, want %d", i, r, want[i])
			}
		}
	})

	t.Run("S10: Extra arguments ignored", func(t *testing.T) {
		addTwo := func(args ...any) any { return args[0].(int) + args[1].(int) }
		curried := CurryVariadic(addTwo, 2)
		// With arity 2, passing 3 args: only first 2 used
		result := curried(1, 2, 999)
		if result != 3 {
			t.Errorf("CurryVariadic(add, 2)(1, 2, 999) = %v, want 3", result)
		}
	})

	t.Run("S11: Does not mutate original", func(t *testing.T) {
		fn := func(args ...any) any { return args[0].(int) + args[1].(int) }
		CurryVariadic(fn, 2)
		if got := fn(1, 2); got != 3 {
			t.Errorf("fn(1, 2) after curry = %v, want 3", got)
		}
	})

	t.Run("S12: Nested curry — 4 args in different groupings", func(t *testing.T) {
		fn := CurryVariadic(addVariadic, 4)
		// 1)(2)(3)(4)
		result1 := fn(1).(func(...any) any)(2).(func(...any) any)(3).(func(...any) any)(4)
		if result1 != 10 {
			t.Errorf("fn(1)(2)(3)(4) = %v, want 10", result1)
		}
		// (1,2)(3,4)
		result2 := fn(1, 2).(func(...any) any)(3, 4)
		if result2 != 10 {
			t.Errorf("fn(1,2)(3,4) = %v, want 10", result2)
		}
		// (1)(2,3)(4)
		result3 := fn(1).(func(...any) any)(2, 3).(func(...any) any)(4)
		if result3 != 10 {
			t.Errorf("fn(1)(2,3)(4) = %v, want 10", result3)
		}
	})
}
