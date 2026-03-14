// Package registry provides a semantic primitive marketplace — the Level 7
// ecosystem primitive that stores locked primitives with composition graphs
// and metadata, supports semantic search, lineage tracking, and breaking
// change detection.
//
// Composes from:
//   - L5 web-service patterns (registry API surface)
//   - L4 data-pipeline patterns (indexing)
//   - L3 store patterns (catalog)
//   - L3 cache patterns (search caching)
//   - L2 matcher patterns (semantic matching)
package registry

import (
	"fmt"
	"sort"
	"strings"
	"sync"
	"time"
)

// --- Types ---

// PrimitiveMetadata describes a registered primitive.
type PrimitiveMetadata struct {
	Name         string   `json:"name"`
	Level        int      `json:"level"`
	Lang         string   `json:"lang"`
	Version      int      `json:"version"`
	ComposesFrom []string `json:"composes_from"`
	Tags         []string `json:"tags"`
	Description  string   `json:"description"`
	Code         string   `json:"code,omitempty"`
	Score        float64  `json:"score,omitempty"`
	LockedAt     int64    `json:"locked_at,omitempty"`
}

// Entry is a stored primitive with its dependents and status.
type Entry struct {
	Primitive  PrimitiveMetadata `json:"primitive"`
	Dependents []string          `json:"dependents"`
	Deprecated bool              `json:"deprecated"`
}

// BreakingChange describes a detected breaking change.
type BreakingChange struct {
	Primitive string `json:"primitive"`
	Dependent string `json:"dependent"`
	Reason    string `json:"reason"`
}

// Status reports registry state.
type Status struct {
	TotalPrimitives   int `json:"total_primitives"`
	TotalDependencies int `json:"total_dependencies"`
	Deprecated        int `json:"deprecated"`
}

// Event represents a registry lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Config configures the registry.
type Config struct {
	MaxResults int // default 10
}

// --- Event Bus (inline L4 pattern) ---

type eventBus struct {
	mu     sync.RWMutex
	subs   map[uint64]func(Event)
	nextID uint64
}

func newEventBus() *eventBus {
	return &eventBus{subs: make(map[uint64]func(Event))}
}

func (b *eventBus) emit(e Event) {
	e.Time = time.Now()
	b.mu.RLock()
	fns := make([]func(Event), 0, len(b.subs))
	for _, fn := range b.subs {
		fns = append(fns, fn)
	}
	b.mu.RUnlock()
	for _, fn := range fns {
		func() {
			defer func() { recover() }()
			fn(e)
		}()
	}
}

func (b *eventBus) subscribe(fn func(Event)) func() {
	b.mu.Lock()
	id := b.nextID
	b.nextID++
	b.subs[id] = fn
	b.mu.Unlock()
	return func() {
		b.mu.Lock()
		delete(b.subs, id)
		b.mu.Unlock()
	}
}

// --- Helpers ---

func entryKey(name, lang string) string {
	return lang + ":" + name
}

func tokenize(text string) []string {
	lower := strings.ToLower(text)
	fields := strings.FieldsFunc(lower, func(r rune) bool {
		switch r {
		case ' ', '-', '_', ',', '.', ':', ';':
			return true
		}
		return false
	})
	result := make([]string, 0, len(fields))
	for _, f := range fields {
		if len(f) > 0 {
			result = append(result, f)
		}
	}
	return result
}

func matchScore(tokens []string, meta PrimitiveMetadata) int {
	parts := []string{meta.Name, meta.Description}
	parts = append(parts, meta.Tags...)
	parts = append(parts, meta.ComposesFrom...)
	haystack := strings.ToLower(strings.Join(parts, " "))

	score := 0
	for _, tok := range tokens {
		if strings.Contains(haystack, tok) {
			score++
		}
	}
	return score
}

// --- Registry ---

// Registry is the semantic primitive marketplace.
type Registry struct {
	mu          sync.RWMutex
	config      Config
	catalog     map[string]*Entry
	searchCache map[string][]*Entry
	events      *eventBus
}

// New creates a Registry with the given configuration.
func New(cfg Config) *Registry {
	if cfg.MaxResults == 0 {
		cfg.MaxResults = 10
	}
	return &Registry{
		config:      cfg,
		catalog:     make(map[string]*Entry),
		searchCache: make(map[string][]*Entry),
		events:      newEventBus(),
	}
}

// Publish registers a primitive in the catalog.
func (r *Registry) Publish(meta PrimitiveMetadata) (*Entry, error) {
	if meta.Name == "" {
		return nil, fmt.Errorf("primitive name must not be empty")
	}
	if meta.Lang == "" {
		return nil, fmt.Errorf("primitive lang must not be empty")
	}

	if meta.LockedAt == 0 {
		meta.LockedAt = time.Now().UnixMilli()
	}

	entry := &Entry{
		Primitive:  meta,
		Dependents: []string{},
	}

	key := entryKey(meta.Name, meta.Lang)

	r.mu.Lock()
	r.catalog[key] = entry
	r.searchCache = make(map[string][]*Entry) // invalidate

	// Track dependents
	for _, dep := range meta.ComposesFrom {
		for _, existing := range r.catalog {
			if existing.Primitive.Name == dep {
				found := false
				for _, d := range existing.Dependents {
					if d == meta.Name {
						found = true
						break
					}
				}
				if !found {
					existing.Dependents = append(existing.Dependents, meta.Name)
				}
			}
		}
	}
	r.mu.Unlock()

	r.events.emit(Event{Type: "primitive:published", Message: meta.Name})
	return entry, nil
}

// Find performs semantic search across the catalog.
func (r *Registry) Find(query string) []*Entry {
	r.mu.RLock()
	cached, ok := r.searchCache[query]
	r.mu.RUnlock()

	if ok {
		r.events.emit(Event{Type: "search:hit", Message: query})
		return cached
	}

	tokens := tokenize(query)

	type scored struct {
		entry *Entry
		score int
	}

	r.mu.RLock()
	var results []scored
	for _, entry := range r.catalog {
		if entry.Deprecated {
			continue
		}
		s := matchScore(tokens, entry.Primitive)
		if s > 0 {
			results = append(results, scored{entry, s})
		}
	}
	r.mu.RUnlock()

	// Sort by score descending
	sort.Slice(results, func(i, j int) bool {
		return results[i].score > results[j].score
	})

	limit := r.config.MaxResults
	if limit > len(results) {
		limit = len(results)
	}

	entries := make([]*Entry, limit)
	for i := 0; i < limit; i++ {
		entries[i] = results[i].entry
	}

	r.mu.Lock()
	if len(r.searchCache) > 1000 {
		r.searchCache = make(map[string][]*Entry)
	}
	r.searchCache[query] = entries
	r.mu.Unlock()

	if len(entries) > 0 {
		r.events.emit(Event{Type: "search:hit", Message: query})
	} else {
		r.events.emit(Event{Type: "search:miss", Message: query})
	}

	return entries
}

// Resolve finds a primitive by name, optionally filtered by language.
func (r *Registry) Resolve(name, lang string) *Entry {
	r.mu.RLock()
	defer r.mu.RUnlock()

	if lang != "" {
		return r.catalog[entryKey(name, lang)]
	}

	for _, entry := range r.catalog {
		if entry.Primitive.Name == name && !entry.Deprecated {
			return entry
		}
	}
	return nil
}

// Dependents returns primitives that depend on the named primitive.
func (r *Registry) Dependents(name string) []string {
	r.mu.RLock()
	defer r.mu.RUnlock()

	deps := make(map[string]bool)
	for _, entry := range r.catalog {
		if entry.Primitive.Name == name {
			for _, d := range entry.Dependents {
				deps[d] = true
			}
		}
	}

	result := make([]string, 0, len(deps))
	for d := range deps {
		result = append(result, d)
	}
	return result
}

// CheckBreaking detects breaking changes if composition dependencies change.
func (r *Registry) CheckBreaking(name string, newComposesFrom []string) []BreakingChange {
	newSet := make(map[string]bool, len(newComposesFrom))
	for _, c := range newComposesFrom {
		newSet[c] = true
	}

	deps := r.Dependents(name)
	if len(deps) == 0 {
		return nil
	}

	var changes []BreakingChange

	r.mu.RLock()
	for _, entry := range r.catalog {
		if entry.Primitive.Name == name {
			var removed []string
			for _, c := range entry.Primitive.ComposesFrom {
				if !newSet[c] {
					removed = append(removed, c)
				}
			}
			if len(removed) > 0 {
				for _, dep := range deps {
					changes = append(changes, BreakingChange{
						Primitive: name,
						Dependent: dep,
						Reason:    "Removed: " + strings.Join(removed, ", "),
					})
				}
			}
		}
	}
	r.mu.RUnlock()

	if len(changes) > 0 {
		r.events.emit(Event{Type: "breaking:detected", Message: name})
	}

	return changes
}

// Deprecate marks a primitive as deprecated.
func (r *Registry) Deprecate(name string) bool {
	r.mu.Lock()
	found := false
	for _, entry := range r.catalog {
		if entry.Primitive.Name == name {
			entry.Deprecated = true
			found = true
		}
	}

	if found {
		r.searchCache = make(map[string][]*Entry)
	}
	r.mu.Unlock()

	if found {
		r.events.emit(Event{Type: "primitive:deprecated", Message: name})
	}
	return found
}

// Status returns the registry's current status.
func (r *Registry) Status() Status {
	r.mu.RLock()
	defer r.mu.RUnlock()

	var totalDeps, deprecated int
	for _, entry := range r.catalog {
		totalDeps += len(entry.Dependents)
		if entry.Deprecated {
			deprecated++
		}
	}

	return Status{
		TotalPrimitives:   len(r.catalog),
		TotalDependencies: totalDeps,
		Deprecated:        deprecated,
	}
}

// On subscribes to registry events.
func (r *Registry) On(fn func(Event)) func() {
	return r.events.subscribe(fn)
}
