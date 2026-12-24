// Added 24 Dec 2026: what the copy did with private fields, with a slice that holds itself and with a
// pointer into the struct it stands in (BUGS.md, rows 696 to 698). Each test failed before.
package clone

import (
	"reflect"
	"testing"
	"time"
	"unsafe"
)

type account struct {
	Name   string
	limit  int
	tags   []string
	opened time.Time
	raw    unsafe.Pointer
}

func someAccount() account {
	n := 1
	return account{"x", 7, []string{"a"}, time.Date(2026, 12, 24, 0, 0, 0, 0, time.UTC), unsafe.Pointer(&n)}
}

func TestPrivateFieldsAreCopiedHoweverTheStructIsReached(t *testing.T) {
	a := someAccount()
	for name, got := range map[string]account{
		"by value":      Clone(a).(account),
		"by pointer":    *Clone(&a).(*account),
		"in a map":      Clone(map[string]account{"k": a}).(map[string]account)["k"],
		"in a slice":    Clone([]account{a}).([]account)[0],
		"in an any":     Clone([]any{a}).([]any)[0].(account),
		"in a struct":   Clone(struct{ A account }{a}).(struct{ A account }).A,
		"in an array":   Clone([1]account{a}).([1]account)[0],
		"in a map, any": Clone(map[string]any{"k": a}).(map[string]any)["k"].(account),
	} {
		if !reflect.DeepEqual(got, a) {
			t.Errorf("%s: %+v, want %+v", name, got, a)
		}
	}
}

func TestPrivateFieldsAreNotShared(t *testing.T) {
	a := someAccount()
	byPointer, byValue := Clone(&a).(*account), Clone(a).(account)
	a.tags[0] = "changed"
	if byPointer.tags[0] != "a" || byValue.tags[0] != "a" {
		t.Errorf("a change to the original shows in the clone: %v %v", byPointer.tags, byValue.tags)
	}
}

func TestSliceThatHoldsItself(t *testing.T) {
	s := []any{1, nil}
	s[1] = s
	c := Clone(s).([]any)
	in := c[1].([]any)
	if &in[0] != &c[0] || &c[0] == &s[0] || c[0] != 1 {
		t.Errorf("want a new slice that holds itself")
	}
}

func TestPointerIntoItsOwnStruct(t *testing.T) {
	type counter struct {
		First int
		P     *int
	}
	s := &counter{First: 1}
	s.P = &s.First
	c := Clone(s).(*counter)
	s.First = 2
	if c.First != 1 || *c.P != 1 {
		t.Errorf("got %d and %d, want 1 and 1", c.First, *c.P)
	}
}

func TestTypesAndLocationsAreGivenAsTheyAre(t *testing.T) {
	type field struct {
		T    reflect.Type
		In   *time.Location
		kept reflect.Type
	}
	f := field{reflect.TypeOf(1), time.Local, reflect.TypeOf("")}
	if c := Clone(f).(field); c != f {
		t.Errorf("got %v, want %v: both are compared by address", c, f)
	}
}
