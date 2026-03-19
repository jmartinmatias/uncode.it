package observer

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
		{Name: "identity", Level: 0, Lang: "go", ComposesFrom: nil, Tags: []string{"core"}, Score: 5.0, UsageCount: 100},
		{Name: "pipe", Level: 1, Lang: "go", ComposesFrom: []string{"identity"}, Tags: []string{"core"}, Score: 4.5, UsageCount: 80},
		{Name: "validator", Level: 2, Lang: "go", ComposesFrom: []string{"identity", "pipe"}, Tags: []string{"validation"}, Score: 4.0, UsageCount: 50},
	}
}

// --- Tests ---

func TestNew(t *testing.T) {
	o := New()
	s := o.Status()
	if s.Ecosystems != 0 {
		t.Errorf("ecosystems = %d, want 0", s.Ecosystems)
	}
	if s.SnapshotCount != 0 {
		t.Errorf("snapshots = %d, want 0", s.SnapshotCount)
	}
}

func TestNew_WithOptions(t *testing.T) {
	o := New(
		WithMinPatternFreq(3),
		WithDeprecationThreshold(10),
		WithQualityThreshold(4.0),
		WithMaxSnapshots(50),
	)
	if o.minPatternFreq != 3 {
		t.Errorf("minPatternFreq = %d, want 3", o.minPatternFreq)
	}
	if o.deprecationThreshold != 10 {
		t.Errorf("deprecationThreshold = %d, want 10", o.deprecationThreshold)
	}
	if o.qualityThreshold != 4.0 {
		t.Errorf("qualityThreshold = %f, want 4.0", o.qualityThreshold)
	}
	if o.maxSnapshots != 50 {
		t.Errorf("maxSnapshots = %d, want 50", o.maxSnapshots)
	}
}

func TestAddEcosystem(t *testing.T) {
	o := New()
	err := o.AddEcosystem(newMockEco("alpha", samplePrims()...))
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if o.Status().Ecosystems != 1 {
		t.Errorf("ecosystems = %d, want 1", o.Status().Ecosystems)
	}
}

func TestAddEcosystem_Nil(t *testing.T) {
	o := New()
	err := o.AddEcosystem(nil)
	if err == nil {
		t.Error("expected error for nil ecosystem")
	}
}

func TestAddEcosystem_EmptyName(t *testing.T) {
	o := New()
	err := o.AddEcosystem(&mockEcosystem{name: ""})
	if err == nil {
		t.Error("expected error for empty name")
	}
}

func TestRemoveEcosystem(t *testing.T) {
	o := New()
	o.AddEcosystem(newMockEco("alpha"))

	if !o.RemoveEcosystem("alpha") {
		t.Error("expected true for existing ecosystem")
	}
	if o.RemoveEcosystem("alpha") {
		t.Error("expected false for already-removed")
	}
	if o.Status().Ecosystems != 0 {
		t.Error("expected 0 ecosystems")
	}
}

func TestObserve_Success(t *testing.T) {
	o := New(WithMinPatternFreq(1))
	o.AddEcosystem(newMockEco("alpha", samplePrims()...))

	ctx := context.Background()
	snap, err := o.Observe(ctx)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if snap == nil {
		t.Fatal("expected snapshot")
	}
	if len(snap.Ecosystems) != 1 {
		t.Errorf("ecosystems = %d, want 1", len(snap.Ecosystems))
	}
	if snap.TakenAt.IsZero() {
		t.Error("expected non-zero TakenAt")
	}
}

func TestObserve_NoEcosystems(t *testing.T) {
	o := New()
	_, err := o.Observe(context.Background())
	if err == nil {
		t.Error("expected error with no ecosystems")
	}
}

func TestObserve_CancelledContext(t *testing.T) {
	o := New()
	o.AddEcosystem(newMockEco("alpha", samplePrims()...))

	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	_, err := o.Observe(ctx)
	if err == nil {
		t.Error("expected error for cancelled context")
	}
}

func TestObserve_EcosystemError(t *testing.T) {
	o := New()
	o.AddEcosystem(&mockEcosystem{name: "broken", err: fmt.Errorf("offline")})

	_, err := o.Observe(context.Background())
	if err == nil {
		t.Error("expected error when all ecosystems fail")
	}
}

func TestObserve_PartialFailure(t *testing.T) {
	o := New(WithMinPatternFreq(1))
	o.AddEcosystem(newMockEco("good", samplePrims()...))
	o.AddEcosystem(&mockEcosystem{name: "broken", err: fmt.Errorf("fail")})

	snap, err := o.Observe(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(snap.Ecosystems) != 1 {
		t.Errorf("ecosystems = %d, want 1", len(snap.Ecosystems))
	}
}

func TestObserve_DetectsPatterns(t *testing.T) {
	prims := []Primitive{
		{Name: "validator", Level: 2, Lang: "go", ComposesFrom: []string{"identity", "pipe"}, UsageCount: 100, Score: 5.0},
		{Name: "router", Level: 2, Lang: "go", ComposesFrom: []string{"identity", "pipe"}, UsageCount: 100, Score: 5.0},
	}
	o := New(WithMinPatternFreq(1))
	o.AddEcosystem(newMockEco("alpha", prims...))
	o.AddEcosystem(newMockEco("beta", prims...))

	snap, err := o.Observe(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(snap.Patterns) == 0 {
		t.Error("expected patterns")
	}

	found := false
	for _, p := range snap.Patterns {
		for _, name := range p.Primitives {
			if name == "identity" || name == "pipe" {
				found = true
			}
		}
	}
	if !found {
		t.Error("expected identity/pipe pattern")
	}
}

func TestObserve_MergeCandidates(t *testing.T) {
	prim := Primitive{Name: "shared", Level: 0, Lang: "go", UsageCount: 100, Score: 5.0}
	o := New(WithMinPatternFreq(1))
	o.AddEcosystem(newMockEco("alpha", prim))
	o.AddEcosystem(newMockEco("beta", prim))

	snap, _ := o.Observe(context.Background())

	found := false
	for _, ins := range snap.Insights {
		if ins.Kind == InsightMerge {
			found = true
		}
	}
	if !found {
		t.Error("expected merge candidate insight")
	}
}

func TestObserve_DeprecationCandidates(t *testing.T) {
	prim := Primitive{Name: "unused", Level: 0, Lang: "go", UsageCount: 1, Score: 5.0}
	o := New(WithMinPatternFreq(1))
	o.AddEcosystem(newMockEco("alpha", prim))

	snap, _ := o.Observe(context.Background())

	found := false
	for _, ins := range snap.Insights {
		if ins.Kind == InsightDeprecation {
			found = true
		}
	}
	if !found {
		t.Error("expected deprecation candidate insight")
	}
}

func TestObserve_QualityTrends(t *testing.T) {
	prim := Primitive{Name: "low-quality", Level: 0, Lang: "go", Score: 1.5, UsageCount: 100}
	o := New(WithMinPatternFreq(1))
	o.AddEcosystem(newMockEco("alpha", prim))

	snap, _ := o.Observe(context.Background())

	found := false
	for _, ins := range snap.Insights {
		if ins.Kind == InsightQuality {
			found = true
		}
	}
	if !found {
		t.Error("expected quality trend insight")
	}
}

func TestSnapshots(t *testing.T) {
	o := New(WithMinPatternFreq(1))
	o.AddEcosystem(newMockEco("alpha", samplePrims()...))

	o.Observe(context.Background())
	o.Observe(context.Background())

	snaps := o.Snapshots()
	if len(snaps) != 2 {
		t.Errorf("snapshots = %d, want 2", len(snaps))
	}
}

func TestSnapshots_MaxRetained(t *testing.T) {
	o := New(WithMaxSnapshots(2), WithMinPatternFreq(1))
	o.AddEcosystem(newMockEco("alpha", samplePrims()...))

	for range 5 {
		o.Observe(context.Background())
	}

	if len(o.Snapshots()) != 2 {
		t.Errorf("snapshots = %d, want 2", len(o.Snapshots()))
	}
}

func TestEvents(t *testing.T) {
	o := New(WithMinPatternFreq(1))

	var mu sync.Mutex
	var events []Event
	o.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	o.AddEcosystem(newMockEco("alpha", samplePrims()...))
	o.Observe(context.Background())

	mu.Lock()
	defer mu.Unlock()

	if len(events) == 0 {
		t.Error("expected events")
	}

	foundCompleted := false
	for _, e := range events {
		if e.Type == "observe:completed" {
			foundCompleted = true
		}
	}
	if !foundCompleted {
		t.Error("expected observe:completed event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	o := New()

	var mu sync.Mutex
	count := 0
	unsub := o.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	o.AddEcosystem(newMockEco("a"))
	unsub()
	o.AddEcosystem(newMockEco("b"))

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}

func TestStatus(t *testing.T) {
	o := New(WithMinPatternFreq(1))
	o.AddEcosystem(newMockEco("alpha", samplePrims()...))
	o.Observe(context.Background())

	s := o.Status()
	if s.Ecosystems != 1 {
		t.Errorf("ecosystems = %d, want 1", s.Ecosystems)
	}
	if s.SnapshotCount != 1 {
		t.Errorf("snapshots = %d, want 1", s.SnapshotCount)
	}
	if s.Primitives == 0 {
		t.Error("expected primitives > 0")
	}
}
