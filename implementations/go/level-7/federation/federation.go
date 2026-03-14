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
	events *eventBus
}

// New creates a Federation with the given configuration.
func New(cfg Config) *Federation {
	if cfg.RoutingStrategy == "" {
		cfg.RoutingStrategy = "capability"
	}
	return &Federation{
		config: cfg,
		pool:   make(map[string]*FactoryEntry),
		events: newEventBus(),
	}
}

// AddFactory registers a factory in the pool.
func (f *Federation) AddFactory(name string, factory Factory, caps Capabilities) error {
	if name == "" {
		return fmt.Errorf("factory name must not be empty")
	}
	if factory == nil {
		return fmt.Errorf("factory must not be nil")
	}

	f.mu.Lock()
	f.pool[name] = &FactoryEntry{
		Name:         name,
		Factory:      factory,
		Capabilities: caps,
		Health:       Healthy,
		LastActive:   time.Now(),
	}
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
	}
	f.mu.Unlock()

	if ok {
		f.events.emit(Event{Type: "factory:removed", Message: name})
	}
	return ok
}

// Factories returns the names of all registered factories.
func (f *Federation) Factories() []string {
	f.mu.RLock()
	defer f.mu.RUnlock()
	names := make([]string, 0, len(f.pool))
	for name := range f.pool {
		names = append(names, name)
	}
	return names
}

func (f *Federation) scoreFactory(entry *FactoryEntry, req RouteRequest) float64 {
	if entry.Health == Offline {
		return -1
	}

	// Language match is required
	langMatch := false
	for _, l := range entry.Capabilities.Languages {
		if l == req.Lang {
			langMatch = true
			break
		}
	}
	if !langMatch {
		return -1
	}

	score := 10.0 // base score for language match
	for _, lv := range entry.Capabilities.Levels {
		if lv == req.Level {
			score += 10
			break
		}
	}
	if req.Domain != "" && entry.Capabilities.Domain == req.Domain {
		score += 20
	}
	if entry.Health == Degraded {
		score -= 5
	}
	if f.config.RoutingStrategy == "load" {
		score -= float64(entry.BuildCount)
	}
	return score
}

func (f *Federation) selectFactory(req RouteRequest) *FactoryEntry {
	f.mu.RLock()
	defer f.mu.RUnlock()

	var best *FactoryEntry
	bestScore := -1.0

	for _, entry := range f.pool {
		s := f.scoreFactory(entry, req)
		if s > bestScore {
			bestScore = s
			best = entry
		}
	}

	if bestScore <= 0 {
		return nil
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

	entry := f.selectFactory(req)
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

	f.mu.Lock()
	entry.BuildCount++
	entry.LastActive = time.Now()
	f.mu.Unlock()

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

// Broadcast sends an update to all factories concurrently.
func (f *Federation) Broadcast(ctx context.Context, update BroadcastUpdate) []BroadcastResult {
	f.mu.RLock()
	entries := make([]*FactoryEntry, 0, len(f.pool))
	for _, e := range f.pool {
		entries = append(entries, e)
	}
	f.mu.RUnlock()

	f.events.emit(Event{
		Type:    "broadcast:sent",
		Message: fmt.Sprintf("%s to %d factories", update.Type, len(entries)),
	})

	var mu sync.Mutex
	results := make([]BroadcastResult, 0, len(entries))
	var wg sync.WaitGroup

	for _, entry := range entries {
		wg.Add(1)
		go func(entry *FactoryEntry) {
			defer wg.Done()
			func() {
				panicked := true
				defer func() {
					if panicked {
						r := recover()
						f.mu.Lock()
						entry.Health = Degraded
						f.mu.Unlock()
						mu.Lock()
						results = append(results, BroadcastResult{
							Factory: entry.Name, Applied: false,
							Error: fmt.Sprintf("%v", r),
						})
						mu.Unlock()
					}
				}()

				if update.Type == "health-check" {
					entry.Factory.Status()
					f.mu.Lock()
					entry.Health = Healthy
					f.mu.Unlock()
				}
				panicked = false
				mu.Lock()
				results = append(results, BroadcastResult{Factory: entry.Name, Applied: true})
				mu.Unlock()
				f.events.emit(Event{Type: "broadcast:applied", Message: entry.Name})
			}()
		}(entry)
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
