// Package genesis provides the factory-of-factories — the Level 7 ecosystem
// primitive that takes a domain specification, decomposes it into subsystems,
// maps subsystems to existing primitives, and spawns a specialized L6 factory.
//
// Composes from:
//   - L6 factory + council + evolver (spawned factory template)
//   - L5 agent patterns (domain decomposition)
//   - L4 task-engine patterns (factory construction DAG)
package genesis

import (
	"context"
	"fmt"
	"strings"
	"sync"
	"time"
)

// --- Types ---

// Subsystem represents a decomposed part of a domain.
type Subsystem struct {
	Name             string   `json:"name"`
	Description      string   `json:"description"`
	MappedPrimitives []string `json:"mapped_primitives"`
	Gaps             []string `json:"gaps"`
}

// DomainAnalysis is the result of analyzing a domain specification.
type DomainAnalysis struct {
	Domain     string      `json:"domain"`
	Subsystems []Subsystem `json:"subsystems"`
	Coverage   float64     `json:"coverage"`
	Gaps       []string    `json:"gaps"`
}

// SpawnedFactory tracks a factory created by genesis.
type SpawnedFactory struct {
	Name      string          `json:"name"`
	Domain    string          `json:"domain"`
	Factory   FactoryInstance `json:"factory"`
	Analysis  DomainAnalysis  `json:"analysis"`
	SpawnedAt time.Time       `json:"spawned_at"`
}

// FactoryInstance is the interface for spawned factories.
type FactoryInstance interface {
	Build(ctx context.Context, lang string, level int, primitive string) error
}

// GenesisStatus reports genesis state.
type GenesisStatus struct {
	Spawned         int `json:"spawned"`
	TotalSubsystems int `json:"total_subsystems"`
	TotalGaps       int `json:"total_gaps"`
}

// Event represents a genesis lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Config configures genesis.
type Config struct {
	KnownPrimitives []string
	FactoryBuilder  func(name string, targets []string) FactoryInstance
	MaxSpawned      int // default 100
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

func extractDomain(spec string) string {
	parts := strings.SplitN(spec, ".", 2)
	first := strings.SplitN(parts[0], "\n", 2)[0]
	first = strings.TrimSpace(first)
	if len(first) > 50 {
		return first[:50]
	}
	return first
}

func decomposeSpec(spec string, known map[string]bool) []Subsystem {
	// Split by sentences/newlines
	parts := strings.FieldsFunc(spec, func(r rune) bool {
		return r == '.' || r == '\n'
	})

	var subsystems []Subsystem
	for _, part := range parts {
		section := strings.TrimSpace(part)
		if len(section) < 4 {
			continue
		}

		words := strings.FieldsFunc(strings.ToLower(section), func(r rune) bool {
			return r == ' ' || r == '-' || r == '_' || r == ','
		})

		var mapped []string
		for _, w := range words {
			if known[w] {
				mapped = append(mapped, w)
			}
		}

		var gaps []string
		if len(mapped) == 0 {
			gaps = []string{section}
		}

		name := section
		if len(name) > 40 {
			name = name[:40]
		}

		subsystems = append(subsystems, Subsystem{
			Name:             name,
			Description:      section,
			MappedPrimitives: mapped,
			Gaps:             gaps,
		})
	}

	return subsystems
}

// --- Default Factory ---

type defaultFactory struct {
	name    string
	targets []string
}

func (f *defaultFactory) Build(ctx context.Context, lang string, level int, primitive string) error {
	return nil
}

// --- Genesis ---

// Genesis is the factory-of-factories.
type Genesis struct {
	mu         sync.RWMutex
	config     Config
	known      map[string]bool
	spawned    []*SpawnedFactory
	maxSpawned int
	events     *eventBus
}

// New creates a Genesis with the given configuration.
func New(cfg Config) *Genesis {
	known := make(map[string]bool, len(cfg.KnownPrimitives))
	for _, p := range cfg.KnownPrimitives {
		known[strings.ToLower(p)] = true
	}
	maxSpawned := cfg.MaxSpawned
	if maxSpawned <= 0 {
		maxSpawned = 100
	}
	return &Genesis{
		config:     cfg,
		known:      known,
		spawned:    nil,
		maxSpawned: maxSpawned,
		events:     newEventBus(),
	}
}

// Analyze decomposes a domain spec into subsystems and maps primitives.
func (g *Genesis) Analyze(domainSpec string) DomainAnalysis {
	domain := extractDomain(domainSpec)
	subsystems := decomposeSpec(domainSpec, g.known)

	var allGaps []string
	for _, sub := range subsystems {
		allGaps = append(allGaps, sub.Gaps...)
		for _, prim := range sub.MappedPrimitives {
			g.events.emit(Event{Type: "primitive:mapped", Message: prim})
		}
		for _, gap := range sub.Gaps {
			g.events.emit(Event{Type: "primitive:gap", Message: gap})
		}
	}

	total := len(subsystems)
	covered := 0
	for _, s := range subsystems {
		if len(s.MappedPrimitives) > 0 {
			covered++
		}
	}

	coverage := 0.0
	if total > 0 {
		coverage = float64(covered) / float64(total)
	}

	analysis := DomainAnalysis{
		Domain:     domain,
		Subsystems: subsystems,
		Coverage:   coverage,
		Gaps:       allGaps,
	}

	g.events.emit(Event{
		Type:    "domain:analyzed",
		Message: fmt.Sprintf("%s: %d subsystems, %.0f%% coverage", domain, total, coverage*100),
	})

	return analysis
}

// Spawn creates a new specialized factory for the given domain.
func (g *Genesis) Spawn(ctx context.Context, domainSpec string) (*SpawnedFactory, error) {
	if strings.TrimSpace(domainSpec) == "" {
		return nil, fmt.Errorf("domainSpec must not be empty")
	}

	// Check spawned limit
	g.mu.RLock()
	count := len(g.spawned)
	g.mu.RUnlock()
	if count >= g.maxSpawned {
		return nil, fmt.Errorf("max spawned factory limit (%d) reached", g.maxSpawned)
	}

	analysis := g.Analyze(domainSpec)

	safeDomain := strings.ToLower(strings.ReplaceAll(analysis.Domain, " ", "-"))
	if len(safeDomain) > 30 {
		safeDomain = safeDomain[:30]
	}
	name := fmt.Sprintf("factory-%s-%d", safeDomain, time.Now().UnixMilli())

	g.events.emit(Event{Type: "factory:spawning", Message: name})

	// Collect gap words as build targets
	var targets []string
	for _, gap := range analysis.Gaps {
		words := strings.Fields(gap)
		if len(words) > 0 {
			targets = append(targets, words[0])
		}
	}
	if len(targets) == 0 {
		targets = []string{"domain-core"}
	}

	var factory FactoryInstance
	if g.config.FactoryBuilder != nil {
		// Recover from FactoryBuilder panic
		var builderPanic interface{}
		func() {
			defer func() {
				builderPanic = recover()
			}()
			factory = g.config.FactoryBuilder(name, targets)
		}()
		if builderPanic != nil {
			return nil, fmt.Errorf("FactoryBuilder panicked: %v", builderPanic)
		}
	} else {
		factory = &defaultFactory{name: name, targets: targets}
	}

	entry := &SpawnedFactory{
		Name:      name,
		Domain:    analysis.Domain,
		Factory:   factory,
		Analysis:  analysis,
		SpawnedAt: time.Now(),
	}

	g.mu.Lock()
	g.spawned = append(g.spawned, entry)
	g.mu.Unlock()

	g.events.emit(Event{Type: "factory:spawned", Message: name})

	return entry, nil
}

// Spawned returns all spawned factories.
func (g *Genesis) Spawned() []*SpawnedFactory {
	g.mu.RLock()
	defer g.mu.RUnlock()
	result := make([]*SpawnedFactory, len(g.spawned))
	copy(result, g.spawned)
	return result
}

// Status returns genesis status.
func (g *Genesis) Status() GenesisStatus {
	g.mu.RLock()
	defer g.mu.RUnlock()

	totalSub := 0
	totalGaps := 0
	for _, sf := range g.spawned {
		totalSub += len(sf.Analysis.Subsystems)
		totalGaps += len(sf.Analysis.Gaps)
	}

	return GenesisStatus{
		Spawned:         len(g.spawned),
		TotalSubsystems: totalSub,
		TotalGaps:       totalGaps,
	}
}

// On subscribes to genesis events.
func (g *Genesis) On(fn func(Event)) func() {
	return g.events.subscribe(fn)
}
