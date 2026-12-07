package governor

// Added 7 Dec 2026, when the rest of the governor (rules, conflicts, audit, status) was written
// down, proved on a model in Lean (Level8.lean, `governor_*`) and compared in three languages.
// Until that day the Go governor had none of it, so each test fails on the code as it was.

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"sync"
	"testing"
)

func checkOK(Primitive) *RuleViolation { return nil }
func checkFails(Primitive) *RuleViolation {
	return &RuleViolation{Description: "no", Severity: SeverityWarning}
}

// heard collects the types of the events it is told to keep.
func heard(g *Governor, types ...string) *[]string {
	var mu sync.Mutex
	said := []string{}
	g.On(func(e Event) {
		for _, t := range types {
			if e.Type == t {
				mu.Lock()
				said = append(said, e.Type)
				mu.Unlock()
			}
		}
	})
	return &said
}

func statuses(g *Governor) string {
	var out []string
	for _, r := range g.Rules(false) {
		out = append(out, string(r.Status))
	}
	return strings.Join(out, ",")
}

func mustRule(t *testing.T) func(Rule, error) Rule {
	return func(r Rule, err error) Rule {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
		return r
	}
}

func TestADeprecatedRuleDoesNotEvolve(t *testing.T) {
	g := New()
	rule := mustRule(t)(g.AddRule("a", "d", checkFails))
	mustRule(t)(g.DeprecateRule(rule.ID))
	said := heard(g, "rule:evolved")
	if _, err := g.EvolveRule(rule.ID, checkFails, ""); !errors.Is(err, ErrRefused) {
		t.Fatalf("evolving a deprecated rule: %v", err)
	}
	s := g.Status()
	if s.RulesActive != 0 || s.RulesTotal != 1 || len(*said) != 0 {
		t.Fatalf("status %+v, heard %v", s, *said)
	}
	if r := g.AuditRules([]Primitive{{Name: "p"}}); len(r.Findings) != 0 || r.RulesChecked != 0 {
		t.Fatalf("an audit applied a deprecated rule: %+v", r)
	}
}

func TestASupersededRuleDoesNotEvolveAgain(t *testing.T) {
	g := New()
	first := mustRule(t)(g.AddRule("a", "d", checkOK))
	second := mustRule(t)(g.EvolveRule(first.ID, checkOK, ""))
	if _, err := g.EvolveRule(first.ID, checkOK, ""); !errors.Is(err, ErrRefused) {
		t.Fatalf("evolving a superseded rule: %v", err)
	}
	if active := g.Rules(true); len(active) != 1 || active[0].ID != second.ID || g.Status().RulesTotal != 2 {
		t.Fatalf("active %v", active)
	}
}

func TestOnlyAnActiveRuleIsDeprecated(t *testing.T) {
	g := New()
	first := mustRule(t)(g.AddRule("a", "d", checkOK))
	mustRule(t)(g.EvolveRule(first.ID, checkOK, ""))
	other := mustRule(t)(g.AddRule("b", "d", checkOK))
	mustRule(t)(g.DeprecateRule(other.ID))
	said := heard(g, "rule:deprecated")
	if _, err := g.DeprecateRule(first.ID); !errors.Is(err, ErrRefused) {
		t.Fatalf("deprecating a superseded rule: %v", err)
	}
	if _, err := g.DeprecateRule(other.ID); !errors.Is(err, ErrRefused) {
		t.Fatalf("deprecating twice: %v", err)
	}
	if _, err := g.DeprecateRule("rule-none"); !errors.Is(err, ErrNotFound) {
		t.Fatalf("deprecating an unknown rule: %v", err)
	}
	if statuses(g) != "superseded,active,deprecated" || len(*said) != 0 {
		t.Fatalf("statuses %s, heard %v", statuses(g), *said)
	}
}

func TestARuleHandedOutIsACopy(t *testing.T) {
	g := New()
	rule := mustRule(t)(g.AddRule("a", "d", checkFails))
	mustRule(t)(g.DeprecateRule(rule.ID))
	rule.Status = RuleActive
	list := g.Rules(false)
	list[0].Status = RuleActive
	if g.Status().RulesActive != 0 || len(g.AuditRules([]Primitive{{Name: "p"}}).Findings) != 0 {
		t.Fatal("a rule handed out was set back to active")
	}
}

func TestARuleNeedsANameAndACheck(t *testing.T) {
	g := New()
	if _, err := g.AddRule("a", "d", nil); !errors.Is(err, ErrRefused) {
		t.Fatalf("a rule with no check: %v", err)
	}
	if _, err := g.AddRule("  ", "d", checkOK); !errors.Is(err, ErrRefused) {
		t.Fatalf("a rule with a blank name: %v", err)
	}
	rule := mustRule(t)(g.AddRule("a", "d", checkOK))
	if _, err := g.EvolveRule(rule.ID, nil, ""); !errors.Is(err, ErrRefused) {
		t.Fatalf("evolving to no check: %v", err)
	}
	if statuses(g) != "active" {
		t.Fatalf("statuses %s", statuses(g))
	}
}

func TestEvolvingGivesANewIDAndTheNextVersion(t *testing.T) {
	g := New()
	said := heard(g, "rule:added", "rule:evolved")
	first := mustRule(t)(g.AddRule("a", "first", checkOK))
	second := mustRule(t)(g.EvolveRule(first.ID, checkOK, ""))
	third := mustRule(t)(g.EvolveRule(second.ID, checkOK, "third"))
	if first.ID == second.ID || second.ID == third.ID || first.ID == third.ID || !strings.HasPrefix(third.ID, "rule-") {
		t.Fatalf("ids %s %s %s", first.ID, second.ID, third.ID)
	}
	var got []string
	for _, r := range g.Rules(false) {
		got = append(got, fmt.Sprintf("%d %s %s %s", r.Version, r.Status, r.Name, r.Description))
	}
	want := "1 superseded a first|2 superseded a first|3 active a third"
	if strings.Join(got, "|") != want {
		t.Fatalf("rules %v", got)
	}
	if strings.Join(*said, ",") != "rule:added,rule:evolved,rule:evolved" {
		t.Fatalf("heard %v", *said)
	}
}

func TestConflictsAreRegisteredAndResolvedOnce(t *testing.T) {
	g := New()
	for _, bad := range []func() (Conflict, error){
		func() (Conflict, error) { return g.RegisterConflict([]string{"a", "a"}, "d", "") },
		func() (Conflict, error) { return g.RegisterConflict([]string{"a"}, "d", "") },
		func() (Conflict, error) { return g.RegisterConflict([]string{"a", "b"}, "  ", "") },
		func() (Conflict, error) { return g.RegisterConflict([]string{"a", "b"}, "d", "bogus") },
	} {
		if _, err := bad(); !errors.Is(err, ErrRefused) {
			t.Fatalf("a bad conflict was registered: %v", err)
		}
	}
	if g.Status().ConflictsTotal != 0 {
		t.Fatal("a refused conflict was kept")
	}
	said := heard(g, "conflict:registered", "conflict:resolved")
	c, err := g.RegisterConflict([]string{"a", "b"}, "d", "")
	if err != nil || c.Severity != ConflictMedium || c.Resolved || !strings.HasPrefix(c.ID, "conflict-") {
		t.Fatalf("conflict %+v %v", c, err)
	}
	if _, err := g.RegisterConflict([]string{"a", "c"}, "d", ConflictHigh); err != nil {
		t.Fatal(err)
	}
	if _, err := g.ResolveConflict(c.ID, " "); !errors.Is(err, ErrRefused) {
		t.Fatalf("a resolution with no words: %v", err)
	}
	if _, err := g.ResolveConflict("conflict-none", "x"); !errors.Is(err, ErrNotFound) {
		t.Fatalf("resolving an unknown conflict: %v", err)
	}
	done, err := g.ResolveConflict(c.ID, "first")
	if err != nil || !done.Resolved || done.Resolution != "first" {
		t.Fatalf("resolved %+v %v", done, err)
	}
	if _, err := g.ResolveConflict(c.ID, "second"); !errors.Is(err, ErrRefused) {
		t.Fatalf("resolving twice: %v", err)
	}
	if g.Conflicts(false)[0].Resolution != "first" || len(g.Conflicts(true)) != 1 {
		t.Fatalf("conflicts %+v", g.Conflicts(false))
	}
	if s := g.Status(); s.ConflictsTotal != 2 || s.ConflictsResolved != 1 {
		t.Fatalf("status %+v", s)
	}
	if strings.Join(*said, ",") != "conflict:registered,conflict:registered,conflict:resolved" {
		t.Fatalf("heard %v", *said)
	}
}

func TestACheckThatPanicsIsAFindingAndTheAuditGoesOn(t *testing.T) {
	g := New()
	bad := mustRule(t)(g.AddRule("boom", "d", func(Primitive) *RuleViolation { panic("broken check") }))
	mustRule(t)(g.AddRule("ok", "d", checkOK))
	r := g.AuditRules([]Primitive{{Name: "p"}, {Name: "q"}})
	if len(r.Findings) != 2 || r.Findings[0] != (RuleFinding{RuleID: bad.ID, Primitive: "p", Description: "the check failed: broken check", Severity: SeverityError}) ||
		r.Findings[1].Primitive != "q" || r.Passed != 2 || r.Failed != 2 || g.Status().AuditsRun != 1 {
		t.Fatalf("report %+v", r)
	}
}

func TestACheckThatGivesNoVerdictIsAFinding(t *testing.T) {
	g := New()
	mustRule(t)(g.AddRule("sev", "d", func(Primitive) *RuleViolation { return &RuleViolation{Description: "d", Severity: "loud"} }))
	mustRule(t)(g.AddRule("fails", "d", checkFails))
	said := heard(g, "audit:completed", "audit:finding")
	r := g.AuditRules([]Primitive{{Name: "p"}})
	if len(r.Findings) != 2 || r.Findings[0].Severity != SeverityError || r.Findings[0].Description != "the check gave no verdict" || r.Findings[1].Severity != SeverityWarning {
		t.Fatalf("report %+v", r)
	}
	if strings.Join(*said, ",") != "audit:completed,audit:finding,audit:finding" {
		t.Fatalf("heard %v", *said)
	}
}

func TestAnAuditAppliesTheActiveRulesOnlyAndItsCountsAddUp(t *testing.T) {
	g := New()
	a := mustRule(t)(g.AddRule("a", "d", checkFails))
	b := mustRule(t)(g.AddRule("b", "d", checkFails))
	c := mustRule(t)(g.AddRule("c", "d", func(p Primitive) *RuleViolation {
		if p.Name == "q" {
			return checkFails(p)
		}
		return nil
	}))
	mustRule(t)(g.EvolveRule(b.ID, checkOK, ""))
	mustRule(t)(g.DeprecateRule(a.ID))
	r := g.AuditRules([]Primitive{{Name: "p"}, {Name: "q"}})
	if len(r.Findings) != 1 || r.Findings[0].RuleID != c.ID || r.Findings[0].Primitive != "q" {
		t.Fatalf("findings %+v", r.Findings)
	}
	if r.RulesChecked != 2 || r.PrimitivesChecked != 2 || r.Passed != 3 || r.Failed != 1 || len(g.RuleAudits()) != 1 {
		t.Fatalf("report %+v", r)
	}
}

func TestStatusCountsAddUp(t *testing.T) {
	g := New()
	a := mustRule(t)(g.AddRule("a", "d", checkOK))
	b := mustRule(t)(g.AddRule("b", "d", checkOK))
	mustRule(t)(g.EvolveRule(a.ID, checkOK, ""))
	mustRule(t)(g.DeprecateRule(b.ID))
	c1, _ := g.RegisterConflict([]string{"a", "b"}, "d", "")
	_, _ = g.RegisterConflict([]string{"a", "c"}, "d", "")
	_, _ = g.ResolveConflict(c1.ID, "merged")
	_, _ = g.DeprecateRule(b.ID)
	_, _ = g.ResolveConflict(c1.ID, "again")
	_, _ = g.EvolveRule(a.ID, checkOK, "")
	g.AuditRules(nil)
	s := g.Status()
	if s.RulesActive != 1 || s.RulesTotal != 3 || s.ConflictsTotal != 2 || s.ConflictsResolved != 1 || s.AuditsRun != 1 {
		t.Fatalf("status %+v", s)
	}
	if len(g.Conflicts(true))+s.ConflictsResolved != s.ConflictsTotal {
		t.Fatal("resolved and unresolved do not make the total")
	}
}

func TestAChangeThatReachesSomethingIsACascade(t *testing.T) {
	g := New()
	_ = g.AddEcosystem(&chainEco{prims: []Primitive{{Name: "a"}, {Name: "b", ComposesFrom: []string{"a"}}}})
	said := heard(g, "cascade:detected")
	if got, err := g.Cascade(context.Background(), "b"); err != nil || len(got) != 0 {
		t.Fatalf("cascade %v %v", got, err)
	}
	if g.Status().CascadesDetected != 0 || len(*said) != 0 {
		t.Fatal("a change that reaches nothing was counted as a cascade")
	}
	if got, err := g.Cascade(context.Background(), "a"); err != nil || len(got) != 1 {
		t.Fatalf("cascade %v %v", got, err)
	}
	if g.Status().CascadesDetected != 1 || len(*said) != 1 {
		t.Fatalf("a cascade was not counted or announced: %d, %v", g.Status().CascadesDetected, *said)
	}
}

func TestRulesAndConflictsFromManyGoroutines(t *testing.T) {
	g := New()
	var wg sync.WaitGroup
	for i := 0; i < 20; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			r, err := g.AddRule("a", "d", checkFails)
			if err != nil {
				t.Error(err)
				return
			}
			_, _ = g.EvolveRule(r.ID, checkOK, "")
			_, _ = g.DeprecateRule(r.ID)
			c, _ := g.RegisterConflict([]string{"a", "b"}, "d", "")
			_, _ = g.ResolveConflict(c.ID, "x")
			g.AuditRules([]Primitive{{Name: "p"}})
			g.Status()
		}()
	}
	wg.Wait()
	s := g.Status()
	ids := map[string]bool{}
	for _, r := range g.Rules(false) {
		ids[r.ID] = true
	}
	if s.RulesTotal != 40 || len(ids) != 40 || s.RulesActive != 20 || s.ConflictsResolved != 20 || s.AuditsRun != 20 {
		t.Fatalf("status %+v, %d ids", s, len(ids))
	}
}
