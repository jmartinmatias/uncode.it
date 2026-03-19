package synthesizer

import (
	"context"
	"fmt"
	"sync"
	"testing"
)

// --- Mock DomainSource ---

type mockSource struct {
	domain   string
	concepts []Concept
	err      error
}

func (m *mockSource) Concepts(_ context.Context) ([]Concept, error) {
	if m.err != nil {
		return nil, m.err
	}
	return m.concepts, nil
}

func (m *mockSource) Domain() string { return m.domain }

func newMockSource(domain string, concepts ...Concept) *mockSource {
	return &mockSource{domain: domain, concepts: concepts}
}

func mathConcepts() []Concept {
	return []Concept{
		{Name: "group", Domain: "math", Properties: map[string]string{"operation": "binary", "identity": "exists", "inverse": "exists"}, Relations: []string{"monoid", "ring"}, Depth: 2},
		{Name: "ring", Domain: "math", Properties: map[string]string{"operation": "binary", "identity": "exists", "distributive": "yes"}, Relations: []string{"group", "field"}, Depth: 3},
	}
}

func musicConcepts() []Concept {
	return []Concept{
		{Name: "chord", Domain: "music", Properties: map[string]string{"operation": "binary", "identity": "exists", "harmony": "yes"}, Relations: []string{"scale", "progression"}, Depth: 2},
		{Name: "scale", Domain: "music", Properties: map[string]string{"operation": "binary", "interval": "defined"}, Relations: []string{"chord", "mode"}, Depth: 3},
	}
}

// --- Tests ---

func TestNew(t *testing.T) {
	s := New()
	st := s.Status()
	if st.Domains != 0 {
		t.Errorf("domains = %d, want 0", st.Domains)
	}
	if st.TotalRuns != 0 {
		t.Errorf("runs = %d, want 0", st.TotalRuns)
	}
}

func TestNew_WithOptions(t *testing.T) {
	s := New(
		WithMinStrength(0.5),
		WithMaxAbstractions(10),
		WithMinNovelty(0.4),
	)
	if s.minStrength != 0.5 {
		t.Errorf("minStrength = %f, want 0.5", s.minStrength)
	}
	if s.maxAbstractions != 10 {
		t.Errorf("maxAbstractions = %d, want 10", s.maxAbstractions)
	}
	if s.minNovelty != 0.4 {
		t.Errorf("minNovelty = %f, want 0.4", s.minNovelty)
	}
}

func TestAddSource(t *testing.T) {
	s := New()
	err := s.AddSource(newMockSource("math", mathConcepts()...))
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if s.Status().Domains != 1 {
		t.Errorf("domains = %d, want 1", s.Status().Domains)
	}
}

func TestAddSource_Nil(t *testing.T) {
	s := New()
	err := s.AddSource(nil)
	if err == nil {
		t.Error("expected error for nil source")
	}
}

func TestAddSource_EmptyDomain(t *testing.T) {
	s := New()
	err := s.AddSource(&mockSource{domain: ""})
	if err == nil {
		t.Error("expected error for empty domain")
	}
}

func TestRemoveSource(t *testing.T) {
	s := New()
	s.AddSource(newMockSource("math"))

	if !s.RemoveSource("math") {
		t.Error("expected true for existing source")
	}
	if s.RemoveSource("math") {
		t.Error("expected false for already-removed")
	}
	if s.Status().Domains != 0 {
		t.Error("expected 0 domains")
	}
}

func TestSynthesize_Success(t *testing.T) {
	s := New(WithMinStrength(0.1), WithMinNovelty(0.1))
	s.AddSource(newMockSource("math", mathConcepts()...))
	s.AddSource(newMockSource("music", musicConcepts()...))

	res, err := s.Synthesize(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if res == nil {
		t.Fatal("expected result")
	}
	if len(res.DomainsUsed) != 2 {
		t.Errorf("domains = %d, want 2", len(res.DomainsUsed))
	}
	if res.SynthesizedAt.IsZero() {
		t.Error("expected non-zero SynthesizedAt")
	}
}

func TestSynthesize_TooFewDomains(t *testing.T) {
	s := New()
	s.AddSource(newMockSource("math", mathConcepts()...))

	_, err := s.Synthesize(context.Background())
	if err == nil {
		t.Error("expected error with < 2 domains")
	}
}

func TestSynthesize_NoDomains(t *testing.T) {
	s := New()
	_, err := s.Synthesize(context.Background())
	if err == nil {
		t.Error("expected error with no domains")
	}
}

func TestSynthesize_CancelledContext(t *testing.T) {
	s := New()
	s.AddSource(newMockSource("math", mathConcepts()...))
	s.AddSource(newMockSource("music", musicConcepts()...))

	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	_, err := s.Synthesize(ctx)
	if err == nil {
		t.Error("expected error for cancelled context")
	}
}

func TestSynthesize_SourceError(t *testing.T) {
	s := New()
	s.AddSource(&mockSource{domain: "broken", err: fmt.Errorf("offline")})
	s.AddSource(&mockSource{domain: "also-broken", err: fmt.Errorf("timeout")})

	_, err := s.Synthesize(context.Background())
	if err == nil {
		t.Error("expected error when all sources fail")
	}
}

func TestSynthesize_PartialFailure(t *testing.T) {
	s := New(WithMinStrength(0.1), WithMinNovelty(0.1))
	s.AddSource(newMockSource("math", mathConcepts()...))
	s.AddSource(newMockSource("music", musicConcepts()...))
	s.AddSource(&mockSource{domain: "broken", err: fmt.Errorf("fail")})

	res, err := s.Synthesize(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(res.DomainsUsed) != 2 {
		t.Errorf("domains = %d, want 2", len(res.DomainsUsed))
	}
}

func TestSynthesize_FindsIsomorphisms(t *testing.T) {
	s := New(WithMinStrength(0.1), WithMinNovelty(0.1))
	s.AddSource(newMockSource("math", mathConcepts()...))
	s.AddSource(newMockSource("music", musicConcepts()...))

	res, err := s.Synthesize(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(res.Isomorphisms) == 0 {
		t.Error("expected isomorphisms between math and music")
	}
}

func TestSynthesize_GeneratesAbstractions(t *testing.T) {
	s := New(WithMinStrength(0.1), WithMinNovelty(0.1))
	s.AddSource(newMockSource("math", mathConcepts()...))
	s.AddSource(newMockSource("music", musicConcepts()...))

	res, err := s.Synthesize(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(res.Abstractions) == 0 {
		t.Error("expected hybrid abstractions")
	}
	for _, a := range res.Abstractions {
		if len(a.SourceDomains) != 2 {
			t.Errorf("abstraction %s: source_domains = %d, want 2", a.Name, len(a.SourceDomains))
		}
	}
}

func TestSynthesize_MaxAbstractionsCap(t *testing.T) {
	s := New(WithMinStrength(0.01), WithMaxAbstractions(1), WithMinNovelty(0.01))
	s.AddSource(newMockSource("math", mathConcepts()...))
	s.AddSource(newMockSource("music", musicConcepts()...))

	res, _ := s.Synthesize(context.Background())
	if len(res.Abstractions) > 1 {
		t.Errorf("abstractions = %d, want <= 1", len(res.Abstractions))
	}
}

func TestRuns(t *testing.T) {
	s := New(WithMinStrength(0.1), WithMinNovelty(0.1))
	s.AddSource(newMockSource("math", mathConcepts()...))
	s.AddSource(newMockSource("music", musicConcepts()...))

	s.Synthesize(context.Background())
	s.Synthesize(context.Background())

	runs := s.Runs()
	if len(runs) != 2 {
		t.Errorf("runs = %d, want 2", len(runs))
	}
}

func TestEvents(t *testing.T) {
	s := New(WithMinStrength(0.1), WithMinNovelty(0.1))

	var mu sync.Mutex
	var events []Event
	s.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	s.AddSource(newMockSource("math", mathConcepts()...))
	s.AddSource(newMockSource("music", musicConcepts()...))
	s.Synthesize(context.Background())

	mu.Lock()
	defer mu.Unlock()

	if len(events) == 0 {
		t.Error("expected events")
	}

	foundCompleted := false
	for _, e := range events {
		if e.Type == "synthesize:completed" {
			foundCompleted = true
		}
	}
	if !foundCompleted {
		t.Error("expected synthesize:completed event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	s := New()

	var mu sync.Mutex
	count := 0
	unsub := s.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	s.AddSource(newMockSource("a"))
	unsub()
	s.AddSource(newMockSource("b"))

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}

func TestStatus(t *testing.T) {
	s := New(WithMinStrength(0.1), WithMinNovelty(0.1))
	s.AddSource(newMockSource("math", mathConcepts()...))
	s.AddSource(newMockSource("music", musicConcepts()...))
	s.Synthesize(context.Background())

	st := s.Status()
	if st.Domains != 2 {
		t.Errorf("domains = %d, want 2", st.Domains)
	}
	if st.TotalRuns != 1 {
		t.Errorf("runs = %d, want 1", st.TotalRuns)
	}
	if st.TotalIsomorphisms == 0 {
		t.Error("expected isomorphisms > 0")
	}
}
