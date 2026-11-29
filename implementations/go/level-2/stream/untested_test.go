package stream

import (
	"reflect"
	"testing"
)

// These had no test until 29 Nov 2026.
func TestTheRestOfTheStreamOperations(t *testing.T) {
	nat := Generate(1, func(n int) int { return n + 1 })
	if got := nat.Take(4).ToArray(); !reflect.DeepEqual(got, []int{1, 2, 3, 4}) {
		t.Fatalf("Generate %v", got)
	}
	if got := Empty[int]().ToArray(); len(got) != 0 {
		t.Fatalf("Empty %v", got)
	}
	if got := ReduceTo(Of(1, 2, 3), "", func(acc string, n int) string { return acc + string(rune('a'+n)) }); got != "bcd" {
		t.Fatalf("ReduceTo %q", got)
	}
	small := func(n int) bool { return n < 3 }
	if got := Of(1, 2, 3, 1).TakeWhile(small).ToArray(); !reflect.DeepEqual(got, []int{1, 2}) {
		t.Fatalf("TakeWhile %v", got)
	}
	if got := nat.TakeWhile(small).ToArray(); !reflect.DeepEqual(got, []int{1, 2}) {
		t.Fatalf("TakeWhile on an endless stream %v", got)
	}
	if got := Of(1, 2, 3, 1).DropWhile(small).ToArray(); !reflect.DeepEqual(got, []int{3, 1}) {
		t.Fatalf("DropWhile %v", got)
	}
	if got := Of(1, 2).DropWhile(small).ToArray(); len(got) != 0 {
		t.Fatalf("DropWhile of everything %v", got)
	}
	if got := Of(1, 2).Concat(Of(3)).Concat(Empty[int]()).ToArray(); !reflect.DeepEqual(got, []int{1, 2, 3}) {
		t.Fatalf("Concat %v", got)
	}
	twice := FlatMap(Of(1, 0, 2), func(n int) *Stream[int] { return From(make([]int, n)).Map(func(int) int { return n }) })
	if got := twice.ToArray(); !reflect.DeepEqual(got, []int{1, 2, 2}) {
		t.Fatalf("FlatMap %v", got)
	}
	// a stream is not used up by being read
	s := Of(1, 2, 3).TakeWhile(small)
	if a, b := s.ToArray(), s.ToArray(); !reflect.DeepEqual(a, b) {
		t.Fatalf("read twice %v %v", a, b)
	}
}
