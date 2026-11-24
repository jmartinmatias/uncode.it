package lens

import (
	"reflect"
	"testing"
)

// Rules proved in Lean (lens section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to them; they do not prove the code.

type point struct{ X, Y int }
type box struct {
	Name string
	P    point
}

var (
	xOf = NewLens(func(p point) int { return p.X }, func(p point, v int) point { p.X = v; return p })
	pOf = NewLens(func(b box) point { return b.P }, func(b box, p point) box { b.P = p; return b })
)

func TestRulesTheThreeLawsAndModify(t *testing.T) {
	deep := Compose(pOf, xOf)
	w := box{Name: "n", P: point{1, 2}}
	if Get(deep, Set(deep, w, 9)) != 9 { // read back what was set
		t.Fatal("get after set")
	}
	if Set(deep, w, Get(deep, w)) != w { // setting what is there changes nothing
		t.Fatal("set of what is there")
	}
	if Set(deep, Set(deep, w, 7), 9) != Set(deep, w, 9) { // the second set wins
		t.Fatal("set twice")
	}
	f := func(v int) int { return v + 1 }
	g := func(v int) int { return v * 10 }
	if Get(deep, Modify(deep, w, f)) != f(Get(deep, w)) || Modify(deep, w, func(v int) int { return v }) != w {
		t.Fatal("modify reads back, identity changes nothing")
	}
	if Modify(deep, Modify(deep, w, f), g) != Modify(deep, w, func(v int) int { return g(f(v)) }) {
		t.Fatal("two modifies are one")
	}
	after := Set(deep, w, 99)
	if after.Name != "n" || after.P.Y != 2 || w.P.X != 1 { // the others, and the original, untouched
		t.Fatalf("set touched something else: %+v, original %+v", after, w)
	}
}

func TestRulesMapLensLawsAndPath(t *testing.T) {
	w := map[string]any{"x": 1, "in": map[string]any{"a": 3, "b": 4}}
	for _, l := range []MapLens{Prop("x"), Path("in.a"), Prop("in").Compose(Prop("a"))} {
		if l.Get(l.Set(9, w)) != 9 {
			t.Fatal("get after set")
		}
		if !reflect.DeepEqual(l.Set(l.Get(w), w), w) {
			t.Fatal("set of what is there")
		}
		if !reflect.DeepEqual(l.Set(9, l.Set(7, w)), l.Set(9, w)) {
			t.Fatal("set twice")
		}
	}
	after := Path("in.a").Set(99, w)
	if after["x"] != 1 || after["in"].(map[string]any)["b"] != 4 || w["in"].(map[string]any)["a"] != 3 {
		t.Fatalf("set touched something else: %v, original %v", after, w)
	}
}

func TestRulesPositionInsideAndOutsideTheList(t *testing.T) {
	arr := []any{10, 20, 30}
	for i := 0; i < 3; i++ {
		out := Index(i).Set(99, arr)
		if Index(i).Get(out) != 99 || len(out) != 3 {
			t.Fatalf("position %d", i)
		}
		for j := range out {
			if j != i && out[j] != arr[j] {
				t.Fatalf("position %d changed position %d", i, j)
			}
		}
	}
	for _, i := range []int{3, 5, -1} { // outside: nothing changes, nothing reads back
		out := Index(i).Set(9, arr)
		if !reflect.DeepEqual(out, arr) || Index(i).Get(out) != nil {
			t.Fatalf("outside position %d: %v", i, out)
		}
	}
}
