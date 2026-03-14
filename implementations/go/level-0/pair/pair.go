package pair

// Pair is an immutable container holding two values of any type.
type Pair[A, B any] struct {
	first  A
	second B
}

// IsPair implements the PairLike interface for cross-module type detection.
func (Pair[A, B]) IsPair() bool { return true }

// NewPair creates a new Pair with the given first and second values.
func NewPair[A, B any](first A, second B) Pair[A, B] {
	return Pair[A, B]{first: first, second: second}
}

// First returns the first element of the pair.
func First[A, B any](p Pair[A, B]) A {
	return p.first
}

// Second returns the second element of the pair.
func Second[A, B any](p Pair[A, B]) B {
	return p.second
}

// MapPair applies fn1 to the first element and fn2 to the second element,
// returning a new pair with the transformed values.
func MapPair[A, B, C, D any](fn1 func(A) C, fn2 func(B) D, p Pair[A, B]) Pair[C, D] {
	return Pair[C, D]{first: fn1(p.first), second: fn2(p.second)}
}
