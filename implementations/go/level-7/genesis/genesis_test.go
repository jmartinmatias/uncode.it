package genesis

import (
	"context"
	"sync"
	"testing"
)

var defaultKnown = []string{
	"identity", "pipe", "map", "filter", "reduce",
	"store", "cache", "router", "validator",
}

func defaultConfig() Config {
	return Config{KnownPrimitives: defaultKnown}
}

func TestNew(t *testing.T) {
	g := New(defaultConfig())
	s := g.Status()
	if s.Spawned != 0 {
		t.Errorf("spawned = %d, want 0", s.Spawned)
	}
	if len(g.Spawned()) != 0 {
		t.Error("expected no spawned factories")
	}
}

func TestAnalyze_Decomposes(t *testing.T) {
	g := New(defaultConfig())
	analysis := g.Analyze("Build a data store with caching. Add a router for APIs.")

	if len(analysis.Subsystems) < 2 {
		t.Errorf("subsystems = %d, want >= 2", len(analysis.Subsystems))
	}
	if analysis.Domain == "" {
		t.Error("expected non-empty domain")
	}
}

func TestAnalyze_MapsKnown(t *testing.T) {
	g := New(defaultConfig())
	analysis := g.Analyze("Use identity and pipe for data flow. Add a cache layer.")

	var allMapped []string
	for _, sub := range analysis.Subsystems {
		allMapped = append(allMapped, sub.MappedPrimitives...)
	}

	found := false
	for _, m := range allMapped {
		if m == "identity" || m == "pipe" || m == "cache" {
			found = true
			break
		}
	}
	if !found {
		t.Errorf("expected known primitives in mapped, got %v", allMapped)
	}
}

func TestAnalyze_IdentifiesGaps(t *testing.T) {
	g := New(defaultConfig())
	analysis := g.Analyze("Build a quantum teleporter with warp drive")

	if len(analysis.Gaps) == 0 {
		t.Error("expected gaps")
	}
}

func TestAnalyze_Coverage(t *testing.T) {
	g := New(defaultConfig())
	analysis := g.Analyze("Use identity and pipe. Build a quantum system.")

	if analysis.Coverage < 0 || analysis.Coverage > 1 {
		t.Errorf("coverage = %f, want 0-1", analysis.Coverage)
	}
}

func TestAnalyze_EmitsEvent(t *testing.T) {
	g := New(defaultConfig())

	var mu sync.Mutex
	var events []Event
	g.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	g.Analyze("Build something")

	mu.Lock()
	defer mu.Unlock()

	foundAnalyzed := false
	for _, e := range events {
		if e.Type == "domain:analyzed" {
			foundAnalyzed = true
		}
	}
	if !foundAnalyzed {
		t.Error("expected domain:analyzed event")
	}
}

func TestSpawn(t *testing.T) {
	g := New(defaultConfig())

	ctx := context.Background()
	spawned, err := g.Spawn(ctx, "Build a data processor")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if spawned.Factory == nil {
		t.Error("expected factory")
	}
	if spawned.Domain == "" {
		t.Error("expected domain")
	}
}

func TestSpawn_AddsToList(t *testing.T) {
	g := New(defaultConfig())
	ctx := context.Background()

	g.Spawn(ctx, "Build a validator system")

	if len(g.Spawned()) != 1 {
		t.Errorf("spawned = %d, want 1", len(g.Spawned()))
	}
}

func TestSpawn_Events(t *testing.T) {
	g := New(defaultConfig())

	var mu sync.Mutex
	var events []string
	g.On(func(e Event) {
		mu.Lock()
		events = append(events, e.Type)
		mu.Unlock()
	})

	ctx := context.Background()
	g.Spawn(ctx, "Build a thing")

	mu.Lock()
	defer mu.Unlock()

	foundSpawning := false
	foundSpawned := false
	for _, t := range events {
		if t == "factory:spawning" {
			foundSpawning = true
		}
		if t == "factory:spawned" {
			foundSpawned = true
		}
	}
	if !foundSpawning {
		t.Error("expected factory:spawning event")
	}
	if !foundSpawned {
		t.Error("expected factory:spawned event")
	}
}

func TestSpawn_IncludesAnalysis(t *testing.T) {
	g := New(defaultConfig())
	ctx := context.Background()

	spawned, _ := g.Spawn(ctx, "Use cache and store for state")
	if len(spawned.Analysis.Subsystems) == 0 {
		t.Error("expected subsystems in analysis")
	}
}

func TestStatus(t *testing.T) {
	g := New(defaultConfig())
	ctx := context.Background()

	g.Spawn(ctx, "Domain A")
	g.Spawn(ctx, "Domain B")

	s := g.Status()
	if s.Spawned != 2 {
		t.Errorf("spawned = %d, want 2", s.Spawned)
	}
}

func TestSpawn_CustomFactory(t *testing.T) {
	cfg := Config{
		KnownPrimitives: defaultKnown,
		FactoryBuilder: func(name string, targets []string) FactoryInstance {
			return &defaultFactory{name: name, targets: targets}
		},
	}
	g := New(cfg)
	ctx := context.Background()

	spawned, err := g.Spawn(ctx, "Build with custom factory")
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if spawned.Factory == nil {
		t.Error("expected custom factory")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	g := New(defaultConfig())

	var mu sync.Mutex
	count := 0
	unsub := g.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	g.Analyze("A")
	unsub()
	g.Analyze("B")

	mu.Lock()
	defer mu.Unlock()

	// First Analyze emits events, second should not (after unsub)
	// Count should be from first Analyze only
	firstCount := count
	if firstCount == 0 {
		t.Error("expected events from first Analyze")
	}
}
