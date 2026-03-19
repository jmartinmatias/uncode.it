// Package mirror provides self-reflective observation — the Level 10
// conscience primitive that allows a system to observe its own behaviour,
// detect drift between intent and action, and produce corrective insights.
//
// Composes from:
//   - L9 philosopher patterns (assumption challenging)
//   - L8 observer patterns (ecosystem monitoring)
//   - L7 federation patterns (cross-system awareness)
//   - L5 agent patterns (autonomous reasoning)
package mirror

import (
	"context"
	"fmt"
	"math"
	"sort"
	"sync"
	"time"
)

// --- Types ---

// Intent describes a declared goal or principle of the system.
type Intent struct {
	Name        string  `json:"name"`
	Domain      string  `json:"domain"`
	Description string  `json:"description"`
	Weight      float64 `json:"weight"`
}

// Action represents an observed behaviour of the system.
type Action struct {
	Name      string    `json:"name"`
	Domain    string    `json:"domain"`
	Detail    string    `json:"detail"`
	Timestamp time.Time `json:"timestamp"`
	IntentRef string    `json:"intent_ref"`
	Alignment float64   `json:"alignment"`
}

// BehaviourSource is an interface for retrieving declared intents and
// observed actions from a system under reflection.
type BehaviourSource interface {
	Intents(ctx context.Context) ([]Intent, error)
	Actions(ctx context.Context) ([]Action, error)
	Name() string
}

// Drift captures a divergence between intent and observed behaviour.
type Drift struct {
	Intent    string  `json:"intent"`
	Action    string  `json:"action"`
	Gap       float64 `json:"gap"`
	Direction string  `json:"direction"`
}

// Insight is a corrective observation produced by self-reflection.
type Insight struct {
	Title       string  `json:"title"`
	Description string  `json:"description"`
	Severity    float64 `json:"severity"`
	Drifts      []Drift `json:"drifts"`
}

// Reflection captures a full self-observation cycle.
type Reflection struct {
	Drifts      []Drift   `json:"drifts"`
	Insights    []Insight `json:"insights"`
	Coherence   float64   `json:"coherence"`
	ReflectedAt time.Time `json:"reflected_at"`
}

// Status reports mirror state.
type Status struct {
	Sources          int `json:"sources"`
	TotalReflections int `json:"total_reflections"`
	TotalDrifts      int `json:"total_drifts"`
	TotalInsights    int `json:"total_insights"`
}

// Event represents a mirror lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Option configures a Mirror.
type Option func(*Mirror)

// WithDriftThreshold sets the minimum gap to report a drift.
func WithDriftThreshold(threshold float64) Option {
	return func(m *Mirror) {
		if threshold >= 0 && threshold <= 1 {
			m.driftThreshold = threshold
		}
	}
}

// WithMaxInsights caps the insights per reflection.
func WithMaxInsights(n int) Option {
	return func(m *Mirror) {
		if n > 0 {
			m.maxInsights = n
		}
	}
}

// WithMinSeverity sets the minimum severity for an insight to be included.
func WithMinSeverity(s float64) Option {
	return func(m *Mirror) {
		if s >= 0 && s <= 1 {
			m.minSeverity = s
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

// --- Mirror ---

// Mirror observes a system's own behaviour, detects intent-action drift,
// and produces corrective insights.
type Mirror struct {
	mu             sync.RWMutex
	sources        map[string]BehaviourSource
	reflections    []Reflection
	driftThreshold float64
	maxInsights    int
	minSeverity    float64
	events         *eventBus
}

// New creates a Mirror with the given options.
func New(opts ...Option) *Mirror {
	m := &Mirror{
		sources:        make(map[string]BehaviourSource),
		driftThreshold: 0.2,
		maxInsights:    15,
		minSeverity:    0.2,
		events:         newEventBus(),
	}
	for _, opt := range opts {
		opt(m)
	}
	return m
}

// AddSource registers a behaviour source for reflection.
func (m *Mirror) AddSource(src BehaviourSource) error {
	if src == nil {
		return fmt.Errorf("source must not be nil")
	}
	name := src.Name()
	if name == "" {
		return fmt.Errorf("source name must not be empty")
	}

	m.mu.Lock()
	m.sources[name] = src
	m.mu.Unlock()

	m.events.emit(Event{Type: "source:added", Message: name})
	return nil
}

// RemoveSource removes a behaviour source by name.
func (m *Mirror) RemoveSource(name string) bool {
	m.mu.Lock()
	_, ok := m.sources[name]
	if ok {
		delete(m.sources, name)
	}
	m.mu.Unlock()

	if ok {
		m.events.emit(Event{Type: "source:removed", Message: name})
	}
	return ok
}

// Reflect runs a full self-observation cycle: fetch intents and actions,
// detect drift, compute coherence, and generate insights.
func (m *Mirror) Reflect(ctx context.Context) (*Reflection, error) {
	select {
	case <-ctx.Done():
		return nil, fmt.Errorf("reflect cancelled: %w", ctx.Err())
	default:
	}

	m.mu.RLock()
	srcs := make(map[string]BehaviourSource, len(m.sources))
	for k, v := range m.sources {
		srcs[k] = v
	}
	m.mu.RUnlock()

	if len(srcs) == 0 {
		return nil, fmt.Errorf("no sources registered")
	}

	m.events.emit(Event{Type: "reflect:started", Message: fmt.Sprintf("%d sources", len(srcs))})

	// Fetch intents and actions concurrently.
	type result struct {
		name    string
		intents []Intent
		actions []Action
		err     error
	}

	ch := make(chan result, len(srcs))
	for name, src := range srcs {
		go func(n string, s BehaviourSource) {
			intents, err := s.Intents(ctx)
			if err != nil {
				ch <- result{name: n, err: fmt.Errorf("intents: %w", err)}
				return
			}
			actions, err := s.Actions(ctx)
			if err != nil {
				ch <- result{name: n, err: fmt.Errorf("actions: %w", err)}
				return
			}
			ch <- result{name: n, intents: intents, actions: actions}
		}(name, src)
	}

	var allIntents []Intent
	var allActions []Action
	var errs []string
	for range srcs {
		r := <-ch
		if r.err != nil {
			errs = append(errs, fmt.Sprintf("%s: %s", r.name, r.err))
			continue
		}
		allIntents = append(allIntents, r.intents...)
		allActions = append(allActions, r.actions...)
	}

	if len(allIntents) == 0 && len(errs) > 0 {
		return nil, fmt.Errorf("all sources failed: %w", fmt.Errorf("%s", joinStrings(errs, "; ")))
	}

	drifts := m.detectDrifts(allIntents, allActions)
	coherence := m.computeCoherence(allActions)
	insights := m.generateInsights(allIntents, drifts)

	ref := Reflection{
		Drifts:      drifts,
		Insights:    insights,
		Coherence:   coherence,
		ReflectedAt: time.Now(),
	}

	m.mu.Lock()
	m.reflections = append(m.reflections, ref)
	m.mu.Unlock()

	m.events.emit(Event{
		Type:    "reflect:completed",
		Message: fmt.Sprintf("%d drifts, %.2f coherence, %d insights", len(drifts), coherence, len(insights)),
	})

	return &ref, nil
}

// detectDrifts finds actions that diverge from their declared intents.
func (m *Mirror) detectDrifts(intents []Intent, actions []Action) []Drift {
	intentMap := make(map[string]Intent, len(intents))
	for _, i := range intents {
		intentMap[i.Name] = i
	}

	var drifts []Drift
	for _, a := range actions {
		if a.IntentRef == "" {
			continue
		}
		intent, ok := intentMap[a.IntentRef]
		if !ok {
			continue
		}

		gap := 1.0 - a.Alignment
		if gap < m.driftThreshold {
			continue
		}

		direction := "under-delivering"
		if a.Alignment < 0 {
			direction = "contradicting"
		}

		_ = intent // used for lookup

		drifts = append(drifts, Drift{
			Intent:    a.IntentRef,
			Action:    a.Name,
			Gap:       gap,
			Direction: direction,
		})

		m.events.emit(Event{Type: "drift:detected", Message: fmt.Sprintf("%s -> %s (gap %.2f)", a.IntentRef, a.Name, gap)})
	}

	sort.Slice(drifts, func(i, j int) bool {
		return drifts[i].Gap > drifts[j].Gap
	})

	return drifts
}

// computeCoherence returns a 0-1 score of how well actions align with intents overall.
func (m *Mirror) computeCoherence(actions []Action) float64 {
	if len(actions) == 0 {
		return 1.0
	}

	total := 0.0
	for _, a := range actions {
		if a.Alignment < 0 {
			total += 0
		} else {
			total += a.Alignment
		}
	}

	return total / float64(len(actions))
}

// generateInsights groups drifts by intent and produces corrective observations.
func (m *Mirror) generateInsights(intents []Intent, drifts []Drift) []Insight {
	intentMap := make(map[string]Intent, len(intents))
	for _, i := range intents {
		intentMap[i.Name] = i
	}

	// Group drifts by intent.
	grouped := make(map[string][]Drift)
	for _, d := range drifts {
		grouped[d.Intent] = append(grouped[d.Intent], d)
	}

	var insights []Insight
	for intentName, ds := range grouped {
		if len(insights) >= m.maxInsights {
			break
		}

		maxGap := 0.0
		for _, d := range ds {
			if d.Gap > maxGap {
				maxGap = d.Gap
			}
		}

		severity := maxGap
		intent, ok := intentMap[intentName]
		if ok {
			severity = math.Min(maxGap*intent.Weight, 1.0)
		}

		if severity < m.minSeverity {
			continue
		}

		desc := fmt.Sprintf("%d actions drifting from intent %q (max gap %.2f)", len(ds), intentName, maxGap)
		if len(ds) == 1 {
			desc = fmt.Sprintf("Action %q drifts from intent %q (gap %.2f)", ds[0].Action, intentName, maxGap)
		}

		insights = append(insights, Insight{
			Title:       fmt.Sprintf("Drift from %q", intentName),
			Description: desc,
			Severity:    severity,
			Drifts:      ds,
		})

		m.events.emit(Event{Type: "insight:generated", Message: intentName})
	}

	sort.Slice(insights, func(i, j int) bool {
		return insights[i].Severity > insights[j].Severity
	})

	return insights
}

// Reflections returns all reflection results.
func (m *Mirror) Reflections() []Reflection {
	m.mu.RLock()
	defer m.mu.RUnlock()
	result := make([]Reflection, len(m.reflections))
	copy(result, m.reflections)
	return result
}

// Status returns the mirror's current status.
func (m *Mirror) Status() Status {
	m.mu.RLock()
	defer m.mu.RUnlock()

	totalDrifts := 0
	totalInsights := 0
	for _, r := range m.reflections {
		totalDrifts += len(r.Drifts)
		totalInsights += len(r.Insights)
	}

	return Status{
		Sources:          len(m.sources),
		TotalReflections: len(m.reflections),
		TotalDrifts:      totalDrifts,
		TotalInsights:    totalInsights,
	}
}

// On subscribes to mirror events. Returns an unsubscribe function.
func (m *Mirror) On(fn func(Event)) func() {
	return m.events.subscribe(fn)
}

func joinStrings(ss []string, sep string) string {
	if len(ss) == 0 {
		return ""
	}
	result := ss[0]
	for _, s := range ss[1:] {
		result += sep + s
	}
	return result
}
