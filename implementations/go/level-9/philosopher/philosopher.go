// Package philosopher provides foundation questioning — the Level 9
// emergence primitive that challenges assumptions, runs what-if
// simulations against existing structures, and proposes restructuring
// plans that could improve an ecosystem's foundations.
//
// Composes from:
//   - L8 governor patterns (policy and structural awareness)
//   - L8 observer patterns (ecosystem analysis)
//   - L7 federation patterns (cross-ecosystem reasoning)
//   - L5 agent patterns (simulation intelligence)
//   - L3 validator patterns (assumption checking)
package philosopher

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

// Assumption represents a foundational belief held by the ecosystem.
type Assumption struct {
	Name        string   `json:"name"`
	Domain      string   `json:"domain"`
	Description string   `json:"description"`
	Confidence  float64  `json:"confidence"`
	DependsOn   []string `json:"depends_on"`
}

// StructureSource is an interface for retrieving ecosystem assumptions.
type StructureSource interface {
	Assumptions(ctx context.Context) ([]Assumption, error)
	Name() string
}

// Challenge questions a specific assumption and its downstream effects.
type Challenge struct {
	Assumption string   `json:"assumption"`
	Question   string   `json:"question"`
	Impact     float64  `json:"impact"`
	Affected   []string `json:"affected"`
}

// Scenario describes a what-if simulation outcome.
type Scenario struct {
	Name        string      `json:"name"`
	Description string      `json:"description"`
	Removed     []string    `json:"removed"`
	Added       []string    `json:"added"`
	Challenges  []Challenge `json:"challenges"`
	Feasibility float64     `json:"feasibility"`
	Benefit     float64     `json:"benefit"`
}

// Proposal is a restructuring recommendation.
type Proposal struct {
	Title       string            `json:"title"`
	Description string            `json:"description"`
	Rationale   string            `json:"rationale"`
	Removes     []string          `json:"removes,omitempty"`
	Adds        []string          `json:"adds,omitempty"`
	Replaces    map[string]string `json:"replaces,omitempty"`
	Priority    float64           `json:"priority"`
	ProposedAt  time.Time         `json:"proposed_at"`
}

// InquiryResult captures a full philosophical inquiry.
type InquiryResult struct {
	Challenges []Challenge `json:"challenges"`
	Scenarios  []Scenario  `json:"scenarios"`
	Proposals  []Proposal  `json:"proposals"`
	InquiredAt time.Time   `json:"inquired_at"`
}

// Status reports philosopher state.
type Status struct {
	Sources         int `json:"sources"`
	TotalInquiries  int `json:"total_inquiries"`
	TotalChallenges int `json:"total_challenges"`
	TotalProposals  int `json:"total_proposals"`
}

// Event represents a philosopher lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Option configures a Philosopher.
type Option func(*Philosopher)

// WithMinImpact sets the minimum impact threshold for challenges.
func WithMinImpact(impact float64) Option {
	return func(p *Philosopher) {
		if impact >= 0 && impact <= 1 {
			p.minImpact = impact
		}
	}
}

// WithMaxProposals caps the proposals per inquiry.
func WithMaxProposals(n int) Option {
	return func(p *Philosopher) {
		if n > 0 {
			p.maxProposals = n
		}
	}
}

// WithMinFeasibility sets the minimum feasibility for scenarios to
// become proposals.
func WithMinFeasibility(f float64) Option {
	return func(p *Philosopher) {
		if f >= 0 && f <= 1 {
			p.minFeasibility = f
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

// --- Philosopher ---

// Philosopher challenges foundational assumptions and proposes restructuring.
type Philosopher struct {
	mu             sync.RWMutex
	sources        map[string]StructureSource
	inquiries      []InquiryResult
	minImpact      float64
	maxProposals   int
	minFeasibility float64
	events         *eventBus
}

// New creates a Philosopher with the given options.
func New(opts ...Option) *Philosopher {
	p := &Philosopher{
		sources:        make(map[string]StructureSource),
		minImpact:      0.2,
		maxProposals:   15,
		minFeasibility: 0.3,
		events:         newEventBus(),
	}
	for _, opt := range opts {
		opt(p)
	}
	return p
}

// AddSource registers a structure source for inquiry.
func (p *Philosopher) AddSource(src StructureSource) error {
	if src == nil {
		return fmt.Errorf("source must not be nil")
	}
	name := src.Name()
	if name == "" {
		return fmt.Errorf("source name must not be empty")
	}

	p.mu.Lock()
	p.sources[name] = src
	p.mu.Unlock()

	p.events.emit(Event{Type: "source:added", Message: name})
	return nil
}

// RemoveSource removes a structure source by name.
func (p *Philosopher) RemoveSource(name string) bool {
	p.mu.Lock()
	_, ok := p.sources[name]
	if ok {
		delete(p.sources, name)
	}
	p.mu.Unlock()

	if ok {
		p.events.emit(Event{Type: "source:removed", Message: name})
	}
	return ok
}

// Inquire runs a full philosophical inquiry: fetch assumptions,
// challenge them, simulate scenarios, and generate proposals.
func (p *Philosopher) Inquire(ctx context.Context) (*InquiryResult, error) {
	select {
	case <-ctx.Done():
		return nil, fmt.Errorf("inquire cancelled: %w", ctx.Err())
	default:
	}

	p.mu.RLock()
	srcs := make(map[string]StructureSource, len(p.sources))
	for k, v := range p.sources {
		srcs[k] = v
	}
	p.mu.RUnlock()

	if len(srcs) == 0 {
		return nil, fmt.Errorf("no sources registered")
	}

	p.events.emit(Event{Type: "inquire:started", Message: fmt.Sprintf("%d sources", len(srcs))})

	// Fetch assumptions concurrently.
	type result struct {
		name        string
		assumptions []Assumption
		err         error
	}

	ch := make(chan result, len(srcs))
	for name, src := range srcs {
		go func(n string, s StructureSource) {
			assumptions, err := s.Assumptions(ctx)
			ch <- result{name: n, assumptions: assumptions, err: err}
		}(name, src)
	}

	var allAssumptions []Assumption
	var errs []string
	for range srcs {
		r := <-ch
		if r.err != nil {
			errs = append(errs, fmt.Sprintf("%s: %s", r.name, r.err))
			continue
		}
		allAssumptions = append(allAssumptions, r.assumptions...)
	}

	if len(allAssumptions) == 0 && len(errs) > 0 {
		return nil, fmt.Errorf("all sources failed: %s", strings.Join(errs, "; "))
	}

	challenges := p.challengeAssumptions(allAssumptions)
	scenarios := p.simulateScenarios(allAssumptions, challenges)
	proposals := p.generateProposals(scenarios)

	res := InquiryResult{
		Challenges: challenges,
		Scenarios:  scenarios,
		Proposals:  proposals,
		InquiredAt: time.Now(),
	}

	p.mu.Lock()
	p.inquiries = append(p.inquiries, res)
	p.mu.Unlock()

	p.events.emit(Event{
		Type:    "inquire:completed",
		Message: fmt.Sprintf("%d challenges, %d scenarios, %d proposals", len(challenges), len(scenarios), len(proposals)),
	})

	return &res, nil
}

// challengeAssumptions generates challenges for assumptions that have
// low confidence or many dependents.
func (p *Philosopher) challengeAssumptions(assumptions []Assumption) []Challenge {
	// Build dependency graph: who depends on what.
	dependents := make(map[string][]string)
	for _, a := range assumptions {
		for _, dep := range a.DependsOn {
			dependents[dep] = append(dependents[dep], a.Name)
		}
	}

	nameSet := make(map[string]Assumption, len(assumptions))
	for _, a := range assumptions {
		nameSet[a.Name] = a
	}

	var challenges []Challenge

	for _, a := range assumptions {
		// Impact: lower confidence and more dependents means higher impact.
		depCount := float64(len(dependents[a.Name]))
		impact := (1.0 - a.Confidence) * 0.5
		if depCount > 0 {
			impact += math.Min(depCount*0.1, 0.5)
		}
		if impact > 1.0 {
			impact = 1.0
		}

		if impact < p.minImpact {
			continue
		}

		affected := make([]string, len(dependents[a.Name]))
		copy(affected, dependents[a.Name])
		sort.Strings(affected)

		question := fmt.Sprintf("What if %q (%s) were not true?", a.Name, a.Domain)
		if a.Confidence < 0.5 {
			question = fmt.Sprintf("Why do we still assume %q (%s) with only %.0f%% confidence?", a.Name, a.Domain, a.Confidence*100)
		}

		challenges = append(challenges, Challenge{
			Assumption: a.Name,
			Question:   question,
			Impact:     impact,
			Affected:   affected,
		})

		p.events.emit(Event{Type: "challenge:raised", Message: a.Name})
	}

	sort.Slice(challenges, func(i, j int) bool {
		return challenges[i].Impact > challenges[j].Impact
	})

	return challenges
}

// simulateScenarios creates what-if scenarios by removing challenged
// assumptions and evaluating the consequences.
func (p *Philosopher) simulateScenarios(assumptions []Assumption, challenges []Challenge) []Scenario {
	nameSet := make(map[string]Assumption, len(assumptions))
	for _, a := range assumptions {
		nameSet[a.Name] = a
	}

	var scenarios []Scenario

	for _, ch := range challenges {
		a, ok := nameSet[ch.Assumption]
		if !ok {
			continue
		}

		// The removed set is the challenged assumption and any that solely depend on it.
		removed := []string{ch.Assumption}
		for _, dep := range ch.Affected {
			if depA, exists := nameSet[dep]; exists {
				allDepsRemoved := true
				for _, d := range depA.DependsOn {
					if d != ch.Assumption {
						allDepsRemoved = false
						break
					}
				}
				if allDepsRemoved {
					removed = append(removed, dep)
				}
			}
		}
		sort.Strings(removed)

		// Propose what could replace the removed assumptions.
		var added []string
		if a.Domain != "" {
			added = append(added, fmt.Sprintf("alternative-%s-foundation", a.Domain))
		}

		feasibility := 1.0 - float64(len(removed))*0.15
		if feasibility < 0 {
			feasibility = 0
		}

		benefit := ch.Impact * 0.8
		if a.Confidence < 0.5 {
			benefit += 0.2
		}
		if benefit > 1.0 {
			benefit = 1.0
		}

		scenarios = append(scenarios, Scenario{
			Name:        fmt.Sprintf("without-%s", ch.Assumption),
			Description: fmt.Sprintf("Scenario removing assumption %q and %d dependents", ch.Assumption, len(removed)-1),
			Removed:     removed,
			Added:       added,
			Challenges:  []Challenge{ch},
			Feasibility: feasibility,
			Benefit:     benefit,
		})

		p.events.emit(Event{Type: "scenario:simulated", Message: fmt.Sprintf("without-%s", ch.Assumption)})
	}

	sort.Slice(scenarios, func(i, j int) bool {
		return scenarios[i].Benefit > scenarios[j].Benefit
	})

	return scenarios
}

// generateProposals converts feasible scenarios into restructuring proposals.
func (p *Philosopher) generateProposals(scenarios []Scenario) []Proposal {
	var proposals []Proposal
	now := time.Now()

	for _, sc := range scenarios {
		if len(proposals) >= p.maxProposals {
			break
		}

		if sc.Feasibility < p.minFeasibility {
			continue
		}

		replaces := make(map[string]string)
		for i, rem := range sc.Removed {
			if i < len(sc.Added) {
				replaces[rem] = sc.Added[i]
			}
		}

		priority := sc.Benefit*0.6 + sc.Feasibility*0.4

		proposals = append(proposals, Proposal{
			Title:       fmt.Sprintf("Restructure: %s", sc.Name),
			Description: sc.Description,
			Rationale:   fmt.Sprintf("Benefit %.2f with feasibility %.2f", sc.Benefit, sc.Feasibility),
			Removes:     sc.Removed,
			Adds:        sc.Added,
			Replaces:    replaces,
			Priority:    priority,
			ProposedAt:  now,
		})

		p.events.emit(Event{Type: "proposal:created", Message: sc.Name})
	}

	sort.Slice(proposals, func(i, j int) bool {
		return proposals[i].Priority > proposals[j].Priority
	})

	return proposals
}

// Inquiries returns all inquiry results.
func (p *Philosopher) Inquiries() []InquiryResult {
	p.mu.RLock()
	defer p.mu.RUnlock()
	result := make([]InquiryResult, len(p.inquiries))
	copy(result, p.inquiries)
	return result
}

// Status returns the philosopher's current status.
func (p *Philosopher) Status() Status {
	p.mu.RLock()
	defer p.mu.RUnlock()

	totalChallenges := 0
	totalProposals := 0
	for _, r := range p.inquiries {
		totalChallenges += len(r.Challenges)
		totalProposals += len(r.Proposals)
	}

	return Status{
		Sources:         len(p.sources),
		TotalInquiries:  len(p.inquiries),
		TotalChallenges: totalChallenges,
		TotalProposals:  totalProposals,
	}
}

// On subscribes to philosopher events. Returns an unsubscribe function.
func (p *Philosopher) On(fn func(Event)) func() {
	return p.events.subscribe(fn)
}
