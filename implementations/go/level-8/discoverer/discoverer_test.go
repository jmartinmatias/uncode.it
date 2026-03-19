package discoverer

import (
	"context"
	"fmt"
	"sync"
	"testing"
)

// --- Mock Catalog ---

type mockCatalog struct {
	name  string
	prims []Primitive
	err   error
}

func (m *mockCatalog) Primitives(_ context.Context) ([]Primitive, error) {
	if m.err != nil {
		return nil, m.err
	}
	return m.prims, nil
}

func (m *mockCatalog) Name() string { return m.name }

func newMockCatalog(name string, prims ...Primitive) *mockCatalog {
	return &mockCatalog{name: name, prims: prims}
}

func samplePrims() []Primitive {
	return []Primitive{
		{Name: "identity", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "pipe", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 4.5},
		{Name: "map", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 4.0},
		{Name: "validator", Level: 1, Lang: "go", ComposesFrom: []string{"identity", "pipe"}, Tags: []string{"validation"}, Score: 4.0},
		{Name: "router", Level: 1, Lang: "go", ComposesFrom: []string{"pipe", "map"}, Tags: []string{"api"}, Score: 3.5},
	}
}

// --- Tests ---

func TestNew(t *testing.T) {
	d := New()
	s := d.Status()
	if s.Catalogs != 0 {
		t.Errorf("catalogs = %d, want 0", s.Catalogs)
	}
	if s.TotalRuns != 0 {
		t.Errorf("runs = %d, want 0", s.TotalRuns)
	}
}

func TestNew_WithOptions(t *testing.T) {
	d := New(
		WithDomains([]string{"finance", "healthcare"}),
		WithMinConfidence(0.8),
		WithMaxCandidates(5),
	)
	if len(d.domains) != 2 {
		t.Errorf("domains = %d, want 2", len(d.domains))
	}
	if d.minConfidence != 0.8 {
		t.Errorf("minConfidence = %f, want 0.8", d.minConfidence)
	}
	if d.maxCandidates != 5 {
		t.Errorf("maxCandidates = %d, want 5", d.maxCandidates)
	}
}

func TestAddCatalog(t *testing.T) {
	d := New()
	err := d.AddCatalog(newMockCatalog("alpha", samplePrims()...))
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if d.Status().Catalogs != 1 {
		t.Errorf("catalogs = %d, want 1", d.Status().Catalogs)
	}
}

func TestAddCatalog_Nil(t *testing.T) {
	d := New()
	if err := d.AddCatalog(nil); err == nil {
		t.Error("expected error for nil catalog")
	}
}

func TestAddCatalog_EmptyName(t *testing.T) {
	d := New()
	if err := d.AddCatalog(&mockCatalog{name: ""}); err == nil {
		t.Error("expected error for empty name")
	}
}

func TestRemoveCatalog(t *testing.T) {
	d := New()
	d.AddCatalog(newMockCatalog("alpha"))

	if !d.RemoveCatalog("alpha") {
		t.Error("expected true for existing catalog")
	}
	if d.RemoveCatalog("alpha") {
		t.Error("expected false for already-removed")
	}
}

func TestDiscover_Success(t *testing.T) {
	d := New(WithDomains([]string{"security"}), WithMinConfidence(0.1))
	d.AddCatalog(newMockCatalog("alpha", samplePrims()...))

	res, err := d.Discover(context.Background())
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if res == nil {
		t.Fatal("expected result")
	}
	if res.RunAt.IsZero() {
		t.Error("expected non-zero RunAt")
	}
}

func TestDiscover_NoCatalogs(t *testing.T) {
	d := New()
	_, err := d.Discover(context.Background())
	if err == nil {
		t.Error("expected error with no catalogs")
	}
}

func TestDiscover_CancelledContext(t *testing.T) {
	d := New()
	d.AddCatalog(newMockCatalog("alpha", samplePrims()...))

	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	_, err := d.Discover(ctx)
	if err == nil {
		t.Error("expected error for cancelled context")
	}
}

func TestDiscover_CatalogError(t *testing.T) {
	d := New()
	d.AddCatalog(&mockCatalog{name: "broken", err: fmt.Errorf("offline")})

	_, err := d.Discover(context.Background())
	if err == nil {
		t.Error("expected error when all catalogs fail")
	}
}

func TestDiscover_DetectsGaps(t *testing.T) {
	// Many L0 primitives, few L1 -> should detect level gap.
	prims := []Primitive{
		{Name: "a", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "b", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "c", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "d", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
	}
	d := New(WithDomains([]string{"security"}), WithMinConfidence(0.1))
	d.AddCatalog(newMockCatalog("alpha", prims...))

	res, _ := d.Discover(context.Background())
	if len(res.Gaps) == 0 {
		t.Error("expected gaps")
	}
}

func TestDiscover_DomainGaps(t *testing.T) {
	prims := []Primitive{
		{Name: "identity", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
	}
	d := New(WithDomains([]string{"finance", "healthcare"}), WithMinConfidence(0.1))
	d.AddCatalog(newMockCatalog("alpha", prims...))

	res, _ := d.Discover(context.Background())

	foundDomain := false
	for _, g := range res.Gaps {
		if g.Domain == "finance" || g.Domain == "healthcare" {
			foundDomain = true
		}
	}
	if !foundDomain {
		t.Error("expected domain gap")
	}
}

func TestDiscover_GeneratesCandidates(t *testing.T) {
	prims := []Primitive{
		{Name: "a", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "b", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "c", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "d", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
	}
	d := New(WithDomains([]string{"security"}), WithMinConfidence(0.1))
	d.AddCatalog(newMockCatalog("alpha", prims...))

	res, _ := d.Discover(context.Background())
	if len(res.Candidates) == 0 {
		t.Error("expected candidates")
	}
}

func TestDiscover_ValidatesCandidates(t *testing.T) {
	prims := []Primitive{
		{Name: "a", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "b", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "c", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "d", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
	}
	d := New(WithDomains([]string{"security"}), WithMinConfidence(0.1))
	d.AddCatalog(newMockCatalog("alpha", prims...))

	res, _ := d.Discover(context.Background())
	if len(res.Validated) == 0 {
		t.Error("expected validation results")
	}
}

func TestDiscover_MaxCandidates(t *testing.T) {
	prims := []Primitive{
		{Name: "a", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "b", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
		{Name: "c", Level: 0, Lang: "go", Tags: []string{"core"}, Score: 5.0},
	}
	d := New(WithMaxCandidates(1), WithDomains([]string{"security", "finance", "healthcare"}), WithMinConfidence(0.1))
	d.AddCatalog(newMockCatalog("alpha", prims...))

	res, _ := d.Discover(context.Background())
	if len(res.Candidates) > 1 {
		t.Errorf("candidates = %d, want <= 1", len(res.Candidates))
	}
}

func TestRuns(t *testing.T) {
	d := New(WithDomains([]string{"security"}), WithMinConfidence(0.1))
	d.AddCatalog(newMockCatalog("alpha", samplePrims()...))

	d.Discover(context.Background())
	d.Discover(context.Background())

	if len(d.Runs()) != 2 {
		t.Errorf("runs = %d, want 2", len(d.Runs()))
	}
}

func TestStatus(t *testing.T) {
	d := New(WithDomains([]string{"security"}), WithMinConfidence(0.1))
	d.AddCatalog(newMockCatalog("alpha", samplePrims()...))
	d.Discover(context.Background())

	s := d.Status()
	if s.Catalogs != 1 {
		t.Errorf("catalogs = %d, want 1", s.Catalogs)
	}
	if s.TotalRuns != 1 {
		t.Errorf("runs = %d, want 1", s.TotalRuns)
	}
}

func TestEvents(t *testing.T) {
	d := New(WithDomains([]string{"security"}), WithMinConfidence(0.1))

	var mu sync.Mutex
	var events []Event
	d.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	d.AddCatalog(newMockCatalog("alpha", samplePrims()...))
	d.Discover(context.Background())

	mu.Lock()
	defer mu.Unlock()

	if len(events) == 0 {
		t.Error("expected events")
	}

	foundCompleted := false
	for _, e := range events {
		if e.Type == "discover:completed" {
			foundCompleted = true
		}
	}
	if !foundCompleted {
		t.Error("expected discover:completed event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	d := New()

	var mu sync.Mutex
	count := 0
	unsub := d.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	d.AddCatalog(newMockCatalog("a"))
	unsub()
	d.AddCatalog(newMockCatalog("b"))

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}
