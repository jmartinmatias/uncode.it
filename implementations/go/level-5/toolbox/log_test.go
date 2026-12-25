package toolbox

// A toolbox under rules that name their log (specs/level-3/gate/SPEC.md, "A rule names its log
// (25 Dec 2026)"), as the Python toolbox has it in test_toolbox_log.py.

import (
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

func TestAToolboxAsksUnderTheNameOfItsLogAndRunsNothingInALogOfAnother(t *testing.T) {
	named := func(name string) gate.Rules {
		return gate.Rules{"signed": {Askers: map[string]string{asker: publicA}, Stamped: true, Log: name}, "plain": {Stamped: true, Log: name}}
	}
	ran := 0
	box := func(p string, rules gate.Rules) *Toolbox {
		run := func(args any) (any, error) { ran++; return args, nil }
		b, err := New(p, rules, asker, map[string]Tool{"a": {Fn: run, Rule: "signed"}, "b": {Fn: run, Rule: "plain"}}, secretA)
		if err != nil {
			t.Fatal(err)
		}
		return b
	}
	ours, theirs := named("payments-2026"), named("payments-2027")
	p := askLog(t)
	for tool, key := range map[string]string{"a": "x", "b": "y"} {
		if s, err := box(p, ours).Call(tool, n(1), key); err != nil || s.Status != gate.Done {
			t.Fatalf("%s: %v, status %s", tool, err, s.Status)
		}
	}
	asks := 0
	for _, link := range mustLoad(t, p) {
		entry := link.Entry.(map[string]any)
		if d := entry["detail"].(map[string]any); d["kind"] == "request" {
			asks++
			if d["stamp"] != gate.RuleStamp(ours[entry["rule"].(string)]) {
				t.Errorf("the request under %v does not carry the stamp of its rule", entry["rule"])
			}
		}
	}
	if v := keeper.Audit(p, ours); asks != 2 || !v.Ok || ran != 2 {
		t.Fatalf("%d requests, audit %+v, ran %d", asks, v, ran)
	}
	// the same log in the place of a log of another name: a toolbox there reads nothing it can trust
	if v := keeper.Audit(p, theirs); v != (keeper.Verdict{Ok: false, At: 0, Reason: "rule does not match its stamp"}) {
		t.Errorf("under another name: %+v", v)
	}
	before := len(mustLoad(t, p))
	if s, err := box(p, theirs).Call("a", n(2), "z"); err == nil {
		t.Errorf("a call was taken: status %s", s.Status)
	}
	if ran != 2 || len(mustLoad(t, p)) != before {
		t.Errorf("ran %d, %d records, want 2 and %d", ran, len(mustLoad(t, p)), before)
	}
}
