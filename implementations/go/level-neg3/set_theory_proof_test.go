// MATHEMATICAL PROOF: Set Theory
//
// Verifies set-theoretic laws using Go's map[T]struct{} as sets.
package levelneg3_test

import (
	"testing"
)

type Set[T comparable] map[T]struct{}

func NewSet[T comparable](vals ...T) Set[T] {
	s := make(Set[T], len(vals))
	for _, v := range vals {
		s[v] = struct{}{}
	}
	return s
}

func (s Set[T]) Contains(v T) bool {
	_, ok := s[v]
	return ok
}

func (s Set[T]) Union(other Set[T]) Set[T] {
	result := make(Set[T])
	for k := range s {
		result[k] = struct{}{}
	}
	for k := range other {
		result[k] = struct{}{}
	}
	return result
}

func (s Set[T]) Intersect(other Set[T]) Set[T] {
	result := make(Set[T])
	for k := range s {
		if other.Contains(k) {
			result[k] = struct{}{}
		}
	}
	return result
}

func (s Set[T]) Difference(other Set[T]) Set[T] {
	result := make(Set[T])
	for k := range s {
		if !other.Contains(k) {
			result[k] = struct{}{}
		}
	}
	return result
}

func (s Set[T]) Equal(other Set[T]) bool {
	if len(s) != len(other) {
		return false
	}
	for k := range s {
		if !other.Contains(k) {
			return false
		}
	}
	return true
}

func (s Set[T]) Subset(other Set[T]) bool {
	for k := range s {
		if !other.Contains(k) {
			return false
		}
	}
	return true
}

func Complement[T comparable](s Set[T], universe Set[T]) Set[T] {
	return universe.Difference(s)
}

var (
	universe = NewSet(0, 1, 2, 3, 4, 5, 6, 7, 8, 9)
	setA     = NewSet(1, 2, 3, 4, 5)
	setB     = NewSet(3, 4, 5, 6, 7)
	setC     = NewSet(5, 6, 7, 8, 9)
	empty    = NewSet[int]()
)

func TestSetTheory_IdentityLaws(t *testing.T) {
	if !setA.Union(empty).Equal(setA) {
		t.Error("A ∪ ∅ ≠ A")
	}
	if !setA.Intersect(universe).Equal(setA) {
		t.Error("A ∩ U ≠ A")
	}
}

func TestSetTheory_AnnihilationLaws(t *testing.T) {
	if !setA.Union(universe).Equal(universe) {
		t.Error("A ∪ U ≠ U")
	}
	if !setA.Intersect(empty).Equal(empty) {
		t.Error("A ∩ ∅ ≠ ∅")
	}
}

func TestSetTheory_Idempotence(t *testing.T) {
	if !setA.Union(setA).Equal(setA) {
		t.Error("A ∪ A ≠ A")
	}
	if !setA.Intersect(setA).Equal(setA) {
		t.Error("A ∩ A ≠ A")
	}
}

func TestSetTheory_ComplementLaws(t *testing.T) {
	ac := Complement(setA, universe)
	if !setA.Union(ac).Equal(universe) {
		t.Error("A ∪ Aᶜ ≠ U")
	}
	if !setA.Intersect(ac).Equal(empty) {
		t.Error("A ∩ Aᶜ ≠ ∅")
	}
	if !Complement(ac, universe).Equal(setA) {
		t.Error("(Aᶜ)ᶜ ≠ A")
	}
}

func TestSetTheory_Commutativity(t *testing.T) {
	if !setA.Union(setB).Equal(setB.Union(setA)) {
		t.Error("A ∪ B ≠ B ∪ A")
	}
	if !setA.Intersect(setB).Equal(setB.Intersect(setA)) {
		t.Error("A ∩ B ≠ B ∩ A")
	}
}

func TestSetTheory_Associativity(t *testing.T) {
	if !setA.Union(setB.Union(setC)).Equal(setA.Union(setB).Union(setC)) {
		t.Error("A ∪ (B ∪ C) ≠ (A ∪ B) ∪ C")
	}
	if !setA.Intersect(setB.Intersect(setC)).Equal(setA.Intersect(setB).Intersect(setC)) {
		t.Error("A ∩ (B ∩ C) ≠ (A ∩ B) ∩ C")
	}
}

func TestSetTheory_DeMorgans(t *testing.T) {
	if !Complement(setA.Union(setB), universe).Equal(Complement(setA, universe).Intersect(Complement(setB, universe))) {
		t.Error("(A ∪ B)ᶜ ≠ Aᶜ ∩ Bᶜ")
	}
	if !Complement(setA.Intersect(setB), universe).Equal(Complement(setA, universe).Union(Complement(setB, universe))) {
		t.Error("(A ∩ B)ᶜ ≠ Aᶜ ∪ Bᶜ")
	}
}

func TestSetTheory_Distributivity(t *testing.T) {
	if !setA.Intersect(setB.Union(setC)).Equal(setA.Intersect(setB).Union(setA.Intersect(setC))) {
		t.Error("A ∩ (B ∪ C) ≠ (A ∩ B) ∪ (A ∩ C)")
	}
	if !setA.Union(setB.Intersect(setC)).Equal(setA.Union(setB).Intersect(setA.Union(setC))) {
		t.Error("A ∪ (B ∩ C) ≠ (A ∪ B) ∩ (A ∪ C)")
	}
}

func TestSetTheory_SubsetLaws(t *testing.T) {
	if !empty.Subset(setA) {
		t.Error("∅ ⊄ A")
	}
	if !setA.Subset(universe) {
		t.Error("A ⊄ U")
	}
	if !setA.Intersect(setB).Subset(setA) {
		t.Error("A ∩ B ⊄ A")
	}
}
