package mirror

import (
	"context"
	"fmt"
	"sync"
	"testing"
	"time"
)

// --- Mock BehaviourSource ---

type mockSource struct {
	name    string
	intents []Intent
	actions []Action
	err     error
}

func (m *mockSource) Intents(_ context.Context) ([]Intent, error) {
	if m.err != nil {
		return nil, m.err
	}
	return m.intents, nil
}

func (m *mockSource) Actions(_ context.Context) ([]Action, error) {
	if m.err != nil {
		return nil, m.err
	}
	return m.actions, nil
}

func (m *mockSource) Name() string { return m.name }

func sampleIntents() []Intent {
	return []Intent{
		{Name: "fast-response", Domain: "performance", Description: "Respond within 100ms", Weight: 1.0},
		{Name: "data-privacy", Domain: "security", Description: "Never expose PII", Weight: 1.5},
		{Name: "graceful-degradation", Domain: "resilience", Description: "Degrade gracefully under load", Weight: 0.8},
	}
}

func sampleActions() []Action {
	now := time.Now()
	return []Action{
		{Name: "api-response", Domain: "performance", Detail: "200ms average", Timestamp: now, IntentRef: "fast-response", Alignment: 0.5},
		{Name: "log-pii-leak", Domain: "security", Detail: "PII in debug logs", Timestamp: now, IntentRef: "data-privacy", Alignment: 0.1},
		{Name: "circuit-break", Domain: "resilience", Detail: "Circuit breaker active", Timestamp: now, IntentRef: "graceful-degradation", Alignment: 0.9},
		{Name: "orphan-action", Domain: "misc", Detail: "No intent ref", Timestamp: now, IntentRef: "", Alignment: 0.5},
	}
}

func newMockSource(name string, intents []Intent, actions []Action) *mockSource {
	return &mockSource{name: name, intents: intents, actions: actions}
}

// --- Tests ---

func TestNew(t *testing.T) {
	m := New()
	st := m.Status()
	if st.Sources != 0 {
		t.Errorf("sources = %d, want 0", st.Sources)
	}
	if st.TotalReflections != 0 {
		t.Errorf("reflections = %d, want 0", st.TotalReflections)
	}
}

func TestNew_WithOptions(t *testing.T) {
	m := New(
		WithDriftThreshold(0.5),
		WithMaxInsights(3),
		WithMinSeverity(0.4),
	)
	if m.driftThreshold != 0.5 {
		t.Errorf("driftThreshold = %f, want 0.5", m.driftThreshold)
	}
	if m.maxInsights != 3 {
		t.Errorf("maxInsights = %d, want 3", m.maxInsights)
	}
	if m.minSeverity != 0.4 {
		t.Errorf("minSeverity = %f, want 0.4", m.minSeverity)
	}
}

func TestNew_OptionValidation(t *testing.T) {
	tests := []struct {
		name string
		opt  Option
		// We just verify no panic.
	}{
		{"negative drift threshold", WithDriftThreshold(-1)},
		{"drift threshold > 1", WithDriftThreshold(2)},
		{"zero max insights", WithMaxInsights(0)},
		{"negative min severity", WithMinSeverity(-1)},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			m := New(tt.opt)
			_ = m // no panic means pass
		})
	}
}

func TestAddSource(t *testing.T) {
	m := New()
	err := m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if m.Status().Sources != 1 {
		t.Errorf("sources = %d, want 1", m.Status().Sources)
	}
}

func TestAddSource_Nil(t *testing.T) {
	m := New()
	err := m.AddSource(nil)
	if err == nil {
		t.Error("expected error for nil source")
	}
}

func TestAddSource_EmptyName(t *testing.T) {
	m := New()
	err := m.AddSource(&mockSource{name: ""})
	if err == nil {
		t.Error("expected error for empty name")
	}
}

func TestRemoveSource(t *testing.T) {
	m := New()
	m.AddSource(newMockSource("alpha", nil, nil))

	if !m.RemoveSource("alpha") {
		t.Error("expected true for existing source")
	}
	if m.RemoveSource("alpha") {
		t.Error("expected false for already-removed")
	}
	if m.Status().Sources != 0 {
		t.Error("expected 0 sources")
	}
}

func TestReflect_Success(t *testing.T) {
	m := New(WithDriftThreshold(0.1), WithMinSeverity(0.1))
	m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))

	ref, err := m.Reflect(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if ref == nil {
		t.Fatal("expected result")
	}
	if ref.ReflectedAt.IsZero() {
		t.Error("expected non-zero ReflectedAt")
	}
}

func TestReflect_NoSources(t *testing.T) {
	m := New()
	_, err := m.Reflect(context.Background())
	if err == nil {
		t.Error("expected error with no sources")
	}
}

func TestReflect_CancelledContext(t *testing.T) {
	m := New()
	m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))

	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	_, err := m.Reflect(ctx)
	if err == nil {
		t.Error("expected error for cancelled context")
	}
}

func TestReflect_SourceError(t *testing.T) {
	m := New()
	m.AddSource(&mockSource{name: "broken", err: fmt.Errorf("offline")})

	_, err := m.Reflect(context.Background())
	if err == nil {
		t.Error("expected error when all sources fail")
	}
}

func TestReflect_PartialFailure(t *testing.T) {
	m := New(WithDriftThreshold(0.1), WithMinSeverity(0.1))
	m.AddSource(newMockSource("good", sampleIntents(), sampleActions()))
	m.AddSource(&mockSource{name: "broken", err: fmt.Errorf("fail")})

	ref, err := m.Reflect(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if ref == nil {
		t.Fatal("expected result")
	}
}

func TestReflect_DetectsDrifts(t *testing.T) {
	m := New(WithDriftThreshold(0.1))
	m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))

	ref, err := m.Reflect(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(ref.Drifts) == 0 {
		t.Error("expected drifts for misaligned actions")
	}

	// log-pii-leak has alignment 0.1, gap 0.9.
	found := false
	for _, d := range ref.Drifts {
		if d.Action == "log-pii-leak" {
			found = true
			if d.Gap < 0.8 {
				t.Errorf("expected gap >= 0.8, got %f", d.Gap)
			}
		}
	}
	if !found {
		t.Error("expected drift for log-pii-leak")
	}
}

func TestReflect_DriftsSortedByGap(t *testing.T) {
	m := New(WithDriftThreshold(0.1))
	m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))

	ref, _ := m.Reflect(context.Background())
	for i := 1; i < len(ref.Drifts); i++ {
		if ref.Drifts[i].Gap > ref.Drifts[i-1].Gap {
			t.Error("expected drifts sorted by gap descending")
		}
	}
}

func TestReflect_SkipsOrphanActions(t *testing.T) {
	m := New(WithDriftThreshold(0.01))
	m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))

	ref, _ := m.Reflect(context.Background())
	for _, d := range ref.Drifts {
		if d.Action == "orphan-action" {
			t.Error("should not drift-detect actions without intent ref")
		}
	}
}

func TestReflect_Coherence(t *testing.T) {
	m := New(WithDriftThreshold(0.1))
	m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))

	ref, _ := m.Reflect(context.Background())
	if ref.Coherence < 0 || ref.Coherence > 1 {
		t.Errorf("coherence = %f, want in [0,1]", ref.Coherence)
	}
}

func TestReflect_CoherencePerfect(t *testing.T) {
	perfect := []Action{
		{Name: "a1", IntentRef: "fast-response", Alignment: 1.0},
		{Name: "a2", IntentRef: "data-privacy", Alignment: 1.0},
	}
	m := New()
	m.AddSource(newMockSource("alpha", sampleIntents(), perfect))

	ref, _ := m.Reflect(context.Background())
	if ref.Coherence != 1.0 {
		t.Errorf("coherence = %f, want 1.0", ref.Coherence)
	}
}

func TestReflect_CoherenceNoActions(t *testing.T) {
	m := New()
	m.AddSource(newMockSource("alpha", sampleIntents(), nil))

	ref, _ := m.Reflect(context.Background())
	if ref.Coherence != 1.0 {
		t.Errorf("coherence = %f, want 1.0 for no actions", ref.Coherence)
	}
}

func TestReflect_GeneratesInsights(t *testing.T) {
	m := New(WithDriftThreshold(0.1), WithMinSeverity(0.1))
	m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))

	ref, _ := m.Reflect(context.Background())
	if len(ref.Insights) == 0 {
		t.Error("expected insights for drifts")
	}
	for _, ins := range ref.Insights {
		if ins.Title == "" {
			t.Error("insight should have a title")
		}
		if ins.Severity <= 0 {
			t.Errorf("insight %s: severity = %f, want > 0", ins.Title, ins.Severity)
		}
		if len(ins.Drifts) == 0 {
			t.Errorf("insight %s: expected associated drifts", ins.Title)
		}
	}
}

func TestReflect_MaxInsightsCap(t *testing.T) {
	m := New(WithDriftThreshold(0.01), WithMaxInsights(1), WithMinSeverity(0.01))
	m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))

	ref, _ := m.Reflect(context.Background())
	if len(ref.Insights) > 1 {
		t.Errorf("insights = %d, want <= 1", len(ref.Insights))
	}
}

func TestReflections(t *testing.T) {
	m := New(WithDriftThreshold(0.1), WithMinSeverity(0.1))
	m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))

	m.Reflect(context.Background())
	m.Reflect(context.Background())

	refs := m.Reflections()
	if len(refs) != 2 {
		t.Errorf("reflections = %d, want 2", len(refs))
	}
}

func TestEvents(t *testing.T) {
	m := New(WithDriftThreshold(0.1), WithMinSeverity(0.1))

	var mu sync.Mutex
	var events []Event
	m.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))
	m.Reflect(context.Background())

	mu.Lock()
	defer mu.Unlock()

	if len(events) == 0 {
		t.Error("expected events")
	}

	foundCompleted := false
	for _, e := range events {
		if e.Type == "reflect:completed" {
			foundCompleted = true
		}
	}
	if !foundCompleted {
		t.Error("expected reflect:completed event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	m := New()

	var mu sync.Mutex
	count := 0
	unsub := m.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	m.AddSource(newMockSource("a", nil, nil))
	unsub()
	m.AddSource(newMockSource("b", nil, nil))

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}

func TestStatus(t *testing.T) {
	m := New(WithDriftThreshold(0.1), WithMinSeverity(0.1))
	m.AddSource(newMockSource("alpha", sampleIntents(), sampleActions()))
	m.Reflect(context.Background())

	st := m.Status()
	if st.Sources != 1 {
		t.Errorf("sources = %d, want 1", st.Sources)
	}
	if st.TotalReflections != 1 {
		t.Errorf("reflections = %d, want 1", st.TotalReflections)
	}
	if st.TotalDrifts == 0 {
		t.Error("expected drifts > 0")
	}
}
