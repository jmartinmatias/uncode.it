// Package list implements an immutable singly-linked list with structural sharing.
//
// All mutation operations (Cons, Append, Map, etc.) return new lists without
// modifying the originals. Structural sharing means Cons reuses the existing
// tail nodes, making prepend O(1).
package list

// node is the internal linked list node.
type node[T any] struct {
	head T
	tail *node[T]
}

// List[T] is an immutable singly-linked list. The zero value is the empty list.
type List[T any] struct {
	root   *node[T]
	length int
}

// Nil creates an empty list.
func Nil[T any]() List[T] { return List[T]{} }

// Cons prepends head to tail in O(1) with structural sharing.
func Cons[T any](head T, tail List[T]) List[T] {
	return List[T]{
		root:   &node[T]{head: head, tail: tail.root},
		length: tail.length + 1,
	}
}

// FromSlice creates a List from a slice (first element becomes head).
func FromSlice[T any](items []T) List[T] {
	l := Nil[T]()
	for i := len(items) - 1; i >= 0; i-- {
		l = Cons(items[i], l)
	}
	return l
}

// Of creates a List from variadic arguments.
func Of[T any](items ...T) List[T] { return FromSlice(items) }

// IsEmpty returns true if the list has no elements.
func IsEmpty[T any](l List[T]) bool { return l.root == nil }

// Length returns the number of elements in O(1).
func Length[T any](l List[T]) int { return l.length }

// Head returns the first element. Panics if empty.
func Head[T any](l List[T]) T {
	if l.root == nil {
		panic("Head called on empty list")
	}
	return l.root.head
}

// Tail returns the list without the first element. Panics if empty.
func Tail[T any](l List[T]) List[T] {
	if l.root == nil {
		panic("Tail called on empty list")
	}
	return List[T]{root: l.root.tail, length: l.length - 1}
}

// ToSlice converts the list to a slice, pre-allocating based on length.
func ToSlice[T any](l List[T]) []T {
	out := make([]T, 0, l.length)
	for cur := l.root; cur != nil; cur = cur.tail {
		out = append(out, cur.head)
	}
	return out
}

// Append concatenates two lists with structural sharing on the tail.
func Append[T any](l1, l2 List[T]) List[T] {
	if l1.root == nil {
		return l2
	}
	if l2.root == nil {
		return l1
	}
	// Iterative: collect l1 elements, rebuild from back to front on top of l2.
	elems := make([]T, 0, l1.length)
	for cur := l1.root; cur != nil; cur = cur.tail {
		elems = append(elems, cur.head)
	}
	result := l2
	for i := len(elems) - 1; i >= 0; i-- {
		result = Cons(elems[i], result)
	}
	return result
}

// Reverse returns a new list with elements in reverse order.
func Reverse[T any](l List[T]) List[T] {
	result := Nil[T]()
	for cur := l.root; cur != nil; cur = cur.tail {
		result = Cons(cur.head, result)
	}
	return result
}

// Map applies fn to each element, returning a new list.
func Map[T, U any](l List[T], fn func(T) U) List[U] {
	if l.root == nil {
		return Nil[U]()
	}
	// Collect mapped values then build from back to front.
	mapped := make([]U, 0, l.length)
	for cur := l.root; cur != nil; cur = cur.tail {
		mapped = append(mapped, fn(cur.head))
	}
	result := Nil[U]()
	for i := len(mapped) - 1; i >= 0; i-- {
		result = Cons(mapped[i], result)
	}
	return result
}

// Filter keeps elements for which pred returns true.
func Filter[T any](l List[T], pred func(T) bool) List[T] {
	var kept []T
	for cur := l.root; cur != nil; cur = cur.tail {
		if pred(cur.head) {
			kept = append(kept, cur.head)
		}
	}
	return FromSlice(kept)
}

// Fold reduces the list left-associatively starting with initial.
func Fold[T, U any](l List[T], initial U, fn func(U, T) U) U {
	acc := initial
	for cur := l.root; cur != nil; cur = cur.tail {
		acc = fn(acc, cur.head)
	}
	return acc
}

// Equals compares two lists for equality using the provided function.
func Equals[T any](l1, l2 List[T], eq func(T, T) bool) bool {
	if l1.length != l2.length {
		return false
	}
	a, b := l1.root, l2.root
	for a != nil && b != nil {
		if !eq(a.head, b.head) {
			return false
		}
		a = a.tail
		b = b.tail
	}
	return true
}

// EqualsCmp compares two lists of comparable elements using ==.
func EqualsCmp[T comparable](l1, l2 List[T]) bool {
	// NaN is the one value that == says is not equal to itself. Here it is, so that every
	// list equals itself (the level 0 rule for equals).
	return Equals(l1, l2, func(a, b T) bool { return a == b || (a != a && b != b) })
}
