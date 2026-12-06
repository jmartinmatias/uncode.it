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
	"unicode"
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

// The rules proved in Lean (Level7.lean, `genesis_*`). Until 29 Nov 2026: a primitive named twice
// in a subsystem was listed twice; a gap's primitive was its first word, common or not ("the"),
// as written ("Ledger"), and could come twice; the domain name was not cleaned; a spec with no
// subsystem spawned a factory; two spawns at once could pass the limit; a FactoryBuilder that
// panicked sent no factory:failed; there was no Destroy and no spawning from an analysis made before.

var commonWords = map[string]bool{}

func init() {
	for _, w := range strings.Fields(`a an the and or but in on at to for of with by from is it as be was are
		been being have has had do does did will would could should may might shall can need use build
		create make add get set that this not no so if then than too very just`) {
		commonWords[w] = true
	}
}

func extractDomain(spec string) string {
	parts := strings.SplitN(spec, ".", 2)
	first := strings.SplitN(parts[0], "\n", 2)[0]
	first = strings.Map(func(r rune) rune {
		if r < 128 && (unicode.IsLetter(r) || unicode.IsDigit(r) || unicode.IsSpace(r) || r == '-' || r == '_') {
			return r
		}
		return -1
	}, strings.TrimSpace(first))
	if len(first) > 50 {
		return first[:50]
	}
	return first
}

func splitWords(s string) []string {
	return strings.FieldsFunc(strings.ToLower(s), func(r rune) bool {
		return unicode.IsSpace(r) || r == '-' || r == '_' || r == ','
	})
}

// gapPrimitive gives the primitive a gap stands for: its first word of letters that is not a common word.
func gapPrimitive(gap string) string {
	for _, w := range splitWords(gap) {
		letters := len(w) > 1
		for _, r := range w {
			if r < 'a' || r > 'z' {
				letters = false
			}
		}
		if letters && !commonWords[w] {
			return w
		}
	}
	return ""
}

// InitialPrimitives gives the primitives a factory spawned from this analysis starts with: those of
// the gaps, each once, or "domain-core" when there is none.
func InitialPrimitives(a DomainAnalysis) []string {
	var out []string
	seen := map[string]bool{}
	for _, g := range a.Gaps {
		if p := gapPrimitive(g); p != "" && !seen[p] {
			seen[p] = true
			out = append(out, p)
		}
	}
	if len(out) == 0 {
		return []string{"domain-core"}
	}
	return out
}

func decomposeSpec(spec string, known map[string]bool) []Subsystem {
	// Split by sentences/newlines
	parts := strings.FieldsFunc(spec, func(r rune) bool {
		return r == '.' || r == '\n'
	})

	var subsystems []Subsystem
	for _, part := range parts {
		// A sentence is a subsystem when it holds a word (a letter or a digit), however short.
		// (6 Dec 2026: a sentence of three bytes or fewer was dropped, so the specs "CRM", "API"
		// and "CRM.\nETL." were refused as having no subsystem, and a longer sentence of signs
		// only, "----", was one.)
		section := strings.TrimSpace(part)
		if !strings.ContainsFunc(section, func(r rune) bool { return unicode.IsLetter(r) || unicode.IsNumber(r) }) {
			continue
		}

		var mapped []string
		seen := map[string]bool{}
		for _, w := range splitWords(section) {
			if known[w] && !seen[w] {
				seen[w] = true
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
	return g.spawn(ctx, domainSpec, nil)
}

// SpawnFrom spawns a factory from an analysis made before, without analysing the spec again.
func (g *Genesis) SpawnFrom(ctx context.Context, domainSpec string, analysis DomainAnalysis) (*SpawnedFactory, error) {
	return g.spawn(ctx, domainSpec, &analysis)
}

func (g *Genesis) spawn(ctx context.Context, domainSpec string, given *DomainAnalysis) (*SpawnedFactory, error) {
	if strings.TrimSpace(domainSpec) == "" {
		return nil, fmt.Errorf("domainSpec must not be empty")
	}
	limit := func() error {
		if len(g.spawned) >= g.maxSpawned {
			return fmt.Errorf("max spawned factory limit (%d) reached", g.maxSpawned)
		}
		return nil
	}
	g.mu.RLock()
	err := limit()
	g.mu.RUnlock()
	if err != nil {
		return nil, err
	}

	var analysis DomainAnalysis
	if given != nil {
		analysis = *given
	} else {
		analysis = g.Analyze(domainSpec)
	}
	if len(analysis.Subsystems) == 0 {
		return nil, fmt.Errorf("domainSpec has no subsystem")
	}

	safeDomain := strings.ToLower(strings.ReplaceAll(analysis.Domain, " ", "-"))
	if len(safeDomain) > 30 {
		safeDomain = safeDomain[:30]
	}
	name := fmt.Sprintf("factory-%s-%d", safeDomain, time.Now().UnixMilli())

	g.events.emit(Event{Type: "factory:spawning", Message: name})

	targets := InitialPrimitives(analysis)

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
			err := fmt.Errorf("FactoryBuilder panicked: %v", builderPanic)
			g.events.emit(Event{Type: "factory:failed", Message: err.Error()})
			return nil, err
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

	// The limit is looked at again where the entry goes in, so that two spawns at once cannot pass it.
	g.mu.Lock()
	if err := limit(); err != nil {
		g.mu.Unlock()
		return nil, err
	}
	g.spawned = append(g.spawned, entry)
	g.mu.Unlock()

	g.events.emit(Event{Type: "factory:spawned", Message: name})

	return entry, nil
}

// Destroy forgets every spawned factory and drops every subscriber.
func (g *Genesis) Destroy() {
	g.mu.Lock()
	g.spawned = nil
	g.mu.Unlock()
	g.events.mu.Lock()
	g.events.subs = make(map[uint64]func(Event))
	g.events.mu.Unlock()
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
