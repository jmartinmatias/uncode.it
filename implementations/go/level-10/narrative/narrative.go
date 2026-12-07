// Package narrative keeps the story of a system: the events chronicled, the
// chapters they fall into, the arcs that say where the system came from, where
// it is heading and where it means to go, the arcs whose heading has left
// their mission (drift), and a report of how much of a period fits an arc.
//
// Rewritten 7 Dec 2026 to the one design of the three languages
// (specs/level-10/narrative/SPEC.md). Until then this package was another
// brick under the same name: it read episodes from registered sources, counted
// the values they named as themes and made one arc for each domain. It had no
// chapter, no drift and no report.
//
// The rules are proved in Lean on a small model
// (proofs/lean/Uncode/Level10.lean, narrative_*). This code is tested against
// them and compared with the Lean definitions; it is not proved.
package narrative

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

// The kinds of an event.
const (
	Milestone = "milestone"
	Incident  = "incident"
	Shift     = "shift"
	Discovery = "discovery"
)

// The statuses of an arc.
const (
	Active    = "active"
	Completed = "completed"
	Abandoned = "abandoned"
)

// DefaultChapterMinEvents is the least number of events a chapter has before
// a shift ends it, when none is given.
const DefaultChapterMinEvents = 10

// DefaultDriftThreshold is the deviation above which an arc drifts, when none
// is given.
const DefaultDriftThreshold = 0.3

// ChronicleEvent is an event of the story. Kind is "milestone", "incident",
// "shift" or "discovery". A shift says that the story turns to something
// else: it is where a chapter can end. An incident counts as unresolved
// unless Resolved is true. The other fields are kept and not read.
type ChronicleEvent struct {
	Kind         string  `json:"kind"`
	ID           string  `json:"id"`
	Timestamp    float64 `json:"timestamp"`
	Title        string  `json:"title"`
	Description  string  `json:"description"`
	Significance string  `json:"significance"`
	Severity     string  `json:"severity"`
	Resolved     bool    `json:"resolved"`
	From         string  `json:"from"`
	To           string  `json:"to"`
	Impact       string  `json:"impact"`
}

// Chapter is a stretch of the story between two shifts. Open is true for the
// last chapter.
type Chapter struct {
	ID        string           `json:"id"`
	Title     string           `json:"title"`
	StartTime float64          `json:"start_time"`
	EndTime   float64          `json:"end_time"`
	Events    []ChronicleEvent `json:"events"`
	Summary   string           `json:"summary"`
	Theme     string           `json:"theme"`
	Open      bool             `json:"open"`
}

// ArcStep is one event put on an arc, and where the arc was heading after it.
type ArcStep struct {
	EventID    string `json:"event_id"`
	Trajectory string `json:"trajectory"`
}

// Arc says where it started, where it is heading now, and where it means to
// go. Coherence is the share of the words of the trajectory that are words of
// the origin or the destination.
type Arc struct {
	ID          string    `json:"id"`
	Name        string    `json:"name"`
	Origin      string    `json:"origin"`
	Trajectory  string    `json:"trajectory"`
	Destination string    `json:"destination"`
	Events      []string  `json:"events"`
	Steps       []ArcStep `json:"steps"`
	Status      string    `json:"status"`
	Coherence   float64   `json:"coherence"`
}

// Drift is an active arc whose heading has left its mission. Direction is the
// words of the trajectory that are not of the mission; Causes the events of
// the last unbroken run of steps that deviate.
type Drift struct {
	ArcID       string   `json:"arc_id"`
	Description string   `json:"description"`
	Deviation   float64  `json:"deviation"`
	Severity    string   `json:"severity"`
	Direction   []string `json:"direction"`
	Causes      []string `json:"causes"`
}

// Report says how much of a period fits an arc.
type Report struct {
	ID               string    `json:"id"`
	Timestamp        time.Time `json:"timestamp"`
	Title            string    `json:"title"`
	Start            float64   `json:"start"`
	End              float64   `json:"end"`
	EventsReviewed   int       `json:"events_reviewed"`
	ChaptersReviewed int       `json:"chapters_reviewed"`
	ArcsTracked      int       `json:"arcs_tracked"`
	DriftsDetected   int       `json:"drifts_detected"`
	Value            string    `json:"value"`
	ValueAssessment  string    `json:"value_assessment"`
	CoherenceScore   float64   `json:"coherence_score"`
	Unaligned        []string  `json:"unaligned"`
	Insights         []string  `json:"insights"`
}

// Status counts what the narrative holds.
type Status struct {
	EventsChronicled int `json:"events_chronicled"`
	ChaptersFormed   int `json:"chapters_formed"`
	ArcsTracked      int `json:"arcs_tracked"`
	ArcsDrifting     int `json:"arcs_drifting"`
	ReportsGenerated int `json:"reports_generated"`
}

// Event is what a listener gets. Type is "event:chronicled",
// "chapter:formed", "arc:updated", "drift:detected" or "report:generated",
// and the field of that kind is set.
type Event struct {
	Type       string
	Chronicled *ChronicleEvent
	Chapter    *Chapter
	Arc        *Arc
	Drift      *Drift
	Report     *Report
	Time       time.Time
}

// What the calls refuse.
var (
	ErrEmptyID       = errors.New("event must have a non-empty id")
	ErrEmptyTitle    = errors.New("title must be a non-empty string")
	ErrUnknownKind   = errors.New("event kind is not known")
	ErrBadTimestamp  = errors.New("timestamp must be a number")
	ErrDuplicate     = errors.New("event already chronicled")
	ErrEmptyName     = errors.New("arc name must be a non-empty string")
	ErrEmptyMission  = errors.New("arc origin and destination must be non-empty strings")
	ErrArcNotFound   = errors.New("arc not found")
	ErrArcNotActive  = errors.New("arc is not active")
	ErrEventNotFound = errors.New("event not found in chronicle")
	ErrEventOnArc    = errors.New("event is already on the arc")
	ErrEmptyHeading  = errors.New("trajectory must be a non-empty string")
	ErrBadPeriod     = errors.New("report start must be a number before end")
)

// Option configures a Narrative.
type Option func(*Narrative)

// WithChapterMinEvents sets how many events a chapter has before a shift ends
// it. A number below 1 is not taken.
func WithChapterMinEvents(n int) Option {
	return func(nar *Narrative) {
		if n >= 1 {
			nar.minEvents = n
		}
	}
}

// WithDriftThreshold sets the deviation above which an arc drifts. A number
// that is not from 0 to 1 is not taken.
func WithDriftThreshold(t float64) Option {
	return func(nar *Narrative) {
		if t >= 0 && t <= 1 {
			nar.threshold = t
		}
	}
}

// --- Pure helpers ---

func blank(text string) bool {
	return strings.Trim(text, " \t\n\r") == ""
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
// is not a letter or a digit ends a word. The rule of the transcender
// (level 9).
func Tokens(text string) []string {
	out := []string{}
	word := []rune{}
	flush := func() {
		if len(word) > 0 {
			if w := string(word); !contains(out, w) {
				out = append(out, w)
			}
			word = word[:0]
		}
	}
	for _, r := range text {
		if r >= 'A' && r <= 'Z' {
			r += 32
		}
		if r >= 128 || (r >= 'a' && r <= 'z') || (r >= '0' && r <= '9') {
			word = append(word, r)
		} else {
			flush()
		}
	}
	flush()
	return out
}

// StrayWords gives the words of trajectory that are neither of origin nor of
// destination.
func StrayWords(origin, destination, trajectory string) []string {
	mission := append(Tokens(origin), Tokens(destination)...)
	out := []string{}
	for _, w := range Tokens(trajectory) {
		if !contains(mission, w) {
			out = append(out, w)
		}
	}
	return out
}

// Deviation is the share of the words of trajectory that are stray, 0 to 1;
// 0 when it has no word.
func Deviation(origin, destination, trajectory string) float64 {
	total := len(Tokens(trajectory))
	if total == 0 {
		return 0
	}
	return float64(len(StrayWords(origin, destination, trajectory))) / float64(total)
}

// ByTime gives the events in the order of their time; those of the same time
// in the order given.
func ByTime(events []ChronicleEvent) []ChronicleEvent {
	out := append([]ChronicleEvent{}, events...)
	sort.SliceStable(out, func(i, j int) bool { return out[i].Timestamp < out[j].Timestamp })
	return out
}

// SplitChapters cuts the events, already in the order of their time, into
// chapters: a shift event starts a new chapter when the chapter before it has
// at least minEvents events, and joins it otherwise.
func SplitChapters(sorted []ChronicleEvent, minEvents int) [][]ChronicleEvent {
	out := [][]ChronicleEvent{}
	current := []ChronicleEvent{}
	for _, e := range sorted {
		if e.Kind == Shift && len(current) > 0 && len(current) >= minEvents {
			out = append(out, current)
			current = []ChronicleEvent{}
		}
		current = append(current, e)
	}
	if len(current) > 0 {
		out = append(out, current)
	}
	return out
}

var themes = map[string]string{
	Milestone: "Progress and Achievement",
	Incident:  "Challenges and Resolution",
	Shift:     "Transition and Change",
	Discovery: "Exploration and Learning",
}

func countKind(events []ChronicleEvent, kind string) int {
	n := 0
	for _, e := range events {
		if e.Kind == kind {
			n++
		}
	}
	return n
}

// deriveTheme is the theme of the kind most events have; among equals, the
// kind that comes first in the chapter.
func deriveTheme(events []ChronicleEvent) string {
	dominant, most := "", 0
	for _, e := range events {
		if c := countKind(events, e.Kind); c > most {
			dominant, most = e.Kind, c
		}
	}
	if t, ok := themes[dominant]; ok {
		return t
	}
	return "Diverse Activity"
}

func summarize(events []ChronicleEvent) string {
	parts := []string{}
	if c := countKind(events, Milestone); c > 0 {
		parts = append(parts, fmt.Sprintf("%d milestone(s)", c))
	}
	if c := countKind(events, Incident); c > 0 {
		parts = append(parts, fmt.Sprintf("%d incident(s)", c))
	}
	if c := countKind(events, Shift); c > 0 {
		parts = append(parts, fmt.Sprintf("%d shift(s)", c))
	}
	if c := countKind(events, Discovery); c > 0 {
		parts = append(parts, fmt.Sprintf("%d discovery(ies)", c))
	}
	return fmt.Sprintf("%d events chronicled: %s.", len(events), strings.Join(parts, ", "))
}

func severityOf(dev float64) string {
	if dev > 0.8 {
		return "high"
	}
	if dev > 0.6 {
		return "medium"
	}
	return "low"
}

func finite(x float64) bool {
	return !math.IsNaN(x) && !math.IsInf(x, 0)
}

var assessments = map[string]string{
	"unknown":  "Unknown value: nothing was chronicled in the period",
	"high":     "High value delivery: system narrative is coherent and progressing",
	"moderate": "Moderate value delivery: some narrative fragmentation detected",
	"low":      "Low value delivery: significant narrative fragmentation, recommend review",
}

// --- Narrative ---

type listener struct {
	id uint64
	fn func(Event)
}

type arcRecord struct {
	id, name, origin, destination string
	steps                         []ArcStep
	status                        string
}

func (a *arcRecord) trajectory() string {
	if len(a.steps) == 0 {
		return a.origin
	}
	return a.steps[len(a.steps)-1].Trajectory
}

func (a *arcRecord) view() Arc {
	trajectory := a.trajectory()
	total := len(Tokens(trajectory))
	coherence := 1.0
	if total > 0 {
		coherence = float64(total-len(StrayWords(a.origin, a.destination, trajectory))) / float64(total)
	}
	events := []string{}
	for _, s := range a.steps {
		events = append(events, s.EventID)
	}
	return Arc{
		ID: a.id, Name: a.name, Origin: a.origin, Trajectory: trajectory, Destination: a.destination,
		Events: events, Steps: append([]ArcStep{}, a.steps...), Status: a.status, Coherence: coherence,
	}
}

// Narrative keeps the story of a system. Safe for use from several
// goroutines.
type Narrative struct {
	mu            sync.Mutex
	minEvents     int
	threshold     float64
	events        []ChronicleEvent
	arcs          []*arcRecord
	reports       int
	arcCounter    int
	reportCounter int
	listeners     map[string][]listener
	nextID        uint64
}

// New creates a Narrative with the given options.
func New(opts ...Option) *Narrative {
	n := &Narrative{
		minEvents: DefaultChapterMinEvents,
		threshold: DefaultDriftThreshold,
		listeners: map[string][]listener{},
	}
	for _, opt := range opts {
		opt(n)
	}
	return n
}

// emit calls the listeners of an event in the order they subscribed. A
// listener that panics does not stop the others. Never called with the lock held.
func (n *Narrative) emit(e Event) {
	e.Time = time.Now()
	n.mu.Lock()
	fns := append([]listener(nil), n.listeners[e.Type]...)
	n.mu.Unlock()
	for _, l := range fns {
		func() {
			defer func() { _ = recover() }()
			l.fn(e)
		}()
	}
}

// On listens to one kind of event. The function returned stops listening;
// calling it twice does nothing more.
func (n *Narrative) On(event string, fn func(Event)) func() {
	n.mu.Lock()
	n.nextID++
	id := n.nextID
	n.listeners[event] = append(n.listeners[event], listener{id, fn})
	n.mu.Unlock()
	return func() {
		n.mu.Lock()
		defer n.mu.Unlock()
		ls := n.listeners[event]
		for i, l := range ls {
			if l.id == id {
				n.listeners[event] = append(append([]listener(nil), ls[:i]...), ls[i+1:]...)
				return
			}
		}
	}
}

// Chronicle records an event. It refuses an empty id or title, an unknown
// kind, a timestamp that is not a number, and an id already there.
func (n *Narrative) Chronicle(event ChronicleEvent) error {
	if blank(event.ID) {
		return ErrEmptyID
	}
	if blank(event.Title) {
		return fmt.Errorf("event %q: %w", event.ID, ErrEmptyTitle)
	}
	if _, ok := themes[event.Kind]; !ok {
		return fmt.Errorf("event %q, kind %q: %w", event.ID, event.Kind, ErrUnknownKind)
	}
	if !finite(event.Timestamp) {
		return fmt.Errorf("event %q: %w", event.ID, ErrBadTimestamp)
	}
	n.mu.Lock()
	for _, e := range n.events {
		if e.ID == event.ID {
			n.mu.Unlock()
			return fmt.Errorf("event %q: %w", event.ID, ErrDuplicate)
		}
	}
	n.events = append(n.events, event)
	n.mu.Unlock()
	n.emit(Event{Type: "event:chronicled", Chronicled: &event})
	return nil
}

// groups is the events cut into chapters. Called with the lock held.
func (n *Narrative) groups() [][]ChronicleEvent {
	return SplitChapters(ByTime(n.events), n.minEvents)
}

func (n *Narrative) chaptersLocked() []Chapter {
	groups := n.groups()
	out := []Chapter{}
	for i, g := range groups {
		out = append(out, Chapter{
			ID: fmt.Sprintf("ch-%d", i+1), Title: fmt.Sprintf("Chapter %d", i+1),
			StartTime: g[0].Timestamp, EndTime: g[len(g)-1].Timestamp, Events: g,
			Summary: summarize(g), Theme: deriveTheme(g), Open: i == len(groups)-1,
		})
	}
	return out
}

// Chapters gives the chapters as they are now, the oldest first.
func (n *Narrative) Chapters() []Chapter {
	n.mu.Lock()
	defer n.mu.Unlock()
	return n.chaptersLocked()
}

// FormChapters gives the chapters as they are now, and "chapter:formed" for
// each.
func (n *Narrative) FormChapters() []Chapter {
	chapters := n.Chapters()
	for i := range chapters {
		n.emit(Event{Type: "chapter:formed", Chapter: &chapters[i]})
	}
	return chapters
}

// Events gives the events, in the order they were chronicled.
func (n *Narrative) Events() []ChronicleEvent {
	n.mu.Lock()
	defer n.mu.Unlock()
	return append([]ChronicleEvent{}, n.events...)
}

// TrackArc starts an arc. It refuses an empty name, origin or destination.
func (n *Narrative) TrackArc(name, origin, destination string) (Arc, error) {
	if blank(name) {
		return Arc{}, ErrEmptyName
	}
	if blank(origin) || blank(destination) {
		return Arc{}, ErrEmptyMission
	}
	n.mu.Lock()
	n.arcCounter++
	record := &arcRecord{id: fmt.Sprintf("arc-%d", n.arcCounter), name: name, origin: origin, destination: destination, status: Active}
	n.arcs = append(n.arcs, record)
	arc := record.view()
	n.mu.Unlock()
	n.emit(Event{Type: "arc:updated", Arc: &arc})
	return arc, nil
}

// active finds an arc that is active. Called with the lock held.
func (n *Narrative) active(arcID string) (*arcRecord, error) {
	for _, a := range n.arcs {
		if a.id == arcID {
			if a.status != Active {
				return nil, fmt.Errorf("arc %q (status: %s): %w", arcID, a.status, ErrArcNotActive)
			}
			return a, nil
		}
	}
	return nil, fmt.Errorf("arc %q: %w", arcID, ErrArcNotFound)
}

// AdvanceArc puts an event on an active arc, with where the arc is heading
// now. It refuses an arc that is not there or not active, an event that was
// not chronicled or is on the arc already, and an empty trajectory.
func (n *Narrative) AdvanceArc(arcID, eventID, trajectory string) (Arc, error) {
	n.mu.Lock()
	arc, err := n.active(arcID)
	if err != nil {
		n.mu.Unlock()
		return Arc{}, err
	}
	known := false
	for _, e := range n.events {
		if e.ID == eventID {
			known = true
			break
		}
	}
	if !known {
		n.mu.Unlock()
		return Arc{}, fmt.Errorf("event %q: %w", eventID, ErrEventNotFound)
	}
	for _, s := range arc.steps {
		if s.EventID == eventID {
			n.mu.Unlock()
			return Arc{}, fmt.Errorf("event %q, arc %q: %w", eventID, arcID, ErrEventOnArc)
		}
	}
	if blank(trajectory) {
		n.mu.Unlock()
		return Arc{}, ErrEmptyHeading
	}
	arc.steps = append(arc.steps, ArcStep{EventID: eventID, Trajectory: trajectory})
	updated := arc.view()
	n.mu.Unlock()
	n.emit(Event{Type: "arc:updated", Arc: &updated})
	return updated, nil
}

func (n *Narrative) closeArc(arcID, status string) (Arc, error) {
	n.mu.Lock()
	arc, err := n.active(arcID)
	if err != nil {
		n.mu.Unlock()
		return Arc{}, err
	}
	arc.status = status
	updated := arc.view()
	n.mu.Unlock()
	n.emit(Event{Type: "arc:updated", Arc: &updated})
	return updated, nil
}

// CompleteArc closes an active arc as completed.
func (n *Narrative) CompleteArc(arcID string) (Arc, error) {
	return n.closeArc(arcID, Completed)
}

// AbandonArc closes an active arc as abandoned.
func (n *Narrative) AbandonArc(arcID string) (Arc, error) {
	return n.closeArc(arcID, Abandoned)
}

// Arcs gives the arcs, in the order they were started.
func (n *Narrative) Arcs() []Arc {
	n.mu.Lock()
	defer n.mu.Unlock()
	out := []Arc{}
	for _, a := range n.arcs {
		out = append(out, a.view())
	}
	return out
}

// drifts is the active arcs that drift. Called with the lock held.
func (n *Narrative) drifts() []Drift {
	out := []Drift{}
	for _, a := range n.arcs {
		if a.status != Active {
			continue
		}
		trajectory := a.trajectory()
		dev := Deviation(a.origin, a.destination, trajectory)
		if !(dev > n.threshold) {
			continue
		}
		from := len(a.steps)
		for from > 0 && Deviation(a.origin, a.destination, a.steps[from-1].Trajectory) > n.threshold {
			from--
		}
		causes := []string{}
		for _, s := range a.steps[from:] {
			causes = append(causes, s.EventID)
		}
		direction := StrayWords(a.origin, a.destination, trajectory)
		out = append(out, Drift{
			ArcID: a.id,
			Description: fmt.Sprintf("Arc '%s' is heading to '%s', away from '%s': %d of its %d word(s) are not of its mission",
				a.name, trajectory, a.destination, len(direction), len(Tokens(trajectory))),
			Deviation: dev, Severity: severityOf(dev), Direction: direction, Causes: causes,
		})
	}
	return out
}

// DetectDrift gives the active arcs that drift now, and "drift:detected" for
// each.
func (n *Narrative) DetectDrift() []Drift {
	n.mu.Lock()
	drifts := n.drifts()
	n.mu.Unlock()
	for i := range drifts {
		n.emit(Event{Type: "drift:detected", Drift: &drifts[i]})
	}
	return drifts
}

// GenerateReport reports on the events from start to end, both counted. It
// refuses an empty title, and a start that is not a number before end.
func (n *Narrative) GenerateReport(title string, start, end float64) (Report, error) {
	if blank(title) {
		return Report{}, ErrEmptyTitle
	}
	if !finite(start) || !finite(end) || start >= end {
		return Report{}, ErrBadPeriod
	}
	n.mu.Lock()
	onArc := map[string]bool{}
	kept, completed := 0, 0
	for _, a := range n.arcs {
		if a.status == Abandoned {
			continue
		}
		kept++
		if a.status == Completed {
			completed++
		}
		for _, s := range a.steps {
			onArc[s.EventID] = true
		}
	}
	total, milestones, unresolved := 0, 0, 0
	unaligned := []string{}
	for _, e := range n.events {
		if e.Timestamp < start || e.Timestamp > end {
			continue
		}
		total++
		if !onArc[e.ID] {
			unaligned = append(unaligned, e.ID)
		}
		if e.Kind == Milestone {
			milestones++
		}
		if e.Kind == Incident && !e.Resolved {
			unresolved++
		}
	}
	coherence := 0.0
	if total > 0 {
		coherence = float64(total-len(unaligned)) / float64(total)
	}
	drifts := len(n.drifts())
	within := 0
	for _, g := range n.groups() {
		if g[0].Timestamp >= start && g[len(g)-1].Timestamp <= end {
			within++
		}
	}

	insights := []string{}
	if milestones > 0 {
		insights = append(insights, fmt.Sprintf("%d milestone(s) achieved in period", milestones))
	}
	if unresolved > 0 {
		insights = append(insights, fmt.Sprintf("%d unresolved incident(s) require attention", unresolved))
	}
	if len(unaligned) > 0 {
		insights = append(insights, fmt.Sprintf("%d event(s) of the period fit no arc", len(unaligned)))
	}
	if completed > 0 {
		insights = append(insights, fmt.Sprintf("%d narrative arc(s) completed", completed))
	}
	if drifts > 0 {
		insights = append(insights, fmt.Sprintf("%d arc(s) drifting -- review mission alignment", drifts))
	}
	if total == 0 {
		insights = append(insights, "Nothing was chronicled in the period")
	}
	if len(insights) == 0 {
		insights = append(insights, "System is operating within expected narrative bounds")
	}

	value := "low"
	switch {
	case total == 0:
		value = "unknown"
	case coherence >= 0.7:
		value = "high"
	case coherence >= 0.4:
		value = "moderate"
	}
	n.reportCounter++
	report := Report{
		ID: fmt.Sprintf("rpt-%d", n.reportCounter), Timestamp: time.Now(), Title: title, Start: start, End: end,
		EventsReviewed: total, ChaptersReviewed: within, ArcsTracked: kept, DriftsDetected: drifts,
		Value: value, ValueAssessment: assessments[value], CoherenceScore: coherence,
		Unaligned: unaligned, Insights: insights,
	}
	n.reports++
	n.mu.Unlock()
	n.emit(Event{Type: "report:generated", Report: &report})
	return report, nil
}

// Status counts what the narrative holds.
func (n *Narrative) Status() Status {
	n.mu.Lock()
	defer n.mu.Unlock()
	return Status{
		EventsChronicled: len(n.events),
		ChaptersFormed:   len(n.groups()),
		ArcsTracked:      len(n.arcs),
		ArcsDrifting:     len(n.drifts()),
		ReportsGenerated: n.reports,
	}
}

// Destroy forgets the events, the arcs, the count of reports and the
// listeners. The narrative can be used again.
func (n *Narrative) Destroy() {
	n.mu.Lock()
	defer n.mu.Unlock()
	n.events = nil
	n.arcs = nil
	n.reports = 0
	n.listeners = map[string][]listener{}
}
