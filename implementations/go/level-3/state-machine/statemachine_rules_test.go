package statemachine

import (
	"reflect"
	"testing"
	"time"
)

// Rules proved in Lean (state-machine section of proofs/lean/Uncode/Level3.lean), about a
// model. These tests hold this code to them; they do not prove the code.

type doorCtx struct {
	N     int
	Ready bool
	Log   string
}

func door() Config[string, string, doorCtx] {
	return Config[string, string, doorCtx]{
		Initial: "closed",
		States: map[string]StateConfig[string, string, doorCtx]{
			"closed": {
				Exit: func(c *doorCtx) { c.Log += "exit closed;" },
				On: map[string]Transition[string, string, doorCtx]{
					"OPEN": {Target: "open", Guard: func(c doorCtx) bool { return c.Ready }, Action: func(c *doorCtx) { c.N++; c.Log += "action;" }},
					"ARM":  {Target: "closed", Action: func(c *doorCtx) { c.Ready = true }},
					"LOST": {Target: "nowhere"},
				},
			},
			"open":   {Entry: func(c *doorCtx) { c.Log += "enter open;" }, On: map[string]Transition[string, string, doorCtx]{"CLOSE": {Target: "closed"}}},
			"sealed": {},
		},
	}
}

func TestRulesCanAgreesWithSendAndRefusedChangesNothing(t *testing.T) {
	for _, prep := range [][]string{{}, {"ARM"}, {"ARM", "OPEN"}} {
		for _, e := range []string{"OPEN", "ARM", "LOST", "CLOSE", "nope"} {
			m := New(door())
			for _, p := range prep {
				m.Send(p)
			}
			before := m.Snapshot()
			can := m.Can(e)
			_, err := m.Send(e)
			if can != (err == nil) { // machine_can_agrees_with_send
				t.Fatalf("after %v, event %s: can %v, send error %v", prep, e, can, err)
			}
			if err != nil && !reflect.DeepEqual(m.Snapshot(), before) { // machine_refused_changes_nothing
				t.Fatalf("after %v, refused %s changed the machine", prep, e)
			}
		}
	}
}

func TestRulesStaysInDefinedStatesAndOrderOfEffects(t *testing.T) {
	m := New(door())
	known := map[string]bool{"closed": true, "open": true, "sealed": true}
	for _, e := range []string{"LOST", "ARM", "OPEN", "CLOSE", "OPEN", "LOST"} {
		m.Send(e)
		if !known[m.State()] { // machine_stays_in_known_states
			t.Fatalf("the machine went to %q", m.State())
		}
	}
	n := New(door())
	n.Send("ARM")
	n.Send("OPEN")
	if c := n.Context(); c.Log != "exit closed;exit closed;action;enter open;" || c.N != 1 { // exit, action, entry
		t.Fatalf("effects ran as %q", c.Log)
	}
}

func TestRulesFinalStateNoticesAndResume(t *testing.T) {
	sealed := NewFromSnapshot(door(), Snapshot[string, doorCtx]{State: "sealed"})
	before := sealed.Snapshot()
	for _, e := range []string{"OPEN", "ARM", "CLOSE", "LOST"} {
		sealed.Send(e)
	}
	if !reflect.DeepEqual(sealed.Snapshot(), before) { // machine_no_way_out_is_final
		t.Fatal("a state with no way out was left")
	}
	m := New(door())
	notices := []TransitionInfo[string, string]{}
	m.OnTransition(func(i TransitionInfo[string, string]) { notices = append(notices, i) })
	accepted := []string{}
	for _, e := range []string{"OPEN", "ARM", "LOST", "OPEN", "OPEN", "CLOSE", "nope"} {
		if _, err := m.Send(e); err == nil {
			accepted = append(accepted, e)
		}
	}
	want := []TransitionInfo[string, string]{{"closed", "closed", "ARM"}, {"closed", "open", "OPEN"}, {"open", "closed", "CLOSE"}}
	if !reflect.DeepEqual(notices, want) || len(accepted) != len(notices) { // machine_every_notice_is_a_move
		t.Fatalf("notices %v for accepted %v", notices, accepted)
	}
	events := []string{"ARM", "OPEN", "CLOSE", "ARM", "OPEN"}
	whole, first := New(door()), New(door())
	for _, e := range events {
		whole.Send(e)
	}
	for _, e := range events[:2] {
		first.Send(e)
	}
	resumed := NewFromSnapshot(door(), first.Snapshot())
	for _, e := range events[2:] {
		resumed.Send(e)
	}
	if !reflect.DeepEqual(resumed.Snapshot(), whole.Snapshot()) { // machine_run_can_be_resumed
		t.Fatal("a resumed machine ended somewhere else")
	}
}

// machine_whole_move_or_none, machine_a_failed_effect_changes_nothing
func TestRulesAMoveHappensWholeOrNotAtAll(t *testing.T) {
	m := New(Config[string, string, int]{Initial: "a", States: map[string]StateConfig[string, string, int]{
		"a": {Exit: func(c *int) { *c = 99 }, On: map[string]Transition[string, string, int]{
			"GO": {Target: "b", Action: func(*int) { panic("boom") }},
			"IN": {Target: "c"},
			"G":  {Target: "b", Guard: func(int) bool { panic("bad guard") }},
		}},
		"b": {},
		"c": {Entry: func(*int) { panic("no entry") }},
	}})
	seen := 0
	m.OnTransition(func(TransitionInfo[string, string]) { seen++ })
	for _, e := range []string{"GO", "IN", "G"} {
		if m.Can("G") {
			t.Fatal("a guard that panics let the event through")
		}
		if _, err := m.Send(e); err != ErrEffectFailed {
			t.Fatalf("%s: %v", e, err)
		}
	}
	done := make(chan Snapshot[string, int], 1)
	go func() { done <- m.Snapshot() }()
	select {
	case s := <-done:
		if s.State != "a" || s.Context != 0 || seen != 0 {
			t.Fatalf("the machine was not put back: %+v, %d notices", s, seen)
		}
	case <-time.After(2 * time.Second):
		t.Fatal("the machine is locked after a failed effect")
	}
}
