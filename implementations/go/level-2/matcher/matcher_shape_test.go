package matcher

import (
	"math"
	"testing"
)

// Shapes (added 24 Nov 2026): a pattern for a value made of parts. The rules are proved in
// Lean (matcher_shape_* and matcher_record_shape_* in Level2.lean), about a model.

func TestShapeLists(t *testing.T) {
	pair := Shape([]any{IsString(), IsInt()})
	if !pair([]any{"a", 1}) || pair([]any{"a", "b"}) || pair([]any{"a"}) || pair([]any{"a", 1, 2}) || pair("a1") || pair(nil) {
		t.Fatal("a list shape must fit a list of the same length whose items fit one by one")
	}
	if !Shape([]any{})([]any{}) || Shape([]any{})([]any{1}) {
		t.Fatal("the empty list shape fits only the empty list")
	}
	values := Shape([]any{1, "x", math.NaN()})
	if !values([]any{1, "x", math.NaN()}) || values([]any{1, "x", 0.0}) || values([]any{1, "y", math.NaN()}) || values([]any{1, "x"}) {
		t.Fatal("a shape of plain values must fit exactly that list")
	}
}

func TestShapeRecordsAndNesting(t *testing.T) {
	circle := Shape(map[string]any{"kind": "circle", "r": IsInt()})
	if !circle(map[string]any{"kind": "circle", "r": 2}) || !circle(map[string]any{"kind": "circle", "r": 2, "colour": "red"}) {
		t.Fatal("a record shape must fit when every named key fits, whatever else is there")
	}
	if circle(map[string]any{"kind": "square", "r": 2}) || circle(map[string]any{"kind": "circle"}) || circle(nil) || circle(5) {
		t.Fatal("a record shape fitted something it should not")
	}
	nested := Shape(map[string]any{"at": []any{IsInt(), IsInt()}, "owner": map[string]any{"name": IsString()}})
	if !nested(map[string]any{"at": []any{1, 2}, "owner": map[string]any{"name": "n", "age": 3}}) ||
		nested(map[string]any{"at": []any{1, "x"}, "owner": map[string]any{"name": "n"}}) ||
		nested(map[string]any{"at": []any{1, 2}, "owner": map[string]any{}}) {
		t.Fatal("shapes must nest")
	}
}

func TestShapeIsATestLikeAnyOther(t *testing.T) {
	m := Matcher().
		When(Shape(map[string]any{"kind": "circle", "r": IsInt()}), say("circle")).
		When(Shape(map[string]any{"kind": IsString()}), say("some shape")).
		When(Shape([]any{IsInt(), IsInt()}), say("point")).
		Otherwise(say("other"))
	cases := map[string]any{
		"circle":     map[string]any{"kind": "circle", "r": 1},
		"some shape": map[string]any{"kind": "square"},
		"point":      []any{1, 2},
		"other":      []any{1},
	}
	for want, v := range cases {
		if got := run(t, m, v); got != want {
			t.Fatalf("%v gave %v, want %v", v, got, want)
		}
	}
	whole := map[string]any{"kind": "circle", "r": 2}
	got := run(t, Matcher().When(Shape(map[string]any{"kind": "circle"}), func(v any) any { return v.(map[string]any)["r"].(int) * 2 }), whole)
	if got != 4 { // the handler gets the whole value
		t.Fatalf("handler got %v", got)
	}
}
