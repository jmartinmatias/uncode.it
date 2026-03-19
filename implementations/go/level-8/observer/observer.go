// Package observer provides meta-analysis across ecosystems — the Level 8
// intelligence primitive that monitors registries and ecosystems, detects
// composition patterns, and generates actionable insights such as merge
// candidates, deprecation candidates, and quality trends.
//
// Composes from:
//   - L7 registry patterns (primitive catalog access)
//   - L7 federation patterns (ecosystem awareness)
//   - L5 agent patterns (analysis intelligence)
//   - L4 event-bus patterns (insight streaming)
//   - L2 matcher patterns (pattern detection)
package observer

import (
	"context"
	"fmt"
	"math"
	"sort"
	"strings"
	"sync"
	"time"
)

// --- Types ---

// Primitive describes a primitive entry observed from an ecosystem.
type Primitive struct {
	Name         string   `json:"name"`
	Level        int      `json:"level"`
	Lang         string   `json:"lang"`
	ComposesFrom []string `json:"composes_from"`
	Tags         []string `json:"tags"`
	Score        float64  `json:"score"`
	UsageCount   int      `json:"usage_count"`
	LastUsed     int64    `json:"last_used"`
}

// Ecosystem is an interface for observable primitive sources.
type Ecosystem interface {
	Primitives(ctx context.Context) ([]Primitive, error)
	Name() string
}

// Pattern describes a detected composition pattern.
type Pattern struct {
	Primitives []string `json:"primitives"`
	Frequency  int      `json:"frequency"`
	Ecosystems []string `json:"ecosystems"`
}

// InsightKind is a typed constant for insight categories.
type InsightKind string

const (
	InsightMerge       InsightKind = "merge_candidate"
	InsightDeprecation InsightKind = "deprecation_candidate"
	InsightQuality     InsightKind = "quality_trend"
	InsightPattern     InsightKind = "composition_pattern"
)

// Insight is an actionable observation.
type Insight struct {
	Kind       InsightKind `json:"kind"`
	Message    string      `json:"message"`
	Primitives []string    `json:"primitives,omitempty"`
	Score      float64     `json:"score"`
	Time       time.Time   `json:"time"`
}

// Snapshot captures the state of all ecosystems at a point in time.
type Snapshot struct {
	Ecosystems map[string][]Primitive `json:"ecosystems"`
	Patterns   []Pattern              `json:"patterns"`
	Insights   []Insight              `json:"insights"`
	TakenAt    time.Time              `json:"taken_at"`
}

// Status reports observer state.
type Status struct {
	Ecosystems    int `json:"ecosystems"`
	Primitives    int `json:"primitives"`
	Patterns      int `json:"patterns"`
	Insights      int `json:"insights"`
	SnapshotCount int `json:"snapshot_count"`
}

// Event represents an observer lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Option configures an Observer.
type Option func(*Observer)

// WithMinPatternFreq sets the minimum frequency for pattern detection.
func WithMinPatternFreq(n int) Option {
	return func(o *Observer) {
		if n > 0 {
			o.minPatternFreq = n
		}
	}
}

// WithDeprecationThreshold sets the usage count below which primitives
// become deprecation candidates.
func WithDeprecationThreshold(n int) Option {
	return func(o *Observer) {
		if n >= 0 {
			o.deprecationThreshold = n
		}
	}
}

// WithQualityThreshold sets the score below which primitives are flagged.
func WithQualityThreshold(s float64) Option {
	return func(o *Observer) {
		if s >= 0 {
			o.qualityThreshold = s
		}
	}
}

// WithMaxSnapshots sets the maximum snapshots retained.
func WithMaxSnapshots(n int) Option {
	return func(o *Observer) {
		if n > 0 {
			o.maxSnapshots = n
		}
	}
}

// --- Event Bus ---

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

// --- Observer ---

// Observer performs meta-analysis across ecosystems.
type Observer struct {
	mu                   sync.RWMutex
	ecosystems           map[string]Ecosystem
	snapshots            []Snapshot
	minPatternFreq       int
	deprecationThreshold int
	qualityThreshold     float64
	maxSnapshots         int
	events               *eventBus
}

// New creates an Observer with the given options.
func New(opts ...Option) *Observer {
	o := &Observer{
		ecosystems:           make(map[string]Ecosystem),
		minPatternFreq:       2,
		deprecationThreshold: 5,
		qualityThreshold:     3.0,
		maxSnapshots:         100,
		events:               newEventBus(),
	}
	for _, opt := range opts {
		opt(o)
	}
	return o
}

// AddEcosystem registers an ecosystem to monitor.
func (o *Observer) AddEcosystem(eco Ecosystem) error {
	if eco == nil {
		return fmt.Errorf("ecosystem must not be nil")
	}
	name := eco.Name()
	if name == "" {
		return fmt.Errorf("ecosystem name must not be empty")
	}

	o.mu.Lock()
	o.ecosystems[name] = eco
	o.mu.Unlock()

	o.events.emit(Event{Type: "ecosystem:added", Message: name})
	return nil
}

// RemoveEcosystem removes an ecosystem by name.
func (o *Observer) RemoveEcosystem(name string) bool {
	o.mu.Lock()
	_, ok := o.ecosystems[name]
	if ok {
		delete(o.ecosystems, name)
	}
	o.mu.Unlock()

	if ok {
		o.events.emit(Event{Type: "ecosystem:removed", Message: name})
	}
	return ok
}

// Observe fetches primitives from all ecosystems, detects patterns, and
// generates insights. Returns a snapshot. Respects context cancellation.
func (o *Observer) Observe(ctx context.Context) (*Snapshot, error) {
	select {
	case <-ctx.Done():
		return nil, fmt.Errorf("observe cancelled: %w", ctx.Err())
	default:
	}

	o.mu.RLock()
	ecos := make(map[string]Ecosystem, len(o.ecosystems))
	for k, v := range o.ecosystems {
		ecos[k] = v
	}
	o.mu.RUnlock()

	if len(ecos) == 0 {
		return nil, fmt.Errorf("no ecosystems registered")
	}

	o.events.emit(Event{Type: "observe:started", Message: fmt.Sprintf("%d ecosystems", len(ecos))})

	// Fetch primitives concurrently.
	type result struct {
		name  string
		prims []Primitive
		err   error
	}

	ch := make(chan result, len(ecos))
	for name, eco := range ecos {
		go func(n string, e Ecosystem) {
			prims, err := e.Primitives(ctx)
			ch <- result{name: n, prims: prims, err: err}
		}(name, eco)
	}

	all := make(map[string][]Primitive, len(ecos))
	var errs []string
	for range ecos {
		r := <-ch
		if r.err != nil {
			errs = append(errs, fmt.Sprintf("%s: %s", r.name, r.err))
			continue
		}
		all[r.name] = r.prims
	}

	if len(all) == 0 {
		return nil, fmt.Errorf("all ecosystems failed: %s", strings.Join(errs, "; "))
	}

	patterns := o.detectPatterns(all)
	insights := o.generateInsights(all, patterns)

	snap := Snapshot{
		Ecosystems: all,
		Patterns:   patterns,
		Insights:   insights,
		TakenAt:    time.Now(),
	}

	o.mu.Lock()
	o.snapshots = append(o.snapshots, snap)
	if len(o.snapshots) > o.maxSnapshots {
		o.snapshots = o.snapshots[len(o.snapshots)-o.maxSnapshots:]
	}
	o.mu.Unlock()

	o.events.emit(Event{
		Type:    "observe:completed",
		Message: fmt.Sprintf("%d patterns, %d insights", len(patterns), len(insights)),
	})

	return &snap, nil
}

// detectPatterns finds groups of primitives that commonly appear together.
func (o *Observer) detectPatterns(ecos map[string][]Primitive) []Pattern {
	// Count co-occurrence of composition pairs across ecosystems.
	type pair struct{ a, b string }
	pairCount := make(map[pair]map[string]bool)

	for ecoName, prims := range ecos {
		for _, p := range prims {
			for i := 0; i < len(p.ComposesFrom); i++ {
				for j := i + 1; j < len(p.ComposesFrom); j++ {
					a, b := p.ComposesFrom[i], p.ComposesFrom[j]
					if a > b {
						a, b = b, a
					}
					k := pair{a, b}
					if pairCount[k] == nil {
						pairCount[k] = make(map[string]bool)
					}
					pairCount[k][ecoName] = true
				}
			}
			// Also count single-primitive usage patterns.
			for _, dep := range p.ComposesFrom {
				k := pair{dep, p.Name}
				if k.a > k.b {
					k.a, k.b = k.b, k.a
				}
				if pairCount[k] == nil {
					pairCount[k] = make(map[string]bool)
				}
				pairCount[k][ecoName] = true
			}
		}
	}

	var patterns []Pattern
	for k, ecosMap := range pairCount {
		freq := len(ecosMap)
		if freq < o.minPatternFreq {
			continue
		}
		ecoNames := make([]string, 0, len(ecosMap))
		for e := range ecosMap {
			ecoNames = append(ecoNames, e)
		}
		sort.Strings(ecoNames)
		patterns = append(patterns, Pattern{
			Primitives: []string{k.a, k.b},
			Frequency:  freq,
			Ecosystems: ecoNames,
		})
	}

	sort.Slice(patterns, func(i, j int) bool {
		return patterns[i].Frequency > patterns[j].Frequency
	})

	return patterns
}

// generateInsights produces actionable insights from ecosystem data.
func (o *Observer) generateInsights(ecos map[string][]Primitive, patterns []Pattern) []Insight {
	var insights []Insight
	now := time.Now()

	// Merge candidates: primitives with similar tags/compositions in different ecosystems.
	type primKey struct{ name, lang string }
	seen := make(map[primKey][]string) // primKey -> ecosystems

	for ecoName, prims := range ecos {
		for _, p := range prims {
			k := primKey{p.Name, p.Lang}
			seen[k] = append(seen[k], ecoName)
		}
	}

	for k, ecoNames := range seen {
		if len(ecoNames) > 1 {
			insights = append(insights, Insight{
				Kind:       InsightMerge,
				Message:    fmt.Sprintf("%s (%s) exists in %d ecosystems", k.name, k.lang, len(ecoNames)),
				Primitives: []string{k.name},
				Score:      float64(len(ecoNames)),
				Time:       now,
			})
		}
	}

	// Deprecation candidates: low usage.
	for _, prims := range ecos {
		for _, p := range prims {
			if p.UsageCount <= o.deprecationThreshold && p.UsageCount >= 0 {
				insights = append(insights, Insight{
					Kind:       InsightDeprecation,
					Message:    fmt.Sprintf("%s has low usage (%d)", p.Name, p.UsageCount),
					Primitives: []string{p.Name},
					Score:      math.Max(0, float64(o.deprecationThreshold-p.UsageCount)),
					Time:       now,
				})
			}
		}
	}

	// Quality trends: low scores.
	for _, prims := range ecos {
		for _, p := range prims {
			if p.Score > 0 && p.Score < o.qualityThreshold {
				insights = append(insights, Insight{
					Kind:       InsightQuality,
					Message:    fmt.Sprintf("%s has low quality score (%.1f)", p.Name, p.Score),
					Primitives: []string{p.Name},
					Score:      o.qualityThreshold - p.Score,
					Time:       now,
				})
			}
		}
	}

	// Composition patterns.
	for _, pat := range patterns {
		insights = append(insights, Insight{
			Kind:       InsightPattern,
			Message:    fmt.Sprintf("%s commonly composed together (%dx)", strings.Join(pat.Primitives, "+"), pat.Frequency),
			Primitives: pat.Primitives,
			Score:      float64(pat.Frequency),
			Time:       now,
		})
	}

	sort.Slice(insights, func(i, j int) bool {
		return insights[i].Score > insights[j].Score
	})

	return insights
}

// Snapshots returns all retained snapshots.
func (o *Observer) Snapshots() []Snapshot {
	o.mu.RLock()
	defer o.mu.RUnlock()
	result := make([]Snapshot, len(o.snapshots))
	copy(result, o.snapshots)
	return result
}

// Status returns the observer's current status.
func (o *Observer) Status() Status {
	o.mu.RLock()
	defer o.mu.RUnlock()

	totalPrims := 0
	totalPatterns := 0
	totalInsights := 0
	for _, snap := range o.snapshots {
		for _, prims := range snap.Ecosystems {
			totalPrims += len(prims)
		}
		totalPatterns += len(snap.Patterns)
		totalInsights += len(snap.Insights)
	}

	return Status{
		Ecosystems:    len(o.ecosystems),
		Primitives:    totalPrims,
		Patterns:      totalPatterns,
		Insights:      totalInsights,
		SnapshotCount: len(o.snapshots),
	}
}

// On subscribes to observer events. Returns an unsubscribe function.
func (o *Observer) On(fn func(Event)) func() {
	return o.events.subscribe(fn)
}
