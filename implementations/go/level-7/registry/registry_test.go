package registry

import (
	"sync"
	"testing"
)

func prim(name string) PrimitiveMetadata {
	return PrimitiveMetadata{
		Name:        name,
		Level:       0,
		Lang:        "typescript",
		Version:     1,
		Tags:        []string{},
		Description: "The " + name + " primitive",
	}
}

func TestNew(t *testing.T) {
	r := New(Config{})
	if r.config.MaxResults != 10 {
		t.Errorf("default MaxResults = %d, want 10", r.config.MaxResults)
	}
	s := r.Status()
	if s.TotalPrimitives != 0 {
		t.Errorf("total = %d, want 0", s.TotalPrimitives)
	}
}

func TestPublish(t *testing.T) {
	r := New(Config{})
	entry := r.Publish(prim("identity"))

	if entry.Primitive.Name != "identity" {
		t.Errorf("name = %q, want identity", entry.Primitive.Name)
	}
	if entry.Deprecated {
		t.Error("should not be deprecated")
	}
	if r.Status().TotalPrimitives != 1 {
		t.Errorf("total = %d, want 1", r.Status().TotalPrimitives)
	}
}

func TestPublish_TracksDependents(t *testing.T) {
	r := New(Config{})
	r.Publish(prim("identity"))
	r.Publish(PrimitiveMetadata{
		Name: "pipe", Level: 1, Lang: "typescript", Version: 1,
		ComposesFrom: []string{"identity"}, Description: "pipe",
	})

	deps := r.Dependents("identity")
	if len(deps) != 1 || deps[0] != "pipe" {
		t.Errorf("dependents = %v, want [pipe]", deps)
	}
}

func TestFind_Match(t *testing.T) {
	r := New(Config{})
	r.Publish(PrimitiveMetadata{
		Name: "validator", Level: 2, Lang: "typescript", Version: 1,
		Tags: []string{"validation", "financial"}, Description: "Validates financial data",
	})
	r.Publish(prim("identity"))

	results := r.Find("financial validation")
	if len(results) == 0 {
		t.Fatal("expected results")
	}
	if results[0].Primitive.Name != "validator" {
		t.Errorf("first result = %q, want validator", results[0].Primitive.Name)
	}
}

func TestFind_NoMatch(t *testing.T) {
	r := New(Config{})
	r.Publish(prim("identity"))

	results := r.Find("quantum entanglement")
	if len(results) != 0 {
		t.Errorf("expected no results, got %d", len(results))
	}
}

func TestFind_Cache(t *testing.T) {
	r := New(Config{})
	r.Publish(prim("identity"))

	r.Find("identity")
	results := r.Find("identity")
	if len(results) != 1 {
		t.Errorf("cached results = %d, want 1", len(results))
	}
}

func TestFind_ExcludesDeprecated(t *testing.T) {
	r := New(Config{})
	r.Publish(PrimitiveMetadata{
		Name: "old", Level: 0, Lang: "typescript", Version: 1,
		Tags: []string{"validation"}, Description: "old validator",
	})
	r.Deprecate("old")

	results := r.Find("validation")
	if len(results) != 0 {
		t.Errorf("expected no results for deprecated, got %d", len(results))
	}
}

func TestResolve(t *testing.T) {
	r := New(Config{})
	r.Publish(prim("identity"))

	entry := r.Resolve("identity", "")
	if entry == nil {
		t.Fatal("expected entry")
	}
	if entry.Primitive.Name != "identity" {
		t.Errorf("name = %q, want identity", entry.Primitive.Name)
	}
}

func TestResolve_ByLang(t *testing.T) {
	r := New(Config{})
	r.Publish(PrimitiveMetadata{Name: "identity", Level: 0, Lang: "typescript", Version: 1, Description: "ts"})
	r.Publish(PrimitiveMetadata{Name: "identity", Level: 0, Lang: "python", Version: 1, Description: "py"})

	entry := r.Resolve("identity", "python")
	if entry == nil {
		t.Fatal("expected entry")
	}
	if entry.Primitive.Lang != "python" {
		t.Errorf("lang = %q, want python", entry.Primitive.Lang)
	}
}

func TestResolve_NotFound(t *testing.T) {
	r := New(Config{})
	if r.Resolve("nope", "") != nil {
		t.Error("expected nil")
	}
}

func TestCheckBreaking(t *testing.T) {
	r := New(Config{})
	r.Publish(PrimitiveMetadata{
		Name: "identity", Level: 0, Lang: "typescript", Version: 1,
		ComposesFrom: []string{"core"}, Description: "identity",
	})
	r.Publish(PrimitiveMetadata{
		Name: "pipe", Level: 1, Lang: "typescript", Version: 1,
		ComposesFrom: []string{"identity"}, Description: "pipe",
	})

	changes := r.CheckBreaking("identity", []string{})
	if len(changes) == 0 {
		t.Fatal("expected breaking changes")
	}
	if changes[0].Dependent != "pipe" {
		t.Errorf("dependent = %q, want pipe", changes[0].Dependent)
	}
}

func TestCheckBreaking_NoDependents(t *testing.T) {
	r := New(Config{})
	r.Publish(prim("identity"))

	changes := r.CheckBreaking("identity", []string{})
	if len(changes) != 0 {
		t.Errorf("expected no changes, got %d", len(changes))
	}
}

func TestDeprecate(t *testing.T) {
	r := New(Config{})
	r.Publish(prim("old"))

	if !r.Deprecate("old") {
		t.Error("expected true")
	}
	if r.Deprecate("nope") {
		t.Error("expected false for unknown")
	}
}

func TestEvents(t *testing.T) {
	r := New(Config{})

	var mu sync.Mutex
	var events []Event
	r.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	r.Publish(prim("identity"))

	mu.Lock()
	defer mu.Unlock()
	if len(events) == 0 {
		t.Error("expected events")
	}

	found := false
	for _, e := range events {
		if e.Type == "primitive:published" {
			found = true
		}
	}
	if !found {
		t.Error("expected primitive:published event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	r := New(Config{})

	var mu sync.Mutex
	count := 0
	unsub := r.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	r.Publish(prim("a"))
	unsub()
	r.Publish(prim("b"))

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}
