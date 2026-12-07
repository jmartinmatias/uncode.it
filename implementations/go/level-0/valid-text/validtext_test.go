package validtext

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"strings"
	"testing"
	"unicode/utf8"
)

// The pieces random texts are made of: whole characters of every length, their edges, and bytes
// and sequences that are not UTF-8 (a byte that starts nothing, a sequence cut short, one longer
// than it need be, a surrogate written as three bytes, a number above 10FFFF).
var pieces = []string{"A", "z", "\x00", "\x7f", "\u0080", "\u07ff", "\u0800", "é", "中", "\ud7ff", "\ue000", "\ufffd", "\uffff",
	"\U00010000", "\U0001F600", "\U0010ffff",
	"\x80", "\xbf", "\xc0", "\xc1", "\xc2", "\xe0", "\xe2\x82", "\xf0\x9f\x98", "\xf0", "\xf5", "\xff", "\xfe",
	"\xc0\x80", "\xe0\x80\x80", "\xed\xa0\x80", "\xed\xbf\xbf", "\xf4\x90\x80\x80", "\xf8\x88\x80\x80\x80"}

func texts(n int) []string {
	rng := rand.New(rand.NewSource(20261207))
	out := make([]string, n)
	for i := range out {
		var b strings.Builder
		for j := rng.Intn(9); j > 0; j-- {
			b.WriteString(pieces[rng.Intn(len(pieces))])
		}
		out[i] = b.String()
	}
	return out
}

// S1
func TestValid(t *testing.T) {
	for _, s := range []string{"", "a", "pay 😀", "\ufffd", "\ud7ff\ue000", "\U00010000\U0010ffff", "\x00"} {
		if !Valid(s) {
			t.Errorf("Valid(%q) = false", s)
		}
	}
	for _, s := range []string{"\xff", "a\x80", "\xc0\x80", "\xe2\x82", "\xed\xa0\x80", "\xf4\x90\x80\x80", "caf\xe9"} {
		if Valid(s) {
			t.Errorf("Valid(%q) = true", s)
		}
	}
}

// S2
func TestRepaired(t *testing.T) {
	cases := []struct{ in, want string }{
		{"", ""}, {"a", "a"}, {"pay 😀 \ufffd", "pay 😀 \ufffd"},
		{"\xff", "\ufffd"}, {"caf\xe9", "caf\ufffd"}, {"a\x80b", "a\ufffdb"},
		{"\xe2\x82", "\ufffd\ufffd"},           // a sequence cut short: one U+FFFD for each byte
		{"\xed\xa0\x80", "\ufffd\ufffd\ufffd"}, // a surrogate written as three bytes
		{"\xc0\x80", "\ufffd\ufffd"}, {"\xf0\x9f\x98\x80\xf0\x9f\x98", "😀\ufffd\ufffd\ufffd"},
	}
	for _, c := range cases {
		if got := Repaired(c.in); got != c.want {
			t.Errorf("Repaired(%q) = %q, want %q", c.in, got, c.want)
		}
	}
}

// Repaired is what Go's JSON writer stores, and what comes back when that is read.
func TestRepairedIsWhatJSONStores(t *testing.T) {
	for _, s := range texts(3000) {
		raw, err := json.Marshal(s)
		if err != nil {
			t.Fatal(err)
		}
		var back string
		if err := json.Unmarshal(raw, &back); err != nil {
			t.Fatal(err)
		}
		if back != Repaired(s) {
			t.Fatalf("%q: stored and read back as %q, repaired is %q", s, back, Repaired(s))
		}
	}
}

// Go's JSON reader has repaired a lone surrogate, and joined a pair, before any code sees it.
func TestALoneSurrogateFromJSONIsAlreadyRepaired(t *testing.T) {
	for in, want := range map[string]string{`"a\ud800"`: "a\ufffd", `"\udc00\ud800"`: "\ufffd\ufffd", `"\ud83d\ude00"`: "😀",
		`"\ud800\ud83d\ude00"`: "\ufffd😀"} {
		var s string
		if err := json.Unmarshal([]byte(in), &s); err != nil {
			t.Fatal(err)
		}
		if s != want || !Valid(s) || Repaired(s) != s {
			t.Errorf("%s read as %q, want %q", in, s, want)
		}
	}
}

// S3: the rules proved in Lean on code points, here on bytes.
func TestRules(t *testing.T) {
	all := texts(4000)
	seen := map[string]string{}
	invalid := 0
	for i, s := range all {
		r := Repaired(s)
		if !Valid(r) { // valid_text_repaired_is_valid
			t.Fatalf("Repaired(%q) is not valid", s)
		}
		if Valid(s) != (r == s) { // valid_text_valid_iff_unchanged
			t.Fatalf("%q: valid %v, unchanged %v", s, Valid(s), r == s)
		}
		if Repaired(r) != r { // valid_text_repaired_twice
			t.Fatalf("%q: repaired twice differs", s)
		}
		if utf8.RuneCountInString(r) != utf8.RuneCountInString(s) { // one character for each character or stray byte
			t.Fatalf("%q: repair changed the count", s)
		}
		if Valid(s) {
			if old, ok := seen[string([]byte(s))]; ok && old != s { // valid_text_same_bytes_same_text
				t.Fatalf("two valid texts with the same bytes")
			}
			seen[s] = s
		} else {
			invalid++
			if r == s || !bytes.Contains([]byte(r), []byte("\ufffd")) { // valid_text_invalid_has_a_twin
				t.Fatalf("%q: no twin", s)
			}
		}
		if i > 0 { // valid_text_valid_append: in bytes one way only, and that way always
			if Valid(all[i-1]) && Valid(s) && !Valid(all[i-1]+s) {
				t.Fatalf("two valid texts side by side are not valid")
			}
		}
	}
	if invalid < 1000 || invalid > 3900 {
		t.Fatalf("%d of %d texts are not valid: the generator is off", invalid, len(all))
	}
	// valid_text_repair_collides
	if Repaired("\xff") != Repaired("\xfe") {
		t.Fatal("two stray bytes do not repair alike")
	}
	// valid_text_repair_is_not_piecewise: a character cut in two
	if Repaired("\xf0\x9f"+"\x98\x80") == Repaired("\xf0\x9f")+Repaired("\x98\x80") {
		t.Fatal("repair of pieces is repair of the whole")
	}
}

// S4
func TestValidValue(t *testing.T) {
	good := []any{nil, 1.5, true, "a", []any{}, map[string]any{"k": []any{"a", []any{"b", map[string]any{"c": "😀"}}}, "n": 1},
		[]string{"\xff"}, struct{ S string }{"\xff"}}
	for _, v := range good {
		if !ValidValue(v) {
			t.Errorf("ValidValue(%v) = false", v)
		}
	}
	bad := []any{"\xff", []any{"a", []any{"\xff"}}, map[string]any{"k": map[string]any{"x\xff": 1}},
		map[string]any{"k": map[string]any{"x": "\xff"}}}
	for _, v := range bad {
		if ValidValue(v) {
			t.Errorf("ValidValue(%q) = true", v)
		}
	}
}

func nested(depth int, leaf any) any {
	v := leaf
	for i := 0; i < depth; i++ {
		v = []any{v}
	}
	return v
}

func nestedObjects(depth int, leaf any) any {
	v := leaf
	for i := 0; i < depth; i++ {
		v = map[string]any{"k": v}
	}
	return v
}

// S7. Until 7 Dec 2026 this test said that text 1001 levels down was not looked at and the value
// taken as valid (valid_text_value_limit_can_miss), and that a value that holds itself ended as
// valid. Both are now refused: nothing that is not valid is accepted because it lies deep.
func TestWithinTheLimitTheCheckIsExact(t *testing.T) { // valid_text_value_checked_exact_within
	if MaxDepth != 200 {
		t.Fatalf("MaxDepth is %d", MaxDepth)
	}
	for _, nest := range []func(int, any) any{nested, nestedObjects} {
		for _, depth := range []int{0, 1, MaxDepth - 1, MaxDepth} {
			if TooDeep(nest(depth, "a"), MaxDepth) || !ValidValue(nest(depth, "a")) || !ValidValue(nest(depth, 1)) {
				t.Errorf("a valid value %d deep was refused", depth)
			}
			if ValidValue(nest(depth, "\xff")) {
				t.Errorf("text %d levels down was not looked at", depth)
			}
		}
	}
	if ValidValue(nested(MaxDepth-1, map[string]any{"k\xff": 1})) {
		t.Error("a key at the very bottom was not looked at")
	}
}

func TestBeyondTheLimitTheValueIsRefused(t *testing.T) { // valid_text_value_too_deep_refused, valid_text_value_checked_cannot_miss
	for _, nest := range []func(int, any) any{nested, nestedObjects} {
		for _, depth := range []int{MaxDepth + 1, MaxDepth + 2, 1001, 100_000} {
			for _, leaf := range []any{"a", "\xff", 1, nil} {
				if !TooDeep(nest(depth, leaf), MaxDepth) || ValidValue(nest(depth, leaf)) {
					t.Errorf("a value %d deep with %q at the bottom was taken", depth, leaf)
				}
			}
		}
	}
	if !TooDeep(nested(MaxDepth, []any{}), MaxDepth) || TooDeep(nested(MaxDepth-1, []any{}), MaxDepth) {
		t.Error("an empty list does not count as a level")
	}
	if !TooDeep([]any{"\xff", nested(MaxDepth+1, "a")}, MaxDepth) || !TooDeep([]any{nested(MaxDepth+1, "a"), "\xff"}, MaxDepth) {
		t.Error("too deep must not depend on what else the value holds")
	}
	loop := []any{"a", nil}
	loop[1] = loop
	held := map[string]any{"a": 1}
	held["self"] = held
	if !TooDeep(loop, MaxDepth) || ValidValue(loop) || !TooDeep(held, MaxDepth) || ValidValue(held) {
		t.Error("a value that holds itself was not too deep")
	}
}

func TestTheLimitCanBeGiven(t *testing.T) {
	l := func(items ...any) any { return items }
	if TooDeep("a", 0) || !TooDeep(l(), 0) || TooDeep(l(l()), 2) || !TooDeep(l(l(l())), 2) {
		t.Error("TooDeep with a limit of the caller's own")
	}
	if TooDeep(l(1, l(2, l(3)), map[string]any{"k": l(4)}), 3) || !TooDeep(l(1, l(2, l(3)), map[string]any{"k": l(l(4))}), 3) {
		t.Error("TooDeep takes the deepest branch")
	}
	if !ValidValueWithin(l(l("a")), 2) || ValidValueWithin(l(l(l("a"))), 2) || ValidValueWithin(l(l("\xff")), 2) {
		t.Error("ValidValueWithin")
	}
}

func TestAValueThatIsWideOrSharedDoesNotTakeLong(t *testing.T) {
	var v, bad, deep any = []any{"a"}, []any{"\xff"}, "a"
	for i := 0; i < 60; i++ { // 2 to the 60 paths to the bottom, and 61 lists
		v, bad = []any{v, v}, []any{bad, bad}
	}
	for i := 0; i < MaxDepth+1; i++ {
		deep = []any{deep, deep}
	}
	if TooDeep(v, MaxDepth) || !ValidValue(v) || ValidValue(bad) || !TooDeep(deep, MaxDepth) || ValidValue(deep) {
		t.Error("a list used twice at every level")
	}
	// a list reached first near the top and then again deeper down is counted at its deepest
	shared := nested(MaxDepth-3, "a")
	l := func(items ...any) any { return items }
	if TooDeep(l(shared, l(l(shared))), MaxDepth) || !TooDeep(l(shared, l(l(l(l(shared))))), MaxDepth) || !TooDeep(l(l(l(l(l(shared)))), shared), MaxDepth) {
		t.Error("a shared list is counted at its deepest")
	}
	// two lists that begin at the same place in memory are two lists
	long := []any{"a", "\xff"}
	if ValidValue([]any{long[:1], long}) || ValidValue([]any{long, long[:1]}) || !ValidValue([]any{long[:1], long[:1]}) {
		t.Error("a list and a longer one that begins at the same place")
	}
	wide := make([]any, 200_000)
	if !ValidValue(wide) || ValidValue(append(wide, "\xff")) {
		t.Error("a wide list")
	}
}
