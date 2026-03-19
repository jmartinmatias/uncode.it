// Package synthesizer provides trans-domain creation — the Level 9
// emergence primitive that finds structural isomorphisms across domains,
// generates hybrid abstractions by fusing concepts, and produces novel
// primitives that transcend their source domains.
//
// Composes from:
//   - L8 observer patterns (cross-ecosystem analysis)
//   - L8 discoverer patterns (gap detection and candidate generation)
//   - L7 genesis patterns (specification generation)
//   - L5 agent patterns (creative intelligence)
//   - L2 matcher patterns (isomorphism detection)
package synthesizer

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

// Concept represents a structural element from any domain.
type Concept struct {
	Name       string            `json:"name"`
	Domain     string            `json:"domain"`
	Properties map[string]string `json:"properties"`
	Relations  []string          `json:"relations"`
	Depth      int               `json:"depth"`
}

// DomainSource is an interface for retrieving concepts from a domain.
type DomainSource interface {
	Concepts(ctx context.Context) ([]Concept, error)
	Domain() string
}

// Isomorphism describes a structural correspondence between concepts
// in different domains.
type Isomorphism struct {
	SourceConcept Concept           `json:"source_concept"`
	TargetConcept Concept           `json:"target_concept"`
	Mappings      map[string]string `json:"mappings"`
	Strength      float64           `json:"strength"`
}

// HybridAbstraction is a new abstraction fused from multiple domain concepts.
type HybridAbstraction struct {
	Name            string   `json:"name"`
	Description     string   `json:"description"`
	SourceDomains   []string `json:"source_domains"`
	SourceConcepts  []string `json:"source_concepts"`
	Properties      []string `json:"properties"`
	NoveltyScore    float64  `json:"novelty_score"`
	CoherenceScore  float64  `json:"coherence_score"`
	SynthesizedAt   time.Time `json:"synthesized_at"`
}

// SynthesisResult captures a full synthesis run.
type SynthesisResult struct {
	Isomorphisms  []Isomorphism        `json:"isomorphisms"`
	Abstractions  []HybridAbstraction  `json:"abstractions"`
	DomainsUsed   []string             `json:"domains_used"`
	SynthesizedAt time.Time            `json:"synthesized_at"`
}

// Status reports synthesizer state.
type Status struct {
	Domains           int `json:"domains"`
	TotalRuns         int `json:"total_runs"`
	TotalIsomorphisms int `json:"total_isomorphisms"`
	TotalAbstractions int `json:"total_abstractions"`
}

// Event represents a synthesizer lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Option configures a Synthesizer.
type Option func(*Synthesizer)

// WithMinStrength sets the minimum isomorphism strength to consider.
func WithMinStrength(s float64) Option {
	return func(syn *Synthesizer) {
		if s >= 0 && s <= 1 {
			syn.minStrength = s
		}
	}
}

// WithMaxAbstractions caps the abstractions per synthesis run.
func WithMaxAbstractions(n int) Option {
	return func(syn *Synthesizer) {
		if n > 0 {
			syn.maxAbstractions = n
		}
	}
}

// WithMinNovelty sets the minimum novelty score for generated abstractions.
func WithMinNovelty(n float64) Option {
	return func(syn *Synthesizer) {
		if n >= 0 && n <= 1 {
			syn.minNovelty = n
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

// --- Synthesizer ---

// Synthesizer finds isomorphisms across domains and generates hybrid
// abstractions that transcend their source domains.
type Synthesizer struct {
	mu              sync.RWMutex
	sources         map[string]DomainSource
	runs            []SynthesisResult
	minStrength     float64
	maxAbstractions int
	minNovelty      float64
	events          *eventBus
}

// New creates a Synthesizer with the given options.
func New(opts ...Option) *Synthesizer {
	s := &Synthesizer{
		sources:         make(map[string]DomainSource),
		minStrength:     0.3,
		maxAbstractions: 20,
		minNovelty:      0.2,
		events:          newEventBus(),
	}
	for _, opt := range opts {
		opt(s)
	}
	return s
}

// AddSource registers a domain source.
func (s *Synthesizer) AddSource(src DomainSource) error {
	if src == nil {
		return fmt.Errorf("source must not be nil")
	}
	domain := src.Domain()
	if domain == "" {
		return fmt.Errorf("source domain must not be empty")
	}

	s.mu.Lock()
	s.sources[domain] = src
	s.mu.Unlock()

	s.events.emit(Event{Type: "source:added", Message: domain})
	return nil
}

// RemoveSource removes a domain source by name.
func (s *Synthesizer) RemoveSource(domain string) bool {
	s.mu.Lock()
	_, ok := s.sources[domain]
	if ok {
		delete(s.sources, domain)
	}
	s.mu.Unlock()

	if ok {
		s.events.emit(Event{Type: "source:removed", Message: domain})
	}
	return ok
}

// Synthesize runs a full synthesis cycle: fetch concepts from all domains,
// find isomorphisms, and generate hybrid abstractions.
func (s *Synthesizer) Synthesize(ctx context.Context) (*SynthesisResult, error) {
	select {
	case <-ctx.Done():
		return nil, fmt.Errorf("synthesize cancelled: %w", ctx.Err())
	default:
	}

	s.mu.RLock()
	srcs := make(map[string]DomainSource, len(s.sources))
	for k, v := range s.sources {
		srcs[k] = v
	}
	s.mu.RUnlock()

	if len(srcs) < 2 {
		return nil, fmt.Errorf("at least 2 domain sources required, got %d", len(srcs))
	}

	s.events.emit(Event{Type: "synthesize:started", Message: fmt.Sprintf("%d domains", len(srcs))})

	// Fetch concepts concurrently.
	type result struct {
		domain   string
		concepts []Concept
		err      error
	}

	ch := make(chan result, len(srcs))
	for domain, src := range srcs {
		go func(d string, ds DomainSource) {
			concepts, err := ds.Concepts(ctx)
			ch <- result{domain: d, concepts: concepts, err: err}
		}(domain, src)
	}

	domainConcepts := make(map[string][]Concept, len(srcs))
	var errs []string
	for range srcs {
		r := <-ch
		if r.err != nil {
			errs = append(errs, fmt.Sprintf("%s: %s", r.domain, r.err))
			continue
		}
		domainConcepts[r.domain] = r.concepts
	}

	if len(domainConcepts) < 2 {
		return nil, fmt.Errorf("need concepts from at least 2 domains: %s", strings.Join(errs, "; "))
	}

	isos := s.findIsomorphisms(domainConcepts)
	abstractions := s.generateAbstractions(isos, domainConcepts)

	domains := make([]string, 0, len(domainConcepts))
	for d := range domainConcepts {
		domains = append(domains, d)
	}
	sort.Strings(domains)

	res := SynthesisResult{
		Isomorphisms:  isos,
		Abstractions:  abstractions,
		DomainsUsed:   domains,
		SynthesizedAt: time.Now(),
	}

	s.mu.Lock()
	s.runs = append(s.runs, res)
	s.mu.Unlock()

	s.events.emit(Event{
		Type:    "synthesize:completed",
		Message: fmt.Sprintf("%d isomorphisms, %d abstractions", len(isos), len(abstractions)),
	})

	return &res, nil
}

// findIsomorphisms detects structural correspondences between concepts
// in different domains based on property and relation similarity.
func (s *Synthesizer) findIsomorphisms(domainConcepts map[string][]Concept) []Isomorphism {
	domains := make([]string, 0, len(domainConcepts))
	for d := range domainConcepts {
		domains = append(domains, d)
	}
	sort.Strings(domains)

	var isos []Isomorphism

	for i := 0; i < len(domains); i++ {
		for j := i + 1; j < len(domains); j++ {
			srcDomain := domains[i]
			tgtDomain := domains[j]

			for _, src := range domainConcepts[srcDomain] {
				for _, tgt := range domainConcepts[tgtDomain] {
					strength, mappings := computeIsomorphism(src, tgt)
					if strength < s.minStrength {
						continue
					}
					isos = append(isos, Isomorphism{
						SourceConcept: src,
						TargetConcept: tgt,
						Mappings:      mappings,
						Strength:      strength,
					})
				}
			}
		}
	}

	sort.Slice(isos, func(a, b int) bool {
		return isos[a].Strength > isos[b].Strength
	})

	for _, iso := range isos {
		s.events.emit(Event{
			Type:    "isomorphism:found",
			Message: fmt.Sprintf("%s <-> %s (%.2f)", iso.SourceConcept.Name, iso.TargetConcept.Name, iso.Strength),
		})
	}

	return isos
}

// computeIsomorphism measures structural similarity between two concepts.
func computeIsomorphism(a, b Concept) (float64, map[string]string) {
	mappings := make(map[string]string)

	// Property overlap.
	propScore := 0.0
	totalProps := len(a.Properties) + len(b.Properties)
	if totalProps > 0 {
		matched := 0
		for k := range a.Properties {
			if _, ok := b.Properties[k]; ok {
				mappings[a.Domain+"."+k] = b.Domain + "." + k
				matched++
			}
		}
		propScore = 2.0 * float64(matched) / float64(totalProps)
	}

	// Relation overlap.
	relScore := 0.0
	totalRels := len(a.Relations) + len(b.Relations)
	if totalRels > 0 {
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
		relScore = 2.0 * float64(matched) / float64(totalRels)
	}

	// Depth similarity.
	depthScore := 0.0
	maxDepth := math.Max(float64(a.Depth), float64(b.Depth))
	if maxDepth > 0 {
		depthScore = 1.0 - math.Abs(float64(a.Depth)-float64(b.Depth))/maxDepth
	} else {
		depthScore = 1.0
	}

	strength := (propScore*0.4 + relScore*0.4 + depthScore*0.2)
	return strength, mappings
}

// generateAbstractions fuses isomorphic concepts into hybrid abstractions.
func (s *Synthesizer) generateAbstractions(isos []Isomorphism, domainConcepts map[string][]Concept) []HybridAbstraction {
	// Count total unique concepts for novelty computation.
	allNames := make(map[string]bool)
	for _, concepts := range domainConcepts {
		for _, c := range concepts {
			allNames[c.Name] = true
		}
	}

	var abstractions []HybridAbstraction
	seen := make(map[string]bool)
	now := time.Now()

	for _, iso := range isos {
		if len(abstractions) >= s.maxAbstractions {
			break
		}

		src := iso.SourceConcept
		tgt := iso.TargetConcept

		key := src.Name + "+" + tgt.Name
		if seen[key] {
			continue
		}
		seen[key] = true

		// Merge properties.
		merged := make(map[string]bool)
		for k := range src.Properties {
			merged[k] = true
		}
		for k := range tgt.Properties {
			merged[k] = true
		}
		props := make([]string, 0, len(merged))
		for k := range merged {
			props = append(props, k)
		}
		sort.Strings(props)

		// Novelty: how different are the source domains.
		novelty := 0.0
		if src.Domain != tgt.Domain {
			novelty = iso.Strength * 0.7
			// Boost if concept names are dissimilar.
			if !strings.Contains(strings.ToLower(src.Name), strings.ToLower(tgt.Name)) &&
				!strings.Contains(strings.ToLower(tgt.Name), strings.ToLower(src.Name)) {
				novelty += 0.3
			}
		}
		if novelty > 1.0 {
			novelty = 1.0
		}

		if novelty < s.minNovelty {
			continue
		}

		name := fmt.Sprintf("%s-%s-hybrid", src.Name, tgt.Name)
		desc := fmt.Sprintf("Hybrid abstraction fusing %s (%s) and %s (%s) via %d shared properties",
			src.Name, src.Domain, tgt.Name, tgt.Domain, len(iso.Mappings))

		abstractions = append(abstractions, HybridAbstraction{
			Name:           name,
			Description:    desc,
			SourceDomains:  []string{src.Domain, tgt.Domain},
			SourceConcepts: []string{src.Name, tgt.Name},
			Properties:     props,
			NoveltyScore:   novelty,
			CoherenceScore: iso.Strength,
			SynthesizedAt:  now,
		})

		s.events.emit(Event{Type: "abstraction:created", Message: name})
	}

	sort.Slice(abstractions, func(i, j int) bool {
		return abstractions[i].NoveltyScore > abstractions[j].NoveltyScore
	})

	return abstractions
}

// Runs returns all synthesis results.
func (s *Synthesizer) Runs() []SynthesisResult {
	s.mu.RLock()
	defer s.mu.RUnlock()
	result := make([]SynthesisResult, len(s.runs))
	copy(result, s.runs)
	return result
}

// Status returns the synthesizer's current status.
func (s *Synthesizer) Status() Status {
	s.mu.RLock()
	defer s.mu.RUnlock()

	totalIsos := 0
	totalAbs := 0
	for _, r := range s.runs {
		totalIsos += len(r.Isomorphisms)
		totalAbs += len(r.Abstractions)
	}

	return Status{
		Domains:           len(s.sources),
		TotalRuns:         len(s.runs),
		TotalIsomorphisms: totalIsos,
		TotalAbstractions: totalAbs,
	}
}

// On subscribes to synthesizer events. Returns an unsubscribe function.
func (s *Synthesizer) On(fn func(Event)) func() {
	return s.events.subscribe(fn)
}
