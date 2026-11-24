package stream

import (
	"reflect"
	"testing"
)

// Rules proved in Lean (stream section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to them; they do not prove the code.

func nat() *Stream[int] { return Infinite(0, func(x int) int { return x + 1 }) }

func upTo(n int) []int {
	out := make([]int, n)
	for i := range out {
		out[i] = i
	}
	return out
}

func TestRulesTake(t *testing.T) {
	for n := 0; n <= 30; n++ {
		got := nat().Take(n).ToArray()
		if !reflect.DeepEqual(got, upTo(n)) { // exactly n, the k-th is the k-th
			t.Fatalf("take %d = %v", n, got)
		}
		if more := nat().Take(n + 7).ToArray(); !reflect.DeepEqual(more[:n], got) { // more only adds at the end
			t.Fatalf("take %d is not the start of take %d", n, n+7)
		}
	}
}

func TestRulesAStreamIsAValue(t *testing.T) {
	s := nat()
	a, b := s.Take(3).ToArray(), s.Take(3).ToArray()
	if !reflect.DeepEqual(a, b) || !reflect.DeepEqual(a, []int{0, 1, 2}) {
		t.Fatalf("reading twice gave %v then %v", a, b)
	}
	mapped := s.Map(func(x int) int { return x * 10 }).Take(2).ToArray()
	if again := s.Take(2).ToArray(); !reflect.DeepEqual(again, []int{0, 1}) || !reflect.DeepEqual(mapped, []int{0, 10}) {
		t.Fatalf("a stream built on s used s up: %v %v", mapped, again)
	}
	left, right := Of(1, 2, 3), Of(10)
	if z := Zip(left, right).ToArray(); len(z) != 1 {
		t.Fatalf("zip = %v", z)
	}
	if rest := left.ToArray(); !reflect.DeepEqual(rest, []int{1, 2, 3}) {
		t.Fatalf("zip used up its left stream: %v", rest)
	}
	var zero Stream[int]
	var none *Stream[int]
	if len(zero.ToArray()) != 0 || len(none.ToArray()) != 0 || len(zero.Take(2).ToArray()) != 0 {
		t.Fatal("the zero value is not an empty stream")
	}
}

func TestRulesLazy(t *testing.T) {
	for n := 1; n <= 10; n++ {
		calls := 0
		Infinite(0, func(x int) int {
			calls++
			if x >= n-1 {
				t.Fatalf("take %d looked too far", n)
			}
			return x + 1
		}).Take(n).ToArray()
		if calls != n-1 {
			t.Fatalf("take %d called next %d times", n, calls)
		}
	}
}

func TestRulesMapSkipRepeatFilterZip(t *testing.T) {
	f := func(x int) int { return x * 3 }
	g := func(x int) int { return x + 1 }
	want := []int{}
	for _, x := range upTo(9) {
		want = append(want, f(x))
	}
	if got := nat().Map(f).Take(9).ToArray(); !reflect.DeepEqual(got, want) { // stream_map_then_take
		t.Fatalf("map then take = %v", got)
	}
	if !reflect.DeepEqual(nat().Map(f).Map(g).Take(9).ToArray(), nat().Map(func(x int) int { return g(f(x)) }).Take(9).ToArray()) {
		t.Fatal("two maps are not one map with both steps")
	}
	for k := 0; k <= 6; k++ {
		for n := 0; n <= 6; n++ {
			if got := nat().Skip(k).Take(n).ToArray(); !reflect.DeepEqual(got, upTo(k + n)[k:]) { // stream_skip_then_take
				t.Fatalf("skip %d take %d = %v", k, n, got)
			}
			if !reflect.DeepEqual(nat().Skip(k).Skip(n).Take(4).ToArray(), nat().Skip(k+n).Take(4).ToArray()) {
				t.Fatalf("skip %d then skip %d is not skip %d", k, n, k+n)
			}
		}
	}
	if got := Repeat(7).Take(4).ToArray(); !reflect.DeepEqual(got, []int{7, 7, 7, 7}) { // stream_repeat_take
		t.Fatalf("repeat = %v", got)
	}
	even := func(x int) bool { return x%2 == 0 }
	if got := nat().Filter(even).Take(6).ToArray(); !reflect.DeepEqual(got, []int{0, 2, 4, 6, 8, 10}) {
		t.Fatalf("filter = %v", got)
	}
	if !reflect.DeepEqual(nat().Filter(func(int) bool { return true }).Take(5).ToArray(), upTo(5)) { // stream_filter_that_passes_all
		t.Fatal("a filter that passes all changed the stream")
	}
	z := Zip(nat(), nat().Map(func(x int) int { return x * x })).Take(3).ToArray()
	if len(z) != 3 || z[2] != [2]any{2, 4} { // stream_zip_then_take
		t.Fatalf("zip = %v", z)
	}
}
