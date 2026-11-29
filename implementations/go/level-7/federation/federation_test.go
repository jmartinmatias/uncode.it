package federation

import (
	"context"
	"strings"
	"sync"
	"testing"
)

// --- Test Factory Mock ---

type mockFactory struct {
	buildFn func(ctx context.Context, lang string, level int, primitive string) (BuildResult, error)
}

func (m *mockFactory) Build(ctx context.Context, lang string, level int, primitive string) (BuildResult, error) {
	if m.buildFn != nil {
		return m.buildFn(ctx, lang, level, primitive)
	}
	return BuildResult{
		OK: true, Lang: lang, Level: level, Primitive: primitive,
		Output: "package " + primitive,
	}, nil
}

func (m *mockFactory) Status() FactoryStatus {
	return FactoryStatus{State: "idle"}
}

func newMockFactory() *mockFactory {
	return &mockFactory{}
}

func tsCaps() Capabilities {
	return Capabilities{Languages: []string{"typescript"}, Levels: []int{0, 1}}
}

// --- Tests ---

func TestNew(t *testing.T) {
	f := New(Config{})
	if f.config.RoutingStrategy != "capability" {
		t.Errorf("default strategy = %q, want capability", f.config.RoutingStrategy)
	}
	s := f.Status()
	if s.Factories != 0 {
		t.Errorf("factories = %d, want 0", s.Factories)
	}
}

func TestAddFactory(t *testing.T) {
	f := New(Config{})
	f.AddFactory("ts", newMockFactory(), tsCaps())

	s := f.Status()
	if s.Factories != 1 {
		t.Errorf("factories = %d, want 1", s.Factories)
	}
	if s.Healthy != 1 {
		t.Errorf("healthy = %d, want 1", s.Healthy)
	}
}

func TestRemoveFactory(t *testing.T) {
	f := New(Config{})
	f.AddFactory("ts", newMockFactory(), tsCaps())

	if !f.RemoveFactory("ts") {
		t.Error("expected true for existing factory")
	}
	if f.RemoveFactory("ts") {
		t.Error("expected false for already-removed factory")
	}
	if f.Status().Factories != 0 {
		t.Error("expected 0 factories after removal")
	}
}

func TestRoute_Success(t *testing.T) {
	f := New(Config{})
	f.AddFactory("ts", newMockFactory(), tsCaps())

	ctx := context.Background()
	result, err := f.Route(ctx, RouteRequest{Lang: "typescript", Level: 0, Primitive: "identity"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if !result.OK {
		t.Error("expected OK result")
	}
	if result.FactoryName != "ts" {
		t.Errorf("factory = %q, want ts", result.FactoryName)
	}
}

func TestRoute_NoMatch(t *testing.T) {
	f := New(Config{})
	f.AddFactory("ts", newMockFactory(), tsCaps())

	ctx := context.Background()
	result, err := f.Route(ctx, RouteRequest{Lang: "rust", Level: 0, Primitive: "identity"})
	if err == nil {
		t.Fatal("expected error")
	}
	if result.OK {
		t.Error("expected not OK")
	}
}

func TestRoute_PrefersDomain(t *testing.T) {
	f := New(Config{RoutingStrategy: "domain"})
	f.AddFactory("general", newMockFactory(), tsCaps())
	f.AddFactory("finance", newMockFactory(), Capabilities{
		Languages: []string{"typescript"}, Levels: []int{0}, Domain: "finance",
	})

	ctx := context.Background()
	result, err := f.Route(ctx, RouteRequest{
		Lang: "typescript", Level: 0, Primitive: "identity", Domain: "finance",
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if result.FactoryName != "finance" {
		t.Errorf("routed to %q, want finance", result.FactoryName)
	}
}

func TestBroadcast(t *testing.T) {
	f := New(Config{})
	f.AddFactory("a", newMockFactory(), tsCaps())
	f.AddFactory("b", newMockFactory(), tsCaps())

	ctx := context.Background()
	results := f.Broadcast(ctx, BroadcastUpdate{Type: "health-check"})
	if len(results) != 2 {
		t.Errorf("got %d results, want 2", len(results))
	}
	for _, r := range results {
		if !r.Applied {
			t.Errorf("factory %q not applied", r.Factory)
		}
	}
}

func TestStatus(t *testing.T) {
	f := New(Config{})
	f.AddFactory("ts", newMockFactory(), tsCaps())

	ctx := context.Background()
	f.Route(ctx, RouteRequest{Lang: "typescript", Level: 0, Primitive: "identity"})

	s := f.Status()
	if s.TotalBuilds != 1 {
		t.Errorf("total builds = %d, want 1", s.TotalBuilds)
	}
}

func TestFactories(t *testing.T) {
	f := New(Config{})
	f.AddFactory("a", newMockFactory(), tsCaps())
	f.AddFactory("b", newMockFactory(), tsCaps())

	names := f.Factories()
	if len(names) != 2 {
		t.Errorf("got %d factories, want 2", len(names))
	}
}

func TestEvents(t *testing.T) {
	f := New(Config{})

	var mu sync.Mutex
	var events []Event
	f.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	f.AddFactory("ts", newMockFactory(), tsCaps())

	ctx := context.Background()
	f.Route(ctx, RouteRequest{Lang: "typescript", Level: 0, Primitive: "identity"})

	mu.Lock()
	defer mu.Unlock()
	if len(events) == 0 {
		t.Error("expected events")
	}

	foundRouted := false
	for _, e := range events {
		if e.Type == "request:routed" {
			foundRouted = true
		}
	}
	if !foundRouted {
		t.Error("expected request:routed event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	f := New(Config{})

	var mu sync.Mutex
	count := 0
	unsub := f.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	f.AddFactory("a", newMockFactory(), tsCaps())
	unsub()
	f.AddFactory("b", newMockFactory(), tsCaps())

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}

// --- Found while writing the federation's rules (29 Nov 2026) ---

func TestASecondFactoryOfTheSameNameIsRefused(t *testing.T) {
	f := New(Config{})
	if err := f.AddFactory("a", newMockFactory(), tsCaps()); err != nil {
		t.Fatal(err)
	}
	if err := f.AddFactory("a", newMockFactory(), tsCaps()); err == nil {
		t.Fatal("a second factory a got in")
	}
	if err := f.AddFactory("b", newMockFactory(), Capabilities{}); err == nil {
		t.Fatal("a factory with no language got in")
	}
}

func TestThePoolHasALimit(t *testing.T) {
	f := New(Config{MaxFactories: 1})
	_ = f.AddFactory("a", newMockFactory(), tsCaps())
	if err := f.AddFactory("b", newMockFactory(), tsCaps()); err == nil {
		t.Fatal("the pool went past its limit")
	}
}

func TestUnderLoadABusyFactoryIsStillChosenWhenItIsTheOnlyOne(t *testing.T) {
	f := New(Config{RoutingStrategy: "load"})
	_ = f.AddFactory("only", newMockFactory(), tsCaps())
	for k := 0; k < 12; k++ {
		if r, _ := f.Route(context.Background(), RouteRequest{Lang: "typescript", Level: 5, Primitive: "p"}); r.FactoryName != "only" {
			t.Fatalf("route %d went to %q", k, r.FactoryName)
		}
	}
}

func TestTiesAndListsFollowTheOrderOfAdding(t *testing.T) {
	for k := 0; k < 20; k++ {
		f := New(Config{})
		for _, n := range []string{"e", "d", "c", "b", "a"} {
			_ = f.AddFactory(n, newMockFactory(), tsCaps())
		}
		if got := strings.Join(f.Factories(), ""); got != "edcba" {
			t.Fatalf("Factories %q", got)
		}
		if r, _ := f.Route(context.Background(), RouteRequest{Lang: "typescript", Level: 0, Primitive: "p"}); r.FactoryName != "e" {
			t.Fatalf("a tie went to %q", r.FactoryName)
		}
		got := ""
		for _, r := range f.Broadcast(context.Background(), BroadcastUpdate{Type: "config-change"}) {
			got += r.Factory
		}
		if got != "edcba" {
			t.Fatalf("broadcast results %q", got)
		}
	}
}

func TestDestroyEmptiesThePool(t *testing.T) {
	f := New(Config{})
	_ = f.AddFactory("a", newMockFactory(), tsCaps())
	f.Destroy()
	if len(f.Factories()) != 0 || f.Status().Factories != 0 {
		t.Fatal("the pool is not empty")
	}
}

// Nothing in the spec's operations makes a factory offline; the state is set by hand here.
func TestAnOfflineFactoryIsNeverChosen(t *testing.T) {
	f := New(Config{})
	_ = f.AddFactory("a", newMockFactory(), Capabilities{Languages: []string{"typescript"}, Levels: []int{0}})
	_ = f.AddFactory("b", newMockFactory(), Capabilities{Languages: []string{"typescript"}, Levels: []int{1}})
	f.pool["a"].Health = Offline
	if r, _ := f.Route(context.Background(), RouteRequest{Lang: "typescript", Level: 0, Primitive: "p"}); r.FactoryName != "b" {
		t.Fatalf("went to %q", r.FactoryName)
	}
	f.pool["b"].Health = Offline
	if r, _ := f.Route(context.Background(), RouteRequest{Lang: "typescript", Level: 0, Primitive: "p"}); r.FactoryName != "none" {
		t.Fatalf("went to %q", r.FactoryName)
	}
}
