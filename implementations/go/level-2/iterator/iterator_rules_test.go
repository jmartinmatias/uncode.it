package iterator

import (
	"reflect"
	"testing"
)

// Rules proved in Lean (iterator section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to them; they do not prove the code.

func upTo(n int) []int {
	out := make([]int, n)
	for i := range out {
		out[i] = i
	}
	return out
}

func TestRulesHasNextAgreesWithNext(t *testing.T) {
	for n := 0; n <= 8; n++ {
		it := From(upTo(n))
		seen := []int{}
		for it.HasNext() {
			if !it.HasNext() { // asking twice reads nothing more
				t.Fatal("HasNext changed its answer")
			}
			r := it.Next()
			if r.Done {
				t.Fatalf("HasNext said yes and Next said done at %d of %d", len(seen), n)
			}
			seen = append(seen, r.Value)
		}
		if !reflect.DeepEqual(seen, upTo(n)) || !it.Next().Done { // in order; exhausted gives nothing
			t.Fatalf("walked %v of %d", seen, n)
		}
	}
}

func TestRulesReset(t *testing.T) {
	it := From([]int{1, 2, 3, 4})
	it.Next()
	it.HasNext()
	it.Reset()
	if got := it.ToArray(); !reflect.DeepEqual(got, []int{1, 2, 3, 4}) {
		t.Fatalf("after a reset in the middle: %v", got)
	}
	it.Reset()
	it.Reset()
	if got := it.ToArray(); !reflect.DeepEqual(got, []int{1, 2, 3, 4}) {
		t.Fatalf("after a reset at the end, twice: %v", got)
	}
	chain := From(upTo(10)).Filter(func(x int) bool { return x%2 == 0 }).Map(func(x int) int { return x * 10 }).Skip(1).Take(3)
	first := chain.ToArray()
	chain.Reset()
	if again := chain.ToArray(); !reflect.DeepEqual(first, []int{20, 40, 60}) || !reflect.DeepEqual(again, first) {
		t.Fatalf("a chain after reset: %v then %v", first, again)
	}
	r := Range(0, 3)
	g := Generate(1, func(x int) int { return x * 2 }).Take(3)
	r.ToArray()
	g.ToArray()
	r.Reset()
	g.Reset()
	if !reflect.DeepEqual(r.ToArray(), []int{0, 1, 2}) || !reflect.DeepEqual(g.ToArray(), []int{1, 2, 4}) {
		t.Fatal("Range or Generate did not start again after Reset")
	}
}

func TestRulesTakeAndSkip(t *testing.T) {
	all := upTo(6)
	for n := 0; n <= 7; n++ {
		joined := append(From(all).Take(n).ToArray(), From(all).Skip(n).ToArray()...)
		if !reflect.DeepEqual(joined, all) { // iterator_take_and_drop_split
			t.Fatalf("take %d and skip %d do not split: %v", n, n, joined)
		}
		for m := 0; m <= 4; m++ {
			want := []int{}
			for k := n; k < n+m && k < len(all); k++ {
				want = append(want, all[k])
			}
			if got := From(all).Skip(n).Take(m).ToArray(); !reflect.DeepEqual(got, want) { // law 4
				t.Fatalf("skip %d take %d = %v", n, m, got)
			}
		}
	}
}

func TestRulesTheCorrectedLaw1(t *testing.T) {
	f := func(x int) int { return x * 2 }
	p := func(x int) bool { return x > 2 }
	left := From([]int{1, 2, 3}).Map(f).Filter(p).ToArray()
	right := From([]int{1, 2, 3}).Filter(func(x int) bool { return p(f(x)) }).Map(f).ToArray()
	asWritten := From([]int{1, 2, 3}).Filter(p).Map(f).ToArray()
	if !reflect.DeepEqual(left, right) || !reflect.DeepEqual(left, []int{4, 6}) || reflect.DeepEqual(left, asWritten) {
		t.Fatalf("filter after map %v, corrected %v, as first written %v", left, right, asWritten)
	}
	sum := ReduceU(From([]int{3, 1, 2}), []int{}, func(acc []int, x int) []int { return append(acc, x) })
	if !reflect.DeepEqual(sum, []int{3, 1, 2}) { // iterator_toList_is_a_fold
		t.Fatalf("fold saw %v", sum)
	}
}
