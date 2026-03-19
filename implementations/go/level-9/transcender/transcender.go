// Package transcender provides cross-domain application — the Level 9
// emergence primitive that analyzes domain structures, decomposes them
// into transferable components, and maps solutions from one domain onto
// another to produce emergent cross-domain applications.
//
// Composes from:
//   - L8 observer patterns (multi-domain awareness)
//   - L8 discoverer patterns (gap-to-solution mapping)
//   - L7 federation patterns (domain bridging)
//   - L5 agent patterns (transfer intelligence)
//   - L2 matcher patterns (structural decomposition)
package transcender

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

// Element represents a decomposed structural element within a domain.
type Element struct {
	Name       string   `json:"name"`
	Kind       string   `json:"kind"`
	Domain     string   `json:"domain"`
	Properties []string `json:"properties"`
	Relations  []string `json:"relations"`
	Weight     float64  `json:"weight"`
}

// DomainAnalyzer is an interface for analyzing a domain's structure.
type DomainAnalyzer interface {
	Elements(ctx context.Context) ([]Element, error)
	Domain() string
}

// DomainProfile captures the analyzed structure of a single domain.
type DomainProfile struct {
	Domain       string             `json:"domain"`
	Elements     []Element          `json:"elements"`
	Kinds        map[string]int     `json:"kinds"`
	PropertyFreq map[string]int     `json:"property_freq"`
	Depth        int                `json:"depth"`
}

// Mapping describes how an element from one domain maps onto another.
type Mapping struct {
	Source      Element `json:"source"`
	Target      Element `json:"target"`
	Confidence  float64 `json:"confidence"`
	Explanation string  `json:"explanation"`
}

// Application is a cross-domain solution derived by transferring
// structural patterns from a source domain to a target domain.
type Application struct {
	Name           string    `json:"name"`
	Description    string    `json:"description"`
	SourceDomain   string    `json:"source_domain"`
	TargetDomain   string    `json:"target_domain"`
	Mappings       []Mapping `json:"mappings"`
	TransferScore  float64   `json:"transfer_score"`
	NoveltyScore   float64   `json:"novelty_score"`
	AppliedAt      time.Time `json:"applied_at"`
}

// TranscendResult captures a full transcendence run.
type TranscendResult struct {
	Profiles     []DomainProfile `json:"profiles"`
	Applications []Application   `json:"applications"`
	TranscendedAt time.Time      `json:"transcended_at"`
}

// Status reports transcender state.
type Status struct {
	Analyzers         int `json:"analyzers"`
	TotalRuns         int `json:"total_runs"`
	TotalApplications int `json:"total_applications"`
	TotalMappings     int `json:"total_mappings"`
}

// Event represents a transcender lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Option configures a Transcender.
type Option func(*Transcender)

// WithMinTransferScore sets the minimum transfer score for applications.
func WithMinTransferScore(s float64) Option {
	return func(t *Transcender) {
		if s >= 0 && s <= 1 {
			t.minTransferScore = s
		}
	}
}

// WithMaxApplications caps the applications per run.
func WithMaxApplications(n int) Option {
	return func(t *Transcender) {
		if n > 0 {
			t.maxApplications = n
		}
	}
}

// WithMinMappingConfidence sets the minimum confidence for element mappings.
func WithMinMappingConfidence(c float64) Option {
	return func(t *Transcender) {
		if c >= 0 && c <= 1 {
			t.minMappingConf = c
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

// --- Transcender ---

// Transcender analyzes domain structures, decomposes them, and maps
// solutions across domains to produce emergent applications.
type Transcender struct {
	mu               sync.RWMutex
	analyzers        map[string]DomainAnalyzer
	runs             []TranscendResult
	minTransferScore float64
	maxApplications  int
	minMappingConf   float64
	events           *eventBus
}

// New creates a Transcender with the given options.
func New(opts ...Option) *Transcender {
	t := &Transcender{
		analyzers:        make(map[string]DomainAnalyzer),
		minTransferScore: 0.3,
		maxApplications:  20,
		minMappingConf:   0.25,
		events:           newEventBus(),
	}
	for _, opt := range opts {
		opt(t)
	}
	return t
}

// AddAnalyzer registers a domain analyzer.
func (t *Transcender) AddAnalyzer(a DomainAnalyzer) error {
	if a == nil {
		return fmt.Errorf("analyzer must not be nil")
	}
	domain := a.Domain()
	if domain == "" {
		return fmt.Errorf("analyzer domain must not be empty")
	}

	t.mu.Lock()
	t.analyzers[domain] = a
	t.mu.Unlock()

	t.events.emit(Event{Type: "analyzer:added", Message: domain})
	return nil
}

// RemoveAnalyzer removes a domain analyzer by name.
func (t *Transcender) RemoveAnalyzer(domain string) bool {
	t.mu.Lock()
	_, ok := t.analyzers[domain]
	if ok {
		delete(t.analyzers, domain)
	}
	t.mu.Unlock()

	if ok {
		t.events.emit(Event{Type: "analyzer:removed", Message: domain})
	}
	return ok
}

// Transcend runs a full transcendence cycle: analyze all domains,
// decompose structures, and map solutions across domain boundaries.
func (t *Transcender) Transcend(ctx context.Context) (*TranscendResult, error) {
	select {
	case <-ctx.Done():
		return nil, fmt.Errorf("transcend cancelled: %w", ctx.Err())
	default:
	}

	t.mu.RLock()
	analyzers := make(map[string]DomainAnalyzer, len(t.analyzers))
	for k, v := range t.analyzers {
		analyzers[k] = v
	}
	t.mu.RUnlock()

	if len(analyzers) < 2 {
		return nil, fmt.Errorf("at least 2 domain analyzers required, got %d", len(analyzers))
	}

	t.events.emit(Event{Type: "transcend:started", Message: fmt.Sprintf("%d domains", len(analyzers))})

	// Fetch elements concurrently.
	type result struct {
		domain   string
		elements []Element
		err      error
	}

	ch := make(chan result, len(analyzers))
	for domain, a := range analyzers {
		go func(d string, da DomainAnalyzer) {
			elems, err := da.Elements(ctx)
			ch <- result{domain: d, elements: elems, err: err}
		}(domain, a)
	}

	domainElements := make(map[string][]Element, len(analyzers))
	var errs []string
	for range analyzers {
		r := <-ch
		if r.err != nil {
			errs = append(errs, fmt.Sprintf("%s: %s", r.domain, r.err))
			continue
		}
		domainElements[r.domain] = r.elements
	}

	if len(domainElements) < 2 {
		return nil, fmt.Errorf("need elements from at least 2 domains: %s", strings.Join(errs, "; "))
	}

	profiles := t.analyzeProfiles(domainElements)
	applications := t.mapAcrossDomains(profiles, domainElements)

	res := TranscendResult{
		Profiles:      profiles,
		Applications:  applications,
		TranscendedAt: time.Now(),
	}

	t.mu.Lock()
	t.runs = append(t.runs, res)
	t.mu.Unlock()

	t.events.emit(Event{
		Type:    "transcend:completed",
		Message: fmt.Sprintf("%d profiles, %d applications", len(profiles), len(applications)),
	})

	return &res, nil
}

// analyzeProfiles builds structural profiles for each domain.
func (t *Transcender) analyzeProfiles(domainElements map[string][]Element) []DomainProfile {
	var profiles []DomainProfile

	for domain, elems := range domainElements {
		kinds := make(map[string]int)
		propFreq := make(map[string]int)
		maxWeight := 0.0

		for _, e := range elems {
			kinds[e.Kind]++
			for _, p := range e.Properties {
				propFreq[p]++
			}
			if e.Weight > maxWeight {
				maxWeight = e.Weight
			}
		}

		// Depth is approximated by the max number of relations.
		depth := 0
		for _, e := range elems {
			if len(e.Relations) > depth {
				depth = len(e.Relations)
			}
		}

		profiles = append(profiles, DomainProfile{
			Domain:       domain,
			Elements:     elems,
			Kinds:        kinds,
			PropertyFreq: propFreq,
			Depth:        depth,
		})

		t.events.emit(Event{Type: "profile:analyzed", Message: fmt.Sprintf("%s: %d elements, %d kinds", domain, len(elems), len(kinds))})
	}

	sort.Slice(profiles, func(i, j int) bool {
		return profiles[i].Domain < profiles[j].Domain
	})

	return profiles
}

// mapAcrossDomains finds element-level mappings between domains and
// constructs cross-domain applications.
func (t *Transcender) mapAcrossDomains(profiles []DomainProfile, domainElements map[string][]Element) []Application {
	var applications []Application
	now := time.Now()

	for i := 0; i < len(profiles); i++ {
		for j := i + 1; j < len(profiles); j++ {
			if len(applications) >= t.maxApplications {
				break
			}

			src := profiles[i]
			tgt := profiles[j]

			mappings := t.findMappings(src, tgt)
			if len(mappings) == 0 {
				continue
			}

			transferScore := computeTransferScore(mappings, src, tgt)
			if transferScore < t.minTransferScore {
				continue
			}

			novelty := computeNovelty(src, tgt)

			app := Application{
				Name:          fmt.Sprintf("%s-to-%s-transfer", src.Domain, tgt.Domain),
				Description:   fmt.Sprintf("Transfer of %d structural patterns from %s to %s", len(mappings), src.Domain, tgt.Domain),
				SourceDomain:  src.Domain,
				TargetDomain:  tgt.Domain,
				Mappings:      mappings,
				TransferScore: transferScore,
				NoveltyScore:  novelty,
				AppliedAt:     now,
			}

			applications = append(applications, app)
			t.events.emit(Event{Type: "application:created", Message: app.Name})
		}
	}

	sort.Slice(applications, func(i, j int) bool {
		return applications[i].TransferScore > applications[j].TransferScore
	})

	return applications
}

// findMappings finds element-to-element correspondences between two domain profiles.
func (t *Transcender) findMappings(src, tgt DomainProfile) []Mapping {
	var mappings []Mapping

	for _, se := range src.Elements {
		bestConf := 0.0
		var bestMapping *Mapping

		for _, te := range tgt.Elements {
			conf := computeMappingConfidence(se, te)
			if conf > bestConf {
				bestConf = conf
				m := Mapping{
					Source:      se,
					Target:      te,
					Confidence:  conf,
					Explanation: fmt.Sprintf("%s (%s) maps to %s (%s) via shared structure", se.Name, se.Kind, te.Name, te.Kind),
				}
				bestMapping = &m
			}
		}

		if bestMapping != nil && bestMapping.Confidence >= t.minMappingConf {
			mappings = append(mappings, *bestMapping)
		}
	}

	sort.Slice(mappings, func(i, j int) bool {
		return mappings[i].Confidence > mappings[j].Confidence
	})

	return mappings
}

// computeMappingConfidence measures how well two elements correspond.
func computeMappingConfidence(a, b Element) float64 {
	score := 0.0
	components := 0.0

	// Kind match.
	if a.Kind == b.Kind && a.Kind != "" {
		score += 0.3
	}
	components += 0.3

	// Property overlap.
	if len(a.Properties) > 0 || len(b.Properties) > 0 {
		aSet := make(map[string]bool, len(a.Properties))
		for _, p := range a.Properties {
			aSet[p] = true
		}
		matched := 0
		for _, p := range b.Properties {
			if aSet[p] {
				matched++
			}
		}
		total := len(a.Properties) + len(b.Properties)
		if total > 0 {
			score += 0.4 * (2.0 * float64(matched) / float64(total))
		}
	}
	components += 0.4

	// Relation overlap.
	if len(a.Relations) > 0 || len(b.Relations) > 0 {
		aSet := make(map[string]bool, len(a.Relations))
		for _, r := range a.Relations {
			aSet[r] = true
		}
		matched := 0
		for _, r := range b.Relations {
			if aSet[r] {
				matched++
			}
		}
		total := len(a.Relations) + len(b.Relations)
		if total > 0 {
			score += 0.2 * (2.0 * float64(matched) / float64(total))
		}
	}
	components += 0.2

	// Weight similarity.
	maxW := math.Max(a.Weight, b.Weight)
	if maxW > 0 {
		score += 0.1 * (1.0 - math.Abs(a.Weight-b.Weight)/maxW)
	} else {
		score += 0.1
	}
	_ = components

	return score
}

// computeTransferScore evaluates the overall quality of a cross-domain transfer.
func computeTransferScore(mappings []Mapping, src, tgt DomainProfile) float64 {
	if len(mappings) == 0 {
		return 0
	}

	avgConf := 0.0
	for _, m := range mappings {
		avgConf += m.Confidence
	}
	avgConf /= float64(len(mappings))

	// Coverage: fraction of source elements mapped.
	coverage := 0.0
	if len(src.Elements) > 0 {
		coverage = float64(len(mappings)) / float64(len(src.Elements))
		if coverage > 1.0 {
			coverage = 1.0
		}
	}

	return avgConf*0.6 + coverage*0.4
}

// computeNovelty measures how different two domains are.
func computeNovelty(src, tgt DomainProfile) float64 {
	// Compare kind distributions.
	allKinds := make(map[string]bool)
	for k := range src.Kinds {
		allKinds[k] = true
	}
	for k := range tgt.Kinds {
		allKinds[k] = true
	}

	shared := 0
	for k := range src.Kinds {
		if _, ok := tgt.Kinds[k]; ok {
			shared++
		}
	}

	if len(allKinds) == 0 {
		return 0.5
	}

	// Lower overlap means higher novelty.
	overlap := float64(shared) / float64(len(allKinds))
	return 1.0 - overlap
}

// Runs returns all transcendence results.
func (t *Transcender) Runs() []TranscendResult {
	t.mu.RLock()
	defer t.mu.RUnlock()
	result := make([]TranscendResult, len(t.runs))
	copy(result, t.runs)
	return result
}

// Status returns the transcender's current status.
func (t *Transcender) Status() Status {
	t.mu.RLock()
	defer t.mu.RUnlock()

	totalApps := 0
	totalMappings := 0
	for _, r := range t.runs {
		totalApps += len(r.Applications)
		for _, a := range r.Applications {
			totalMappings += len(a.Mappings)
		}
	}

	return Status{
		Analyzers:         len(t.analyzers),
		TotalRuns:         len(t.runs),
		TotalApplications: totalApps,
		TotalMappings:     totalMappings,
	}
}

// On subscribes to transcender events. Returns an unsubscribe function.
func (t *Transcender) On(fn func(Event)) func() {
	return t.events.subscribe(fn)
}
