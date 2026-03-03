package list

import (
	"reflect"
	"testing"
)

func TestNil(t *testing.T) {
	t.Run("nil is empty", func(t *testing.T) {
		l := Nil[int]()
		if !IsEmpty(l) {
			t.Error("Nil list should be empty")
		}
		if Length(l) != 0 {
			t.Errorf("Nil length = %d, want 0", Length(l))
		}
	})
}

func TestCons(t *testing.T) {
	t.Run("cons prepends element", func(t *testing.T) {
		l := Cons(1, Cons(2, Nil[int]()))
		if IsEmpty(l) {
			t.Error("list should not be empty")
		}
		if Length(l) != 2 {
			t.Errorf("length = %d, want 2", Length(l))
		}
		got := ToSlice(l)
		want := []int{1, 2}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("ToSlice = %v, want %v", got, want)
		}
	})

	t.Run("cons(0, list(1,2)) prepends 0", func(t *testing.T) {
		base := Of(1, 2)
		result := Cons(0, base)
		got := ToSlice(result)
		want := []int{0, 1, 2}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("ToSlice = %v, want %v", got, want)
		}
	})
}

func TestHeadTail(t *testing.T) {
	t.Run("head of list", func(t *testing.T) {
		l := Of(1, 2, 3)
		if Head(l) != 1 {
			t.Errorf("Head = %d, want 1", Head(l))
		}
	})

	t.Run("tail of list", func(t *testing.T) {
		l := Of(1, 2, 3)
		tail := Tail(l)
		got := ToSlice(tail)
		want := []int{2, 3}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Tail ToSlice = %v, want %v", got, want)
		}
	})

	t.Run("head on single element", func(t *testing.T) {
		l := Of(42)
		if Head(l) != 42 {
			t.Errorf("Head = %d, want 42", Head(l))
		}
		tail := Tail(l)
		if !IsEmpty(tail) {
			t.Error("tail of single-element list should be empty")
		}
	})

	t.Run("head on empty panics", func(t *testing.T) {
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic on Head of empty list")
			}
		}()
		Head(Nil[int]())
	})

	t.Run("tail on empty panics", func(t *testing.T) {
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic on Tail of empty list")
			}
		}()
		Tail(Nil[int]())
	})
}

func TestLength(t *testing.T) {
	tests := []struct {
		name   string
		items  []int
		wantLen int
	}{
		{"empty", []int{}, 0},
		{"one element", []int{1}, 1},
		{"three elements", []int{1, 2, 3}, 3},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			l := FromSlice(tt.items)
			if Length(l) != tt.wantLen {
				t.Errorf("Length = %d, want %d", Length(l), tt.wantLen)
			}
		})
	}
}

func TestFromSliceRoundtrip(t *testing.T) {
	t.Run("fromArray roundtrip", func(t *testing.T) {
		input := []int{1, 2, 3}
		l := FromSlice(input)
		got := ToSlice(l)
		if !reflect.DeepEqual(got, input) {
			t.Errorf("roundtrip = %v, want %v", got, input)
		}
	})
}

func TestAppend(t *testing.T) {
	tests := []struct {
		name  string
		l1    []int
		l2    []int
		want  []int
	}{
		{"append two lists", []int{1, 2}, []int{3, 4}, []int{1, 2, 3, 4}},
		{"append empty to list", []int{}, []int{1, 2}, []int{1, 2}},
		{"append list to empty", []int{1, 2}, []int{}, []int{1, 2}},
		{"append two empties", []int{}, []int{}, []int{}},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			l1 := FromSlice(tt.l1)
			l2 := FromSlice(tt.l2)
			result := Append(l1, l2)
			got := ToSlice(result)
			if len(got) == 0 && len(tt.want) == 0 {
				return
			}
			if !reflect.DeepEqual(got, tt.want) {
				t.Errorf("Append = %v, want %v", got, tt.want)
			}
		})
	}
}

func TestAppendLength(t *testing.T) {
	t.Run("length(append(l1, l2)) == length(l1) + length(l2)", func(t *testing.T) {
		l1 := Of(1, 2)
		l2 := Of(3, 4, 5)
		result := Append(l1, l2)
		if Length(result) != Length(l1)+Length(l2) {
			t.Errorf("length law violated: %d != %d", Length(result), Length(l1)+Length(l2))
		}
	})
}

func TestReverse(t *testing.T) {
	t.Run("reverse list", func(t *testing.T) {
		l := Of(1, 2, 3)
		got := ToSlice(Reverse(l))
		want := []int{3, 2, 1}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Reverse = %v, want %v", got, want)
		}
	})

	t.Run("reverse empty", func(t *testing.T) {
		l := Nil[int]()
		result := Reverse(l)
		if !IsEmpty(result) {
			t.Error("reverse of empty should be empty")
		}
	})

	t.Run("reverse twice is identity", func(t *testing.T) {
		l := Of(1, 2, 3)
		result := Reverse(Reverse(l))
		if !EqualsCmp(l, result) {
			t.Errorf("reverse twice failed: %v", ToSlice(result))
		}
	})
}

func TestMap(t *testing.T) {
	t.Run("map doubles", func(t *testing.T) {
		l := Of(1, 2, 3)
		result := Map(l, func(x int) int { return x * 2 })
		got := ToSlice(result)
		want := []int{2, 4, 6}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Map = %v, want %v", got, want)
		}
	})

	t.Run("map on empty", func(t *testing.T) {
		l := Nil[int]()
		result := Map(l, func(x int) int { return x * 2 })
		if !IsEmpty(result) {
			t.Error("map of empty should be empty")
		}
	})

	t.Run("map int to string", func(t *testing.T) {
		l := Of(1, 2, 3)
		result := Map(l, func(x int) string { return "x" })
		got := ToSlice(result)
		want := []string{"x", "x", "x"}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Map = %v, want %v", got, want)
		}
	})
}

func TestFilter(t *testing.T) {
	t.Run("filter evens", func(t *testing.T) {
		l := Of(1, 2, 3, 4)
		result := Filter(l, func(x int) bool { return x%2 == 0 })
		got := ToSlice(result)
		want := []int{2, 4}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Filter = %v, want %v", got, want)
		}
	})

	t.Run("filter greather than 2", func(t *testing.T) {
		l := Of(1, 2, 3, 4)
		result := Filter(l, func(x int) bool { return x > 2 })
		got := ToSlice(result)
		want := []int{3, 4}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("Filter = %v, want %v", got, want)
		}
	})

	t.Run("filter on empty", func(t *testing.T) {
		l := Nil[int]()
		result := Filter(l, func(x int) bool { return true })
		if !IsEmpty(result) {
			t.Error("filter of empty should be empty")
		}
	})

	t.Run("filter all out", func(t *testing.T) {
		l := Of(1, 2, 3)
		result := Filter(l, func(x int) bool { return false })
		if !IsEmpty(result) {
			t.Error("filter all out should be empty")
		}
	})
}

func TestFold(t *testing.T) {
	tests := []struct {
		name    string
		items   []int
		initial int
		fn      func(int, int) int
		want    int
	}{
		{"sum", []int{1, 2, 3}, 0, func(a, x int) int { return a + x }, 6},
		{"product", []int{1, 2, 3, 4}, 1, func(a, x int) int { return a * x }, 24},
		{"fold empty", []int{}, 42, func(a, x int) int { return a + x }, 42},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			l := FromSlice(tt.items)
			got := Fold(l, tt.initial, tt.fn)
			if got != tt.want {
				t.Errorf("Fold = %v, want %v", got, tt.want)
			}
		})
	}
}

func TestEquals(t *testing.T) {
	intEq := func(a, b int) bool { return a == b }
	tests := []struct {
		name string
		l1   List[int]
		l2   List[int]
		want bool
	}{
		{"equal lists", Of(1, 2), Of(1, 2), true},
		{"unequal values", Of(1, 2), Of(1, 3), false},
		{"different lengths", Of(1, 2), Of(1, 2, 3), false},
		{"two empties", Nil[int](), Nil[int](), true},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got := Equals(tt.l1, tt.l2, intEq)
			if got != tt.want {
				t.Errorf("Equals = %v, want %v", got, tt.want)
			}
		})
	}
}

func TestImmutability(t *testing.T) {
	t.Run("cons does not mutate base list", func(t *testing.T) {
		a := Of(2, 3)
		b := Cons(1, a)
		gotA := ToSlice(a)
		gotB := ToSlice(b)
		wantA := []int{2, 3}
		wantB := []int{1, 2, 3}
		if !reflect.DeepEqual(gotA, wantA) {
			t.Errorf("a was mutated: %v", gotA)
		}
		if !reflect.DeepEqual(gotB, wantB) {
			t.Errorf("b = %v, want %v", gotB, wantB)
		}
	})

	t.Run("map does not mutate original", func(t *testing.T) {
		original := Of(1, 2, 3)
		_ = Map(original, func(x int) int { return x * 100 })
		got := ToSlice(original)
		want := []int{1, 2, 3}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("original was mutated: %v", got)
		}
	})
}

func TestStructuralSharingCons(t *testing.T) {
	t.Run("cons shares tail structure", func(t *testing.T) {
		tail := Of(2, 3, 4)
		consed := Cons(1, tail)
		// The consed list's tail should share the same node as tail's root
		if consed.root.tail != tail.root {
			t.Error("structural sharing violated: cons should reuse tail's nodes")
		}
	})
}

func TestNestedOperations(t *testing.T) {
	t.Run("filter > 2, map * 10, sum => 120", func(t *testing.T) {
		l := Of(1, 2, 3, 4, 5)
		filtered := Filter(l, func(x int) bool { return x > 2 })
		mapped := Map(filtered, func(x int) int { return x * 10 })
		sum := Fold(mapped, 0, func(a, x int) int { return a + x })
		if sum != 120 {
			t.Errorf("expected 120, got %d", sum)
		}
	})
}

func TestFunctorLaw(t *testing.T) {
	t.Run("map identity", func(t *testing.T) {
		l := Of(1, 2, 3)
		result := Map(l, func(x int) int { return x })
		if !EqualsCmp(l, result) {
			t.Error("map(l, identity) should equal l")
		}
	})
}

func TestAppendIdentity(t *testing.T) {
	t.Run("append nil is identity", func(t *testing.T) {
		l := Of(1, 2, 3)
		result := Append(l, Nil[int]())
		if !EqualsCmp(l, result) {
			t.Errorf("append with nil should be identity: %v", ToSlice(result))
		}
	})
}
