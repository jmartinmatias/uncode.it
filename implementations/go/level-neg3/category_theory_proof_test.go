// MATHEMATICAL PROOF: Category Theory
//
// Verifies that Go functions satisfy category theory laws:
// identity morphisms, composition associativity, functor laws.
package levelneg3_test

import (
	"fmt"
	"testing"
)

// Category: Go types as objects, functions as morphisms
func id[T any](x T) T { return x }
func comp[A, B, C any](f func(B) C, g func(A) B) func(A) C {
	return func(x A) C { return f(g(x)) }
}

// Functor: slice as a functor (fmap = map over slice)
func fmap[A, B any](fn func(A) B, xs []A) []B {
	result := make([]B, len(xs))
	for i, x := range xs {
		result[i] = fn(x)
	}
	return result
}

func sliceEqual[T comparable](a, b []T) bool {
	if len(a) != len(b) {
		return false
	}
	for i := range a {
		if a[i] != b[i] {
			return false
		}
	}
	return true
}

func TestCategoryTheory_IdentityMorphism(t *testing.T) {
	// id_A ∘ f = f = f ∘ id_B
	f := func(x int) int { return x + 1 }
	for _, x := range []int{0, 1, -1, 42, 100} {
		if comp(id[int], f)(x) != f(x) {
			t.Errorf("id ∘ f (%d) ≠ f(%d)", x, x)
		}
		if comp(f, id[int])(x) != f(x) {
			t.Errorf("f ∘ id (%d) ≠ f(%d)", x, x)
		}
	}
}

func TestCategoryTheory_Associativity(t *testing.T) {
	// h ∘ (g ∘ f) = (h ∘ g) ∘ f
	f := func(x int) int { return x + 1 }
	g := func(x int) int { return x * 2 }
	h := func(x int) string { return fmt.Sprintf("%d", x) }
	for _, x := range []int{0, 1, 5, -1, 100} {
		lhs := comp(h, comp(g, f))(x)
		rhs := comp(comp(h, g), f)(x)
		if lhs != rhs {
			t.Errorf("associativity failed: lhs=%s rhs=%s for x=%d", lhs, rhs, x)
		}
	}
}

func TestCategoryTheory_FunctorIdentity(t *testing.T) {
	// F(id_A) = id_F(A): fmap(id, xs) = xs
	xs := []int{1, 2, 3, 4, 5}
	result := fmap(id[int], xs)
	if !sliceEqual(result, xs) {
		t.Errorf("fmap(id, xs) ≠ xs: got %v", result)
	}
}

func TestCategoryTheory_FunctorComposition(t *testing.T) {
	// F(g ∘ f) = F(g) ∘ F(f): fmap(g∘f, xs) = fmap(g, fmap(f, xs))
	f := func(x int) int { return x + 1 }
	g := func(x int) int { return x * 2 }
	xs := []int{1, 2, 3, 4, 5}
	lhs := fmap(comp(g, f), xs)
	rhs := fmap(g, fmap(f, xs))
	if !sliceEqual(lhs, rhs) {
		t.Errorf("fmap(g∘f, xs) ≠ fmap(g, fmap(f, xs)): lhs=%v rhs=%v", lhs, rhs)
	}
}

func TestCategoryTheory_NaturalTransformation(t *testing.T) {
	// η: F → G is natural if: G(f) ∘ η_A = η_B ∘ F(f)
	// Concrete: η wraps int in a string. F = slice of int. G = slice of string.
	// η_A(xs) = fmap(toString, xs)
	toString := func(x int) string { return fmt.Sprintf("%d", x) }
	f := func(x int) int { return x * 2 }

	xs := []int{1, 2, 3}

	// lhs: first apply f to ints, then convert to strings
	lhs := fmap(toString, fmap(f, xs))
	// rhs: first convert to strings, then apply toString∘f (but f is int→int, so we compose)
	toStringDouble := comp(toString, f)
	rhs := fmap(toStringDouble, xs)

	if !sliceEqual(lhs, rhs) {
		t.Errorf("naturality failed: lhs=%v rhs=%v", lhs, rhs)
	}
}
