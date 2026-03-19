package philosopher

import (
	"context"
	"fmt"
	"sync"
	"testing"
)

// --- Mock StructureSource ---

type mockSource struct {
	name        string
	assumptions []Assumption
	err         error
}

func (m *mockSource) Assumptions(_ context.Context) ([]Assumption, error) {
	if m.err != nil {
		return nil, m.err
	}
	return m.assumptions, nil
}

func (m *mockSource) Name() string { return m.name }

func newMockSource(name string, assumptions ...Assumption) *mockSource {
	return &mockSource{name: name, assumptions: assumptions}
}

func sampleAssumptions() []Assumption {
	return []Assumption{
		{Name: "single-inheritance", Domain: "oop", Description: "Classes inherit from one parent", Confidence: 0.6, DependsOn: nil},
		{Name: "mutable-state", Domain: "core", Description: "State is mutable by default", Confidence: 0.4, DependsOn: []string{"single-inheritance"}},
		{Name: "null-reference", Domain: "core", Description: "Null is a valid reference", Confidence: 0.3, DependsOn: []string{"mutable-state"}},
		{Name: "synchronous-io", Domain: "io", Description: "IO is synchronous", Confidence: 0.7, DependsOn: nil},
	}
}

// --- Tests ---

func TestNew(t *testing.T) {
	p := New()
	st := p.Status()
	if st.Sources != 0 {
		t.Errorf("sources = %d, want 0", st.Sources)
	}
	if st.TotalInquiries != 0 {
		t.Errorf("inquiries = %d, want 0", st.TotalInquiries)
	}
}

func TestNew_WithOptions(t *testing.T) {
	p := New(
		WithMinImpact(0.5),
		WithMaxProposals(5),
		WithMinFeasibility(0.6),
	)
	if p.minImpact != 0.5 {
		t.Errorf("minImpact = %f, want 0.5", p.minImpact)
	}
	if p.maxProposals != 5 {
		t.Errorf("maxProposals = %d, want 5", p.maxProposals)
	}
	if p.minFeasibility != 0.6 {
		t.Errorf("minFeasibility = %f, want 0.6", p.minFeasibility)
	}
}

func TestAddSource(t *testing.T) {
	p := New()
	err := p.AddSource(newMockSource("alpha", sampleAssumptions()...))
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if p.Status().Sources != 1 {
		t.Errorf("sources = %d, want 1", p.Status().Sources)
	}
}

func TestAddSource_Nil(t *testing.T) {
	p := New()
	err := p.AddSource(nil)
	if err == nil {
		t.Error("expected error for nil source")
	}
}

func TestAddSource_EmptyName(t *testing.T) {
	p := New()
	err := p.AddSource(&mockSource{name: ""})
	if err == nil {
		t.Error("expected error for empty name")
	}
}

func TestRemoveSource(t *testing.T) {
	p := New()
	p.AddSource(newMockSource("alpha"))

	if !p.RemoveSource("alpha") {
		t.Error("expected true for existing source")
	}
	if p.RemoveSource("alpha") {
		t.Error("expected false for already-removed")
	}
	if p.Status().Sources != 0 {
		t.Error("expected 0 sources")
	}
}

func TestInquire_Success(t *testing.T) {
	p := New(WithMinImpact(0.1), WithMinFeasibility(0.1))
	p.AddSource(newMockSource("alpha", sampleAssumptions()...))

	res, err := p.Inquire(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if res == nil {
		t.Fatal("expected result")
	}
	if res.InquiredAt.IsZero() {
		t.Error("expected non-zero InquiredAt")
	}
}

func TestInquire_NoSources(t *testing.T) {
	p := New()
	_, err := p.Inquire(context.Background())
	if err == nil {
		t.Error("expected error with no sources")
	}
}

func TestInquire_CancelledContext(t *testing.T) {
	p := New()
	p.AddSource(newMockSource("alpha", sampleAssumptions()...))

	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	_, err := p.Inquire(ctx)
	if err == nil {
		t.Error("expected error for cancelled context")
	}
}

func TestInquire_SourceError(t *testing.T) {
	p := New()
	p.AddSource(&mockSource{name: "broken", err: fmt.Errorf("offline")})

	_, err := p.Inquire(context.Background())
	if err == nil {
		t.Error("expected error when all sources fail")
	}
}

func TestInquire_PartialFailure(t *testing.T) {
	p := New(WithMinImpact(0.1), WithMinFeasibility(0.1))
	p.AddSource(newMockSource("good", sampleAssumptions()...))
	p.AddSource(&mockSource{name: "broken", err: fmt.Errorf("fail")})

	res, err := p.Inquire(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if res == nil {
		t.Fatal("expected result")
	}
}

func TestInquire_ChallengesLowConfidence(t *testing.T) {
	p := New(WithMinImpact(0.1))
	p.AddSource(newMockSource("alpha", sampleAssumptions()...))

	res, err := p.Inquire(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(res.Challenges) == 0 {
		t.Error("expected challenges for low-confidence assumptions")
	}

	// null-reference has confidence 0.3 and depends on mutable-state,
	// so it should be challenged.
	found := false
	for _, ch := range res.Challenges {
		if ch.Assumption == "null-reference" {
			found = true
		}
	}
	if !found {
		t.Error("expected challenge for null-reference")
	}
}

func TestInquire_ChallengesWithDependents(t *testing.T) {
	p := New(WithMinImpact(0.1))
	p.AddSource(newMockSource("alpha", sampleAssumptions()...))

	res, _ := p.Inquire(context.Background())

	// single-inheritance has a dependent (mutable-state), so its
	// challenge should list affected assumptions.
	for _, ch := range res.Challenges {
		if ch.Assumption == "single-inheritance" && len(ch.Affected) > 0 {
			return
		}
	}
	t.Error("expected single-inheritance challenge with affected dependents")
}

func TestInquire_GeneratesScenarios(t *testing.T) {
	p := New(WithMinImpact(0.1), WithMinFeasibility(0.1))
	p.AddSource(newMockSource("alpha", sampleAssumptions()...))

	res, _ := p.Inquire(context.Background())
	if len(res.Scenarios) == 0 {
		t.Error("expected scenarios")
	}
	for _, sc := range res.Scenarios {
		if len(sc.Removed) == 0 {
			t.Errorf("scenario %s has no removed assumptions", sc.Name)
		}
	}
}

func TestInquire_GeneratesProposals(t *testing.T) {
	p := New(WithMinImpact(0.1), WithMinFeasibility(0.1))
	p.AddSource(newMockSource("alpha", sampleAssumptions()...))

	res, _ := p.Inquire(context.Background())
	if len(res.Proposals) == 0 {
		t.Error("expected proposals")
	}
	for _, pr := range res.Proposals {
		if pr.Title == "" {
			t.Error("proposal should have a title")
		}
		if pr.Priority <= 0 {
			t.Errorf("proposal %s: priority = %f, want > 0", pr.Title, pr.Priority)
		}
	}
}

func TestInquire_MaxProposalsCap(t *testing.T) {
	p := New(WithMinImpact(0.01), WithMaxProposals(1), WithMinFeasibility(0.01))
	p.AddSource(newMockSource("alpha", sampleAssumptions()...))

	res, _ := p.Inquire(context.Background())
	if len(res.Proposals) > 1 {
		t.Errorf("proposals = %d, want <= 1", len(res.Proposals))
	}
}

func TestInquiries(t *testing.T) {
	p := New(WithMinImpact(0.1), WithMinFeasibility(0.1))
	p.AddSource(newMockSource("alpha", sampleAssumptions()...))

	p.Inquire(context.Background())
	p.Inquire(context.Background())

	inquiries := p.Inquiries()
	if len(inquiries) != 2 {
		t.Errorf("inquiries = %d, want 2", len(inquiries))
	}
}

func TestEvents(t *testing.T) {
	p := New(WithMinImpact(0.1), WithMinFeasibility(0.1))

	var mu sync.Mutex
	var events []Event
	p.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	p.AddSource(newMockSource("alpha", sampleAssumptions()...))
	p.Inquire(context.Background())

	mu.Lock()
	defer mu.Unlock()

	if len(events) == 0 {
		t.Error("expected events")
	}

	foundCompleted := false
	for _, e := range events {
		if e.Type == "inquire:completed" {
			foundCompleted = true
		}
	}
	if !foundCompleted {
		t.Error("expected inquire:completed event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	p := New()

	var mu sync.Mutex
	count := 0
	unsub := p.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	p.AddSource(newMockSource("a"))
	unsub()
	p.AddSource(newMockSource("b"))

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}

func TestStatus(t *testing.T) {
	p := New(WithMinImpact(0.1), WithMinFeasibility(0.1))
	p.AddSource(newMockSource("alpha", sampleAssumptions()...))
	p.Inquire(context.Background())

	st := p.Status()
	if st.Sources != 1 {
		t.Errorf("sources = %d, want 1", st.Sources)
	}
	if st.TotalInquiries != 1 {
		t.Errorf("inquiries = %d, want 1", st.TotalInquiries)
	}
	if st.TotalChallenges == 0 {
		t.Error("expected challenges > 0")
	}
}
