package empathy

import (
	"context"
	"fmt"
	"sync"
	"testing"
)

// --- Mock PerspectiveSource ---

type mockSource struct {
	name         string
	perspectives []Perspective
	err          error
}

func (m *mockSource) Perspectives(_ context.Context) ([]Perspective, error) {
	if m.err != nil {
		return nil, m.err
	}
	return m.perspectives, nil
}

func (m *mockSource) Name() string { return m.name }

func samplePerspectives() []Perspective {
	return []Perspective{
		{
			Agent:       "service-a",
			Goals:       []string{"low-latency", "high-throughput"},
			Constraints: []string{"limited-memory"},
			Values:      map[string]float64{"speed": 0.9, "safety": 0.3, "cost": 0.2},
			Urgency:     0.8,
		},
		{
			Agent:       "service-b",
			Goals:       []string{"data-integrity", "compliance"},
			Constraints: []string{"regulation"},
			Values:      map[string]float64{"speed": 0.2, "safety": 0.95, "cost": 0.5},
			Urgency:     0.6,
		},
		{
			Agent:       "service-c",
			Goals:       []string{"cost-reduction"},
			Constraints: []string{"budget-cap"},
			Values:      map[string]float64{"speed": 0.5, "safety": 0.5, "cost": 0.95},
			Urgency:     0.4,
		},
	}
}

func newMockSource(name string, perspectives []Perspective) *mockSource {
	return &mockSource{name: name, perspectives: perspectives}
}

// --- Tests ---

func TestNew(t *testing.T) {
	e := New()
	st := e.Status()
	if st.Sources != 0 {
		t.Errorf("sources = %d, want 0", st.Sources)
	}
	if st.TotalAssessments != 0 {
		t.Errorf("assessments = %d, want 0", st.TotalAssessments)
	}
}

func TestNew_WithOptions(t *testing.T) {
	e := New(
		WithConflictThreshold(0.5),
		WithMaxResolutions(3),
		WithMinFairness(0.6),
	)
	if e.conflictThreshold != 0.5 {
		t.Errorf("conflictThreshold = %f, want 0.5", e.conflictThreshold)
	}
	if e.maxResolutions != 3 {
		t.Errorf("maxResolutions = %d, want 3", e.maxResolutions)
	}
	if e.minFairness != 0.6 {
		t.Errorf("minFairness = %f, want 0.6", e.minFairness)
	}
}

func TestNew_OptionValidation(t *testing.T) {
	tests := []struct {
		name string
		opt  Option
	}{
		{"negative conflict threshold", WithConflictThreshold(-1)},
		{"conflict threshold > 1", WithConflictThreshold(2)},
		{"zero max resolutions", WithMaxResolutions(0)},
		{"negative min fairness", WithMinFairness(-1)},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			e := New(tt.opt)
			_ = e
		})
	}
}

func TestAddSource(t *testing.T) {
	e := New()
	err := e.AddSource(newMockSource("alpha", samplePerspectives()))
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if e.Status().Sources != 1 {
		t.Errorf("sources = %d, want 1", e.Status().Sources)
	}
}

func TestAddSource_Nil(t *testing.T) {
	e := New()
	err := e.AddSource(nil)
	if err == nil {
		t.Error("expected error for nil source")
	}
}

func TestAddSource_EmptyName(t *testing.T) {
	e := New()
	err := e.AddSource(&mockSource{name: ""})
	if err == nil {
		t.Error("expected error for empty name")
	}
}

func TestRemoveSource(t *testing.T) {
	e := New()
	e.AddSource(newMockSource("alpha", nil))

	if !e.RemoveSource("alpha") {
		t.Error("expected true for existing source")
	}
	if e.RemoveSource("alpha") {
		t.Error("expected false for already-removed")
	}
	if e.Status().Sources != 0 {
		t.Error("expected 0 sources")
	}
}

func TestAssess_Success(t *testing.T) {
	e := New(WithConflictThreshold(0.1), WithMinFairness(0.1))
	e.AddSource(newMockSource("alpha", samplePerspectives()))

	a, err := e.Assess(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if a == nil {
		t.Fatal("expected result")
	}
	if a.AssessedAt.IsZero() {
		t.Error("expected non-zero AssessedAt")
	}
}

func TestAssess_NoSources(t *testing.T) {
	e := New()
	_, err := e.Assess(context.Background())
	if err == nil {
		t.Error("expected error with no sources")
	}
}

func TestAssess_CancelledContext(t *testing.T) {
	e := New()
	e.AddSource(newMockSource("alpha", samplePerspectives()))

	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	_, err := e.Assess(ctx)
	if err == nil {
		t.Error("expected error for cancelled context")
	}
}

func TestAssess_SourceError(t *testing.T) {
	e := New()
	e.AddSource(&mockSource{name: "broken", err: fmt.Errorf("offline")})

	_, err := e.Assess(context.Background())
	if err == nil {
		t.Error("expected error when all sources fail")
	}
}

func TestAssess_PartialFailure(t *testing.T) {
	e := New(WithConflictThreshold(0.1), WithMinFairness(0.1))
	e.AddSource(newMockSource("good", samplePerspectives()))
	e.AddSource(&mockSource{name: "broken", err: fmt.Errorf("fail")})

	a, err := e.Assess(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if a == nil {
		t.Fatal("expected result")
	}
}

func TestAssess_DetectsConflicts(t *testing.T) {
	e := New(WithConflictThreshold(0.1))
	e.AddSource(newMockSource("alpha", samplePerspectives()))

	a, _ := e.Assess(context.Background())
	if len(a.Conflicts) == 0 {
		t.Error("expected conflicts for divergent perspectives")
	}

	// speed: 0.9 vs 0.2 = range 0.7; should appear.
	found := false
	for _, c := range a.Conflicts {
		if c.Dimension == "speed" {
			found = true
			if c.Severity < 0.6 {
				t.Errorf("speed conflict severity = %f, want >= 0.6", c.Severity)
			}
		}
	}
	if !found {
		t.Error("expected conflict on speed dimension")
	}
}

func TestAssess_ConflictsSortedBySeverity(t *testing.T) {
	e := New(WithConflictThreshold(0.1))
	e.AddSource(newMockSource("alpha", samplePerspectives()))

	a, _ := e.Assess(context.Background())
	for i := 1; i < len(a.Conflicts); i++ {
		if a.Conflicts[i].Severity > a.Conflicts[i-1].Severity {
			t.Error("expected conflicts sorted by severity descending")
		}
	}
}

func TestAssess_NoConflictBelowThreshold(t *testing.T) {
	e := New(WithConflictThreshold(0.99))
	e.AddSource(newMockSource("alpha", samplePerspectives()))

	a, _ := e.Assess(context.Background())
	// Only conflicts with severity >= 0.99 should appear.
	for _, c := range a.Conflicts {
		if c.Severity < 0.99 {
			t.Errorf("conflict %s severity = %f, want >= 0.99", c.Dimension, c.Severity)
		}
	}
}

func TestAssess_Equity(t *testing.T) {
	e := New(WithConflictThreshold(0.1))
	e.AddSource(newMockSource("alpha", samplePerspectives()))

	a, _ := e.Assess(context.Background())
	if a.Equity < 0 || a.Equity > 1 {
		t.Errorf("equity = %f, want in [0,1]", a.Equity)
	}
}

func TestAssess_EquityPerfect(t *testing.T) {
	aligned := []Perspective{
		{Agent: "a", Values: map[string]float64{"speed": 0.5}, Urgency: 0.5},
		{Agent: "b", Values: map[string]float64{"speed": 0.5}, Urgency: 0.5},
	}
	e := New(WithConflictThreshold(0.1))
	e.AddSource(newMockSource("alpha", aligned))

	a, _ := e.Assess(context.Background())
	if a.Equity != 1.0 {
		t.Errorf("equity = %f, want 1.0 for aligned perspectives", a.Equity)
	}
}

func TestAssess_GeneratesResolutions(t *testing.T) {
	e := New(WithConflictThreshold(0.1), WithMinFairness(0.1))
	e.AddSource(newMockSource("alpha", samplePerspectives()))

	a, _ := e.Assess(context.Background())
	if len(a.Resolutions) == 0 {
		t.Error("expected resolutions for conflicts")
	}
	for _, r := range a.Resolutions {
		if r.Title == "" {
			t.Error("resolution should have a title")
		}
		if r.Fairness <= 0 {
			t.Errorf("resolution %s: fairness = %f, want > 0", r.Title, r.Fairness)
		}
		if len(r.Tradeoffs) == 0 {
			t.Errorf("resolution %s: expected tradeoffs", r.Title)
		}
		if len(r.Conflicts) == 0 {
			t.Errorf("resolution %s: expected associated conflicts", r.Title)
		}
	}
}

func TestAssess_MaxResolutionsCap(t *testing.T) {
	e := New(WithConflictThreshold(0.01), WithMaxResolutions(1), WithMinFairness(0.01))
	e.AddSource(newMockSource("alpha", samplePerspectives()))

	a, _ := e.Assess(context.Background())
	if len(a.Resolutions) > 1 {
		t.Errorf("resolutions = %d, want <= 1", len(a.Resolutions))
	}
}

func TestAssessments(t *testing.T) {
	e := New(WithConflictThreshold(0.1), WithMinFairness(0.1))
	e.AddSource(newMockSource("alpha", samplePerspectives()))

	e.Assess(context.Background())
	e.Assess(context.Background())

	assessments := e.Assessments()
	if len(assessments) != 2 {
		t.Errorf("assessments = %d, want 2", len(assessments))
	}
}

func TestEvents(t *testing.T) {
	e := New(WithConflictThreshold(0.1), WithMinFairness(0.1))

	var mu sync.Mutex
	var events []Event
	e.On(func(ev Event) {
		mu.Lock()
		events = append(events, ev)
		mu.Unlock()
	})

	e.AddSource(newMockSource("alpha", samplePerspectives()))
	e.Assess(context.Background())

	mu.Lock()
	defer mu.Unlock()

	if len(events) == 0 {
		t.Error("expected events")
	}

	foundCompleted := false
	for _, ev := range events {
		if ev.Type == "assess:completed" {
			foundCompleted = true
		}
	}
	if !foundCompleted {
		t.Error("expected assess:completed event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	e := New()

	var mu sync.Mutex
	count := 0
	unsub := e.On(func(ev Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	e.AddSource(newMockSource("a", nil))
	unsub()
	e.AddSource(newMockSource("b", nil))

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}

func TestStatus(t *testing.T) {
	e := New(WithConflictThreshold(0.1), WithMinFairness(0.1))
	e.AddSource(newMockSource("alpha", samplePerspectives()))
	e.Assess(context.Background())

	st := e.Status()
	if st.Sources != 1 {
		t.Errorf("sources = %d, want 1", st.Sources)
	}
	if st.TotalAssessments != 1 {
		t.Errorf("assessments = %d, want 1", st.TotalAssessments)
	}
	if st.TotalConflicts == 0 {
		t.Error("expected conflicts > 0")
	}
}
