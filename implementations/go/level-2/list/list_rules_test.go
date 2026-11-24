package list

import (
	"math"
	"reflect"
	"strconv"
	"testing"
)

// Rules proved in Lean (list section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to them; they do not prove the code.

func seq(n, from int) List[int] {
	items := make([]int, n)
	for i := range items {
		items[i] = from + i
	}
	return FromSlice(items)
}

func TestRulesConsHeadTailLength(t *testing.T) {
	for n := 0; n <= 6; n++ {
		l := seq(n, 0)
		c := Cons(99, l)
		if Head(c) != 99 || !EqualsCmp(Tail(c), l) || Length(c) != n+1 {
			t.Fatalf("cons on a list of %d", n)
		}
		if IsEmpty(l) != (Length(l) == 0) {
			t.Fatalf("empty and length disagree at %d", n)
		}
		if n > 0 && !EqualsCmp(Cons(Head(l), Tail(l)), l) {
			t.Fatalf("head in front of tail is not the list at %d", n)
		}
	}
}

func TestRulesMapAppendReverseFold(t *testing.T) {
	f := func(x int) int { return x + 1 }
	g := func(x int) int { return x * 3 }
	say := func(acc string, x int) string { return acc + strconv.Itoa(x) + "," }
	for a := 0; a <= 4; a++ {
		for b := 0; b <= 4; b++ {
			x, y := seq(a, 0), seq(b, 10)
			if !EqualsCmp(Map(Map(x, f), g), Map(x, func(v int) int { return g(f(v)) })) || Length(Map(x, f)) != a {
				t.Fatal("map laws")
			}
			if Length(Append(x, y)) != a+b || !reflect.DeepEqual(ToSlice(Append(x, y)), append(ToSlice(x), ToSlice(y)...)) {
				t.Fatal("append keeps both lists whole and adds the lengths")
			}
			for c := 0; c <= 3; c++ {
				z := seq(c, 20)
				if !EqualsCmp(Append(Append(x, y), z), Append(x, Append(y, z))) {
					t.Fatal("append is not associative")
				}
			}
			if !EqualsCmp(Reverse(Reverse(x)), x) || !EqualsCmp(Reverse(Append(x, y)), Append(Reverse(y), Reverse(x))) {
				t.Fatal("reverse laws")
			}
			if Fold(Append(x, y), "", say) != Fold(y, Fold(x, "", say), say) { // list_fold_of_append
				t.Fatal("fold of an append")
			}
			if Fold(x, 0, func(n int, _ int) int { return n + 1 }) != a { // list_length_is_a_fold
				t.Fatal("length is not a fold that counts")
			}
		}
	}
	if !EqualsCmp(Append(seq(3, 0), Nil[int]()), seq(3, 0)) || !EqualsCmp(Append(Nil[int](), seq(3, 0)), seq(3, 0)) {
		t.Fatal("appending the empty list changed the list")
	}
}

func TestRulesEquals(t *testing.T) {
	if EqualsCmp(seq(2, 0), seq(3, 0)) || EqualsCmp(seq(3, 0), seq(2, 0)) {
		t.Fatal("lists of different lengths compared equal")
	}
	nan := Of(1.0, math.NaN())
	if !EqualsCmp(nan, Of(1.0, math.NaN())) { // a list equals itself, NaN included
		t.Fatal("a list holding NaN is not equal to itself")
	}
	if Equals(nan, nan, func(a, b float64) bool { return a == b }) { // the caller's own comparison is used as given
		t.Fatal("a caller's == was not used as given")
	}
}
