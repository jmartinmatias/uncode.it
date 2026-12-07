// Package mirror is the level 10 mirror: it watches one system. Each decision
// traced is kept as it was given: what was decided, the chain of reasoning, the
// alternatives. From the decisions the mirror finds biases (the same preference
// again and again) and blind spots (what was never chosen, never tested, or
// dropped), and it writes journal entries of what it found.
//
// Spec: specs/level-10/mirror/SPEC.md. The rules are proved in Lean on a small
// model (proofs/lean/Uncode/Level10.lean, section mirror); this code is tested
// against them and compared with the Lean definitions by scripts/mirror_diff.py.
// It is not proved.
//
// Rewritten 7 Dec 2026 to the design of the TypeScript mirror, the one nearest
// to the spec. Until then this package was another brick under the same name:
// it compared declared intents with observed actions and reported drift. None
// of that is here now.
package mirror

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

// ReasoningStep is a single step in a reasoning chain.
type ReasoningStep struct {
	ID          string
	Timestamp   time.Time
	Description string
	Evidence    []string
	Confidence  float64
}

// TracedDecision is a traced decision with its full reasoning chain.
type TracedDecision struct {
	ID           string
	SystemID     string
	Timestamp    time.Time
	Description  string
	Outcome      string
	Chain        []ReasoningStep
	Alternatives []string
}

// BiasKind is a kind of bias. Among biases of the same frequency the
// confirmation ones come first, then recency, then anchoring.
type BiasKind string

const (
	Confirmation BiasKind = "confirmation"
	Recency      BiasKind = "recency"
	Anchoring    BiasKind = "anchoring"
)

// Bias is a preference the decisions show. Pattern is what the decisions share:
// the outcome key, the shared evidence joined by ", ", or the first step.
// AffectedDecisions are their ids, oldest first.
type Bias struct {
	Kind              BiasKind
	Pattern           string
	Frequency         int
	AffectedDecisions []string
	Description       string
}

// BlindSpotKind is a kind of blind spot, here most severe first.
type BlindSpotKind string

const (
	Assumed    BlindSpotKind = "assumed"
	Unexplored BlindSpotKind = "unexplored"
	Neglected  BlindSpotKind = "neglected"
)

// BlindSpot is what the decisions leave out. Subject is the assumption, the
// area or the topic. Severity is "high", "medium" or "low". LastConsidered
// (neglected only) is the time of the last decision that had a step of this
// description. Reason is given for the unexplored ones.
type BlindSpot struct {
	Kind           BlindSpotKind
	Subject        string
	Severity       string
	Reason         string
	LastConsidered time.Time
}

// JournalEntry is what the mirror had found when the entry was written.
type JournalEntry struct {
	ID              string
	Timestamp       time.Time
	Title           string
	Reflection      string
	BiasesFound     []Bias
	BlindSpotsFound []BlindSpot
	InsightCount    int
}

// System is what the mirror attaches to.
type System struct {
	ID     string
	Name   string
	Domain string
}

// Status counts what the mirror holds. BiasesDetected and BlindSpotsFound are
// those of the last look.
type Status struct {
	Attached        bool
	SystemID        string
	DecisionsTraced int
	BiasesDetected  int
	BlindSpotsFound int
	JournalEntries  int
}

// Event is what a listener gets. Type is "system:attached", "decision:traced",
// "bias:detected", "blindspot:found" or "journal:written".
type Event struct {
	Type      string
	System    *System
	Decision  *TracedDecision
	Bias      *Bias
	BlindSpot *BlindSpot
	Entry     *JournalEntry
	Time      time.Time
}

// Errors.
var (
	ErrNotAttached     = errors.New("no system attached: call Attach first")
	ErrAlreadyAttached = errors.New("a system is attached already: call Destroy first")
	ErrInvalid         = errors.New("invalid")
)

const (
	// DefaultBiasThreshold is how many decisions must show a preference for it to be a bias.
	DefaultBiasThreshold = 3
	// DefaultMaxJournalEntries is how many journal entries are kept.
	DefaultMaxJournalEntries = 100
	// WeakConfidence: a step below this confidence, with no evidence, is an untested assumption.
	WeakConfidence = 0.3
)

// Option configures a Mirror.
type Option func(*Mirror)

// WithBiasThreshold sets how many decisions must show a preference for it to
// be a bias. A value below 2 is ignored (the default, 3, stays).
func WithBiasThreshold(n int) Option {
	return func(m *Mirror) {
		if n >= 2 {
			m.threshold = n
		}
	}
}

// WithMaxJournalEntries sets how many journal entries are kept. A value below
// 1 is ignored (the default, 100, stays).
func WithMaxJournalEntries(n int) Option {
	return func(m *Mirror) {
		if n >= 1 {
			m.maxJournal = n
		}
	}
}

// WithClock sets the clock. Default time.Now.
func WithClock(now func() time.Time) Option {
	return func(m *Mirror) {
		if now != nil {
			m.now = now
		}
	}
}

// --- Pure functions ---

// OutcomeKey is the key of an outcome: its first three words, in lower case.
// Words are split at single spaces.
func OutcomeKey(outcome string) string {
	words := strings.Split(strings.ToLower(outcome), " ")
	if len(words) > 3 {
		words = words[:3]
	}
	return strings.Join(words, " ")
}

func unique(xs []string) []string {
	seen := map[string]bool{}
	out := []string{}
	for _, x := range xs {
		if !seen[x] {
			seen[x] = true
			out = append(out, x)
		}
	}
	return out
}

type group struct {
	key string
	ids []string
}

// groups gives the values in the order first seen, each with the ids of the decisions that have it.
func groups(keys, ids []string) []group {
	at := map[string]int{}
	out := []group{}
	for i, k := range keys {
		j, ok := at[k]
		if !ok {
			j = len(out)
			at[k] = j
			out = append(out, group{key: k})
		}
		out[j].ids = append(out[j].ids, ids[i])
	}
	return out
}

func evidenceOf(d TracedDecision) []string {
	out := []string{}
	for _, s := range d.Chain {
		out = append(out, s.Evidence...)
	}
	return out
}

func set(xs []string) map[string]bool {
	out := map[string]bool{}
	for _, x := range xs {
		out[x] = true
	}
	return out
}

// SharedEvidence is the evidence that at least two of three decisions rely on,
// in the order first seen.
func SharedEvidence(a, b, c TracedDecision) []string {
	ea, eb, ec := set(evidenceOf(a)), set(evidenceOf(b)), set(evidenceOf(c))
	all := append(append(evidenceOf(a), evidenceOf(b)...), evidenceOf(c)...)
	in := []string{}
	for _, e := range all {
		n := 0
		for _, s := range []map[string]bool{ea, eb, ec} {
			if s[e] {
				n++
			}
		}
		if n >= 2 {
			in = append(in, e)
		}
	}
	return unique(in)
}

// FindBiases gives the biases a list of decisions shows, most frequent first;
// among those of the same frequency the confirmation ones, then recency, then
// anchoring, each in the order first seen.
//   - confirmation: at least threshold decisions whose outcomes have the same key;
//   - recency: some evidence is relied on by at least two of the last three decisions;
//   - anchoring: at least threshold decisions whose chains start with the same step.
//
// With fewer than threshold decisions there is none. A threshold below 2 counts as 3.
func FindBiases(decisions []TracedDecision, threshold int) []Bias {
	th := threshold
	if th < 2 {
		th = DefaultBiasThreshold
	}
	found := []Bias{}
	if len(decisions) < th {
		return found
	}

	keys, ids := []string{}, []string{}
	for _, d := range decisions {
		keys = append(keys, OutcomeKey(d.Outcome))
		ids = append(ids, d.ID)
	}
	for _, g := range groups(keys, ids) {
		if len(g.ids) >= th {
			found = append(found, Bias{
				Kind: Confirmation, Pattern: g.key, Frequency: len(g.ids), AffectedDecisions: g.ids,
				Description: fmt.Sprintf("Repeated preference for outcomes matching '%s' (%d times)", g.key, len(g.ids)),
			})
		}
	}

	if n := len(decisions); n >= 3 {
		shared := SharedEvidence(decisions[n-3], decisions[n-2], decisions[n-1])
		if len(shared) > 0 {
			found = append(found, Bias{
				Kind: Recency, Pattern: strings.Join(shared, ", "), Frequency: 3,
				AffectedDecisions: []string{decisions[n-3].ID, decisions[n-2].ID, decisions[n-1].ID},
				Description:       "Last 3 decisions rely on overlapping evidence, suggesting recency bias",
			})
		}
	}

	keys, ids = []string{}, []string{}
	for _, d := range decisions {
		if len(d.Chain) > 0 {
			keys = append(keys, d.Chain[0].Description)
			ids = append(ids, d.ID)
		}
	}
	for _, g := range groups(keys, ids) {
		if len(g.ids) >= th {
			found = append(found, Bias{
				Kind: Anchoring, Pattern: g.key, Frequency: len(g.ids), AffectedDecisions: g.ids,
				Description: fmt.Sprintf("Decisions anchored on '%s' (%d decisions start from same premise)", g.key, len(g.ids)),
			})
		}
	}

	// stable: those of the same frequency stay in the order above
	sort.SliceStable(found, func(i, j int) bool { return found[i].Frequency > found[j].Frequency })
	return found
}

func hasTopic(d TracedDecision, topic string) bool {
	for _, s := range d.Chain {
		if s.Description == topic {
			return true
		}
	}
	return false
}

// FindBlindSpotsIn gives the blind spots a list of decisions shows, most severe
// first, each once:
//   - assumed (high): the description of a step with a confidence below 0.3 and no evidence;
//   - unexplored (medium): an alternative that is the outcome of no decision;
//   - neglected (low), with four decisions or more: the description of a step of the first
//     half of the decisions that no step of the second half has.
func FindBlindSpotsIn(decisions []TracedDecision) []BlindSpot {
	spots := []BlindSpot{}

	weak := []string{}
	for _, d := range decisions {
		for _, s := range d.Chain {
			if s.Confidence < WeakConfidence && len(s.Evidence) == 0 {
				weak = append(weak, s.Description)
			}
		}
	}
	for _, a := range unique(weak) {
		spots = append(spots, BlindSpot{Kind: Assumed, Subject: a, Severity: "high"})
	}

	chosen := map[string]bool{}
	alts := []string{}
	for _, d := range decisions {
		chosen[d.Outcome] = true
		alts = append(alts, d.Alternatives...)
	}
	for _, a := range unique(alts) {
		if !chosen[a] {
			spots = append(spots, BlindSpot{Kind: Unexplored, Subject: a, Severity: "medium",
				Reason: fmt.Sprintf("Alternative '%s' was listed but never selected", a)})
		}
	}

	if len(decisions) >= 4 {
		mid := len(decisions) / 2
		early, late := decisions[:mid], decisions[mid:]
		topics := []string{}
		for _, d := range early {
			for _, s := range d.Chain {
				topics = append(topics, s.Description)
			}
		}
		for _, t := range unique(topics) {
			inLate := false
			for _, d := range late {
				if hasTopic(d, t) {
					inLate = true
					break
				}
			}
			if inLate {
				continue
			}
			var last time.Time
			for _, d := range early {
				if hasTopic(d, t) {
					last = d.Timestamp
				}
			}
			spots = append(spots, BlindSpot{Kind: Neglected, Subject: t, Severity: "low", LastConsidered: last})
		}
	}
	return spots
}

// --- copies ---

func copyStrings(xs []string) []string { return append([]string{}, xs...) }

func copyDecision(d TracedDecision) TracedDecision {
	chain := make([]ReasoningStep, len(d.Chain))
	for i, s := range d.Chain {
		s.Evidence = copyStrings(s.Evidence)
		chain[i] = s
	}
	d.Chain = chain
	d.Alternatives = copyStrings(d.Alternatives)
	return d
}

func copyBias(b Bias) Bias {
	b.AffectedDecisions = copyStrings(b.AffectedDecisions)
	return b
}

func copyBiases(bs []Bias) []Bias {
	out := make([]Bias, len(bs))
	for i, b := range bs {
		out[i] = copyBias(b)
	}
	return out
}

func copyEntry(e JournalEntry) JournalEntry {
	e.BiasesFound = copyBiases(e.BiasesFound)
	e.BlindSpotsFound = append([]BlindSpot{}, e.BlindSpotsFound...)
	return e
}

// --- Mirror ---

type listener struct {
	id uint64
	fn func(Event)
}

// Mirror watches one system. Safe for use from several goroutines.
type Mirror struct {
	mu              sync.Mutex
	threshold       int
	maxJournal      int
	now             func() time.Time
	system          *System
	decisions       []TracedDecision
	biases          []Bias
	blindSpots      []BlindSpot
	journal         []JournalEntry
	seenBiases      map[string]bool
	seenSpots       map[string]bool
	decisionCounter int
	journalCounter  int
	listeners       map[string][]listener
	nextID          uint64
}

// New creates a Mirror.
func New(opts ...Option) *Mirror {
	m := &Mirror{
		threshold:  DefaultBiasThreshold,
		maxJournal: DefaultMaxJournalEntries,
		now:        time.Now,
		seenBiases: map[string]bool{},
		seenSpots:  map[string]bool{},
		listeners:  map[string][]listener{},
	}
	for _, opt := range opts {
		opt(m)
	}
	return m
}

// emit calls the listeners of an event in the order they subscribed. A
// listener that panics does not stop the others. Never called with the lock held.
func (m *Mirror) emit(e Event) {
	e.Time = time.Now()
	m.mu.Lock()
	fns := append([]listener(nil), m.listeners[e.Type]...)
	m.mu.Unlock()
	for _, l := range fns {
		func() {
			defer func() { _ = recover() }()
			l.fn(e)
		}()
	}
}

// On listens to one kind of event. The function returned stops listening;
// calling it twice does nothing more.
func (m *Mirror) On(event string, fn func(Event)) func() {
	m.mu.Lock()
	m.nextID++
	id := m.nextID
	m.listeners[event] = append(m.listeners[event], listener{id, fn})
	m.mu.Unlock()
	return func() {
		m.mu.Lock()
		defer m.mu.Unlock()
		ls := m.listeners[event]
		for i, l := range ls {
			if l.id == id {
				m.listeners[event] = append(append([]listener(nil), ls[:i]...), ls[i+1:]...)
				return
			}
		}
	}
}

// Attach attaches the mirror to a system. Its id and name must not be empty,
// and no system may be attached already: one mirror watches one system.
func (m *Mirror) Attach(s System) error {
	if s.ID == "" {
		return fmt.Errorf("%w: system id must not be empty", ErrInvalid)
	}
	if s.Name == "" {
		return fmt.Errorf("%w: system name must not be empty", ErrInvalid)
	}
	m.mu.Lock()
	if m.system != nil {
		m.mu.Unlock()
		return ErrAlreadyAttached
	}
	m.system = &s
	m.mu.Unlock()
	told := s
	m.emit(Event{Type: "system:attached", System: &told})
	return nil
}

// TraceDecision traces a decision with its reasoning chain. The chain must
// have a step, and every confidence must be a number from 0 to 1. The decision
// kept is a copy: writing to the slices given, or to the decision returned,
// changes nothing traced.
func (m *Mirror) TraceDecision(description, outcome string, chain []ReasoningStep, alternatives ...string) (TracedDecision, error) {
	m.mu.Lock()
	if m.system == nil {
		m.mu.Unlock()
		return TracedDecision{}, ErrNotAttached
	}
	if len(chain) == 0 {
		m.mu.Unlock()
		return TracedDecision{}, fmt.Errorf("%w: reasoning chain must contain at least one step", ErrInvalid)
	}
	for i, s := range chain {
		if math.IsNaN(s.Confidence) || s.Confidence < 0 || s.Confidence > 1 {
			m.mu.Unlock()
			return TracedDecision{}, fmt.Errorf("%w: reasoning step %d: confidence must be a number from 0 to 1", ErrInvalid, i)
		}
	}
	m.decisionCounter++
	d := copyDecision(TracedDecision{
		ID:           fmt.Sprintf("dec-%d", m.decisionCounter),
		SystemID:     m.system.ID,
		Timestamp:    m.now(),
		Description:  description,
		Outcome:      outcome,
		Chain:        chain,
		Alternatives: alternatives,
	})
	m.decisions = append(m.decisions, d)
	m.mu.Unlock()
	told := copyDecision(d)
	m.emit(Event{Type: "decision:traced", Decision: &told})
	return copyDecision(d), nil
}

func biasID(b Bias) string {
	if b.Kind == Recency { // there is one recency bias
		return string(b.Kind) + "\x00"
	}
	return string(b.Kind) + "\x00" + b.Pattern
}

// DetectBiases gives the biases the decisions show now, most frequent first.
// Each is told of once ("bias:detected").
func (m *Mirror) DetectBiases() ([]Bias, error) {
	m.mu.Lock()
	if m.system == nil {
		m.mu.Unlock()
		return nil, ErrNotAttached
	}
	found := FindBiases(m.decisions, m.threshold)
	fresh := []Bias{}
	for _, b := range found {
		if !m.seenBiases[biasID(b)] {
			m.seenBiases[biasID(b)] = true
			fresh = append(fresh, copyBias(b))
		}
	}
	m.biases = found
	m.mu.Unlock()
	for i := range fresh {
		m.emit(Event{Type: "bias:detected", Bias: &fresh[i]})
	}
	return copyBiases(found), nil
}

// FindBlindSpots gives the blind spots the decisions show now, most severe
// first. Each is told of once ("blindspot:found").
func (m *Mirror) FindBlindSpots() ([]BlindSpot, error) {
	m.mu.Lock()
	if m.system == nil {
		m.mu.Unlock()
		return nil, ErrNotAttached
	}
	found := FindBlindSpotsIn(m.decisions)
	fresh := []BlindSpot{}
	for _, s := range found {
		id := string(s.Kind) + "\x00" + s.Subject
		if !m.seenSpots[id] {
			m.seenSpots[id] = true
			fresh = append(fresh, s)
		}
	}
	m.blindSpots = found
	m.mu.Unlock()
	for i := range fresh {
		m.emit(Event{Type: "blindspot:found", BlindSpot: &fresh[i]})
	}
	return append([]BlindSpot{}, found...), nil
}

// WriteJournal writes a journal entry of what was last found. The title must
// not be empty. Only the last entries, up to the capacity, are kept.
func (m *Mirror) WriteJournal(title string) (JournalEntry, error) {
	m.mu.Lock()
	if m.system == nil {
		m.mu.Unlock()
		return JournalEntry{}, ErrNotAttached
	}
	if title == "" {
		m.mu.Unlock()
		return JournalEntry{}, fmt.Errorf("%w: journal title must not be empty", ErrInvalid)
	}
	kinds := []string{}
	for _, b := range m.biases {
		kinds = append(kinds, string(b.Kind))
	}
	patterns := strings.Join(unique(kinds), ", ")
	if patterns == "" {
		patterns = "none detected"
	}
	reflection := "No decisions traced yet. The system awaits observation."
	if n := len(m.decisions); n > 0 {
		reflection = fmt.Sprintf("Reflected on %d decision(s). Found %d bias(es) and %d blind spot(s). Key patterns: %s.",
			n, len(m.biases), len(m.blindSpots), patterns)
	}
	m.journalCounter++
	e := copyEntry(JournalEntry{
		ID:              fmt.Sprintf("jrn-%d", m.journalCounter),
		Timestamp:       m.now(),
		Title:           title,
		Reflection:      reflection,
		BiasesFound:     m.biases,
		BlindSpotsFound: m.blindSpots,
		InsightCount:    len(m.biases) + len(m.blindSpots),
	})
	m.journal = append(m.journal, e)
	if over := len(m.journal) - m.maxJournal; over > 0 {
		m.journal = append([]JournalEntry{}, m.journal[over:]...)
	}
	m.mu.Unlock()
	told := copyEntry(e)
	m.emit(Event{Type: "journal:written", Entry: &told})
	return copyEntry(e), nil
}

// Decisions gives copies of all traced decisions, oldest first.
func (m *Mirror) Decisions() []TracedDecision {
	m.mu.Lock()
	defer m.mu.Unlock()
	out := make([]TracedDecision, len(m.decisions))
	for i, d := range m.decisions {
		out[i] = copyDecision(d)
	}
	return out
}

// Biases gives the biases of the last detection.
func (m *Mirror) Biases() []Bias {
	m.mu.Lock()
	defer m.mu.Unlock()
	return copyBiases(m.biases)
}

// BlindSpots gives the blind spots of the last search.
func (m *Mirror) BlindSpots() []BlindSpot {
	m.mu.Lock()
	defer m.mu.Unlock()
	return append([]BlindSpot{}, m.blindSpots...)
}

// Journal gives copies of the journal entries kept, oldest first.
func (m *Mirror) Journal() []JournalEntry {
	m.mu.Lock()
	defer m.mu.Unlock()
	out := make([]JournalEntry, len(m.journal))
	for i, e := range m.journal {
		out[i] = copyEntry(e)
	}
	return out
}

// Status counts what the mirror holds.
func (m *Mirror) Status() Status {
	m.mu.Lock()
	defer m.mu.Unlock()
	s := Status{
		DecisionsTraced: len(m.decisions),
		BiasesDetected:  len(m.biases),
		BlindSpotsFound: len(m.blindSpots),
		JournalEntries:  len(m.journal),
	}
	if m.system != nil {
		s.Attached = true
		s.SystemID = m.system.ID
	}
	return s
}

// Destroy forgets the system, the decisions, what was found, the journal and
// the listeners. The mirror is as new and can attach again.
func (m *Mirror) Destroy() {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.system = nil
	m.decisions = nil
	m.biases = nil
	m.blindSpots = nil
	m.journal = nil
	m.seenBiases = map[string]bool{}
	m.seenSpots = map[string]bool{}
	m.decisionCounter = 0
	m.journalCounter = 0
	m.listeners = map[string][]listener{}
}
