package emitter

import (
	"reflect"
	"testing"
)

// Rules proved in Lean (emitter section of proofs/lean/Uncode/Level2.lean), about a model.
// These tests hold this code to them; they do not prove the code.

func TestRulesOrderAndOtherEvents(t *testing.T) {
	e := NewEmitter()
	log := []string{}
	e.On("x", func(any) { log = append(log, "a") })
	e.On("y", func(any) { log = append(log, "other") })
	e.On("x", func(any) { log = append(log, "b") })
	e.On("x", func(any) { log = append(log, "c") })
	e.Emit("x", 1)
	e.Emit("nobody", 1)
	if !reflect.DeepEqual(log, []string{"a", "b", "c"}) || len(e.Listeners("x")) != 3 {
		t.Fatalf("called %v", log)
	}
}

func TestRulesOnce(t *testing.T) {
	e := NewEmitter()
	n := 0
	e.Once("x", func(any) {
		n++
		if n < 5 {
			e.Emit("x", 1) // an emit from inside must not call it again
		}
	})
	e.Emit("x", 1)
	e.Emit("x", 1)
	if n != 1 || len(e.Listeners("x")) != 0 {
		t.Fatalf("once ran %d times, %d left", n, len(e.Listeners("x")))
	}
	m := 0
	h := func(any) { m++ }
	e.Once("z", h)
	e.Off("z", h) // Off finds a handler registered with Once
	e.Emit("z", 1)
	if m != 0 {
		t.Fatalf("a once handler removed with Off still ran %d times", m)
	}
}

func TestRulesUnsubscribe(t *testing.T) {
	e := NewEmitter()
	log := []string{}
	off := e.On("x", func(any) { log = append(log, "gone") })
	e.On("x", func(any) { log = append(log, "stays") })
	off()
	off()
	e.Emit("x", 1)
	e.Emit("x", 1)
	if !reflect.DeepEqual(log, []string{"stays", "stays"}) {
		t.Fatalf("called %v", log)
	}
	e.Clear()
	e.Emit("x", 1)
	if len(log) != 2 {
		t.Fatal("a listener was called after Clear")
	}
}

func TestRulesAPanicDoesNotStopTheOthers(t *testing.T) {
	e := NewEmitter()
	ran := 0
	e.On("x", func(any) { panic("boom") })
	e.On("x", func(any) { ran++ })
	e.Emit("x", 1)
	if ran != 1 {
		t.Fatal("the second listener did not run")
	}
}

func TestRulesAnEventNamedStarIsToldOnce(t *testing.T) {
	e := NewEmitter()
	n := 0
	e.On("*", func(any) { n++ })
	e.Emit("*", 1)
	e.Emit("other", 1)
	if n != 2 {
		t.Fatalf("wildcard listener ran %d times for two emits", n)
	}
}
