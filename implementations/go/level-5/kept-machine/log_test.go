package keptmachine

// A kept machine under a rule that names its log (specs/level-3/gate/SPEC.md, "A rule names its log
// (25 Dec 2026)"), as the Python kept machine has it in test_kept_machine_log.py.

import (
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

func TestAMachineAsksUnderTheNameOfItsLogAndDoesNotMoveInALogOfAnother(t *testing.T) {
	named := func(name string) gate.Rules {
		return gate.Rules{"steps": {Askers: map[string]string{asker: publicA}, Stamped: true, Log: name}}
	}
	machine := func(p string, rules gate.Rules) *Machine {
		m, err := New(p, rules, asker, "run", askConfig(), "steps", secretA)
		if err != nil {
			t.Fatal(err)
		}
		return m
	}
	ours, theirs := named("payments-2026"), named("payments-2027")
	p := fresh(t)
	m := machine(p, ours)
	if !send(t, m, "PROPOSE", "") || !send(t, m, "NEXT", "") {
		t.Fatal("an event was refused")
	}
	asks := 0
	for _, link := range logOf(t, p) {
		if d := link.Entry.(map[string]any)["detail"].(map[string]any); d["kind"] == "request" {
			if asks++; d["stamp"] != gate.RuleStamp(ours["steps"]) {
				t.Errorf("event %d does not carry the stamp of its rule", asks)
			}
		}
	}
	if v := keeper.Audit(p, ours); asks != 2 || !v.Ok {
		t.Fatalf("%d requests, audit %+v", asks, v)
	}
	// the same log in the place of a log of another name: the machine there does not move
	if v := keeper.Audit(p, theirs); v != (keeper.Verdict{Ok: false, At: 0, Reason: "rule does not match its stamp"}) {
		t.Errorf("under another name: %+v", v)
	}
	before := len(logOf(t, p))
	if _, accepted, _, err := machine(p, theirs).Send("PROPOSE", nil, ""); err == nil || accepted {
		t.Errorf("an event was taken: accepted %v, err %v", accepted, err)
	}
	if got := len(logOf(t, p)); got != before {
		t.Errorf("%d records, want %d", got, before)
	}
}
