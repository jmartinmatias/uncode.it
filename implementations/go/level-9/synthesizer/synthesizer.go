// Package synthesizer takes domains, each a set of primitives with properties
// and the relationships between them. For every two domains it maps
// primitives of the first to primitives of the second, one to one, by how
// alike they are. A primitive left without a partner is a gap. Each mapped
// pair gives a fusion or a bridge, each gap a transposition into the other
// domain; of those that are novel enough the most novel are kept, up to a cap.
//
// The rules are proved in Lean on a small model
// (proofs/lean/Uncode/Level9.lean, synthesizer_*), and this code is compared
// with those definitions by scripts/synthesizer_diff.py.
//
// Until 7 Dec 2026 this package was another brick under the same name: it
// asked sources for concepts, concurrently, and paired every concept of one
// domain with every concept of another that looked alike, so one concept had
// many partners, there were no gaps, and the cap was applied before the
// ranking. The spec asks for a mapping between two domains and for what one
// has and the other lacks, which is what the TypeScript synthesizer did, so
// that design is now the one in every language.
//
// Composes from:
//   - L8 observer (what is alike across ecosystems)
//   - L8 discoverer (gaps)
package synthesizer

import (
	"errors"
	"fmt"
	"sort"
	"sync"
	"time"
)

// --- Types ---

// Primitive is a primitive of a domain. Its properties are a set: one listed
// twice counts once.
type Primitive struct {
	Name        string   `json:"name"`
	Description string   `json:"description"`
	Properties  []string `json:"properties"`
}

// Relationship goes from one primitive of a domain to another, and has a type.
type Relationship struct {
	From string `json:"from"`
	To   string `json:"to"`
	Type string `json:"type"`
}

// Domain is a domain: its id, its name, its primitives and the relationships
// between them.
type Domain struct {
	ID            string         `json:"id"`
	Name          string         `json:"name"`
	Primitives    []Primitive    `json:"primitives"`
	Relationships []Relationship `json:"relationships"`
}

// Mapping is one mapped pair: a primitive of the first domain and its partner
// in the second.
type Mapping struct {
	PrimitiveA           string   `json:"primitive_a"`
	PrimitiveB           string   `json:"primitive_b"`
	SharedProperties     []string `json:"shared_properties"`
	StructuralSimilarity float64  `json:"structural_similarity"`
}

// Isomorphism is the mapping between two domains. Preserved is how many
// relationships of the first domain the mapping carries onto relationships
// of the second. Exact is true when no primitive of either domain is left out
// and every relationship of each is one of the other.
type Isomorphism struct {
	DomainA    string    `json:"domain_a"`
	DomainB    string    `json:"domain_b"`
	Mappings   []Mapping `json:"mappings"`
	Confidence float64   `json:"confidence"`
	Preserved  int       `json:"preserved"`
	Exact      bool      `json:"exact"`
}

// Gap is a primitive of the source domain that the mapping to the target
// domain leaves out.
type Gap struct {
	TargetDomain     string `json:"target_domain"`
	SourceDomain     string `json:"source_domain"`
	MissingConcept   string `json:"missing_concept"`
	AnalogousConcept string `json:"analogous_concept"`
	Reason           string `json:"reason"`
}

// The kinds of abstraction.
const (
	Fusion    = "fusion"
	Bridge    = "bridge"
	Transpose = "transpose"
)

// Abstraction is a fusion or a bridge of two mapped concepts, or the
// transpose of one concept into the other domain. SourceDomains is (first,
// second) for a fusion or a bridge and (from, into) for a transpose;
// SourceConcepts holds two names or one.
type Abstraction struct {
	Kind           string   `json:"kind"`
	Name           string   `json:"name"`
	Description    string   `json:"description"`
	SourceDomains  []string `json:"source_domains"`
	SourceConcepts []string `json:"source_concepts"`
	Novelty        float64  `json:"novelty"`
	Utility        float64  `json:"utility"`
	Feasibility    float64  `json:"feasibility"`
}

// Snapshot is what one Synthesize found.
type Snapshot struct {
	Timestamp       time.Time     `json:"timestamp"`
	DomainsAnalyzed int           `json:"domains_analyzed"`
	Isomorphisms    []Isomorphism `json:"isomorphisms"`
	Gaps            []Gap         `json:"gaps"`
	Abstractions    []Abstraction `json:"abstractions"`
}

// Status holds the counts: the domains held, what the last calls found, the
// snapshots kept.
type Status struct {
	Domains      int `json:"domains"`
	Isomorphisms int `json:"isomorphisms"`
	Gaps         int `json:"gaps"`
	Abstractions int `json:"abstractions"`
	Snapshots    int `json:"snapshots"`
}

// Event is what a listener gets. Type is "domain:added", "domain:removed",
// "isomorphism:found", "gap:identified", "abstraction:generated" or
// "synthesis:complete".
type Event struct {
	Type        string
	Domain      string
	Isomorphism *Isomorphism
	Gap         *Gap
	Abstraction *Abstraction
	Snapshot    *Snapshot
	Time        time.Time
}

// ErrDomain is the error of AddDomain: the domain cannot be taken.
var ErrDomain = errors.New("domain refused")

// Option configures a Synthesizer. A value that makes no sense is ignored,
// and the default stays.
type Option func(*Synthesizer)

// WithSimilarityThreshold sets the least similarity, 0 to 1, for two
// primitives to be mapped (default 0.3).
func WithSimilarityThreshold(x float64) Option {
	return func(s *Synthesizer) {
		if x >= 0 && x <= 1 {
			s.similarity = x
		}
	}
}

// WithNoveltyThreshold sets the least novelty, 0 to 1, for an abstraction to
// be kept (default 0.2).
func WithNoveltyThreshold(x float64) Option {
	return func(s *Synthesizer) {
		if x >= 0 && x <= 1 {
			s.novelty = x
		}
	}
}

// WithMaxAbstractions sets the most abstractions kept by one call (default 20).
func WithMaxAbstractions(n int) Option {
	return func(s *Synthesizer) {
		if n >= 1 {
			s.maxAbstractions = n
		}
	}
}

// WithMaxSnapshots sets how many snapshots are kept (default 50).
func WithMaxSnapshots(n int) Option {
	return func(s *Synthesizer) {
		if n >= 1 {
			s.maxSnapshots = n
		}
	}
}

// --- The model (Level9.lean) ---
// Scores are whole thousandths in here, so that the three languages agree to
// the last digit.

// score is syScore: six tenths of s/u plus four tenths of m/M, in
// thousandths, a half going up.
func score(s, u, m, bigM int) int {
	u1, m1 := max(u, 1), max(bigM, 1)
	num := 6*s*m1 + 4*m*u1
	den := 10 * u1 * m1
	return (2000*num + den) / (2 * den)
}

type sigKey struct {
	out bool
	typ string
}

// signatures gives, for each primitive, how many relationships of each type
// leave it and arrive at it.
func signatures(d Domain) map[string]map[sigKey]int {
	sig := make(map[string]map[sigKey]int, len(d.Primitives))
	for _, p := range d.Primitives {
		sig[p.Name] = map[sigKey]int{}
	}
	for _, r := range d.Relationships {
		if sig[r.From] != nil {
			sig[r.From][sigKey{true, r.Type}]++
		}
		if sig[r.To] != nil {
			sig[r.To][sigKey{false, r.Type}]++
		}
	}
	return sig
}

func shared(a, b []string) []string {
	in := make(map[string]bool, len(b))
	for _, x := range b {
		in[x] = true
	}
	out := []string{}
	for _, x := range a {
		if in[x] {
			out = append(out, x)
		}
	}
	return out
}

// similarity is sySim: the similarity of two primitives, in thousandths.
func similarity(pa, pb Primitive, sigA, sigB map[sigKey]int) int {
	s := len(shared(pa.Properties, pb.Properties))
	u := len(pa.Properties) + len(pb.Properties) - s
	low, high := 0, 0
	for k, va := range sigA {
		vb := sigB[k]
		low += min(va, vb)
		high += max(va, vb)
	}
	for k, vb := range sigB {
		if _, both := sigA[k]; !both {
			high += vb
		}
	}
	return score(s, u, low, high)
}

type pair struct {
	a, b Primitive
	k    int
}

// mapDomains is syMap: each primitive of a in turn takes the best of b that
// is still free.
func mapDomains(a, b Domain, threshold float64) []pair {
	sigA, sigB := signatures(a), signatures(b)
	used := map[string]bool{}
	pairs := []pair{}
	for _, pa := range a.Primitives {
		best, bestK := -1, 0
		for j, pb := range b.Primitives {
			if used[pb.Name] {
				continue
			}
			k := similarity(pa, pb, sigA[pa.Name], sigB[pb.Name])
			if k > bestK && float64(k)/1000 >= threshold {
				best, bestK = j, k
			}
		}
		if best >= 0 {
			used[b.Primitives[best].Name] = true
			pairs = append(pairs, pair{pa, b.Primitives[best], bestK})
		}
	}
	return pairs
}

func isomorphismOf(a, b Domain, pairs []pair) Isomorphism {
	toB, toA := map[string]string{}, map[string]string{}
	for _, p := range pairs {
		toB[p.a.Name] = p.b.Name
		toA[p.b.Name] = p.a.Name
	}
	relsA, relsB := map[Relationship]bool{}, map[Relationship]bool{}
	for _, r := range a.Relationships {
		relsA[Relationship{r.From, r.To, r.Type}] = true
	}
	for _, r := range b.Relationships {
		relsB[Relationship{r.From, r.To, r.Type}] = true
	}
	carried, back := 0, 0
	for r := range relsA {
		x, okx := toB[r.From]
		y, oky := toB[r.To]
		if okx && oky && relsB[Relationship{x, y, r.Type}] {
			carried++
		}
	}
	for r := range relsB {
		x, okx := toA[r.From]
		y, oky := toA[r.To]
		if okx && oky && relsA[Relationship{x, y, r.Type}] {
			back++
		}
	}
	total := 0
	mappings := make([]Mapping, 0, len(pairs))
	for _, p := range pairs {
		total += p.k
		mappings = append(mappings, Mapping{
			PrimitiveA:           p.a.Name,
			PrimitiveB:           p.b.Name,
			SharedProperties:     shared(p.a.Properties, p.b.Properties),
			StructuralSimilarity: float64(p.k) / 1000,
		})
	}
	return Isomorphism{
		DomainA:    a.ID,
		DomainB:    b.ID,
		Mappings:   mappings,
		Confidence: float64((2*total+len(pairs))/(2*len(pairs))) / 1000,
		Preserved:  carried,
		Exact: len(pairs) == len(a.Primitives) && len(pairs) == len(b.Primitives) &&
			carried == len(relsA) && back == len(relsB),
	}
}

func gapOf(source, target Domain, name string) Gap {
	return Gap{
		TargetDomain:     target.ID,
		SourceDomain:     source.ID,
		MissingConcept:   name + "-in-" + target.ID,
		AnalogousConcept: name,
		Reason:           fmt.Sprintf("Concept '%s' from '%s' has no partner in '%s'", name, source.ID, target.ID),
	}
}

type candidate struct {
	novelty     int
	abstraction Abstraction
}

// ofPair is syOfPair: a fusion from a score of 500, a bridge above 200, else
// nothing.
func ofPair(a, b Domain, pa, pb string, k int) []candidate {
	switch {
	case k >= 500:
		return []candidate{{1000 - k/2, Abstraction{
			Kind:           Fusion,
			Name:           pa + "-" + pb + "-fusion",
			Description:    fmt.Sprintf("Fusion of '%s' (%s) and '%s' (%s) leveraging shared structure", pa, a.ID, pb, b.ID),
			SourceDomains:  []string{a.ID, b.ID},
			SourceConcepts: []string{pa, pb},
			Novelty:        float64(1000-k/2) / 1000,
			Utility:        float64(k) / 1000,
			Feasibility:    float64((k+1001)/2) / 1000,
		}}}
	case k > 200:
		return []candidate{{1200 - k, Abstraction{
			Kind:           Bridge,
			Name:           pa + "-to-" + pb + "-bridge",
			Description:    fmt.Sprintf("Bridge connecting '%s' (%s) to '%s' (%s)", pa, a.ID, pb, b.ID),
			SourceDomains:  []string{a.ID, b.ID},
			SourceConcepts: []string{pa, pb},
			Novelty:        float64(1200-k) / 1000,
			Utility:        float64(500+(3*k+5)/10) / 1000,
			Feasibility:    float64(k+300) / 1000,
		}}}
	}
	return nil
}

func ofGap(g Gap) candidate {
	return candidate{800, Abstraction{
		Kind:           Transpose,
		Name:           g.AnalogousConcept + "-transposed-to-" + g.TargetDomain,
		Description:    fmt.Sprintf("Transposition of '%s' from '%s' into '%s'", g.AnalogousConcept, g.SourceDomain, g.TargetDomain),
		SourceDomains:  []string{g.SourceDomain, g.TargetDomain},
		SourceConcepts: []string{g.AnalogousConcept},
		Novelty:        0.8,
		Utility:        0.6,
		Feasibility:    0.5,
	}}
}

// Analyze gives the isomorphisms, the gaps and the abstractions of a list of
// domains, every two of them in the order of the list (Level9.lean: syMap,
// syGapsA, syGapsB, syCands, syKeep). The domains are taken as AddDomain
// leaves them: no two primitives of one name, no property or relationship
// twice.
func Analyze(domains []Domain, similarityThreshold, noveltyThreshold float64, maxAbstractions int) ([]Isomorphism, []Gap, []Abstraction) {
	isos, gaps := []Isomorphism{}, []Gap{}
	cands := []candidate{}
	for i, a := range domains {
		for _, b := range domains[i+1:] {
			pairs := mapDomains(a, b, similarityThreshold)
			if len(pairs) > 0 {
				isos = append(isos, isomorphismOf(a, b, pairs))
			}
			mappedA, mappedB := map[string]bool{}, map[string]bool{}
			for _, p := range pairs {
				cands = append(cands, ofPair(a, b, p.a.Name, p.b.Name, p.k)...)
				mappedA[p.a.Name] = true
				mappedB[p.b.Name] = true
			}
			for _, p := range a.Primitives {
				if !mappedA[p.Name] {
					gaps = append(gaps, gapOf(a, b, p.Name))
				}
			}
			for _, p := range b.Primitives {
				if !mappedB[p.Name] {
					gaps = append(gaps, gapOf(b, a, p.Name))
				}
			}
		}
	}
	for _, g := range gaps {
		cands = append(cands, ofGap(g))
	}
	novel := []candidate{}
	for _, c := range cands {
		if float64(c.novelty)/1000 >= noveltyThreshold {
			novel = append(novel, c)
		}
	}
	// stable: those of the same novelty stay in their order
	sort.SliceStable(novel, func(i, j int) bool { return novel[i].novelty > novel[j].novelty })
	if len(novel) > maxAbstractions {
		novel = novel[:maxAbstractions]
	}
	abstractions := make([]Abstraction, 0, len(novel))
	for _, c := range novel {
		abstractions = append(abstractions, c.abstraction)
	}
	return isos, gaps, abstractions
}

// normal gives the domain as it is kept: its own copy, each property once,
// each relationship once; or why it cannot be taken.
func normal(d Domain) (Domain, error) {
	if d.ID == "" {
		return Domain{}, fmt.Errorf("%w: id must not be empty", ErrDomain)
	}
	if d.Name == "" {
		return Domain{}, fmt.Errorf("%w: name must not be empty", ErrDomain)
	}
	names := make(map[string]bool, len(d.Primitives))
	prims := make([]Primitive, 0, len(d.Primitives))
	for _, p := range d.Primitives {
		if p.Name == "" {
			return Domain{}, fmt.Errorf("%w: '%s': a primitive name must not be empty", ErrDomain, d.ID)
		}
		if names[p.Name] {
			return Domain{}, fmt.Errorf("%w: '%s': two primitives are named '%s'", ErrDomain, d.ID, p.Name)
		}
		names[p.Name] = true
		seen := map[string]bool{}
		props := []string{}
		for _, x := range p.Properties {
			if !seen[x] {
				seen[x] = true
				props = append(props, x)
			}
		}
		prims = append(prims, Primitive{Name: p.Name, Description: p.Description, Properties: props})
	}
	seen := map[Relationship]bool{}
	rels := make([]Relationship, 0, len(d.Relationships))
	for _, r := range d.Relationships {
		for _, end := range []string{r.From, r.To} {
			if !names[end] {
				return Domain{}, fmt.Errorf("%w: '%s': relationship end '%s' is not one of its primitives", ErrDomain, d.ID, end)
			}
		}
		if !seen[r] {
			seen[r] = true
			rels = append(rels, r)
		}
	}
	return Domain{ID: d.ID, Name: d.Name, Primitives: prims, Relationships: rels}, nil
}

// --- Synthesizer ---

type listener struct {
	id uint64
	fn func(Event)
}

// Synthesizer holds the domains, what the last calls found, and the
// snapshots. Safe for use from several goroutines.
type Synthesizer struct {
	mu              sync.Mutex
	similarity      float64
	novelty         float64
	maxAbstractions int
	maxSnapshots    int
	order           []string
	domains         map[string]Domain
	isomorphisms    []Isomorphism
	gaps            []Gap
	abstractions    []Abstraction
	snapshots       []Snapshot
	listeners       map[string][]listener
	nextID          uint64
}

// New creates a Synthesizer with the given options.
func New(opts ...Option) *Synthesizer {
	s := &Synthesizer{
		similarity:      0.3,
		novelty:         0.2,
		maxAbstractions: 20,
		maxSnapshots:    50,
		domains:         map[string]Domain{},
		listeners:       map[string][]listener{},
	}
	for _, opt := range opts {
		opt(s)
	}
	return s
}

// emit calls the listeners of an event in the order they subscribed. A
// listener that panics does not stop the others. Never called with the lock held.
func (s *Synthesizer) emit(e Event) {
	e.Time = time.Now()
	s.mu.Lock()
	fns := append([]listener(nil), s.listeners[e.Type]...)
	s.mu.Unlock()
	for _, l := range fns {
		func() {
			defer func() { _ = recover() }()
			l.fn(e)
		}()
	}
}

// On listens to one kind of event. The function returned stops listening;
// calling it twice does nothing more.
func (s *Synthesizer) On(event string, fn func(Event)) func() {
	s.mu.Lock()
	s.nextID++
	id := s.nextID
	s.listeners[event] = append(s.listeners[event], listener{id, fn})
	s.mu.Unlock()
	return func() {
		s.mu.Lock()
		defer s.mu.Unlock()
		ls := s.listeners[event]
		for i, l := range ls {
			if l.id == id {
				s.listeners[event] = append(append([]listener(nil), ls[:i]...), ls[i+1:]...)
				return
			}
		}
	}
}

// AddDomain takes a domain. One of the same id is replaced, and keeps its
// place in the order. The error wraps ErrDomain when the id or the name is
// empty, when two primitives have one name, or when a relationship has an end
// that is not a primitive of the domain; nothing is changed then.
func (s *Synthesizer) AddDomain(d Domain) error {
	kept, err := normal(d)
	if err != nil {
		return err
	}
	s.mu.Lock()
	if _, had := s.domains[kept.ID]; !had {
		s.order = append(s.order, kept.ID)
	}
	s.domains[kept.ID] = kept
	s.mu.Unlock()
	s.emit(Event{Type: "domain:added", Domain: kept.ID})
	return nil
}

// RemoveDomain removes a domain. True exactly when a domain of that id was there.
func (s *Synthesizer) RemoveDomain(id string) bool {
	s.mu.Lock()
	_, had := s.domains[id]
	if had {
		delete(s.domains, id)
		for i, x := range s.order {
			if x == id {
				s.order = append(append([]string(nil), s.order[:i]...), s.order[i+1:]...)
				break
			}
		}
	}
	s.mu.Unlock()
	if had {
		s.emit(Event{Type: "domain:removed", Domain: id})
	}
	return had
}

// DomainIDs gives the ids of the domains, in the order they were first added.
func (s *Synthesizer) DomainIDs() []string {
	s.mu.Lock()
	defer s.mu.Unlock()
	return append([]string{}, s.order...)
}

// analyze runs Analyze on the domains as they are now. Called with the lock held.
func (s *Synthesizer) analyze() ([]Isomorphism, []Gap, []Abstraction) {
	list := make([]Domain, 0, len(s.order))
	for _, id := range s.order {
		list = append(list, s.domains[id])
	}
	return Analyze(list, s.similarity, s.novelty, s.maxAbstractions)
}

func copyIsos(xs []Isomorphism) []Isomorphism {
	out := make([]Isomorphism, len(xs))
	for i, x := range xs {
		x.Mappings = append([]Mapping{}, x.Mappings...)
		for j, m := range x.Mappings {
			x.Mappings[j].SharedProperties = append([]string{}, m.SharedProperties...)
		}
		out[i] = x
	}
	return out
}

func copyAbs(xs []Abstraction) []Abstraction {
	out := make([]Abstraction, len(xs))
	for i, x := range xs {
		x.SourceDomains = append([]string{}, x.SourceDomains...)
		x.SourceConcepts = append([]string{}, x.SourceConcepts...)
		out[i] = x
	}
	return out
}

func (s *Synthesizer) emitIsos(xs []Isomorphism) {
	for _, x := range copyIsos(xs) {
		s.emit(Event{Type: "isomorphism:found", Isomorphism: &x})
	}
}

func (s *Synthesizer) emitGaps(xs []Gap) {
	for _, x := range xs {
		s.emit(Event{Type: "gap:identified", Gap: &x})
	}
}

func (s *Synthesizer) emitAbs(xs []Abstraction) {
	for _, x := range copyAbs(xs) {
		s.emit(Event{Type: "abstraction:generated", Abstraction: &x})
	}
}

// FindIsomorphisms gives the mapping of every two domains that has at least
// one pair.
func (s *Synthesizer) FindIsomorphisms() []Isomorphism {
	s.mu.Lock()
	isos, _, _ := s.analyze()
	s.isomorphisms = isos
	s.mu.Unlock()
	s.emitIsos(isos)
	return copyIsos(isos)
}

// IdentifyGaps gives, for every two domains, the primitives of each that the
// mapping leaves out.
func (s *Synthesizer) IdentifyGaps() []Gap {
	s.mu.Lock()
	_, gaps, _ := s.analyze()
	s.gaps = gaps
	s.mu.Unlock()
	s.emitGaps(gaps)
	return append([]Gap{}, gaps...)
}

// GenerateAbstractions gives the abstractions novel enough, most novel first,
// no more than the cap.
func (s *Synthesizer) GenerateAbstractions() []Abstraction {
	s.mu.Lock()
	_, _, abs := s.analyze()
	s.abstractions = abs
	s.mu.Unlock()
	s.emitAbs(abs)
	return copyAbs(abs)
}

func copySnapshot(x Snapshot) Snapshot {
	x.Isomorphisms = copyIsos(x.Isomorphisms)
	x.Gaps = append([]Gap{}, x.Gaps...)
	x.Abstractions = copyAbs(x.Abstractions)
	return x
}

// Synthesize does the three steps at once and keeps what it found as a snapshot.
func (s *Synthesizer) Synthesize() Snapshot {
	s.mu.Lock()
	isos, gaps, abs := s.analyze()
	s.isomorphisms, s.gaps, s.abstractions = isos, gaps, abs
	snap := Snapshot{
		Timestamp:       time.Now(),
		DomainsAnalyzed: len(s.order),
		Isomorphisms:    isos,
		Gaps:            gaps,
		Abstractions:    abs,
	}
	s.snapshots = append(s.snapshots, snap)
	if len(s.snapshots) > s.maxSnapshots {
		s.snapshots = append([]Snapshot(nil), s.snapshots[1:]...)
	}
	s.mu.Unlock()
	s.emitIsos(isos)
	s.emitGaps(gaps)
	s.emitAbs(abs)
	told := copySnapshot(snap)
	s.emit(Event{Type: "synthesis:complete", Snapshot: &told})
	return copySnapshot(snap)
}

// Isomorphisms gives what the last FindIsomorphisms or Synthesize found.
func (s *Synthesizer) Isomorphisms() []Isomorphism {
	s.mu.Lock()
	defer s.mu.Unlock()
	return copyIsos(s.isomorphisms)
}

// Gaps gives what the last IdentifyGaps or Synthesize found.
func (s *Synthesizer) Gaps() []Gap {
	s.mu.Lock()
	defer s.mu.Unlock()
	return append([]Gap{}, s.gaps...)
}

// Abstractions gives what the last GenerateAbstractions or Synthesize kept.
func (s *Synthesizer) Abstractions() []Abstraction {
	s.mu.Lock()
	defer s.mu.Unlock()
	return copyAbs(s.abstractions)
}

// Snapshots gives the snapshots kept, oldest first: the newest of them, up
// to the cap.
func (s *Synthesizer) Snapshots() []Snapshot {
	s.mu.Lock()
	defer s.mu.Unlock()
	out := make([]Snapshot, len(s.snapshots))
	for i, x := range s.snapshots {
		out[i] = copySnapshot(x)
	}
	return out
}

// Status returns the counts.
func (s *Synthesizer) Status() Status {
	s.mu.Lock()
	defer s.mu.Unlock()
	return Status{
		Domains:      len(s.order),
		Isomorphisms: len(s.isomorphisms),
		Gaps:         len(s.gaps),
		Abstractions: len(s.abstractions),
		Snapshots:    len(s.snapshots),
	}
}

// Destroy forgets the domains, what was found, the snapshots and the listeners.
func (s *Synthesizer) Destroy() {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.order = nil
	s.domains = map[string]Domain{}
	s.isomorphisms, s.gaps, s.abstractions, s.snapshots = nil, nil, nil, nil
	s.listeners = map[string][]listener{}
}
