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
	UsageCount   int      `json:"usage_count"` // not used for deprecation since 29 Nov 2026: usage is counted from what the observed primitives compose from
	Deprecated   bool     `json:"deprecated"`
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
	InsightOutlier     InsightKind = "score_outlier"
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
	order                []string // the ecosystem names in the order they were added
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
		minPatternFreq:       3,
		deprecationThreshold: 1,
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
	if _, ok := o.ecosystems[name]; !ok {
		o.order = append(o.order, name)
	}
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
		for i, n := range o.order {
			if n == name {
				o.order = append(o.order[:i:i], o.order[i+1:]...)
				break
			}
		}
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
	order := append([]string(nil), o.order...)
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

	var pool []observed
	for _, name := range order {
		if prims, ok := all[name]; ok {
			for _, p := range prims {
				pool = append(pool, observed{name, p})
			}
		}
	}
	patterns := o.detectPatterns(pool)
	insights := o.generateInsights(pool, patterns)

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

// The rules proved in Lean (Level8.lean, `observer_*`). Until 29 Nov 2026: a pattern's frequency was
// the number of ecosystems it was in, not of compositions; a primitive was paired with each thing
// it composes from as if that were composing them together; the threshold was 2, not the spec's 3;
// patterns of the same frequency, and the insights, came in a random order; a merge candidate was
// a primitive in two ecosystems; a deprecation candidate was one with a usage count at or under 5;
// no score was looked at as an outlier; the ecosystems were a map, in no set order.

// observed is an observed primitive with its ecosystem: a context of composition.
type observed struct {
	eco  string
	prim Primitive
}

// detectPatterns gives the pairs of different primitives that at least minPatternFreq contexts
// compose from, most frequent first, ties in the order of the names.
func (o *Observer) detectPatterns(ctx []observed) []Pattern {
	type pair struct{ a, b string }
	count := map[pair]int{}
	ecos := map[pair]map[string]bool{}
	for _, c := range ctx {
		seen := map[string]bool{}
		var deps []string
		for _, d := range c.prim.ComposesFrom {
			if !seen[d] {
				seen[d] = true
				deps = append(deps, d)
			}
		}
		sort.Strings(deps)
		for i := 0; i < len(deps); i++ {
			for j := i + 1; j < len(deps); j++ {
				k := pair{deps[i], deps[j]}
				count[k]++
				if ecos[k] == nil {
					ecos[k] = map[string]bool{}
				}
				ecos[k][c.eco] = true
			}
		}
	}

	var patterns []Pattern
	for k, n := range count {
		if n < o.minPatternFreq {
			continue
		}
		names := make([]string, 0, len(ecos[k]))
		for e := range ecos[k] {
			names = append(names, e)
		}
		sort.Strings(names)
		patterns = append(patterns, Pattern{Primitives: []string{k.a, k.b}, Frequency: n, Ecosystems: names})
	}
	sort.Slice(patterns, func(i, j int) bool {
		x, y := patterns[i], patterns[j]
		if x.Frequency != y.Frequency {
			return x.Frequency > y.Frequency
		}
		if x.Primitives[0] != y.Primitives[0] {
			return x.Primitives[0] < y.Primitives[0]
		}
		return x.Primitives[1] < y.Primitives[1]
	})
	return patterns
}

// mergeCandidates gives the patterns seen in more than twice minPatternFreq contexts whose two
// primitives share a tag.
func mergeCandidates(ctx []observed, patterns []Pattern, minPatternFreq int) []Pattern {
	tags := map[string]map[string]bool{}
	for _, c := range ctx {
		if tags[c.prim.Name] == nil {
			tags[c.prim.Name] = map[string]bool{}
		}
		for _, t := range c.prim.Tags {
			tags[c.prim.Name][t] = true
		}
	}
	var out []Pattern
	for _, p := range patterns {
		shared := false
		for t := range tags[p.Primitives[0]] {
			if tags[p.Primitives[1]][t] {
				shared = true
			}
		}
		if p.Frequency > 2*minPatternFreq && shared {
			out = append(out, p)
		}
	}
	return out
}

// deprecationCandidates gives the live primitives that fewer than threshold contexts compose from,
// in the order of the names.
func deprecationCandidates(ctx []observed, threshold int) []string {
	live := map[string]bool{}
	for _, c := range ctx {
		if !c.prim.Deprecated {
			live[c.prim.Name] = true
		}
	}
	var out []string
	for n := range live {
		usage := 0
		for _, c := range ctx {
			for _, d := range c.prim.ComposesFrom {
				if d == n {
					usage++
					break
				}
			}
		}
		if usage < threshold {
			out = append(out, n)
		}
	}
	sort.Strings(out)
	return out
}

// scoreOutliers gives the primitives whose score is more than two standard deviations from the
// mean, in context order; a score of 0 or less is no score. Three is the fewest scores it computes
// for, six the fewest it can flag one among: of n scores none is more than sqrt(n - 1) deviations
// from their mean, which is two at n = 5. Compared as (n x - S)^2 > 4 (n Q - S^2), exact on whole
// numbers up to 1,000, up to 500 of them. On fractions rounding can flag a score at exactly two, as
// the last of 0.4, 0.4, 0.4, 0.4, 0.41. A deviation of about 1/30,000 of the scores or less counts as
// none: 12001 after five of 12000 is not flagged.
func scoreOutliers(ctx []observed) []string {
	var xs []float64
	var names []string
	for _, c := range ctx {
		if c.prim.Score > 0 {
			xs = append(xs, c.prim.Score)
			names = append(names, c.prim.Name)
		}
	}
	n := float64(len(xs))
	var s, q float64
	for _, x := range xs {
		s += x
		q += x * x
	}
	spread := n*q - s*s
	if len(xs) < 3 || spread <= 1e-9*math.Max(1, n*q) {
		return nil
	}
	var out []string
	for i, x := range xs {
		if d := n*x - s; d*d > 4*spread*(1+1e-12) {
			out = append(out, names[i])
		}
	}
	return out
}

// generateInsights produces actionable insights from ecosystem data.
func (o *Observer) generateInsights(ctx []observed, patterns []Pattern) []Insight {
	var insights []Insight
	now := time.Now()

	for _, p := range mergeCandidates(ctx, patterns, o.minPatternFreq) {
		insights = append(insights, Insight{
			Kind:       InsightMerge,
			Message:    fmt.Sprintf("%s composed together %d times and share a tag", strings.Join(p.Primitives, "+"), p.Frequency),
			Primitives: p.Primitives,
			Score:      float64(p.Frequency),
			Time:       now,
		})
	}

	for _, n := range deprecationCandidates(ctx, o.deprecationThreshold) {
		insights = append(insights, Insight{
			Kind:       InsightDeprecation,
			Message:    fmt.Sprintf("%s is used by fewer than %d observed primitives", n, o.deprecationThreshold),
			Primitives: []string{n},
			Score:      1,
			Time:       now,
		})
	}

	for _, n := range scoreOutliers(ctx) {
		insights = append(insights, Insight{
			Kind:       InsightOutlier,
			Message:    fmt.Sprintf("%s scores more than two standard deviations from the mean", n),
			Primitives: []string{n},
			Score:      1,
			Time:       now,
		})
	}

	// Quality trends: low scores.
	for _, c := range ctx {
		p := c.prim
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

	// Highest score first; the same score keeps the order above.
	sort.SliceStable(insights, func(i, j int) bool {
		return insights[i].Score > insights[j].Score
	})
	return insights
}

// The spec's names, beside the ones the code already had (added 30 Nov 2026). The spec's
// observe(ecosystem) is AddEcosystem here: Observe was already the name of an analysis.

// Unobserve is the spec's name for RemoveEcosystem.
func (o *Observer) Unobserve(name string) bool { return o.RemoveEcosystem(name) }

// Patterns returns the patterns of the last analysis; none before the first.
func (o *Observer) Patterns() []Pattern {
	o.mu.RLock()
	defer o.mu.RUnlock()
	if len(o.snapshots) == 0 {
		return []Pattern{}
	}
	return append([]Pattern{}, o.snapshots[len(o.snapshots)-1].Patterns...)
}

// Insights returns the insights of the last analysis; none before the first.
func (o *Observer) Insights() []Insight {
	o.mu.RLock()
	defer o.mu.RUnlock()
	if len(o.snapshots) == 0 {
		return []Insight{}
	}
	return append([]Insight{}, o.snapshots[len(o.snapshots)-1].Insights...)
}

// Stop is the spec's stop. This observer runs no cycle of its own (each analysis is asked for
// with Observe), so there is nothing to stop; it is here so that code written to the spec builds.
func (o *Observer) Stop() {}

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
