package transformer

import (
	"reflect"
	"testing"
)

// Rules proved in Lean (transformer section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to them; they do not prove the code.

var data = []int{5, -2, 8, 0, 3, -7}

func f(x int) int  { return x + 1 }
func g(x int) int  { return x * 2 }
func p(x int) bool { return x > 0 }
func q(x int) bool { return x%2 == 0 }

func TestRulesChainAndCombine(t *testing.T) {
	if got := New[int]().Build()(data); !reflect.DeepEqual(got, data) { // no steps is identity
		t.Fatalf("no steps gave %v", got)
	}
	first := New[int]().Map(f).Filter(p)
	joined := first.Map(g).Build()(data)
	if !reflect.DeepEqual(joined, New[int]().Map(g).Build()(first.Build()(data))) { // steps chain
		t.Fatal("steps do not chain")
	}
	if !reflect.DeepEqual(first.Build()(data), []int{6, 9, 1, 4}) { // adding a step left the others alone
		t.Fatal("adding a step changed the transformer it was added to")
	}
	if !reflect.DeepEqual(New[int]().Map(f).Map(g).Build()(data), New[int]().Map(func(x int) int { return g(f(x)) }).Build()(data)) {
		t.Fatal("two maps are not one")
	}
	if !reflect.DeepEqual(New[int]().Filter(p).Filter(q).Build()(data), New[int]().Filter(func(x int) bool { return p(x) && q(x) }).Build()(data)) {
		t.Fatal("two filters are not one")
	}
	if !reflect.DeepEqual(New[int]().Map(f).Filter(p).Build()(data), New[int]().Filter(func(x int) bool { return p(f(x)) }).Map(f).Build()(data)) {
		t.Fatal("map then filter")
	}
	if len(New[int]().Map(f).Filter(p).Filter(q).Build()(data)) > len(data) { // no step adds items
		t.Fatal("a step added items")
	}
}

func TestRulesTap(t *testing.T) {
	var seen [][]int
	withTap := New[int]().Map(f).Tap(func(a []int) { seen = append(seen, append([]int{}, a...)) }).Filter(p).Build()(data)
	if !reflect.DeepEqual(withTap, New[int]().Map(f).Filter(p).Build()(data)) { // a tap changes nothing
		t.Fatal("a tap changed the result")
	}
	if len(seen) != 1 || !reflect.DeepEqual(seen[0], []int{6, -1, 9, 1, 4, -6}) { // it sees its place
		t.Fatalf("the tap saw %v", seen)
	}
	in := []int{3, 1, 2}
	out := New[int]().Tap(func(a []int) { a[0] = 100 }).Map(g).Build()(in)
	if !reflect.DeepEqual(in, []int{3, 1, 2}) || !reflect.DeepEqual(out, []int{6, 2, 4}) { // a tap that writes
		t.Fatalf("a tap that writes changed something: input %v result %v", in, out)
	}
}

func TestRulesBatchesGiveTheSame(t *testing.T) {
	items := make([]int, 23)
	want := make([]int, 23)
	for i := range items {
		items[i] = i
		want[i] = g(i)
	}
	for size := 1; size < 30; size++ {
		got, err := Batch(items, size, func(c []int) ([]int, error) {
			out := make([]int, len(c))
			for i, v := range c {
				out[i] = g(v)
			}
			return out, nil
		})
		if err != nil || !reflect.DeepEqual(got, want) { // transformer_batches_give_the_same
			t.Fatalf("size %d: %v", size, got)
		}
	}
	keep := []int{1, 2, 3, 4, 5, 6}
	Batch(keep, 2, func(c []int) ([]int, error) { c = append(c, 99); return c[:1], nil })
	if !reflect.DeepEqual(keep, []int{1, 2, 3, 4, 5, 6}) {
		t.Fatalf("a batch function that appends to its chunk changed the caller's data: %v", keep)
	}
}
