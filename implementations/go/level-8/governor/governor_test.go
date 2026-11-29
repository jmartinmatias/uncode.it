package governor

import (
	"context"
	"fmt"
	"sync"
	"testing"
)

// --- Mock Ecosystem ---

type mockEcosystem struct {
	name  string
	prims []Primitive
	err   error
}

func (m *mockEcosystem) Primitives(_ context.Context) ([]Primitive, error) {
	if m.err != nil {
		return nil, m.err
	}
	return m.prims, nil
}

func (m *mockEcosystem) Name() string { return m.name }

func newMockEco(name string, prims ...Primitive) *mockEcosystem {
	return &mockEcosystem{name: name, prims: prims}
}

func samplePrims() []Primitive {
	return []Primitive{
		{Name: "identity", Level: 0, Lang: "go", Score: 5.0, UsageCount: 100, Ecosystem: "alpha"},
		{Name: "pipe", Level: 1, Lang: "go", Score: 4.5, UsageCount: 80, Ecosystem: "alpha"},
		{Name: "validator", Level: 2, Lang: "go", Score: 4.0, UsageCount: 50, Ecosystem: "alpha"},
	}
}

func minScorePolicy() Policy {
	return Policy{Name: "quality-gate", Kind: PolicyMinScore, Threshold: 4.2, Enabled: true}
}

// --- Tests ---

func TestNew(t *testing.T) {
	g := New()
	s := g.Status()
	if s.Ecosystems != 0 {
		t.Errorf("ecosystems = %d, want 0", s.Ecosystems)
	}
	if s.Policies != 0 {
		t.Errorf("policies = %d, want 0", s.Policies)
	}
}

func TestNew_WithOptions(t *testing.T) {
	g := New(WithAutoEnforce(true), WithMaxActions(10))
	if !g.autoEnforce {
		t.Error("expected autoEnforce true")
	}
	if g.maxActions != 10 {
		t.Errorf("maxActions = %d, want 10", g.maxActions)
	}
}

func TestAddEcosystem(t *testing.T) {
	g := New()
	err := g.AddEcosystem(newMockEco("alpha", samplePrims()...))
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if g.Status().Ecosystems != 1 {
		t.Errorf("ecosystems = %d, want 1", g.Status().Ecosystems)
	}
}

func TestAddEcosystem_Nil(t *testing.T) {
	g := New()
	if err := g.AddEcosystem(nil); err == nil {
		t.Error("expected error for nil")
	}
}

func TestAddEcosystem_EmptyName(t *testing.T) {
	g := New()
	if err := g.AddEcosystem(&mockEcosystem{name: ""}); err == nil {
		t.Error("expected error for empty name")
	}
}

func TestRemoveEcosystem(t *testing.T) {
	g := New()
	g.AddEcosystem(newMockEco("alpha"))

	if !g.RemoveEcosystem("alpha") {
		t.Error("expected true")
	}
	if g.RemoveEcosystem("alpha") {
		t.Error("expected false for already-removed")
	}
}

func TestAddPolicy(t *testing.T) {
	g := New()
	err := g.AddPolicy(minScorePolicy())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if g.Status().Policies != 1 {
		t.Errorf("policies = %d, want 1", g.Status().Policies)
	}
}

func TestAddPolicy_EmptyName(t *testing.T) {
	g := New()
	if err := g.AddPolicy(Policy{Kind: PolicyMinScore}); err == nil {
		t.Error("expected error for empty name")
	}
}

func TestRemovePolicy(t *testing.T) {
	g := New()
	g.AddPolicy(minScorePolicy())

	if !g.RemovePolicy("quality-gate") {
		t.Error("expected true")
	}
	if g.RemovePolicy("quality-gate") {
		t.Error("expected false for already-removed")
	}
}

func TestPolicies(t *testing.T) {
	g := New()
	g.AddPolicy(minScorePolicy())
	g.AddPolicy(Policy{Name: "usage", Kind: PolicyMinUsage, Threshold: 10, Enabled: true})

	pols := g.Policies()
	if len(pols) != 2 {
		t.Errorf("policies = %d, want 2", len(pols))
	}
}

func TestAudit_Success(t *testing.T) {
	g := New()
	g.AddEcosystem(newMockEco("alpha", samplePrims()...))
	g.AddPolicy(minScorePolicy())

	res, err := g.Audit(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if res == nil {
		t.Fatal("expected result")
	}
	if res.Total != 3 {
		t.Errorf("total = %d, want 3", res.Total)
	}
	if res.AuditedAt.IsZero() {
		t.Error("expected non-zero AuditedAt")
	}
}

func TestAudit_DetectsViolations(t *testing.T) {
	g := New()
	g.AddEcosystem(newMockEco("alpha", samplePrims()...))
	g.AddPolicy(minScorePolicy()) // threshold 4.2; validator has 4.0

	res, _ := g.Audit(context.Background())

	if len(res.Violations) == 0 {
		t.Error("expected violations")
	}

	found := false
	for _, v := range res.Violations {
		if v.Primitive == "validator" {
			found = true
		}
	}
	if !found {
		t.Error("expected violation for validator")
	}
}

func TestAudit_NoEcosystems(t *testing.T) {
	g := New()
	_, err := g.Audit(context.Background())
	if err == nil {
		t.Error("expected error with no ecosystems")
	}
}

func TestAudit_CancelledContext(t *testing.T) {
	g := New()
	g.AddEcosystem(newMockEco("alpha", samplePrims()...))

	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	_, err := g.Audit(ctx)
	if err == nil {
		t.Error("expected error for cancelled context")
	}
}

func TestAudit_EcosystemError(t *testing.T) {
	g := New()
	g.AddEcosystem(&mockEcosystem{name: "broken", err: fmt.Errorf("offline")})

	_, err := g.Audit(context.Background())
	if err == nil {
		t.Error("expected error when all ecosystems fail")
	}
}

func TestAudit_AutoEnforce(t *testing.T) {
	g := New(WithAutoEnforce(true))
	g.AddEcosystem(newMockEco("alpha", samplePrims()...))
	g.AddPolicy(minScorePolicy())

	res, _ := g.Audit(context.Background())
	if len(res.Actions) == 0 {
		t.Error("expected actions with autoEnforce")
	}
}

func TestAudit_NoAutoEnforce(t *testing.T) {
	g := New(WithAutoEnforce(false))
	g.AddEcosystem(newMockEco("alpha", samplePrims()...))
	g.AddPolicy(minScorePolicy())

	res, _ := g.Audit(context.Background())
	if len(res.Actions) != 0 {
		t.Errorf("actions = %d, want 0 without autoEnforce", len(res.Actions))
	}
}

func TestAudit_MinUsagePolicy(t *testing.T) {
	prims := []Primitive{
		{Name: "unused", Level: 0, Lang: "go", Score: 5.0, UsageCount: 2},
	}
	g := New()
	g.AddEcosystem(newMockEco("alpha", prims...))
	g.AddPolicy(Policy{Name: "min-usage", Kind: PolicyMinUsage, Threshold: 10, Enabled: true})

	res, _ := g.Audit(context.Background())
	if len(res.Violations) == 0 {
		t.Error("expected usage violation")
	}
}

func TestAudit_MaxLevelPolicy(t *testing.T) {
	prims := []Primitive{
		{Name: "high", Level: 5, Lang: "go", Score: 5.0, UsageCount: 100},
	}
	g := New()
	g.AddEcosystem(newMockEco("alpha", prims...))
	g.AddPolicy(Policy{Name: "max-level", Kind: PolicyMaxLevel, Threshold: 3, Enabled: true})

	res, _ := g.Audit(context.Background())
	if len(res.Violations) == 0 {
		t.Error("expected level violation")
	}
}

func TestAudit_DisabledPolicy(t *testing.T) {
	g := New()
	g.AddEcosystem(newMockEco("alpha", samplePrims()...))
	g.AddPolicy(Policy{Name: "disabled", Kind: PolicyMinScore, Threshold: 10.0, Enabled: false})

	res, _ := g.Audit(context.Background())
	if len(res.Violations) != 0 {
		t.Errorf("violations = %d, want 0 for disabled policy", len(res.Violations))
	}
}

func TestAudit_Compliant(t *testing.T) {
	prims := []Primitive{
		{Name: "good", Level: 0, Lang: "go", Score: 5.0, UsageCount: 100},
	}
	g := New()
	g.AddEcosystem(newMockEco("alpha", prims...))
	g.AddPolicy(minScorePolicy())

	res, _ := g.Audit(context.Background())
	if res.Compliant != 1 {
		t.Errorf("compliant = %d, want 1", res.Compliant)
	}
}

func TestApprove(t *testing.T) {
	g := New()
	a := g.Approve("identity", "alpha", "manual review passed")
	if a.Kind != ActionApprove {
		t.Errorf("kind = %s, want approve", a.Kind)
	}
	if a.Primitive != "identity" {
		t.Errorf("primitive = %s, want identity", a.Primitive)
	}
}

func TestPromote(t *testing.T) {
	g := New()
	a := g.Promote("pipe", "alpha", "high quality")
	if a.Kind != ActionPromote {
		t.Errorf("kind = %s, want promote", a.Kind)
	}
}

func TestAudits(t *testing.T) {
	g := New()
	g.AddEcosystem(newMockEco("alpha", samplePrims()...))

	g.Audit(context.Background())
	g.Audit(context.Background())

	if len(g.Audits()) != 2 {
		t.Errorf("audits = %d, want 2", len(g.Audits()))
	}
}

func TestEvents(t *testing.T) {
	g := New()

	var mu sync.Mutex
	var events []Event
	g.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	g.AddEcosystem(newMockEco("alpha", samplePrims()...))
	g.AddPolicy(minScorePolicy())
	g.Audit(context.Background())

	mu.Lock()
	defer mu.Unlock()

	if len(events) == 0 {
		t.Error("expected events")
	}

	foundCompleted := false
	for _, e := range events {
		if e.Type == "audit:completed" {
			foundCompleted = true
		}
	}
	if !foundCompleted {
		t.Error("expected audit:completed event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	g := New()

	var mu sync.Mutex
	count := 0
	unsub := g.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	g.AddEcosystem(newMockEco("a"))
	unsub()
	g.AddEcosystem(newMockEco("b"))

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}

func TestStatus(t *testing.T) {
	g := New()
	g.AddEcosystem(newMockEco("alpha", samplePrims()...))
	g.AddPolicy(minScorePolicy())
	g.Audit(context.Background())

	s := g.Status()
	if s.Ecosystems != 1 {
		t.Errorf("ecosystems = %d, want 1", s.Ecosystems)
	}
	if s.Policies != 1 {
		t.Errorf("policies = %d, want 1", s.Policies)
	}
	if s.TotalAudits != 1 {
		t.Errorf("audits = %d, want 1", s.TotalAudits)
	}
}

// --- Found while writing the governor's cascade rules (29 Nov 2026) ---

type chainEco struct{ prims []Primitive }

func (e *chainEco) Primitives(context.Context) ([]Primitive, error) { return e.prims, nil }
func (e *chainEco) Name() string                                    { return "chain" }

func TestACascadeGoesThreeStepsByDefault(t *testing.T) {
	e := &chainEco{}
	for k := 0; k < 6; k++ {
		p := Primitive{Name: fmt.Sprintf("p%d", k)}
		if k > 0 {
			p.ComposesFrom = []string{fmt.Sprintf("p%d", k-1)}
		}
		e.prims = append(e.prims, p)
	}
	g := New()
	_ = g.AddEcosystem(e)
	got, err := g.Cascade(context.Background(), "p0")
	if err != nil {
		t.Fatal(err)
	}
	if len(got) != 3 || got[2] != (Affected{Name: "p3", Distance: 3}) {
		t.Fatalf("cascade %v", got)
	}
	if _, err := g.Cascade(context.Background(), "nope"); err == nil {
		t.Fatal("an unknown primitive gave a cascade")
	}
}
