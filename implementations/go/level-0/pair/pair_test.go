package pair

import "testing"

func TestPair(t *testing.T) {
	t.Run("S1: Create and access", func(t *testing.T) {
		p := NewPair(1, 2)
		if First(p) != 1 {
			t.Errorf("First(pair(1,2)) = %d, want 1", First(p))
		}
		if Second(p) != 2 {
			t.Errorf("Second(pair(1,2)) = %d, want 2", Second(p))
		}
	})

	t.Run("S2: Different types", func(t *testing.T) {
		p := NewPair("name", 42)
		if First(p) != "name" {
			t.Errorf("First(pair(\"name\", 42)) = %q, want \"name\"", First(p))
		}
		if Second(p) != 42 {
			t.Errorf("Second(pair(\"name\", 42)) = %d, want 42", Second(p))
		}
	})

	t.Run("S3: Nested pairs", func(t *testing.T) {
		inner1 := NewPair(1, 2)
		inner2 := NewPair(3, 4)
		outer := NewPair(inner1, inner2)
		if First(First(outer)) != 1 {
			t.Errorf("First(First(nested)) = %d, want 1", First(First(outer)))
		}
		if Second(Second(outer)) != 4 {
			t.Errorf("Second(Second(nested)) = %d, want 4", Second(Second(outer)))
		}
	})

	t.Run("S4: mapPair", func(t *testing.T) {
		p := NewPair(1, 2)
		addOne := func(x int) int { return x + 1 }
		double := func(x int) int { return x * 2 }
		result := MapPair(addOne, double, p)
		if First(result) != 2 {
			t.Errorf("MapPair first = %d, want 2", First(result))
		}
		if Second(result) != 4 {
			t.Errorf("MapPair second = %d, want 4", Second(result))
		}
	})

	t.Run("S5: mapPair with identity", func(t *testing.T) {
		p := NewPair(1, 2)
		identity := func(x int) int { return x }
		result := MapPair(identity, identity, p)
		if First(result) != First(p) {
			t.Errorf("MapPair(identity, identity) first = %d, want %d", First(result), First(p))
		}
		if Second(result) != Second(p) {
			t.Errorf("MapPair(identity, identity) second = %d, want %d", Second(result), Second(p))
		}
	})

	t.Run("S6: Immutability — original unchanged after mapPair", func(t *testing.T) {
		p := NewPair(1, 2)
		addOne := func(x int) int { return x + 1 }
		_ = MapPair(addOne, addOne, p)
		if First(p) != 1 {
			t.Errorf("Pair should be immutable: First = %d, want 1", First(p))
		}
		if Second(p) != 2 {
			t.Errorf("Pair should be immutable: Second = %d, want 2", Second(p))
		}
	})

	t.Run("S7: Functions as values", func(t *testing.T) {
		addOne := func(x int) int { return x + 1 }
		double := func(x int) int { return x * 2 }
		p := NewPair(addOne, double)
		if First(p)(5) != 6 {
			t.Errorf("First(p)(5) = %d, want 6", First(p)(5))
		}
		if Second(p)(5) != 10 {
			t.Errorf("Second(p)(5) = %d, want 10", Second(p)(5))
		}
	})
}

func TestPairLinkedList(t *testing.T) {
	t.Run("S9: Linked list via pairs", func(t *testing.T) {
		// list = pair(1, pair(2, pair(3, nothing)))
		// We use any for this test to allow mixed types in the chain
		type listPair = Pair[any, any]
		nothing := struct{}{}
		list := NewPair[any, any](1, NewPair[any, any](2, NewPair[any, any](3, nothing)))

		if First(list) != 1 {
			t.Errorf("First(list) = %v, want 1", First(list))
		}
		tail1 := Second(list).(listPair)
		if First(tail1) != 2 {
			t.Errorf("First(second(list)) = %v, want 2", First(tail1))
		}
		tail2 := Second(tail1).(listPair)
		if First(tail2) != 3 {
			t.Errorf("First(second(second(list))) = %v, want 3", First(tail2))
		}
		if Second(tail2) != nothing {
			t.Errorf("Second(second(second(list))) = %v, want nothing", Second(tail2))
		}
	})
}
