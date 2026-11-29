// Package empathy provides perspective-taking — the Level 10 conscience
// primitive that models other agents' viewpoints, detects conflicts of
// interest, and proposes fair resolutions that balance competing needs.
//
// Composes from:
//   - L9 philosopher patterns (foundational questioning)
//   - L8 governor patterns (policy fairness)
//   - L7 federation patterns (multi-agent coordination)
//   - L6 swarm patterns (collective intelligence)
//   - L5 agent patterns (autonomous reasoning)
package empathy

import (
	"context"
	"fmt"
	"math"
	"sort"
	"sync"
	"time"
)

// --- Types ---

// Perspective represents another agent's viewpoint.
type Perspective struct {
	Agent       string             `json:"agent"`
	Goals       []string           `json:"goals"`
	Constraints []string           `json:"constraints"`
	Values      map[string]float64 `json:"values"`
	Urgency     float64            `json:"urgency"`
}

// PerspectiveSource is an interface for retrieving perspectives
// from agents in an ecosystem.
type PerspectiveSource interface {
	Perspectives(ctx context.Context) ([]Perspective, error)
	Name() string
}

// Conflict represents a tension between two or more perspectives.
type Conflict struct {
	Agents      []string `json:"agents"`
	Dimension   string   `json:"dimension"`
	Description string   `json:"description"`
	Severity    float64  `json:"severity"`
}

// Resolution proposes a fair balancing of competing needs.
type Resolution struct {
	Title       string            `json:"title"`
	Description string            `json:"description"`
	Tradeoffs   map[string]string `json:"tradeoffs"`
	Fairness    float64           `json:"fairness"`
	Conflicts   []Conflict        `json:"conflicts"`
	ProposedAt  time.Time         `json:"proposed_at"`
}

// Assessment captures a full empathy evaluation cycle.
type Assessment struct {
	Perspectives []Perspective `json:"perspectives"`
	Conflicts    []Conflict    `json:"conflicts"`
	Resolutions  []Resolution  `json:"resolutions"`
	Equity       float64       `json:"equity"`
	AssessedAt   time.Time     `json:"assessed_at"`
}

// Status reports empathy engine state.
type Status struct {
	Sources          int `json:"sources"`
	TotalAssessments int `json:"total_assessments"`
	TotalConflicts   int `json:"total_conflicts"`
	TotalResolutions int `json:"total_resolutions"`
}

// Event represents an empathy lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Option configures an Empathy engine.
type Option func(*Empathy)

// WithConflictThreshold sets the minimum severity for a conflict to be reported.
func WithConflictThreshold(threshold float64) Option {
	return func(e *Empathy) {
		if threshold >= 0 && threshold <= 1 {
			e.conflictThreshold = threshold
		}
	}
}

// WithMaxResolutions caps the resolutions per assessment.
func WithMaxResolutions(n int) Option {
	return func(e *Empathy) {
		if n > 0 {
			e.maxResolutions = n
		}
	}
}

// WithMinFairness sets the minimum fairness score for a resolution to be included.
func WithMinFairness(f float64) Option {
	return func(e *Empathy) {
		if f >= 0 && f <= 1 {
			e.minFairness = f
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

// --- Empathy ---

// Empathy models other agents' viewpoints, detects conflicts of interest,
// and proposes fair resolutions.
type Empathy struct {
	mu                sync.RWMutex
	sources           map[string]PerspectiveSource
	assessments       []Assessment
	conflictThreshold float64
	maxResolutions    int
	minFairness       float64
	events            *eventBus
}

// New creates an Empathy engine with the given options.
func New(opts ...Option) *Empathy {
	e := &Empathy{
		sources:           make(map[string]PerspectiveSource),
		conflictThreshold: 0.2,
		maxResolutions:    15,
		minFairness:       0.3,
		events:            newEventBus(),
	}
	for _, opt := range opts {
		opt(e)
	}
	return e
}

// AddSource registers a perspective source for assessment.
func (e *Empathy) AddSource(src PerspectiveSource) error {
	if src == nil {
		return fmt.Errorf("source must not be nil")
	}
	name := src.Name()
	if name == "" {
		return fmt.Errorf("source name must not be empty")
	}

	e.mu.Lock()
	e.sources[name] = src
	e.mu.Unlock()

	e.events.emit(Event{Type: "source:added", Message: name})
	return nil
}

// RemoveSource removes a perspective source by name.
func (e *Empathy) RemoveSource(name string) bool {
	e.mu.Lock()
	_, ok := e.sources[name]
	if ok {
		delete(e.sources, name)
	}
	e.mu.Unlock()

	if ok {
		e.events.emit(Event{Type: "source:removed", Message: name})
	}
	return ok
}

// Assess runs a full empathy cycle: gather perspectives, detect conflicts,
// compute equity, and propose resolutions.
func (e *Empathy) Assess(ctx context.Context) (*Assessment, error) {
	select {
	case <-ctx.Done():
		return nil, fmt.Errorf("assess cancelled: %w", ctx.Err())
	default:
	}

	e.mu.RLock()
	srcs := make(map[string]PerspectiveSource, len(e.sources))
	for k, v := range e.sources {
		srcs[k] = v
	}
	e.mu.RUnlock()

	if len(srcs) == 0 {
		return nil, fmt.Errorf("no sources registered")
	}

	e.events.emit(Event{Type: "assess:started", Message: fmt.Sprintf("%d sources", len(srcs))})

	// Fetch perspectives concurrently.
	type result struct {
		name         string
		perspectives []Perspective
		err          error
	}

	ch := make(chan result, len(srcs))
	for name, src := range srcs {
		go func(n string, s PerspectiveSource) {
			perspectives, err := s.Perspectives(ctx)
			ch <- result{name: n, perspectives: perspectives, err: err}
		}(name, src)
	}

	var allPerspectives []Perspective
	var errs []string
	for range srcs {
		r := <-ch
		if r.err != nil {
			errs = append(errs, fmt.Sprintf("%s: %s", r.name, r.err))
			continue
		}
		allPerspectives = append(allPerspectives, r.perspectives...)
	}

	if len(allPerspectives) == 0 && len(errs) > 0 {
		return nil, fmt.Errorf("all sources failed: %w", fmt.Errorf("%s", joinStrings(errs, "; ")))
	}

	conflicts := e.detectConflicts(allPerspectives)
	equity := e.computeEquity(allPerspectives, conflicts)
	resolutions := e.proposeResolutions(allPerspectives, conflicts)

	assessment := Assessment{
		Perspectives: allPerspectives,
		Conflicts:    conflicts,
		Resolutions:  resolutions,
		Equity:       equity,
		AssessedAt:   time.Now(),
	}

	e.mu.Lock()
	e.assessments = append(e.assessments, assessment)
	e.mu.Unlock()

	e.events.emit(Event{
		Type:    "assess:completed",
		Message: fmt.Sprintf("%d conflicts, %.2f equity, %d resolutions", len(conflicts), equity, len(resolutions)),
	})

	return &assessment, nil
}

// detectConflicts finds value dimensions where agents disagree.
func (e *Empathy) detectConflicts(perspectives []Perspective) []Conflict {
	// Gather all value dimensions and who holds what.
	type agentValue struct {
		agent string
		score float64
	}
	dimensions := make(map[string][]agentValue)
	for _, p := range perspectives {
		for dim, score := range p.Values {
			dimensions[dim] = append(dimensions[dim], agentValue{agent: p.Agent, score: score})
		}
	}

	var conflicts []Conflict
	for dim, avs := range dimensions {
		if len(avs) < 2 {
			continue
		}

		// Severity is the range of values on this dimension.
		minVal, maxVal := avs[0].score, avs[0].score
		for _, av := range avs[1:] {
			if av.score < minVal {
				minVal = av.score
			}
			if av.score > maxVal {
				maxVal = av.score
			}
		}

		severity := maxVal - minVal
		if severity < e.conflictThreshold {
			continue
		}

		agents := make([]string, len(avs))
		for i, av := range avs {
			agents[i] = av.agent
		}
		sort.Strings(agents)

		conflicts = append(conflicts, Conflict{
			Agents:      agents,
			Dimension:   dim,
			Description: fmt.Sprintf("Agents diverge on %q (range %.2f)", dim, severity),
			Severity:    severity,
		})

		e.events.emit(Event{Type: "conflict:detected", Message: dim})
	}

	sort.Slice(conflicts, func(i, j int) bool {
		return conflicts[i].Severity > conflicts[j].Severity
	})

	return conflicts
}

// computeEquity returns a 0-1 score of how balanced the ecosystem is
// across perspectives.
func (e *Empathy) computeEquity(perspectives []Perspective, conflicts []Conflict) float64 {
	if len(perspectives) == 0 {
		return 1.0
	}
	if len(conflicts) == 0 {
		return 1.0
	}

	totalSeverity := 0.0
	for _, c := range conflicts {
		totalSeverity += c.Severity
	}

	avgSeverity := totalSeverity / float64(len(conflicts))
	equity := 1.0 - math.Min(avgSeverity, 1.0)

	return equity
}

// proposeResolutions generates fair resolutions for detected conflicts.
func (e *Empathy) proposeResolutions(perspectives []Perspective, conflicts []Conflict) []Resolution {
	// Build urgency map for weighting.
	urgencyMap := make(map[string]float64, len(perspectives))
	for _, p := range perspectives {
		urgencyMap[p.Agent] = p.Urgency
	}

	now := time.Now()
	var resolutions []Resolution

	for _, c := range conflicts {
		if len(resolutions) >= e.maxResolutions {
			break
		}

		// Build tradeoffs: each agent concedes toward the mean.
		tradeoffs := make(map[string]string, len(c.Agents))
		for _, agent := range c.Agents {
			tradeoffs[agent] = fmt.Sprintf("adjust %s toward consensus", c.Dimension)
		}

		// Fairness: lower severity conflicts are easier to resolve fairly.
		// Weight by urgency balance.
		maxUrgency := 0.0
		minUrgency := 1.0
		for _, agent := range c.Agents {
			u := urgencyMap[agent]
			if u > maxUrgency {
				maxUrgency = u
			}
			if u < minUrgency {
				minUrgency = u
			}
		}

		urgencyBalance := 1.0
		if maxUrgency > 0 {
			urgencyBalance = minUrgency / maxUrgency
		}

		fairness := (1.0-c.Severity)*0.6 + urgencyBalance*0.4
		if fairness > 1.0 {
			fairness = 1.0
		}

		if fairness < e.minFairness {
			continue
		}

		resolutions = append(resolutions, Resolution{
			Title:       fmt.Sprintf("Resolve: %s", c.Dimension),
			Description: fmt.Sprintf("Balance %d agents on %q (severity %.2f)", len(c.Agents), c.Dimension, c.Severity),
			Tradeoffs:   tradeoffs,
			Fairness:    fairness,
			Conflicts:   []Conflict{c},
			ProposedAt:  now,
		})

		e.events.emit(Event{Type: "resolution:proposed", Message: c.Dimension})
	}

	sort.Slice(resolutions, func(i, j int) bool {
		return resolutions[i].Fairness > resolutions[j].Fairness
	})

	return resolutions
}

// Assessments returns all assessment results.
func (e *Empathy) Assessments() []Assessment {
	e.mu.RLock()
	defer e.mu.RUnlock()
	result := make([]Assessment, len(e.assessments))
	copy(result, e.assessments)
	return result
}

// Status returns the empathy engine's current status.
func (e *Empathy) Status() Status {
	e.mu.RLock()
	defer e.mu.RUnlock()

	totalConflicts := 0
	totalResolutions := 0
	for _, a := range e.assessments {
		totalConflicts += len(a.Conflicts)
		totalResolutions += len(a.Resolutions)
	}

	return Status{
		Sources:          len(e.sources),
		TotalAssessments: len(e.assessments),
		TotalConflicts:   totalConflicts,
		TotalResolutions: totalResolutions,
	}
}

// On subscribes to empathy events. Returns an unsubscribe function.
func (e *Empathy) On(fn func(Event)) func() {
	return e.events.subscribe(fn)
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
