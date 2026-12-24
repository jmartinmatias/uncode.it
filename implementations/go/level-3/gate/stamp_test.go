package gate

// Tests for the stamp of a rule on a request (specs/level-3/gate/SPEC.md, "A request names its
// rule (24 Dec 2026)"). The rules these follow are proved in Lean on a model
// (gate_wrong_stamp_is_refused, gate_stamped_log_is_refused_under_another_rule in
// proofs/lean/Uncode/Level3.lean); the code is tested against them here, as the Python gate is in
// test_gate_stamp.py.

import (
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
)

const s0, s1 = "2026-12-24T00:00:00Z", "2026-12-24T00:00:01Z"

func money() Rule { return Rule{Approval: true, Approvers: []string{ana}, Stamped: true} }

func stampRules() Rules { return Rules{"money": money(), "free": {}} }

// oneRecord is a log of one record with its seal right: only the rules can object.
func oneRecord(t *testing.T, rule string, detail map[string]any) []chain.Link {
	t.Helper()
	r, err := record.Make(asker, "pay", rule, s0, detail)
	if err != nil {
		t.Fatal(err)
	}
	log, err := record.Add(nil, r)
	if err != nil {
		t.Fatal(err)
	}
	return log
}

func TestStampOfAFixedRuleIsTheSameInEveryLanguage(t *testing.T) {
	fixed := Rule{Approval: true, Approvers: []string{"person:ana", "person:bo"}, Needs: 2, Check: true, Checkers: []string{"person:cy"},
		Keys: map[string]string{"person:ana": "aa", "person:bo": "bb"}, Askers: map[string]string{"agent:a": "cc"}, Stamped: true}
	if got := RuleStamp(fixed); got != "76603c5a0483ce189063299550e8455425a2ab7d1ea288bb6584d2783fa674ae" {
		t.Fatalf("stamp %s", got)
	}
}

func TestStampIsOfWhatTheGateReads(t *testing.T) {
	plain := money()
	same := Rule{Approval: true, Approvers: []string{ana}, Needs: 1, Checkers: []string{}, Keys: map[string]string{}, Stamped: true}
	if RuleStamp(plain) != RuleStamp(same) {
		t.Fatal("the same rule written two ways has two stamps")
	}
	others := []func(*Rule){
		func(r *Rule) { r.Needs = 2 }, func(r *Rule) { r.Approvers = []string{ana, bo} }, func(r *Rule) { r.Approval = false },
		func(r *Rule) { r.Check = true }, func(r *Rule) { r.Checkers = []string{ana} }, func(r *Rule) { r.Keys = map[string]string{ana: publicA} },
		func(r *Rule) { r.Askers = map[string]string{asker: publicA} }, func(r *Rule) { r.Stamped = false },
	}
	for i, change := range others {
		other := money()
		change(&other)
		if RuleStamp(other) == RuleStamp(plain) {
			t.Fatalf("change %d leaves the stamp as it was", i)
		}
	}
}

func TestRequestUnderAStampedRuleCarriesTheStamp(t *testing.T) {
	rules := stampRules()
	log, err := Request(rules, nil, asker, "pay", "money", s0, one)
	if err != nil {
		t.Fatal(err)
	}
	id := chain.Head(log)
	if detailOf(log[0])["stamp"] != RuleStamp(money()) || StampFor(rules, "money") != RuleStamp(money()) {
		t.Fatal("the request does not carry the stamp of its rule")
	}
	if log, err = Approve(rules, log, ana, id, s1); err != nil {
		t.Fatal(err)
	}
	if status, _ := Status(rules, log, id); status != Allowed || !Audit(rules, log).Ok {
		t.Fatalf("status %s, audit %v", status, Audit(rules, log))
	}
	free, err := Request(rules, nil, asker, "look", "free", s0, nil)
	if _, has := detailOf(free[0])["stamp"]; err != nil || has || StampFor(rules, "free") != "" || !Audit(rules, free).Ok {
		t.Fatal("a request under a rule without the flag carries a stamp")
	}
}

func TestTheSameLogIsRefusedUnderAChangedRule(t *testing.T) {
	log, err := Request(stampRules(), nil, asker, "pay", "money", s0, one)
	if err != nil {
		t.Fatal(err)
	}
	changes := []func(*Rule){
		func(r *Rule) { r.Approval = false }, func(r *Rule) { r.Approvers = []string{ana, asker} },
		func(r *Rule) { r.Needs = 2; r.Approvers = []string{ana, bo} }, func(r *Rule) { r.Check = true },
		func(r *Rule) { r.Keys = map[string]string{ana: publicA} }, func(r *Rule) { r.Stamped = false },
	}
	for i, change := range changes {
		other := money()
		change(&other)
		if got := Audit(Rules{"money": other, "free": {}}, log); got.Ok || got.At != 0 || got.Reason != "rule does not match its stamp" {
			t.Fatalf("change %d: %v", i, got)
		}
	}
	// a change to another rule leaves the log good
	if got := Audit(Rules{"money": money(), "free": {Approval: true}, "new": {}}, log); !got.Ok {
		t.Fatalf("another rule changed: %v", got)
	}
}

func TestRequestWithoutItsStampOrWithAnotherIsRefused(t *testing.T) {
	rules := stampRules()
	for _, c := range []struct {
		detail map[string]any
		reason string
	}{
		{map[string]any{"kind": "request", "data": nil}, "no rule stamp"},
		{map[string]any{"kind": "request", "data": nil, "stamp": chain.Head(nil)}, "rule does not match its stamp"},
		{map[string]any{"kind": "request", "data": nil, "stamp": 7}, "rule does not match its stamp"},
		{map[string]any{"kind": "request", "data": nil, "stamp": []any{"a"}}, "rule does not match its stamp"},
	} {
		if got := Audit(rules, oneRecord(t, "money", c.detail)); got.Ok || got.At != 0 || got.Reason != c.reason {
			t.Fatalf("%v: %v", c.detail, got)
		}
	}
	// a stamp is held to even under a rule that asks for none
	good := oneRecord(t, "free", map[string]any{"kind": "request", "data": nil, "stamp": RuleStamp(Rule{})})
	if !Audit(Rules{"free": {}}, good).Ok || Audit(Rules{"free": {Approval: true}}, good).Reason != "rule does not match its stamp" {
		t.Fatal("a stamp under a rule without the flag is not held to")
	}
}

func TestWithAskersTheAskerSignsTheStampToo(t *testing.T) {
	rule := money()
	rule.Askers, rule.Keys = map[string]string{asker: publicA}, map[string]string{ana: publicB}
	rules := Rules{"money": rule}
	stamp := StampFor(rules, "money")
	good := signed(t, RequestMessage(chain.Head(nil), asker, "pay", "money", s0, one, stamp), secretA)
	without := signed(t, RequestMessage(chain.Head(nil), asker, "pay", "money", s0, one), secretA)
	if _, err := Request(rules, nil, asker, "pay", "money", s0, one, without); err == nil || err.Error() != "gate: bad signature" {
		t.Fatalf("a signature that leaves the stamp out: %v", err)
	}
	log, err := Request(rules, nil, asker, "pay", "money", s0, one, good)
	if err != nil || !Audit(rules, log).Ok {
		t.Fatalf("a signature over the stamp: %v", err)
	}
	// whoever holds the log cannot move it to a changed rule by writing the new stamp in: the asker signed the old one
	other := rule
	other.Approvers = []string{ana, "person:eve"}
	changed := Rules{"money": other}
	if got := Audit(changed, log); got.Reason != "rule does not match its stamp" {
		t.Fatalf("the log under a changed rule: %v", got)
	}
	detail := map[string]any{}
	for k, v := range detailOf(log[0]) {
		detail[k] = v
	}
	detail["stamp"] = RuleStamp(other)
	if got := Audit(changed, oneRecord(t, "money", detail)); got.Ok || got.Reason != "bad signature" {
		t.Fatalf("the log restamped for the changed rule: %v", got)
	}
}

// Across a roll-over an open request keeps its stamp, and the new file alone is refused under a
// changed rule (24 Dec 2026).
func carriedLog(t *testing.T, rules Rules, change func(open []any)) []chain.Link {
	t.Helper()
	log := must(t)(Request(stampRules(), nil, asker, "pay", "money", s0, one))
	log = must(t)(Request(stampRules(), log, asker, "look", "free", s0, nil))
	state, err := CarryState(stampRules(), log)
	if err != nil {
		t.Fatal(err)
	}
	state["kind"] = "carry"
	if change != nil {
		change(state["open"].([]any))
	}
	return slip(t, nil, "keeper", "carry", "carry", s1, state)
}

func TestACarriedRequestKeepsTheStampOfItsRule(t *testing.T) {
	next := carriedLog(t, stampRules(), func(open []any) {
		if got := open[0].(map[string]any)["stamp"]; got != RuleStamp(money()) {
			t.Errorf("carried stamp %v", got)
		}
		if _, has := open[1].(map[string]any)["stamp"]; has {
			t.Error("a request under a rule without the flag carries a stamp")
		}
	})
	if c := Audit(stampRules(), next); c != clean {
		t.Fatalf("audit %+v", c)
	}
	rows, err := Requests(stampRules(), next)
	if err != nil || rows[0].Stamp != RuleStamp(money()) || rows[1].Stamp != "" {
		t.Errorf("requests %+v %v", rows, err)
	}
}

func TestTheNewFileAloneIsRefusedUnderAChangedRule(t *testing.T) {
	other := stampRules()
	other["money"] = Rule{Approval: true, Approvers: []string{ana, "person:eve"}, Stamped: true}
	row := func(open []any, i int) map[string]any { return open[i].(map[string]any) }
	cases := []struct {
		rules  Rules
		change func(open []any)
		reason string
	}{
		{other, nil, "rule does not match its stamp"},
		{stampRules(), func(open []any) { delete(row(open, 0), "stamp") }, "no rule stamp"},
		{stampRules(), func(open []any) { row(open, 0)["stamp"] = nil }, "carry record is not well formed"},
		{stampRules(), func(open []any) { row(open, 0)["stamp"] = 7.0 }, "rule does not match its stamp"},
		{stampRules(), func(open []any) { row(open, 1)["stamp"] = RuleStamp(money()) }, "rule does not match its stamp"},
	}
	for _, c := range cases {
		if got := Audit(c.rules, carriedLog(t, c.rules, c.change)); got.Ok || got.At != 0 || got.Reason != c.reason {
			t.Errorf("want %q, got %+v", c.reason, got)
		}
	}
}

// 24 Dec 2026, found by comparing the stamps of 400 odd rules in Python and TypeScript: a count
// above the largest whole number every language reads alike gave the rule two stamps.
func TestACountAboveTheLargestSafeWholeNumberIsRefused(t *testing.T) {
	for _, stamped := range []bool{true, false} {
		rules := Rules{"r": {Approval: true, Needs: 1 << 53, Stamped: stamped}}
		if got := why(Request(rules, nil, asker, "pay", "r", s0, nil)); got != "gate: rule is not well formed" {
			t.Errorf("stamped %v: %s", stamped, got)
		}
	}
	top := Rules{"r": {Approval: true, Needs: 1<<53 - 1}}
	if c := Audit(top, must(t)(Request(top, nil, asker, "pay", "r", s0, nil))); c != clean {
		t.Errorf("the largest count: %+v", c)
	}
}
