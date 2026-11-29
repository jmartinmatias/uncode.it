// Added 29 Nov 2026: the initial context, a reset, a failed move and a snapshot shared the maps
// inside the context with the live one (see deepcopy.go). Each test fails on the old code.
package statemachine

import "testing"

type cx = map[string]int

func counter(entry func(*cx)) *Machine[string, string, cx] {
	return New(Config[string, string, cx]{
		Initial: "a",
		States: map[string]StateConfig[string, string, cx]{
			"a": {On: map[string]Transition[string, string, cx]{
				"inc":  {Target: "a", Action: func(c *cx) { (*c)["n"]++ }},
				"boom": {Target: "b", Action: func(c *cx) { (*c)["n"] = 99 }},
			}},
			"b": {Entry: entry},
		},
		Context: cx{"n": 0},
	})
}

func TestResetGoesBackToTheInitialContext(t *testing.T) {
	given := cx{"n": 0}
	m := New(Config[string, string, cx]{
		Initial: "a",
		States:  map[string]StateConfig[string, string, cx]{"a": {On: map[string]Transition[string, string, cx]{"inc": {Target: "a", Action: func(c *cx) { (*c)["n"]++ }}}}},
		Context: given,
	})
	m.Send("inc")
	m.Send("inc")
	if given["n"] != 0 {
		t.Errorf("the context given in the configuration is not changed by the machine: n=%d", given["n"])
	}
	m.Reset()
	if n := m.Context()["n"]; n != 0 {
		t.Fatalf("after reset the context is the initial one: n=%d", n)
	}
}

func TestAFailedMovePutsTheContextBack(t *testing.T) {
	m := counter(func(*cx) { panic("entry fails") })
	m.Send("inc")
	if _, err := m.Send("boom"); err == nil {
		t.Fatal("the move fails")
	}
	if n := m.Context()["n"]; n != 1 || m.State() != "a" {
		t.Fatalf("a move happens whole or not at all: state %s, n=%d", m.State(), n)
	}
}

func TestASnapshotIsACopy(t *testing.T) {
	m := counter(nil)
	snap := m.Snapshot()
	m.Send("inc")
	if snap.Context["n"] != 0 {
		t.Fatalf("a snapshot taken before the move still says n=0, says %d", snap.Context["n"])
	}
}

func TestDeepCopyOfNestedValues(t *testing.T) {
	type inner struct{ L []int }
	type outer struct {
		M map[string]*inner
		A any
	}
	v := outer{M: map[string]*inner{"k": {L: []int{1}}}, A: []string{"x"}}
	c := deepCopy(v)
	c.M["k"].L[0] = 9
	c.A.([]string)[0] = "y"
	if v.M["k"].L[0] != 1 || v.A.([]string)[0] != "x" {
		t.Fatalf("nothing is shared: %v %v", v.M["k"].L, v.A)
	}
}
