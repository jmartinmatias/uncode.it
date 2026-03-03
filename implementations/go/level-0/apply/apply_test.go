package apply

import "testing"

func TestApply(t *testing.T) {
	t.Run("S1: Basic application", func(t *testing.T) {
		addOne := func(x int) int { return x + 1 }
		if got := Apply(addOne, 5); got != 6 {
			t.Errorf("Apply(addOne, 5) = %d, want 6", got)
		}
	})

	t.Run("S2: Apply with identity", func(t *testing.T) {
		identity := func(x int) int { return x }
		if got := Apply(identity, 42); got != 42 {
			t.Errorf("Apply(identity, 42) = %d, want 42", got)
		}
	})

	t.Run("S3: Apply with constant", func(t *testing.T) {
		constant := func(_ int) string { return "hello" }
		if got := Apply(constant, 999); got != "hello" {
			t.Errorf("Apply(constant, 999) = %q, want \"hello\"", got)
		}
	})
}

func TestApplyTo(t *testing.T) {
	t.Run("S4: applyTo — value first", func(t *testing.T) {
		double := func(x int) int { return x * 2 }
		applyTo5 := ApplyTo[int, int](5)
		if got := applyTo5(double); got != 10 {
			t.Errorf("ApplyTo(5)(double) = %d, want 10", got)
		}
	})

	t.Run("S5: applyTo — multiple functions applied to one value", func(t *testing.T) {
		applyTo3 := ApplyTo[int, int](3)
		fns := []func(int) int{
			func(x int) int { return x + 1 },
			func(x int) int { return x * 2 },
			func(x int) int { return x * x },
		}
		want := []int{4, 6, 9}
		for i, fn := range fns {
			if got := applyTo3(fn); got != want[i] {
				t.Errorf("ApplyTo(3)(fn[%d]) = %d, want %d", i, got, want[i])
			}
		}
	})
}

func TestApplyAll(t *testing.T) {
	t.Run("S6: applyAll — spread", func(t *testing.T) {
		sum3 := func(args ...any) any {
			return args[0].(int) + args[1].(int) + args[2].(int)
		}
		if got := ApplyAll(sum3, []any{1, 2, 3}); got != 6 {
			t.Errorf("ApplyAll(sum3, [1,2,3]) = %v, want 6", got)
		}
	})
}

func TestApplyLater(t *testing.T) {
	t.Run("S7: applyLater — deferred", func(t *testing.T) {
		addOne := func(x int) int { return x + 1 }
		thunk := ApplyLater(addOne, 5)
		// thunk is a function, not yet evaluated
		if got := thunk(); got != 6 {
			t.Errorf("thunk() = %d, want 6", got)
		}
	})
}

func TestApplyNoMutation(t *testing.T) {
	t.Run("S8: No mutation", func(t *testing.T) {
		original := 42
		addOne := func(x int) int { return x + 1 }
		Apply(addOne, original)
		if original != 42 {
			t.Errorf("Apply should not mutate the input value")
		}
	})
}

func TestApplyComposeEquivalence(t *testing.T) {
	t.Run("S9: Compose expressed as apply", func(t *testing.T) {
		f := func(x int) int { return x + 1 }
		g := func(x int) int { return x * 2 }
		// apply(g, apply(f, x)) ≡ compose(f, g)(x)
		x := 5
		viaApply := Apply(g, Apply(f, x))
		viaCompose := g(f(x))
		if viaApply != viaCompose {
			t.Errorf("Apply equivalence: apply(g, apply(f, %d)) = %d, want %d", x, viaApply, viaCompose)
		}
	})
}
