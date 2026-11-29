// Package discoverer provides autonomous primitive discovery — the Level 8
// intelligence primitive that scans ecosystems for gaps, identifies
// opportunities for new primitives, generates candidate specifications, and
// validates them against existing catalogs.
//
// Composes from:
//   - L7 registry patterns (catalog awareness)
//   - L7 genesis patterns (specification generation)
//   - L5 agent patterns (autonomous search)
//   - L4 event-bus patterns (discovery streaming)
//   - L2 matcher patterns (gap detection)
package discoverer

import (
	"context"
	"fmt"
	"sort"
	"strings"
	"sync"
	"time"
)

// --- Types ---

// Primitive describes an existing primitive in the ecosystem.
type Primitive struct {
	Name         string   `json:"name"`
	Level        int      `json:"level"`
	Lang         string   `json:"lang"`
	ComposesFrom []string `json:"composes_from"`
	Tags         []string `json:"tags"`
	Score        float64  `json:"score"`
}

// Catalog is an interface for querying existing primitives.
type Catalog interface {
	Primitives(ctx context.Context) ([]Primitive, error)
	Name() string
}

// Gap represents a missing capability detected in the ecosystem.
type Gap struct {
	Description string   `json:"description"`
	Domain      string   `json:"domain"`
	RelatedTags []string `json:"related_tags"`
	Severity    float64  `json:"severity"`
}

// Candidate is a proposed new primitive to fill a gap.
type Candidate struct {
	Name         string    `json:"name"`
	Level        int       `json:"level"`
	Description  string    `json:"description"`
	ComposesFrom []string  `json:"composes_from"`
	Tags         []string  `json:"tags"`
	FillsGap     Gap       `json:"fills_gap"`
	Confidence   float64   `json:"confidence"`
	ProposedAt   time.Time `json:"proposed_at"`
}

// ValidationResult reports whether a candidate is viable.
type ValidationResult struct {
	Candidate  Candidate `json:"candidate"`
	Valid      bool      `json:"valid"`
	Conflicts  []string  `json:"conflicts,omitempty"`
	Duplicates []string  `json:"duplicates,omitempty"`
	Reason     string    `json:"reason"`
}

// DiscoveryResult captures a full discovery run.
type DiscoveryResult struct {
	Gaps       []Gap              `json:"gaps"`
	Candidates []Candidate        `json:"candidates"`
	Validated  []ValidationResult `json:"validated"`
	RunAt      time.Time          `json:"run_at"`
}

// Status reports discoverer state.
type Status struct {
	Catalogs        int `json:"catalogs"`
	TotalRuns       int `json:"total_runs"`
	TotalGaps       int `json:"total_gaps"`
	TotalCandidates int `json:"total_candidates"`
}

// Event represents a discoverer lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Option configures a Discoverer.
type Option func(*Discoverer)

// WithDomains sets the domains to scan for gaps.
func WithDomains(domains []string) Option {
	return func(d *Discoverer) {
		d.domains = domains
	}
}

// WithMinConfidence sets the minimum confidence for candidate proposals.
func WithMinConfidence(c float64) Option {
	return func(d *Discoverer) {
		if c >= 0 && c <= 1 {
			d.minConfidence = c
		}
	}
}

// WithMaxCandidates sets the maximum candidates per run.
func WithMaxCandidates(n int) Option {
	return func(d *Discoverer) {
		if n > 0 {
			d.maxCandidates = n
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

// --- Discoverer ---

// Discoverer autonomously discovers gaps and proposes new primitives.
type Discoverer struct {
	mu            sync.RWMutex
	catalogs      map[string]Catalog
	domains       []string
	minConfidence float64
	maxCandidates int
	runs          []DiscoveryResult
	events        *eventBus
}

// New creates a Discoverer with the given options.
func New(opts ...Option) *Discoverer {
	d := &Discoverer{
		catalogs:      make(map[string]Catalog),
		domains:       []string{"core", "data", "api", "security"},
		minConfidence: 0.5,
		maxCandidates: 20,
		events:        newEventBus(),
	}
	for _, opt := range opts {
		opt(d)
	}
	return d
}

// AddCatalog registers a catalog to scan.
func (d *Discoverer) AddCatalog(cat Catalog) error {
	if cat == nil {
		return fmt.Errorf("catalog must not be nil")
	}
	name := cat.Name()
	if name == "" {
		return fmt.Errorf("catalog name must not be empty")
	}

	d.mu.Lock()
	d.catalogs[name] = cat
	d.mu.Unlock()

	d.events.emit(Event{Type: "catalog:added", Message: name})
	return nil
}

// RemoveCatalog removes a catalog by name.
func (d *Discoverer) RemoveCatalog(name string) bool {
	d.mu.Lock()
	_, ok := d.catalogs[name]
	if ok {
		delete(d.catalogs, name)
	}
	d.mu.Unlock()

	if ok {
		d.events.emit(Event{Type: "catalog:removed", Message: name})
	}
	return ok
}

// Discover runs a full discovery cycle: fetch primitives, detect gaps,
// generate candidates, and validate them.
func (d *Discoverer) Discover(ctx context.Context) (*DiscoveryResult, error) {
	select {
	case <-ctx.Done():
		return nil, fmt.Errorf("discover cancelled: %w", ctx.Err())
	default:
	}

	d.mu.RLock()
	cats := make(map[string]Catalog, len(d.catalogs))
	for k, v := range d.catalogs {
		cats[k] = v
	}
	d.mu.RUnlock()

	if len(cats) == 0 {
		return nil, fmt.Errorf("no catalogs registered")
	}

	d.events.emit(Event{Type: "discover:started", Message: fmt.Sprintf("%d catalogs", len(cats))})

	// Fetch all primitives concurrently.
	type result struct {
		name  string
		prims []Primitive
		err   error
	}

	ch := make(chan result, len(cats))
	for name, cat := range cats {
		go func(n string, c Catalog) {
			prims, err := c.Primitives(ctx)
			ch <- result{name: n, prims: prims, err: err}
		}(name, cat)
	}

	var allPrims []Primitive
	var errs []string
	for range cats {
		r := <-ch
		if r.err != nil {
			errs = append(errs, fmt.Sprintf("%s: %s", r.name, r.err))
			continue
		}
		allPrims = append(allPrims, r.prims...)
	}

	if len(allPrims) == 0 && len(errs) > 0 {
		return nil, fmt.Errorf("all catalogs failed: %s", strings.Join(errs, "; "))
	}

	gaps := d.detectGaps(allPrims)
	candidates := d.generateCandidates(allPrims, gaps)
	validated := d.validateCandidates(allPrims, candidates)

	res := DiscoveryResult{
		Gaps:       gaps,
		Candidates: candidates,
		Validated:  validated,
		RunAt:      time.Now(),
	}

	d.mu.Lock()
	d.runs = append(d.runs, res)
	d.mu.Unlock()

	d.events.emit(Event{
		Type:    "discover:completed",
		Message: fmt.Sprintf("%d gaps, %d candidates, %d valid", len(gaps), len(candidates), countValid(validated)),
	})

	return &res, nil
}

func countValid(vr []ValidationResult) int {
	n := 0
	for _, v := range vr {
		if v.Valid {
			n++
		}
	}
	return n
}

// detectGaps finds missing capabilities by analyzing level coverage and domain gaps.
func (d *Discoverer) detectGaps(prims []Primitive) []Gap {
	// Build tag and level coverage maps.
	tagCount := make(map[string]int)
	levelCount := make(map[int]int)
	domainTags := make(map[string]map[string]bool)

	for _, p := range prims {
		levelCount[p.Level]++
		for _, tag := range p.Tags {
			tagCount[strings.ToLower(tag)]++
		}
	}

	d.mu.RLock()
	domains := make([]string, len(d.domains))
	copy(domains, d.domains)
	d.mu.RUnlock()

	for _, dom := range domains {
		domainTags[dom] = make(map[string]bool)
	}

	for _, p := range prims {
		for _, tag := range p.Tags {
			lt := strings.ToLower(tag)
			for dom := range domainTags {
				if strings.Contains(lt, dom) || strings.Contains(dom, lt) {
					domainTags[dom][p.Name] = true
				}
			}
		}
	}

	var gaps []Gap

	// Level gaps: if lower levels have more primitives than higher, there's room to compose.
	maxLevel := 0
	for l := range levelCount {
		if l > maxLevel {
			maxLevel = l
		}
	}

	for l := 1; l <= maxLevel+1; l++ {
		if levelCount[l] < levelCount[l-1]/2 && levelCount[l-1] > 0 {
			gaps = append(gaps, Gap{
				Description: fmt.Sprintf("Level %d has few primitives (%d) relative to L%d (%d)", l, levelCount[l], l-1, levelCount[l-1]),
				Domain:      "general",
				Severity:    float64(levelCount[l-1]-levelCount[l]) / float64(levelCount[l-1]+1),
			})
		}
	}

	// Domain gaps: domains with no primitives.
	for dom, prims := range domainTags {
		if len(prims) == 0 {
			gaps = append(gaps, Gap{
				Description: fmt.Sprintf("No primitives found for domain %q", dom),
				Domain:      dom,
				Severity:    0.8,
			})
		}
	}

	sort.Slice(gaps, func(i, j int) bool {
		return gaps[i].Severity > gaps[j].Severity
	})

	for i := range gaps {
		d.events.emit(Event{Type: "gap:detected", Message: gaps[i].Description})
	}

	return gaps
}

// generateCandidates proposes primitives that could fill detected gaps.
func (d *Discoverer) generateCandidates(prims []Primitive, gaps []Gap) []Candidate {
	// Build available composition sources by level.
	byLevel := make(map[int][]string)
	nameSet := make(map[string]bool)
	for _, p := range prims {
		byLevel[p.Level] = append(byLevel[p.Level], p.Name)
		nameSet[p.Name] = true
	}

	var candidates []Candidate
	now := time.Now()

	for _, gap := range gaps {
		if len(candidates) >= d.maxCandidates {
			break
		}

		// Determine target level from gap.
		targetLevel := 1
		if gap.Domain != "general" {
			targetLevel = 2
		}

		// Find composition sources from lower levels.
		var sources []string
		for l := 0; l < targetLevel; l++ {
			sources = append(sources, byLevel[l]...)
		}
		if len(sources) > 3 {
			sources = sources[:3]
		}

		name := fmt.Sprintf("%s-%s", gap.Domain, "primitive")
		if gap.Domain == "general" {
			name = fmt.Sprintf("level-%d-primitive", targetLevel)
		}

		confidence := gap.Severity * 0.8
		if len(sources) > 0 {
			confidence += 0.2
		}
		if confidence > 1.0 {
			confidence = 1.0
		}

		if confidence < d.minConfidence {
			continue
		}

		tags := []string{gap.Domain}
		if len(gap.RelatedTags) > 0 {
			tags = append(tags, gap.RelatedTags...)
		}

		candidates = append(candidates, Candidate{
			Name:         name,
			Level:        targetLevel,
			Description:  fmt.Sprintf("Proposed to fill: %s", gap.Description),
			ComposesFrom: sources,
			Tags:         tags,
			FillsGap:     gap,
			Confidence:   confidence,
			ProposedAt:   now,
		})

		d.events.emit(Event{Type: "candidate:proposed", Message: name})
	}

	return candidates
}

// validateCandidates checks candidates against the existing catalog.
func (d *Discoverer) validateCandidates(prims []Primitive, candidates []Candidate) []ValidationResult {
	nameSet := make(map[string]bool, len(prims))
	for _, p := range prims {
		nameSet[p.Name] = true
	}

	results := make([]ValidationResult, len(candidates))
	for i, c := range candidates {
		var conflicts, duplicates []string

		if nameSet[c.Name] {
			duplicates = append(duplicates, c.Name)
		}

		// Check that composition sources exist.
		for _, src := range c.ComposesFrom {
			if !nameSet[src] {
				conflicts = append(conflicts, fmt.Sprintf("missing source: %s", src))
			}
		}

		valid := len(duplicates) == 0 && len(conflicts) == 0
		reason := "OK"
		if !valid {
			parts := append(duplicates, conflicts...)
			reason = strings.Join(parts, "; ")
		}

		results[i] = ValidationResult{
			Candidate:  c,
			Valid:      valid,
			Conflicts:  conflicts,
			Duplicates: duplicates,
			Reason:     reason,
		}

		if valid {
			d.events.emit(Event{Type: "candidate:valid", Message: c.Name})
		} else {
			d.events.emit(Event{Type: "candidate:invalid", Message: c.Name + ": " + reason})
		}
	}

	return results
}

// Runs returns all discovery results.
func (d *Discoverer) Runs() []DiscoveryResult {
	d.mu.RLock()
	defer d.mu.RUnlock()
	result := make([]DiscoveryResult, len(d.runs))
	copy(result, d.runs)
	return result
}

// Status returns the discoverer's current status.
func (d *Discoverer) Status() Status {
	d.mu.RLock()
	defer d.mu.RUnlock()

	totalGaps := 0
	totalCandidates := 0
	for _, r := range d.runs {
		totalGaps += len(r.Gaps)
		totalCandidates += len(r.Candidates)
	}

	return Status{
		Catalogs:        len(d.catalogs),
		TotalRuns:       len(d.runs),
		TotalGaps:       totalGaps,
		TotalCandidates: totalCandidates,
	}
}

// On subscribes to discoverer events. Returns an unsubscribe function.
func (d *Discoverer) On(fn func(Event)) func() {
	return d.events.subscribe(fn)
}
