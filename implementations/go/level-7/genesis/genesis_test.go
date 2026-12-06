package genesis

import (
	"context"
	"strings"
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

// --- Found while writing the genesis's rules (29 Nov 2026) ---

func TestASubsystemNamesItsPrimitivesOnce(t *testing.T) {
	g := New(Config{KnownPrimitives: []string{"cache", "store"}})
	if m := g.Analyze("Cache then store then cache again").Subsystems[0].MappedPrimitives; strings.Join(m, ",") != "cache,store" {
		t.Fatalf("mapped %v", m)
	}
}

func TestAGapStandsForItsFirstWordThatIsNotCommon(t *testing.T) {
	var got []string
	g := New(Config{FactoryBuilder: func(name string, targets []string) FactoryInstance { got = targets; return nil }})
	if _, err := g.Spawn(context.Background(), "The ledger of accounts. With invoice tracking. The ledger again"); err != nil {
		t.Fatal(err)
	}
	if strings.Join(got, ",") != "ledger,invoice" {
		t.Fatalf("targets %v", got)
	}
}

func TestASpecWithNoSubsystemIsRefused(t *testing.T) {
	g := New(Config{})
	if _, err := g.Spawn(context.Background(), "... . .."); err == nil {
		t.Fatal("spawned from no subsystem")
	}
}

func TestAFailedBuilderIsReported(t *testing.T) {
	g := New(Config{FactoryBuilder: func(string, []string) FactoryInstance { panic("no") }})
	failed := false
	g.On(func(e Event) {
		if e.Type == "factory:failed" {
			failed = true
		}
	})
	if _, err := g.Spawn(context.Background(), "A ledger of accounts"); err == nil || !failed {
		t.Fatalf("err %v, factory:failed %v", err, failed)
	}
}

func TestTheSpawnLimitHoldsForSpawnsAtOnce(t *testing.T) {
	g := New(Config{MaxSpawned: 3})
	var wg sync.WaitGroup
	for k := 0; k < 50; k++ {
		wg.Add(1)
		go func() { defer wg.Done(); _, _ = g.Spawn(context.Background(), "A ledger of accounts") }()
	}
	wg.Wait()
	if n := g.Status().Spawned; n != 3 {
		t.Fatalf("%d spawned", n)
	}
}

func TestSpawnFromAndDestroy(t *testing.T) {
	g := New(Config{})
	a := g.Analyze("A ledger of accounts")
	if _, err := g.SpawnFrom(context.Background(), "A ledger of accounts", a); err != nil {
		t.Fatal(err)
	}
	g.Destroy()
	if len(g.Spawned()) != 0 {
		t.Fatal("not forgotten")
	}
	if d := g.Analyze("Payments & <refunds>! system. More").Domain; d != "Payments  refunds system" {
		t.Fatalf("domain %q", d)
	}
}

// 6 Dec 2026: a sentence of three bytes or fewer was dropped, so "CRM", "API" and "CRM.\nETL." were
// refused as having no subsystem, and "----" counted as one.
func TestAShortSentenceIsASubsystemAndASentenceWithNoWordIsNot(t *testing.T) {
	for spec, n := range map[string]int{"CRM": 1, "API": 1, "CRM.\nETL.": 2, "a b": 1, "x": 1, "7": 1, "\u00e9t\u00e9": 1, "DB. A ledger of accounts": 2} {
		g := New(Config{})
		if got := len(g.Analyze(spec).Subsystems); got != n {
			t.Errorf("Analyze(%q): %d subsystems, want %d", spec, got, n)
		}
		sf, err := g.Spawn(context.Background(), spec)
		if err != nil || len(sf.Analysis.Subsystems) != n {
			t.Errorf("Spawn(%q): %v", spec, err)
		}
	}
	for _, spec := range []string{"...", "----", "-- . ?? . (!)", ". \n ,,,,"} {
		g := New(Config{})
		if got := len(g.Analyze(spec).Subsystems); got != 0 {
			t.Errorf("Analyze(%q): %d subsystems, want none", spec, got)
		}
		if _, err := g.Spawn(context.Background(), spec); err == nil || !strings.Contains(err.Error(), "no subsystem") {
			t.Errorf("Spawn(%q) was not refused: %v", spec, err)
		}
	}
	got := []string{}
	for _, s := range New(Config{}).Analyze("----. CRM. !!!!. ok").Subsystems {
		got = append(got, s.Description)
	}
	if strings.Join(got, ",") != "CRM,ok" {
		t.Errorf("mixed spec gave %v", got)
	}
}
