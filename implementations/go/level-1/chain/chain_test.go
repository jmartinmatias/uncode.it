package chain

import (
	"math"
	"testing"
)

func must(t *testing.T, entries ...any) []Link {
	t.Helper()
	c, err := Build(entries)
	if err != nil {
		t.Fatalf("build: %v", err)
	}
	return c
}

var lists = [][]any{{}, {1}, {3, 1, 2}, {math.NaN(), 1.0}, {[]any{1, 2}, []any{}}, {"a", "\U0001F600"},
	{0, math.Copysign(0, -1)}, {map[string]any{"who": "agent", "did": "refund"}, nil, true}}

func tamper(c []Link, i int, entry any) []Link {
	out := append([]Link{}, c...)
	out[i].Entry = entry
	return out
}

func TestEmptyChain(t *testing.T) {
	if !Verify(Empty()) || Head(Empty()) != Genesis || len(Genesis) != 64 {
		t.Fatal("the empty chain must verify and its head must be genesis")
	}
}

func TestSharedVectors(t *testing.T) {
	cases := []struct {
		entries []any
		want    string
	}{
		{[]any{"a"}, "3352a73659d1372837b988390ded252fb31954a696aba8c549089d9886c49300"},
		{[]any{1, "a", nil}, "483eb17c65f7d8c4f77c73c1cc9cde32b670a0cb49be980182b8ad8922c8fdc2"},
		{[]any{map[string]any{"who": "agent", "did": "refund", "amount": 12.5}, map[string]any{"who": "ana", "did": "approve"}}, "dce5a30d7df8649e2012f0c7fe5d6d6e392980bf80caecde2dee9ca26b19d599"},
	}
	for _, c := range cases {
		if got := Head(must(t, c.entries...)); got != c.want {
			t.Errorf("head = %s, want %s", got, c.want)
		}
	}
}

func TestBuiltChainsVerify(t *testing.T) {
	for _, xs := range lists {
		c := must(t, xs...)
		if !Verify(c) || len(Entries(c)) != len(xs) || Head(must(t, Entries(c)...)) != Head(c) {
			t.Errorf("chain of %v does not verify or loses entries", xs)
		}
	}
}

func TestAppendDoesNotChangeItsInput(t *testing.T) {
	a := must(t, 1, 2)
	headBefore := Head(a)
	b, _ := Append(a, 3)
	c, _ := Append(a, 4)
	if len(a) != 2 || len(b) != 3 || Head(a) != headBefore || !Verify(a) || !Verify(b) || !Verify(c) || b[2].Entry != 3 {
		t.Fatal("append changed the chain it was given")
	}
}

func TestTamperingIsDetected(t *testing.T) {
	for _, xs := range lists {
		c := must(t, xs...)
		for i := range c {
			if got := FirstBroken(tamper(c, i, "changed")); got != i {
				t.Errorf("tamper at %d of %v: first broken = %d", i, xs, got)
			}
		}
	}
}

func TestSameContentIsNotTampering(t *testing.T) {
	c := must(t, 1, map[string]any{"a": 1, "b": 2})
	if !Verify(tamper(tamper(c, 0, 1.0), 1, map[string]any{"b": 2, "a": 1})) {
		t.Fatal("1.0 for 1 and reordered keys are the same content")
	}
}

func TestRemovedOrSwappedLinks(t *testing.T) {
	c := must(t, "a", "b", "c")
	if FirstBroken([]Link{c[0], c[2]}) != 1 || FirstBroken([]Link{c[1], c[0], c[2]}) != 0 || Verify(c[1:]) {
		t.Fatal("a removed or swapped link was not detected")
	}
}

func TestCutTailNeedsTheHead(t *testing.T) {
	c := must(t, "a", "b", "c")
	if !Verify(c[:2]) || Head(c[:2]) == Head(c) {
		t.Fatal("a cut tail verifies; only the head shows it")
	}
}

func TestForgedSeal(t *testing.T) {
	c := must(t, "a", "b")
	seal, _ := SealOf(Genesis, "A")
	if FirstBroken([]Link{{Entry: "A", Prev: Genesis, Seal: seal}, c[1]}) != 1 {
		t.Fatal("a forged seal must break the next link")
	}
}

func TestOrderMatters(t *testing.T) {
	seen := map[string]bool{}
	for _, xs := range [][]any{{"a", "b"}, {"b", "a"}, {"a"}, {"a", "b", "b"}, {}} {
		seen[Head(must(t, xs...))] = true
	}
	if len(seen) != 5 {
		t.Fatalf("expected 5 different heads, got %d", len(seen))
	}
}

func TestAFunctionCannotBeLogged(t *testing.T) {
	if _, err := Append(Empty(), func() {}); err == nil {
		t.Fatal("a function has no hash, so it cannot be logged")
	}
	if Verify([]Link{{Entry: func() {}, Prev: Genesis, Seal: "x"}}) {
		t.Fatal("a link holding a function must not verify")
	}
}

// 25 Dec 2026: the keeper works out the first record of a file itself, and it can be megabytes.
func TestLinksTheCallerHasCheckedAreNotHashedAgain(t *testing.T) {
	c := must(t, "a", "b", "c", "d")
	for known := range 5 {
		if FirstBroken(c, known) != -1 {
			t.Fatal(known)
		}
		for at := range c {
			want := -1
			if at >= known {
				want = at
			}
			if got := FirstBroken(tamper(c, at, "x"), known); got != want {
				t.Fatalf("known %d, changed %d: %d", known, at, got)
			}
		}
	}
	if FirstBroken([]Link{c[0], c[1], c[3]}, 2) != 2 {
		t.Fatal("the link after them must still follow them")
	}
}
