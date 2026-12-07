package hash

import (
	"errors"
	"math"
	"regexp"
	"testing"
)

func mustHash(t *testing.T, v any) string {
	t.Helper()
	h, err := Hash(v)
	if err != nil {
		t.Fatalf("Hash(%v): %v", v, err)
	}
	return h
}

func TestSharedVectors(t *testing.T) {
	vectors := []struct {
		name  string
		value any
		want  string
	}{
		{"nothing", nil, "1b16b1df538ba12dc3f97edbb85caa7050d46c148134290feba80f8236c83db9"},
		{"true", true, "e3b98a4da31a127d4bde6e43033f66ba274cab0eb7eb1c70ec41402bf6273dd8"},
		{"false", false, "252f10c83610ebca1a059c0bae8255eba2f95be4d1d7bcfa89d7248a82d9f111"},
		{"0", 0, "594cdd4d44336a3b3af1162fc497a9212f155694ba57f07e9ea518277c54e6c9"},
		{"1", 1, "612223e1497fdc9a85bfb92bfc9fb26c02cd58c3598d956d207386ea77ca1027"},
		{"-1", -1, "7eadebe40c38c0aa8e4932b8a83b2dbcc47dfc30ec4e8a3e50e5eeed4e149921"},
		{"1.0", 1.0, "612223e1497fdc9a85bfb92bfc9fb26c02cd58c3598d956d207386ea77ca1027"},
		{"-0.0", math.Copysign(0, -1), "594cdd4d44336a3b3af1162fc497a9212f155694ba57f07e9ea518277c54e6c9"},
		{"0.5", 0.5, "41c49501208f08286c5ccc26f6446c38ac83002cf6e984dfb13d97008ba9761f"},
		{"-2.5", -2.5, "9b8d474243120232ea589f07c8a547e81c843a3d46ff30c404511c1d9e126119"},
		{"nan", math.NaN(), "bbec6ee580df2035986c9efb13e0bb1cd3dd46781ba11dd2f86af29abf88ec38"},
		{"inf", math.Inf(1), "c5b0c71bd7997d9698ae1436cba567e54c7fd1a2be449fed468c7c83576589a8"},
		{"-inf", math.Inf(-1), "3a6f3154f0c7261706bf44ea4b21886822961425cdbb23e1f601492cc34f3be6"},
		{"2^53", int64(9007199254740992), "9178a7eb4d6185b311ac02e50d0f5c9bb0df22a319cede0a7223b1496b0a9a82"},
		{"1e300", 1e300, "d893d209719d8cb003b8c679220b12d30f000b9844ec3087d4e819a949684031"},
		{"empty text", "", "fb912574cecad54c6a0bc75b46172350b6374929d602d5fbcb4ca0ec831fd532"},
		{"a", "a", "e34d1fb77f49bbb61fc021a215de81cfc20d1bc08b902d51638e62ddd44e50eb"},
		{"e acute", "\u00e9", "0566c2f70ee0c7b722fdbd0dae5e0e79e0e84ab169d7956b688da7823e471650"},
		{"emoji", "\U0001F600", "81509bcc027debace3d85bf16263e065852bf1b58825c19c0a06e04a88d63a24"},
		{"empty list", []any{}, "0db2e8105005bd716261bab87ab0dafb638c42e4ff9c41bec5c39a735053dfc8"},
		{"mixed list", []any{1, "a", nil}, "1f5592de1caf1a767db39d3cd59ac007c377f86abd5671fc62aed1485a870e41"},
		{"empty object", map[string]any{}, "6ca6486412ffd97e14bd93d83faa44cc5b39ddf8a945875c3dc9192193db2bad"},
		{"object", map[string]any{"b": 1, "a": []any{true}}, "b723bf4f504f78728c9554c8de65acfd4a207e1245f04cde0f5ae5efa11dfec2"},
		{"nested", map[string]any{"k": []any{map[string]any{"x": 0.5}, []any{}}, "\U0001F600": "\uff61"}, "ae58d9582bfd88f9e0ebe68460b55a9db4a4511a39534f25986e6b627dae4d66"},
	}
	shape := regexp.MustCompile(`^[0-9a-f]{64}$`)
	for _, v := range vectors {
		got := mustHash(t, v.value)
		if got != v.want {
			t.Errorf("S6 %s: got %s, want %s", v.name, got, v.want)
		}
		if got != mustHash(t, v.value) {
			t.Errorf("S1 %s: not deterministic", v.name)
		}
		if !shape.MatchString(got) {
			t.Errorf("S3 %s: %q is not 64 lowercase hex characters", v.name, got)
		}
	}
}

func TestRespectsEquals(t *testing.T) {
	pairs := [][2]any{
		{1, 1.0}, {0, math.Copysign(0, -1)}, {math.NaN(), math.NaN()}, {int64(1) << 60, float64(int64(1) << 60)},
		{map[string]any{"a": 1, "b": 2}, map[string]any{"b": 2, "a": 1}}, {int8(7), uint64(7)},
	}
	for _, p := range pairs {
		if mustHash(t, p[0]) != mustHash(t, p[1]) {
			t.Errorf("S2: %v and %v hash differently", p[0], p[1])
		}
	}
}

func TestDifferentValuesDiffer(t *testing.T) {
	pairs := [][2]any{{true, 1}, {"1", 1}, {[]any{}, map[string]any{}}, {[]any{"ab"}, []any{"a", "b"}}, {nil, false}}
	for _, p := range pairs {
		if mustHash(t, p[0]) == mustHash(t, p[1]) {
			t.Errorf("%v and %v hash alike", p[0], p[1])
		}
	}
}

func TestAFunctionHasNoHash(t *testing.T) {
	if _, err := Hash(func() {}); err == nil {
		t.Error("S4: expected an error for a function")
	}
}

// Found by scripts/hash_diff.py (29 Nov 2026): Go hashed the raw bytes of text that is not valid
// UTF-8, and its JSON writer stores each such byte as U+FFFD, so a log holding such text (Latin-1,
// say) checked out until it was saved and read back, and then its first link was broken.
func TestTextThatIsNotUTF8IsHashedAsItIsStored(t *testing.T) {
	a, _ := Hash("caf\xe9")
	b, _ := Hash("caf\ufffd")
	if a != b {
		t.Fatal("an invalid byte must hash as U+FFFD, as Go's JSON writer stores it")
	}
	// keys are ordered by the text as stored; the same vector as Python and TypeScript
	got, _ := Hash(map[string]any{"\xff": 1, "\ue000": 2})
	if got != "ede0e06060ad27d2dddd736a6e168896af9b6211769a4d6b3d8ee0583cae3a85" {
		t.Fatalf("shared vector, got %s", got)
	}
}

// 30 Nov 2026: two keys that become the same text would be written as the same bytes twice.
func TestTwoKeysThatBecomeTheSameTextAreRefused(t *testing.T) {
	if _, err := Hash(map[string]any{"\xff": 1, "\xfe": 2}); err == nil {
		t.Fatal("two keys that are both U+FFFD once stored must be refused")
	}
	if _, err := Hash(map[string]any{"a\xff": 1, "a\ufffd": 2}); err == nil {
		t.Fatal("a key equal to another once stored must be refused")
	}
}

func nested(depth int, leaf any, objects bool) any {
	v := leaf
	for i := 0; i < depth; i++ {
		if objects {
			v = map[string]any{"k": v}
		} else {
			v = []any{v}
		}
	}
	return v
}

// 7 Dec 2026: a value nested deeper than 200 lists and objects is refused. There was no limit, and
// a value that holds itself ended the process with a stack overflow.
func TestAValueNestedUpToTheLimitHasAHash(t *testing.T) {
	// shared vectors: the same in Python and TypeScript
	for _, c := range []struct {
		v    any
		want string
	}{{nested(200, "a", false), "b2ed7a62a3d47f48570ff6dc5c5d731f1f9dbd31aa0956ba53b8da680e167e1b"},
		{nested(200, "a", true), "ee41e890d3f3595955b6183ae04b06d5c96dfb43a0174de07b6d7e3c086da22d"},
		{nested(199, []any{}, false), "691dcd5da5ba0394ba9cd31027d61e7d1d78ff280457c6b10a87b1233ceae73e"}} {
		if got, err := Hash(c.v); err != nil || got != c.want {
			t.Errorf("got %s, %v", got, err)
		}
	}
}

func TestAValueNestedDeeperThanTheLimitIsRefused(t *testing.T) {
	for _, depth := range []int{201, 202, 480, 600, 1001, 100_000} {
		for _, v := range []any{nested(depth, "a", false), nested(depth, "a", true), nested(depth, nil, false), nested(depth-1, []any{}, false)} {
			if _, err := Hash(v); !errors.Is(err, ErrTooDeep) {
				t.Errorf("depth %d: %v", depth, err)
			}
		}
	}
	if ErrTooDeep.Error() != "hash: a value nested deeper than 200 lists and objects has no canonical encoding" {
		t.Error(ErrTooDeep)
	}
}

func TestAValueThatHoldsItselfIsRefused(t *testing.T) {
	loop := []any{"a", nil}
	loop[1] = loop
	held := map[string]any{"a": 1}
	held["self"] = held
	for _, v := range []any{loop, held} {
		if _, err := Hash(v); !errors.Is(err, ErrTooDeep) {
			t.Errorf("%v", err)
		}
	}
}
