// Package transcender takes the description of a domain that need not be
// software (its concepts and what each builds on) and gives its structure:
// the concepts in layers, each layer building only on the layers below it;
// the concepts no layer can be given to, because they build on each other in
// a circle; the software primitive nearest to each concept; and one spec item
// for each layered concept.
//
// Rewritten 7 Dec 2026 to the one design of the three languages
// (specs/level-9/transcender/SPEC.md). Until then this package was another
// brick: it compared the elements of two or more domains with each other and
// had no layers at all.
//
// The rules are proved in Lean on a small model
// (proofs/lean/Uncode/Level9.lean, transcender_*). This code is tested against
// them and compared with the Lean definitions; it is not proved.
package transcender

import (
	"errors"
	"fmt"
	"math"
	"sort"
	"strings"
	"sync"
	"time"
)

// --- Types ---

// BuildsOn is the type of the relationships the layers are made from.
const BuildsOn = "builds-on"

// DefaultStrictness is the least similarity a mapping needs when none is given.
const DefaultStrictness = 0.3

var layerNames = []string{"axioms", "molecules", "organisms", "systems", "intelligence"}

// Concept is a concept of the domain.
type Concept struct {
	ID          string `json:"id"`
	Description string `json:"description"`
}

// Relationship says that From relates to To. With the type "builds-on" (also
// when the type is empty), From builds on To.
type Relationship struct {
	From string `json:"from"`
	To   string `json:"to"`
	Type string `json:"type"`
}

// DomainSpec is the description of a domain.
type DomainSpec struct {
	Name          string         `json:"name"`
	Description   string         `json:"description"`
	Concepts      []Concept      `json:"concepts"`
	Relationships []Relationship `json:"relationships"`
	Constraints   []string       `json:"constraints"`
}

// AnalyzedConcept is a concept with what it builds on and the constraints
// that name it. Kind is "atomic" when it builds on nothing, else "compound".
type AnalyzedConcept struct {
	ID          string   `json:"id"`
	Description string   `json:"description"`
	Kind        string   `json:"kind"`
	BuildsOn    []string `json:"builds_on"`
	Constraints []string `json:"constraints"`
}

// Analysis is what Analyze gives.
type Analysis struct {
	Domain        string            `json:"domain"`
	Concepts      []AnalyzedConcept `json:"concepts"`
	Relationships []Relationship    `json:"relationships"`
	Dropped       []Relationship    `json:"dropped"`
}

// Layer holds the concepts that build only on the layers below it.
type Layer struct {
	Level       int      `json:"level"`
	Name        string   `json:"name"`
	Concepts    []string `json:"concepts"`
	Description string   `json:"description"`
}

// Decomposition is what Decompose gives.
type Decomposition struct {
	Domain        string   `json:"domain"`
	Layers        []Layer  `json:"layers"`
	Unlayered     []string `json:"unlayered"`
	TotalConcepts int      `json:"total_concepts"`
}

// Primitive is a software primitive a concept can be mapped to.
type Primitive struct {
	Name  string   `json:"name"`
	Level int      `json:"level"`
	Tags  []string `json:"tags"`
}

// Mapping is the primitive nearest to a concept.
type Mapping struct {
	Concept        string  `json:"concept"`
	Primitive      string  `json:"primitive"`
	PrimitiveLevel int     `json:"primitive_level"`
	Similarity     float64 `json:"similarity"`
}

// SpecItem is the spec of one layered concept. MapsTo is empty when the
// concept has no mapping.
type SpecItem struct {
	Concept      string   `json:"concept"`
	Layer        int      `json:"layer"`
	LayerName    string   `json:"layer_name"`
	ComposedFrom []string `json:"composed_from"`
	MapsTo       string   `json:"maps_to"`
	Constraints  []string `json:"constraints"`
	Description  string   `json:"description"`
}

// SpecOutput is what GenerateSpec gives.
type SpecOutput struct {
	Domain        string        `json:"domain"`
	Analysis      Analysis      `json:"analysis"`
	Decomposition Decomposition `json:"decomposition"`
	Mappings      []Mapping     `json:"mappings"`
	Items         []SpecItem    `json:"items"`
	Unmapped      []string      `json:"unmapped"`
	Timestamp     time.Time     `json:"timestamp"`
}

// Status counts what the transcender holds.
type Status struct {
	Primitives     int `json:"primitives"`
	Analyses       int `json:"analyses"`
	Decompositions int `json:"decompositions"`
	Specs          int `json:"specs"`
}

// Event is what a listener gets. Type is "analysis:complete",
// "decomposition:complete", "mapping:found" or "spec:generated", and the
// field of that kind is set.
type Event struct {
	Type          string
	Analysis      *Analysis
	Decomposition *Decomposition
	Mapping       *Mapping
	Spec          *SpecOutput
	Time          time.Time
}

// Errors of AddPrimitive and Analyze.
var (
	ErrEmptyName      = errors.New("name must be a non-empty string")
	ErrDuplicate      = errors.New("already registered")
	ErrEmptyConceptID = errors.New("concept id must be a non-empty string")
	ErrConceptTwice   = errors.New("concept is given twice")
)

// Option configures a Transcender.
type Option func(*Transcender)

// WithMappingStrictness sets the least similarity a mapping needs, 0 to 1. A
// value that is not a number from 0 to 1 counts as the default.
func WithMappingStrictness(s float64) Option {
	return func(t *Transcender) {
		if !math.IsNaN(s) && s >= 0 && s <= 1 {
			t.strict = s
		} else {
			t.strict = DefaultStrictness
		}
	}
}

// --- Pure helpers ---

// blank reports whether a text is nothing but spaces, tabs and line ends.
func blank(text string) bool {
	return strings.Trim(text, " \t\n\r") == ""
}

// fold makes the letters A to Z small. No other letter is changed.
func fold(text string) string {
	b := []byte(text)
	for i, ch := range b {
		if ch >= 'A' && ch <= 'Z' {
			b[i] = ch + 32
		}
	}
	return string(b)
}

func contains(xs []string, x string) bool {
	for _, y := range xs {
		if y == x {
			return true
		}
	}
	return false
}

// Tokens gives the different words of a text, in the order they first come:
// letters A to Z are made small, and every other character below U+0080 that
// is not a letter or a digit ends a word.
func Tokens(text string) []string {
	out := []string{}
	b := []byte(fold(text))
	start := -1
	for i := 0; i <= len(b); i++ {
		in := i < len(b) && (b[i] >= 128 || (b[i] >= 'a' && b[i] <= 'z') || (b[i] >= '0' && b[i] <= '9'))
		if in {
			if start < 0 {
				start = i
			}
			continue
		}
		if start >= 0 {
			if w := string(b[start:i]); !contains(out, w) {
				out = append(out, w)
			}
			start = -1
		}
	}
	return out
}

// LayerName gives the name of a layer: the five names of the hierarchy, then
// "layer-N".
func LayerName(level int) string {
	if level >= 0 && level < len(layerNames) {
		return layerNames[level]
	}
	return fmt.Sprintf("layer-%d", level)
}

// layerRounds gives the layers and what is left. A round takes the concepts
// all of whose builds-on are already in a layer; the rounds stop when one
// takes nothing.
func layerRounds(ids []string, buildsOn map[string][]string) ([][]string, []string) {
	placed := map[string]bool{}
	rest := []string{}
	for _, c := range ids {
		if !contains(rest, c) {
			rest = append(rest, c)
		}
	}
	layers := [][]string{}
	for {
		ready := []string{}
		for _, c := range rest {
			ok := true
			for _, d := range buildsOn[c] {
				if !placed[d] {
					ok = false
					break
				}
			}
			if ok {
				ready = append(ready, c)
			}
		}
		if len(ready) == 0 {
			return layers, rest
		}
		layers = append(layers, ready)
		for _, c := range ready {
			placed[c] = true
		}
		left := []string{}
		for _, c := range rest {
			if !placed[c] {
				left = append(left, c)
			}
		}
		rest = left
	}
}

// Similarity is the words the concept and the primitive share over the words
// they have together, 0 to 1; 0 when there is no word at all.
func Similarity(conceptID string, p Primitive) float64 {
	mine := Tokens(conceptID)
	theirs := Tokens(p.Name)
	for _, tag := range p.Tags {
		for _, w := range Tokens(tag) {
			if !contains(theirs, w) {
				theirs = append(theirs, w)
			}
		}
	}
	shared := 0
	for _, w := range mine {
		if contains(theirs, w) {
			shared++
		}
	}
	total := len(mine) + len(theirs) - shared
	if total == 0 {
		return 0
	}
	return float64(shared) / float64(total)
}

// --- Transcender ---

type listener struct {
	id uint64
	fn func(Event)
}

// Transcender layers the concepts of a domain and maps them to primitives.
// Safe for use from several goroutines.
type Transcender struct {
	mu             sync.Mutex
	strict         float64
	primitives     []Primitive
	analyses       []Analysis
	decompositions []Decomposition
	specs          []SpecOutput
	listeners      map[string][]listener
	nextID         uint64
}

// New creates a Transcender with the given options.
func New(opts ...Option) *Transcender {
	t := &Transcender{strict: DefaultStrictness, listeners: map[string][]listener{}}
	for _, opt := range opts {
		opt(t)
	}
	return t
}

// emit calls the listeners of an event in the order they subscribed. A
// listener that panics does not stop the others. Never called with the lock held.
func (t *Transcender) emit(e Event) {
	e.Time = time.Now()
	t.mu.Lock()
	fns := append([]listener(nil), t.listeners[e.Type]...)
	t.mu.Unlock()
	for _, l := range fns {
		func() {
			defer func() { _ = recover() }()
			l.fn(e)
		}()
	}
}

// On listens to one kind of event. The function returned stops listening;
// calling it twice does nothing more.
func (t *Transcender) On(event string, fn func(Event)) func() {
	t.mu.Lock()
	t.nextID++
	id := t.nextID
	t.listeners[event] = append(t.listeners[event], listener{id, fn})
	t.mu.Unlock()
	return func() {
		t.mu.Lock()
		defer t.mu.Unlock()
		ls := t.listeners[event]
		for i, l := range ls {
			if l.id == id {
				t.listeners[event] = append(append([]listener(nil), ls[:i]...), ls[i+1:]...)
				return
			}
		}
	}
}

// AddPrimitive registers a primitive. It refuses an empty name and a name
// already there.
func (t *Transcender) AddPrimitive(p Primitive) error {
	if blank(p.Name) {
		return fmt.Errorf("primitive: %w", ErrEmptyName)
	}
	t.mu.Lock()
	defer t.mu.Unlock()
	for _, q := range t.primitives {
		if q.Name == p.Name {
			return fmt.Errorf("primitive %q: %w", p.Name, ErrDuplicate)
		}
	}
	p.Tags = append([]string(nil), p.Tags...)
	t.primitives = append(t.primitives, p)
	return nil
}

// RemovePrimitive removes a primitive by name. True exactly when it was there.
func (t *Transcender) RemovePrimitive(name string) bool {
	t.mu.Lock()
	defer t.mu.Unlock()
	for i, q := range t.primitives {
		if q.Name == name {
			t.primitives = append(append([]Primitive(nil), t.primitives[:i]...), t.primitives[i+1:]...)
			return true
		}
	}
	return false
}

func analysisOf(spec DomainSpec) (Analysis, error) {
	if blank(spec.Name) {
		return Analysis{}, fmt.Errorf("domain spec: %w", ErrEmptyName)
	}
	ids := []string{}
	known := map[string]bool{}
	for _, c := range spec.Concepts {
		if blank(c.ID) {
			return Analysis{}, ErrEmptyConceptID
		}
		if known[c.ID] {
			return Analysis{}, fmt.Errorf("%q: %w", c.ID, ErrConceptTwice)
		}
		known[c.ID] = true
		ids = append(ids, c.ID)
	}
	kept, dropped := []Relationship{}, []Relationship{}
	builds := map[string][]string{}
	for _, r := range spec.Relationships {
		if !known[r.From] || !known[r.To] {
			dropped = append(dropped, r)
			continue
		}
		kept = append(kept, r)
		if (r.Type == "" || r.Type == BuildsOn) && !contains(builds[r.From], r.To) {
			builds[r.From] = append(builds[r.From], r.To)
		}
	}
	concepts := make([]AnalyzedConcept, 0, len(ids))
	for _, c := range spec.Concepts {
		kind := "atomic"
		if len(builds[c.ID]) > 0 {
			kind = "compound"
		}
		named := []string{}
		for _, k := range spec.Constraints {
			if strings.Contains(fold(k), fold(c.ID)) {
				named = append(named, k)
			}
		}
		concepts = append(concepts, AnalyzedConcept{
			ID: c.ID, Description: c.Description, Kind: kind,
			BuildsOn: append([]string{}, builds[c.ID]...), Constraints: named,
		})
	}
	return Analysis{Domain: spec.Name, Concepts: concepts, Relationships: kept, Dropped: dropped}, nil
}

// Analyze gives the concepts with what each builds on. A relationship that
// names a concept the spec does not have is dropped, and listed in Dropped.
// It refuses an empty name, and a concept id that is empty or given twice.
func (t *Transcender) Analyze(spec DomainSpec) (Analysis, error) {
	a, err := analysisOf(spec)
	if err != nil {
		return Analysis{}, err
	}
	t.mu.Lock()
	t.analyses = append(t.analyses, a)
	t.mu.Unlock()
	t.emit(Event{Type: "analysis:complete", Analysis: &a})
	return a, nil
}

func decompositionOf(a Analysis) Decomposition {
	ids := make([]string, 0, len(a.Concepts))
	builds := map[string][]string{}
	seen := map[string]bool{}
	for _, c := range a.Concepts {
		ids = append(ids, c.ID)
		if !seen[c.ID] {
			seen[c.ID] = true
			builds[c.ID] = c.BuildsOn
		}
	}
	rounds, rest := layerRounds(ids, builds)
	d := Decomposition{Domain: a.Domain, Layers: []Layer{}, Unlayered: rest, TotalConcepts: len(rest)}
	for i, cs := range rounds {
		d.Layers = append(d.Layers, Layer{
			Level: i, Name: LayerName(i), Concepts: cs,
			Description: fmt.Sprintf("%s of the %s domain", LayerName(i), a.Domain),
		})
		d.TotalConcepts += len(cs)
	}
	return d
}

// Decompose puts the concepts in layers. Layer 0 holds the concepts that
// build on nothing; every other layer holds the concepts that build only on
// the layers below it and on something in the layer just below. A concept
// that builds on itself, round in a circle, or on a concept that does, has no
// layer: it is in Unlayered.
func (t *Transcender) Decompose(a Analysis) Decomposition {
	d := decompositionOf(a)
	t.mu.Lock()
	t.decompositions = append(t.decompositions, d)
	t.mu.Unlock()
	t.emit(Event{Type: "decomposition:complete", Decomposition: &d})
	return d
}

// MapToPrimitives gives, for each concept, the registered primitive most
// similar to it (the first registered among equals), when that similarity is
// above 0 and at least the strictness. Most similar first.
func (t *Transcender) MapToPrimitives(a Analysis) []Mapping {
	t.mu.Lock()
	prims := append([]Primitive(nil), t.primitives...)
	strict := t.strict
	t.mu.Unlock()
	found := []Mapping{}
	seen := map[string]bool{}
	for _, c := range a.Concepts {
		if seen[c.ID] {
			continue
		}
		seen[c.ID] = true
		best, bestScore := -1, 0.0
		for i, p := range prims {
			if score := Similarity(c.ID, p); score > bestScore {
				best, bestScore = i, score
			}
		}
		if best >= 0 && bestScore >= strict {
			found = append(found, Mapping{Concept: c.ID, Primitive: prims[best].Name, PrimitiveLevel: prims[best].Level, Similarity: bestScore})
		}
	}
	sort.SliceStable(found, func(i, j int) bool { return found[i].Similarity > found[j].Similarity })
	for i := range found {
		m := found[i]
		t.emit(Event{Type: "mapping:found", Mapping: &m})
	}
	return found
}

// GenerateSpec analyzes, decomposes and maps, and gives one spec item for
// each layered concept.
func (t *Transcender) GenerateSpec(spec DomainSpec) (SpecOutput, error) {
	a, err := t.Analyze(spec)
	if err != nil {
		return SpecOutput{}, err
	}
	d := t.Decompose(a)
	mappings := t.MapToPrimitives(a)
	byID := map[string]AnalyzedConcept{}
	for _, c := range a.Concepts {
		if _, ok := byID[c.ID]; !ok {
			byID[c.ID] = c
		}
	}
	maps := map[string]string{}
	for _, m := range mappings {
		maps[m.Concept] = m.Primitive
	}
	items := []SpecItem{}
	for _, layer := range d.Layers {
		for _, id := range layer.Concepts {
			c := byID[id]
			desc := c.Description
			if desc == "" {
				desc = fmt.Sprintf("Concept '%s' in the %s of the %s domain", id, layer.Name, spec.Name)
			}
			items = append(items, SpecItem{
				Concept: id, Layer: layer.Level, LayerName: layer.Name, ComposedFrom: c.BuildsOn,
				MapsTo: maps[id], Constraints: c.Constraints, Description: desc,
			})
		}
	}
	unmapped := []string{}
	for _, c := range a.Concepts {
		if _, ok := maps[c.ID]; !ok {
			unmapped = append(unmapped, c.ID)
		}
	}
	out := SpecOutput{
		Domain: spec.Name, Analysis: a, Decomposition: d, Mappings: mappings,
		Items: items, Unmapped: unmapped, Timestamp: time.Now(),
	}
	t.mu.Lock()
	t.specs = append(t.specs, out)
	t.mu.Unlock()
	t.emit(Event{Type: "spec:generated", Spec: &out})
	return out, nil
}

// Analyses gives every analysis made, oldest first.
func (t *Transcender) Analyses() []Analysis {
	t.mu.Lock()
	defer t.mu.Unlock()
	return append([]Analysis{}, t.analyses...)
}

// Decompositions gives every decomposition made, oldest first.
func (t *Transcender) Decompositions() []Decomposition {
	t.mu.Lock()
	defer t.mu.Unlock()
	return append([]Decomposition{}, t.decompositions...)
}

// Specs gives every spec generated, oldest first.
func (t *Transcender) Specs() []SpecOutput {
	t.mu.Lock()
	defer t.mu.Unlock()
	return append([]SpecOutput{}, t.specs...)
}

// Status counts what the transcender holds.
func (t *Transcender) Status() Status {
	t.mu.Lock()
	defer t.mu.Unlock()
	return Status{
		Primitives:     len(t.primitives),
		Analyses:       len(t.analyses),
		Decompositions: len(t.decompositions),
		Specs:          len(t.specs),
	}
}

// Destroy forgets the primitives, the analyses, decompositions and specs,
// and the listeners.
func (t *Transcender) Destroy() {
	t.mu.Lock()
	defer t.mu.Unlock()
	t.primitives = nil
	t.analyses = nil
	t.decompositions = nil
	t.specs = nil
	t.listeners = map[string][]listener{}
}
