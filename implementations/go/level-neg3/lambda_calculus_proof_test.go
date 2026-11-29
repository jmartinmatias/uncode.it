// MATHEMATICAL PROOF: Lambda Calculus
//
// Verifies core lambda calculus laws using Go functions as lambdas.
// identity, compose, curry, constant, apply are verified structurally.
package levelneg3_test

import (
	"fmt"
	"testing"
)

// Lambda calculus primitives as Go functions
func identity_lc[T any](x T) T { return x }
func compose_lc[A, B, C any](f func(B) C, g func(A) B) func(A) C {
	return func(x A) C { return f(g(x)) }
}
func constant_lc[A, B any](x A) func(B) A   { return func(_ B) A { return x } }
func apply_lc[A, B any](f func(A) B, x A) B { return f(x) }

func TestLambdaCalculus_BetaReduction(t *testing.T) {
	// (λx. x*2)(3) = 6
	double := func(x int) int { return x * 2 }
	if double(3) != 6 {
		t.Error("(λx. x*2)(3) ≠ 6")
	}
	// (λx. x)(42) = 42
	if identity_lc(42) != 42 {
		t.Error("(λx. x)(42) ≠ 42")
	}
}

func TestLambdaCalculus_AlphaEquivalence(t *testing.T) {
	// λx.x ≡ λy.y — variable names don't matter, only structure
	id_x := func(x int) int { return x }
	id_y := func(y int) int { return y }
	id_z := func(z int) int { return z }
	for _, v := range []int{0, 1, -1, 42, 100} {
		if id_x(v) != id_y(v) || id_y(v) != id_z(v) {
			t.Errorf("alpha equivalence failed for v=%d", v)
		}
	}
}

func TestLambdaCalculus_IdentityLaw(t *testing.T) {
	// compose(f, identity) ≡ f ≡ compose(identity, f)
	f := func(x int) int { return x + 1 }
	for _, x := range []int{0, 1, 5, -1, 100} {
		if compose_lc(f, identity_lc[int])(x) != f(x) {
			t.Errorf("compose(f, id)(%d) ≠ f(%d)", x, x)
		}
		if compose_lc(identity_lc[int], f)(x) != f(x) {
			t.Errorf("compose(id, f)(%d) ≠ f(%d)", x, x)
		}
	}
}

func TestLambdaCalculus_Associativity(t *testing.T) {
	// compose(f, compose(g, h)) ≡ compose(compose(f, g), h)
	f := func(x int) int { return x + 1 }
	g := func(x int) int { return x * 2 }
	h := func(x int) int { return x - 3 }
	for _, x := range []int{0, 1, 5, 10, -1} {
		lhs := compose_lc(f, compose_lc(g, h))(x)
		rhs := compose_lc(compose_lc(f, g), h)(x)
		if lhs != rhs {
			t.Errorf("associativity failed: lhs=%d rhs=%d for x=%d", lhs, rhs, x)
		}
	}
}

func TestLambdaCalculus_Currying(t *testing.T) {
	// A curried function λx.λy.x+y applied to x returns a function waiting for y
	curriedAdd := func(x int) func(int) int {
		return func(y int) int { return x + y }
	}
	if curriedAdd(3)(4) != 7 {
		t.Error("curriedAdd(3)(4) ≠ 7")
	}
	add10 := curriedAdd(10)
	for _, y := range []int{0, 1, 5, -10} {
		if add10(y) != 10+y {
			t.Errorf("add10(%d) ≠ %d", y, 10+y)
		}
	}
}

func TestLambdaCalculus_ConstantFunction(t *testing.T) {
	// (λx.λy.x)(a)(b) = a for any b
	for _, a := range []int{1, 0, -1, 42} {
		constA := constant_lc[int, int](a)
		for _, b := range []int{0, 99, -7, 1000} {
			if constA(b) != a {
				t.Errorf("const(%d)(%d) ≠ %d", a, b, a)
			}
		}
	}
}

func TestLambdaCalculus_Application(t *testing.T) {
	addOne := func(x int) int { return x + 1 }
	toString := func(x int) string { return fmt.Sprintf("%d", x) }
	if apply_lc(addOne, 4) != 5 {
		t.Error("apply(addOne, 4) ≠ 5")
	}
	if apply_lc(toString, 42) != "42" {
		t.Error("apply(toString, 42) ≠ \"42\"")
	}
	if apply_lc(identity_lc[int], 99) != 99 {
		t.Error("apply(identity, 99) ≠ 99")
	}
}
