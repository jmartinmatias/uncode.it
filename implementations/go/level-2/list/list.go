// Package list implements an immutable singly-linked list with structural sharing.
package list

// node is the internal linked list node.
type node[T any] struct {
	head T
	tail *node[T]
}

// List[T] is an immutable singly-linked list.
type List[T any] struct {
	root   *node[T]
	length int
}

// Nil creates an empty list.
func Nil[T any]() List[T] {
	return List[T]{}
}

// Cons prepends head to tail, returning a new list in O(1) with structural sharing.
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
func Of[T any](items ...T) List[T] {
	return FromSlice(items)
}

// IsEmpty returns true if the list has no elements.
func IsEmpty[T any](l List[T]) bool {
	return l.root == nil
}

// Length returns the number of elements.
func Length[T any](l List[T]) int {
	return l.length
}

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

// ToSlice converts the list to a slice.
func ToSlice[T any](l List[T]) []T {
	result := make([]T, 0, l.length)
	curr := l.root
	for curr != nil {
		result = append(result, curr.head)
		curr = curr.tail
	}
	return result
}

// Append concatenates two lists. Uses structural sharing for the tail.
func Append[T any](l1, l2 List[T]) List[T] {
	if l1.root == nil {
		return l2
	}
	// Build the prefix of l1 on top of l2 using recursion (structural sharing).
	return appendHelper(l1.root, l2)
}

func appendHelper[T any](n *node[T], tail List[T]) List[T] {
	if n == nil {
		return tail
	}
	rest := appendHelper(n.tail, tail)
	return Cons(n.head, rest)
}

// Reverse returns a new list with elements in reverse order.
func Reverse[T any](l List[T]) List[T] {
	result := Nil[T]()
	curr := l.root
	for curr != nil {
		result = Cons(curr.head, result)
		curr = curr.tail
	}
	return result
}

// Map applies fn to each element, returning a new list.
func Map[T, U any](l List[T], fn func(T) U) List[U] {
	if l.root == nil {
		return Nil[U]()
	}
	// Collect transformed values then rebuild
	slice := ToSlice(l)
	result := make([]U, len(slice))
	for i, v := range slice {
		result[i] = fn(v)
	}
	return FromSlice(result)
}

// Filter keeps elements for which pred returns true.
func Filter[T any](l List[T], pred func(T) bool) List[T] {
	var kept []T
	curr := l.root
	for curr != nil {
		if pred(curr.head) {
			kept = append(kept, curr.head)
		}
		curr = curr.tail
	}
	return FromSlice(kept)
}

// Fold reduces the list left-associatively using fn, starting with initial.
func Fold[T, U any](l List[T], initial U, fn func(U, T) U) U {
	acc := initial
	curr := l.root
	for curr != nil {
		acc = fn(acc, curr.head)
		curr = curr.tail
	}
	return acc
}

// Equals compares two lists for equality using the provided equality function.
func Equals[T any](l1, l2 List[T], eqFn func(T, T) bool) bool {
	if l1.length != l2.length {
		return false
	}
	n1 := l1.root
	n2 := l2.root
	for n1 != nil && n2 != nil {
		if !eqFn(n1.head, n2.head) {
			return false
		}
		n1 = n1.tail
		n2 = n2.tail
	}
	return true
}

// EqualsCmp compares two lists of comparable elements.
func EqualsCmp[T comparable](l1, l2 List[T]) bool {
	return Equals(l1, l2, func(a, b T) bool { return a == b })
}
