// Package federation provides a multi-factory coordinator — the Level 7
// ecosystem primitive that manages a pool of L6 factories, routes build
// requests to the best-fit factory, cascades updates, and tracks
// cross-factory dependencies.
//
// Composes from:
//   - L6 factory (multiple instances — the pool)
//   - L5 agent patterns (routing intelligence)
//   - L4 event-bus patterns (cross-factory events)
//   - L4 task-engine patterns (coordinated build DAGs)
package federation

import (
	"context"
	"fmt"
	"sync"
	"time"
)

// --- Types ---

// Capabilities describes what a factory can build.
type Capabilities struct {
	Languages      []string `json:"languages"`
	Levels         []int    `json:"levels"`
	Domain         string   `json:"domain,omitempty"`
	MaxConcurrency int      `json:"max_concurrency"`
}

// Health represents factory health state.
type Health string

const (
	Healthy  Health = "healthy"
	Degraded Health = "degraded"
	Offline  Health = "offline"
)

// RoutingStrategy is a typed constant for routing strategies.
type RoutingStrategy string

const (
	StrategyCapability RoutingStrategy = "capability"
	StrategyLoad       RoutingStrategy = "load"
	StrategyDomain     RoutingStrategy = "domain"
)

// FactoryEntry tracks a registered factory.
type FactoryEntry struct {
	Name         string
	Factory      Factory
	Capabilities Capabilities
	Health       Health
	BuildCount   int
	LastActive   time.Time
}

// Factory is the interface that L6 factories must satisfy for federation.
type Factory interface {
	Build(ctx context.Context, lang string, level int, primitive string) (BuildResult, error)
	Status() FactoryStatus
}

// BuildResult captures the outcome of a routed build.
type BuildResult struct {
	OK          bool   `json:"ok"`
	FactoryName string `json:"factory_name"`
	Lang        string `json:"lang"`
	Level       int    `json:"level"`
	Primitive   string `json:"primitive"`
	Output      string `json:"output,omitempty"`
	Error       string `json:"error,omitempty"`
}

// FactoryStatus is the status returned by a factory.
type FactoryStatus struct {
	State string `json:"state"`
}

// RouteRequest describes a build request to be routed.
type RouteRequest struct {
	Lang      string `json:"lang"`
	Level     int    `json:"level"`
	Primitive string `json:"primitive"`
	Domain    string `json:"domain,omitempty"`
}

// BroadcastUpdate is an update to send to all factories.
type BroadcastUpdate struct {
	Type    string                 `json:"type"`
	Payload map[string]interface{} `json:"payload"`
}

// BroadcastResult captures the outcome per factory.
type BroadcastResult struct {
	Factory string `json:"factory"`
	Applied bool   `json:"applied"`
	Error   string `json:"error,omitempty"`
}

// FederationStatus reports overall federation state.
type FederationStatus struct {
	Factories   int `json:"factories"`
	Healthy     int `json:"healthy"`
	Degraded    int `json:"degraded"`
	Offline     int `json:"offline"`
	TotalBuilds int `json:"total_builds"`
}

// Event represents a federation lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Config configures the federation.
type Config struct {
	RoutingStrategy string // "capability", "load", "domain"
	MaxFactories    int    // pool size limit, default 100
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

// --- Federation ---

// Federation coordinates multiple L6 factories.
type Federation struct {
	mu     sync.RWMutex
	config Config
	pool   map[string]*FactoryEntry
	order  []string // the names in the order the factories were added
	events *eventBus
}

// New creates a Federation with the given configuration.
func New(cfg Config) *Federation {
	if cfg.RoutingStrategy == "" {
		cfg.RoutingStrategy = "capability"
	}
	if cfg.MaxFactories == 0 {
		cfg.MaxFactories = 100
	}
	return &Federation{
		config: cfg,
		pool:   make(map[string]*FactoryEntry),
		events: newEventBus(),
	}
}

// The rules proved in Lean (Level7.lean, `federation_*`). Until 29 Nov 2026: a second factory of the
// same name replaced the first, one with no language got in, and the pool had no limit; under
// "load" a factory with ten builds or more scored 0 or less and was never chosen, even when it was
// the only one that could build; "domain" boosted nothing more than "capability"; the pool was a
// map, so ties, Factories and the broadcast results came in a random order; there was no Destroy.

// entries gives the pool in order. The lock must be held.
func (f *Federation) entries() []*FactoryEntry {
	out := make([]*FactoryEntry, 0, len(f.order))
	for _, n := range f.order {
		out = append(out, f.pool[n])
	}
	return out
}

// AddFactory registers a factory in the pool.
func (f *Federation) AddFactory(name string, factory Factory, caps Capabilities) error {
	if name == "" {
		return fmt.Errorf("factory name must not be empty")
	}
	if factory == nil {
		return fmt.Errorf("factory must not be nil")
	}
	if len(caps.Languages) == 0 {
		return fmt.Errorf("factory must declare at least one language")
	}
	caps.Languages = append([]string(nil), caps.Languages...)
	caps.Levels = append([]int(nil), caps.Levels...)

	f.mu.Lock()
	if _, ok := f.pool[name]; ok {
		f.mu.Unlock()
		return fmt.Errorf("factory %q already exists", name)
	}
	if len(f.pool) >= f.config.MaxFactories {
		f.mu.Unlock()
		return fmt.Errorf("pool is full (max %d factories)", f.config.MaxFactories)
	}
	f.pool[name] = &FactoryEntry{
		Name:         name,
		Factory:      factory,
		Capabilities: caps,
		Health:       Healthy,
		LastActive:   time.Now(),
	}
	f.order = append(f.order, name)
	f.mu.Unlock()

	f.events.emit(Event{Type: "factory:added", Message: name})
	return nil
}

// RemoveFactory removes a factory from the pool.
func (f *Federation) RemoveFactory(name string) bool {
	f.mu.Lock()
	_, ok := f.pool[name]
	if ok {
		delete(f.pool, name)
		for i, n := range f.order {
			if n == name {
				f.order = append(f.order[:i:i], f.order[i+1:]...)
				break
			}
		}
	}
	f.mu.Unlock()

	if ok {
		f.events.emit(Event{Type: "factory:removed", Message: name})
	}
	return ok
}

// Factories returns the names of the factories, in the order they were added.
func (f *Federation) Factories() []string {
	f.mu.RLock()
	defer f.mu.RUnlock()
	return append([]string{}, f.order...)
}

// Destroy empties the pool and drops every subscriber.
func (f *Federation) Destroy() {
	f.mu.Lock()
	f.pool = make(map[string]*FactoryEntry)
	f.order = nil
	f.mu.Unlock()
	f.events.mu.Lock()
	f.events.subs = make(map[uint64]func(Event))
	f.events.mu.Unlock()
}

func contains[T comparable](xs []T, x T) bool {
	for _, y := range xs {
		if y == x {
			return true
		}
	}
	return false
}

func eligible(entry *FactoryEntry, req RouteRequest) bool {
	return entry.Health != Offline && contains(entry.Capabilities.Languages, req.Lang)
}

// scoreFactory: 10 for the language, 10 for the level, 20 for the domain (40 under "domain"), 5
// less when degraded, and under "load" less by the builds already routed to it.
func (f *Federation) scoreFactory(entry *FactoryEntry, req RouteRequest) int {
	score := 10
	if contains(entry.Capabilities.Levels, req.Level) {
		score += 10
	}
	if req.Domain != "" && entry.Capabilities.Domain == req.Domain {
		if f.config.RoutingStrategy == "domain" {
			score += 40
		} else {
			score += 20
		}
	}
	if entry.Health == Degraded {
		score -= 5
	}
	if f.config.RoutingStrategy == "load" {
		score -= entry.BuildCount
	}
	return score
}

// selectAndCount picks the first eligible factory with the best score and counts the build on it,
// both under one lock; nil when none is eligible.
func (f *Federation) selectAndCount(req RouteRequest) *FactoryEntry {
	f.mu.Lock()
	defer f.mu.Unlock()
	var best *FactoryEntry
	for _, entry := range f.entries() {
		if eligible(entry, req) && (best == nil || f.scoreFactory(entry, req) > f.scoreFactory(best, req)) {
			best = entry
		}
	}
	if best != nil {
		best.BuildCount++
		best.LastActive = time.Now()
	}
	return best
}

// Route sends a build request to the best-fit factory.
func (f *Federation) Route(ctx context.Context, req RouteRequest) (BuildResult, error) {
	// Check context before proceeding
	select {
	case <-ctx.Done():
		return BuildResult{
			OK: false, FactoryName: "none",
			Lang: req.Lang, Level: req.Level, Primitive: req.Primitive,
			Error: ctx.Err().Error(),
		}, ctx.Err()
	default:
	}

	entry := f.selectAndCount(req)
	if entry == nil {
		err := fmt.Errorf("no factory for %s/L%d/%s", req.Lang, req.Level, req.Primitive)
		f.events.emit(Event{Type: "request:failed", Message: err.Error()})
		return BuildResult{
			OK: false, FactoryName: "none",
			Lang: req.Lang, Level: req.Level, Primitive: req.Primitive,
			Error: err.Error(),
		}, err
	}

	f.events.emit(Event{Type: "request:routed", Message: entry.Name})

	result, err := entry.Factory.Build(ctx, req.Lang, req.Level, req.Primitive)
	if err != nil {
		f.events.emit(Event{Type: "request:failed", Message: err.Error()})
		return BuildResult{
			OK: false, FactoryName: entry.Name,
			Lang: req.Lang, Level: req.Level, Primitive: req.Primitive,
			Error: err.Error(),
		}, err
	}

	f.events.emit(Event{Type: "request:completed", Message: entry.Name})
	return BuildResult{
		OK: true, FactoryName: entry.Name,
		Lang: req.Lang, Level: req.Level, Primitive: req.Primitive,
		Output: result.Output,
	}, nil
}

// Broadcast sends an update to all factories concurrently; the results come in pool order.
func (f *Federation) Broadcast(ctx context.Context, update BroadcastUpdate) []BroadcastResult {
	f.mu.RLock()
	entries := f.entries()
	f.mu.RUnlock()

	f.events.emit(Event{
		Type:    "broadcast:sent",
		Message: fmt.Sprintf("%s to %d factories", update.Type, len(entries)),
	})

	results := make([]BroadcastResult, len(entries))
	var wg sync.WaitGroup
	for i, entry := range entries {
		wg.Add(1)
		go func(i int, entry *FactoryEntry) {
			defer wg.Done()
			defer func() {
				if r := recover(); r != nil {
					f.mu.Lock()
					entry.Health = Degraded
					f.mu.Unlock()
					results[i] = BroadcastResult{Factory: entry.Name, Applied: false, Error: fmt.Sprintf("%v", r)}
				}
			}()
			if update.Type == "health-check" {
				entry.Factory.Status()
				f.mu.Lock()
				entry.Health = Healthy
				f.mu.Unlock()
			}
			results[i] = BroadcastResult{Factory: entry.Name, Applied: true}
			f.events.emit(Event{Type: "broadcast:applied", Message: entry.Name})
		}(i, entry)
	}
	wg.Wait()
	return results
}

// Status returns the federation's current status.
func (f *Federation) Status() FederationStatus {
	f.mu.RLock()
	defer f.mu.RUnlock()

	var healthy, degraded, offline, totalBuilds int
	for _, entry := range f.pool {
		switch entry.Health {
		case Healthy:
			healthy++
		case Degraded:
			degraded++
		case Offline:
			offline++
		}
		totalBuilds += entry.BuildCount
	}

	return FederationStatus{
		Factories:   len(f.pool),
		Healthy:     healthy,
		Degraded:    degraded,
		Offline:     offline,
		TotalBuilds: totalBuilds,
	}
}

// On subscribes to federation events. Returns an unsubscribe function.
func (f *Federation) On(fn func(Event)) func() {
	return f.events.subscribe(fn)
}
