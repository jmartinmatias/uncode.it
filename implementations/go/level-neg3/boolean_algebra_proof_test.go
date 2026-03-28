// MATHEMATICAL PROOF: Boolean Algebra
//
// Verifies that boolean operations satisfy all boolean algebra laws.
// Exhaustive: tests all combinations of true/false.
package levelneg3_test

import (
	"testing"
)

// Minimal boolean operations (mirrors L0 not/and/or primitives)
func not(a bool) bool       { return !a }
func and(a, b bool) bool    { return a && b }
func or(a, b bool) bool     { return a || b }

var bools = []bool{true, false}

func TestBooleanAlgebra_Identity(t *testing.T) {
	for _, a := range bools {
		if and(a, true) != a {
			t.Errorf("and(%v, true) ≠ %v", a, a)
		}
		if or(a, false) != a {
			t.Errorf("or(%v, false) ≠ %v", a, a)
		}
	}
}

func TestBooleanAlgebra_Annihilation(t *testing.T) {
	for _, a := range bools {
		if and(a, false) != false {
			t.Errorf("and(%v, false) ≠ false", a)
		}
		if or(a, true) != true {
			t.Errorf("or(%v, true) ≠ true", a)
		}
	}
}

func TestBooleanAlgebra_Idempotence(t *testing.T) {
	for _, a := range bools {
		if and(a, a) != a {
			t.Errorf("and(%v, %v) ≠ %v", a, a, a)
		}
		if or(a, a) != a {
			t.Errorf("or(%v, %v) ≠ %v", a, a, a)
		}
	}
}

func TestBooleanAlgebra_Complement(t *testing.T) {
	for _, a := range bools {
		if and(a, not(a)) != false {
			t.Errorf("and(%v, not(%v)) ≠ false", a, a)
		}
		if or(a, not(a)) != true {
			t.Errorf("or(%v, not(%v)) ≠ true", a, a)
		}
	}
}

func TestBooleanAlgebra_DoubleNegation(t *testing.T) {
	for _, a := range bools {
		if not(not(a)) != a {
			t.Errorf("not(not(%v)) ≠ %v", a, a)
		}
	}
}

func TestBooleanAlgebra_Commutativity(t *testing.T) {
	for _, a := range bools {
		for _, b := range bools {
			if and(a, b) != and(b, a) {
				t.Errorf("and(%v,%v) ≠ and(%v,%v)", a, b, b, a)
			}
			if or(a, b) != or(b, a) {
				t.Errorf("or(%v,%v) ≠ or(%v,%v)", a, b, b, a)
			}
		}
	}
}

func TestBooleanAlgebra_Associativity(t *testing.T) {
	for _, a := range bools {
		for _, b := range bools {
			for _, c := range bools {
				if and(a, and(b, c)) != and(and(a, b), c) {
					t.Errorf("and(%v,and(%v,%v)) ≠ and(and(%v,%v),%v)", a, b, c, a, b, c)
				}
				if or(a, or(b, c)) != or(or(a, b), c) {
					t.Errorf("or(%v,or(%v,%v)) ≠ or(or(%v,%v),%v)", a, b, c, a, b, c)
				}
			}
		}
	}
}

func TestBooleanAlgebra_DeMorgans(t *testing.T) {
	for _, a := range bools {
		for _, b := range bools {
			// not(and(a,b)) ≡ or(not(a), not(b))
			if not(and(a, b)) != or(not(a), not(b)) {
				t.Errorf("De Morgan AND failed for a=%v b=%v", a, b)
			}
			// not(or(a,b)) ≡ and(not(a), not(b))
			if not(or(a, b)) != and(not(a), not(b)) {
				t.Errorf("De Morgan OR failed for a=%v b=%v", a, b)
			}
		}
	}
}

func TestBooleanAlgebra_Distributivity(t *testing.T) {
	for _, a := range bools {
		for _, b := range bools {
			for _, c := range bools {
				if and(a, or(b, c)) != or(and(a, b), and(a, c)) {
					t.Errorf("Distributivity AND-over-OR failed for a=%v b=%v c=%v", a, b, c)
				}
				if or(a, and(b, c)) != and(or(a, b), or(a, c)) {
					t.Errorf("Distributivity OR-over-AND failed for a=%v b=%v c=%v", a, b, c)
				}
			}
		}
	}
}
