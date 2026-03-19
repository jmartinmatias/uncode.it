package transcender

import (
	"context"
	"fmt"
	"sync"
	"testing"
)

// --- Mock DomainAnalyzer ---

type mockAnalyzer struct {
	domain   string
	elements []Element
	err      error
}

func (m *mockAnalyzer) Elements(_ context.Context) ([]Element, error) {
	if m.err != nil {
		return nil, m.err
	}
	return m.elements, nil
}

func (m *mockAnalyzer) Domain() string { return m.domain }

func newMockAnalyzer(domain string, elements ...Element) *mockAnalyzer {
	return &mockAnalyzer{domain: domain, elements: elements}
}

func softwareElements() []Element {
	return []Element{
		{Name: "service", Kind: "component", Domain: "software", Properties: []string{"stateless", "scalable", "composable"}, Relations: []string{"api", "database"}, Weight: 0.8},
		{Name: "pipeline", Kind: "flow", Domain: "software", Properties: []string{"sequential", "composable", "transformative"}, Relations: []string{"filter", "source"}, Weight: 0.7},
		{Name: "cache", Kind: "component", Domain: "software", Properties: []string{"stateful", "fast", "ephemeral"}, Relations: []string{"service", "database"}, Weight: 0.5},
	}
}

func biologyElements() []Element {
	return []Element{
		{Name: "cell", Kind: "component", Domain: "biology", Properties: []string{"stateful", "scalable", "composable"}, Relations: []string{"organ", "tissue"}, Weight: 0.9},
		{Name: "signaling-pathway", Kind: "flow", Domain: "biology", Properties: []string{"sequential", "composable", "regulatory"}, Relations: []string{"receptor", "nucleus"}, Weight: 0.7},
		{Name: "membrane", Kind: "boundary", Domain: "biology", Properties: []string{"selective", "dynamic", "protective"}, Relations: []string{"cell", "transport"}, Weight: 0.6},
	}
}

// --- Tests ---

func TestNew(t *testing.T) {
	tr := New()
	st := tr.Status()
	if st.Analyzers != 0 {
		t.Errorf("analyzers = %d, want 0", st.Analyzers)
	}
	if st.TotalRuns != 0 {
		t.Errorf("runs = %d, want 0", st.TotalRuns)
	}
}

func TestNew_WithOptions(t *testing.T) {
	tr := New(
		WithMinTransferScore(0.5),
		WithMaxApplications(5),
		WithMinMappingConfidence(0.4),
	)
	if tr.minTransferScore != 0.5 {
		t.Errorf("minTransferScore = %f, want 0.5", tr.minTransferScore)
	}
	if tr.maxApplications != 5 {
		t.Errorf("maxApplications = %d, want 5", tr.maxApplications)
	}
	if tr.minMappingConf != 0.4 {
		t.Errorf("minMappingConf = %f, want 0.4", tr.minMappingConf)
	}
}

func TestAddAnalyzer(t *testing.T) {
	tr := New()
	err := tr.AddAnalyzer(newMockAnalyzer("software", softwareElements()...))
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if tr.Status().Analyzers != 1 {
		t.Errorf("analyzers = %d, want 1", tr.Status().Analyzers)
	}
}

func TestAddAnalyzer_Nil(t *testing.T) {
	tr := New()
	err := tr.AddAnalyzer(nil)
	if err == nil {
		t.Error("expected error for nil analyzer")
	}
}

func TestAddAnalyzer_EmptyDomain(t *testing.T) {
	tr := New()
	err := tr.AddAnalyzer(&mockAnalyzer{domain: ""})
	if err == nil {
		t.Error("expected error for empty domain")
	}
}

func TestRemoveAnalyzer(t *testing.T) {
	tr := New()
	tr.AddAnalyzer(newMockAnalyzer("software"))

	if !tr.RemoveAnalyzer("software") {
		t.Error("expected true for existing analyzer")
	}
	if tr.RemoveAnalyzer("software") {
		t.Error("expected false for already-removed")
	}
	if tr.Status().Analyzers != 0 {
		t.Error("expected 0 analyzers")
	}
}

func TestTranscend_Success(t *testing.T) {
	tr := New(WithMinTransferScore(0.1), WithMinMappingConfidence(0.1))
	tr.AddAnalyzer(newMockAnalyzer("software", softwareElements()...))
	tr.AddAnalyzer(newMockAnalyzer("biology", biologyElements()...))

	res, err := tr.Transcend(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if res == nil {
		t.Fatal("expected result")
	}
	if len(res.Profiles) != 2 {
		t.Errorf("profiles = %d, want 2", len(res.Profiles))
	}
	if res.TranscendedAt.IsZero() {
		t.Error("expected non-zero TranscendedAt")
	}
}

func TestTranscend_TooFewDomains(t *testing.T) {
	tr := New()
	tr.AddAnalyzer(newMockAnalyzer("software", softwareElements()...))

	_, err := tr.Transcend(context.Background())
	if err == nil {
		t.Error("expected error with < 2 domains")
	}
}

func TestTranscend_NoDomains(t *testing.T) {
	tr := New()
	_, err := tr.Transcend(context.Background())
	if err == nil {
		t.Error("expected error with no domains")
	}
}

func TestTranscend_CancelledContext(t *testing.T) {
	tr := New()
	tr.AddAnalyzer(newMockAnalyzer("software", softwareElements()...))
	tr.AddAnalyzer(newMockAnalyzer("biology", biologyElements()...))

	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	_, err := tr.Transcend(ctx)
	if err == nil {
		t.Error("expected error for cancelled context")
	}
}

func TestTranscend_AnalyzerError(t *testing.T) {
	tr := New()
	tr.AddAnalyzer(&mockAnalyzer{domain: "broken", err: fmt.Errorf("offline")})
	tr.AddAnalyzer(&mockAnalyzer{domain: "also-broken", err: fmt.Errorf("timeout")})

	_, err := tr.Transcend(context.Background())
	if err == nil {
		t.Error("expected error when all analyzers fail")
	}
}

func TestTranscend_PartialFailure(t *testing.T) {
	tr := New(WithMinTransferScore(0.1), WithMinMappingConfidence(0.1))
	tr.AddAnalyzer(newMockAnalyzer("software", softwareElements()...))
	tr.AddAnalyzer(newMockAnalyzer("biology", biologyElements()...))
	tr.AddAnalyzer(&mockAnalyzer{domain: "broken", err: fmt.Errorf("fail")})

	res, err := tr.Transcend(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(res.Profiles) != 2 {
		t.Errorf("profiles = %d, want 2", len(res.Profiles))
	}
}

func TestTranscend_BuildsProfiles(t *testing.T) {
	tr := New(WithMinTransferScore(0.1), WithMinMappingConfidence(0.1))
	tr.AddAnalyzer(newMockAnalyzer("software", softwareElements()...))
	tr.AddAnalyzer(newMockAnalyzer("biology", biologyElements()...))

	res, _ := tr.Transcend(context.Background())
	for _, p := range res.Profiles {
		if len(p.Kinds) == 0 {
			t.Errorf("profile %s has no kinds", p.Domain)
		}
		if len(p.PropertyFreq) == 0 {
			t.Errorf("profile %s has no property frequencies", p.Domain)
		}
	}
}

func TestTranscend_CreatesApplications(t *testing.T) {
	tr := New(WithMinTransferScore(0.1), WithMinMappingConfidence(0.1))
	tr.AddAnalyzer(newMockAnalyzer("software", softwareElements()...))
	tr.AddAnalyzer(newMockAnalyzer("biology", biologyElements()...))

	res, _ := tr.Transcend(context.Background())
	if len(res.Applications) == 0 {
		t.Error("expected cross-domain applications")
	}
	for _, app := range res.Applications {
		if app.SourceDomain == app.TargetDomain {
			t.Errorf("application %s maps domain to itself", app.Name)
		}
		if len(app.Mappings) == 0 {
			t.Errorf("application %s has no mappings", app.Name)
		}
	}
}

func TestTranscend_MaxApplicationsCap(t *testing.T) {
	tr := New(WithMinTransferScore(0.01), WithMaxApplications(1), WithMinMappingConfidence(0.01))
	tr.AddAnalyzer(newMockAnalyzer("software", softwareElements()...))
	tr.AddAnalyzer(newMockAnalyzer("biology", biologyElements()...))

	res, _ := tr.Transcend(context.Background())
	if len(res.Applications) > 1 {
		t.Errorf("applications = %d, want <= 1", len(res.Applications))
	}
}

func TestRuns(t *testing.T) {
	tr := New(WithMinTransferScore(0.1), WithMinMappingConfidence(0.1))
	tr.AddAnalyzer(newMockAnalyzer("software", softwareElements()...))
	tr.AddAnalyzer(newMockAnalyzer("biology", biologyElements()...))

	tr.Transcend(context.Background())
	tr.Transcend(context.Background())

	runs := tr.Runs()
	if len(runs) != 2 {
		t.Errorf("runs = %d, want 2", len(runs))
	}
}

func TestEvents(t *testing.T) {
	tr := New(WithMinTransferScore(0.1), WithMinMappingConfidence(0.1))

	var mu sync.Mutex
	var events []Event
	tr.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	tr.AddAnalyzer(newMockAnalyzer("software", softwareElements()...))
	tr.AddAnalyzer(newMockAnalyzer("biology", biologyElements()...))
	tr.Transcend(context.Background())

	mu.Lock()
	defer mu.Unlock()

	if len(events) == 0 {
		t.Error("expected events")
	}

	foundCompleted := false
	for _, e := range events {
		if e.Type == "transcend:completed" {
			foundCompleted = true
		}
	}
	if !foundCompleted {
		t.Error("expected transcend:completed event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	tr := New()

	var mu sync.Mutex
	count := 0
	unsub := tr.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	tr.AddAnalyzer(newMockAnalyzer("a"))
	unsub()
	tr.AddAnalyzer(newMockAnalyzer("b"))

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}

func TestStatus(t *testing.T) {
	tr := New(WithMinTransferScore(0.1), WithMinMappingConfidence(0.1))
	tr.AddAnalyzer(newMockAnalyzer("software", softwareElements()...))
	tr.AddAnalyzer(newMockAnalyzer("biology", biologyElements()...))
	tr.Transcend(context.Background())

	st := tr.Status()
	if st.Analyzers != 2 {
		t.Errorf("analyzers = %d, want 2", st.Analyzers)
	}
	if st.TotalRuns != 1 {
		t.Errorf("runs = %d, want 1", st.TotalRuns)
	}
	if st.TotalApplications == 0 {
		t.Error("expected applications > 0")
	}
	if st.TotalMappings == 0 {
		t.Error("expected mappings > 0")
	}
}
