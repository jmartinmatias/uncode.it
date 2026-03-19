// Package narrative provides coherent storytelling — the Level 10
// conscience primitive that weaves a system's history, decisions, and
// values into an explainable narrative, enabling accountability and
// transparent reasoning about past and future actions.
//
// Composes from:
//   - L9 philosopher patterns (foundational reasoning)
//   - L8 observer patterns (historical awareness)
//   - L7 federation patterns (cross-system context)
//   - L5 agent patterns (autonomous interpretation)
//   - L4 pipeline patterns (sequential composition)
package narrative

import (
	"context"
	"fmt"
	"sort"
	"strings"
	"sync"
	"time"
)

// --- Types ---

// Episode is a discrete event in the system's history.
type Episode struct {
	Name      string    `json:"name"`
	Domain    string    `json:"domain"`
	Detail    string    `json:"detail"`
	Outcome   string    `json:"outcome"`
	Values    []string  `json:"values"`
	Timestamp time.Time `json:"timestamp"`
}

// HistorySource is an interface for retrieving episodes from a system's past.
type HistorySource interface {
	Episodes(ctx context.Context) ([]Episode, error)
	Name() string
}

// Theme is a recurring pattern identified across episodes.
type Theme struct {
	Name       string   `json:"name"`
	Episodes   []string `json:"episodes"`
	Frequency  int      `json:"frequency"`
	Sentiment  string   `json:"sentiment"`
}

// Arc represents a narrative arc — a coherent sequence of episodes
// that tells a story about the system's evolution.
type Arc struct {
	Title       string    `json:"title"`
	Description string    `json:"description"`
	Episodes    []string  `json:"episodes"`
	Themes      []string  `json:"themes"`
	Moral       string    `json:"moral"`
	Coherence   float64   `json:"coherence"`
	StartTime   time.Time `json:"start_time"`
	EndTime     time.Time `json:"end_time"`
}

// Chronicle captures a full narrative synthesis.
type Chronicle struct {
	Episodes     []Episode `json:"episodes"`
	Themes       []Theme   `json:"themes"`
	Arcs         []Arc     `json:"arcs"`
	Summary      string    `json:"summary"`
	ChronicledAt time.Time `json:"chronicled_at"`
}

// Status reports narrative engine state.
type Status struct {
	Sources          int `json:"sources"`
	TotalChronicles  int `json:"total_chronicles"`
	TotalThemes      int `json:"total_themes"`
	TotalArcs        int `json:"total_arcs"`
}

// Event represents a narrative lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Option configures a Narrative engine.
type Option func(*Narrative)

// WithMinFrequency sets the minimum episode frequency for a theme to be extracted.
func WithMinFrequency(n int) Option {
	return func(nar *Narrative) {
		if n > 0 {
			nar.minFrequency = n
		}
	}
}

// WithMaxArcs caps the arcs per chronicle.
func WithMaxArcs(n int) Option {
	return func(nar *Narrative) {
		if n > 0 {
			nar.maxArcs = n
		}
	}
}

// WithMinCoherence sets the minimum coherence for an arc to be included.
func WithMinCoherence(c float64) Option {
	return func(nar *Narrative) {
		if c >= 0 && c <= 1 {
			nar.minCoherence = c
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

// --- Narrative ---

// Narrative weaves a system's history into explainable stories,
// extracting themes and constructing arcs for accountability.
type Narrative struct {
	mu           sync.RWMutex
	sources      map[string]HistorySource
	chronicles   []Chronicle
	minFrequency int
	maxArcs      int
	minCoherence float64
	events       *eventBus
}

// New creates a Narrative engine with the given options.
func New(opts ...Option) *Narrative {
	n := &Narrative{
		sources:      make(map[string]HistorySource),
		minFrequency: 2,
		maxArcs:      10,
		minCoherence: 0.3,
		events:       newEventBus(),
	}
	for _, opt := range opts {
		opt(n)
	}
	return n
}

// AddSource registers a history source for chronicling.
func (n *Narrative) AddSource(src HistorySource) error {
	if src == nil {
		return fmt.Errorf("source must not be nil")
	}
	name := src.Name()
	if name == "" {
		return fmt.Errorf("source name must not be empty")
	}

	n.mu.Lock()
	n.sources[name] = src
	n.mu.Unlock()

	n.events.emit(Event{Type: "source:added", Message: name})
	return nil
}

// RemoveSource removes a history source by name.
func (n *Narrative) RemoveSource(name string) bool {
	n.mu.Lock()
	_, ok := n.sources[name]
	if ok {
		delete(n.sources, name)
	}
	n.mu.Unlock()

	if ok {
		n.events.emit(Event{Type: "source:removed", Message: name})
	}
	return ok
}

// Chronicle runs a full narrative synthesis: gather episodes, extract
// themes, construct arcs, and compose a summary.
func (n *Narrative) Chronicle(ctx context.Context) (*Chronicle, error) {
	select {
	case <-ctx.Done():
		return nil, fmt.Errorf("chronicle cancelled: %w", ctx.Err())
	default:
	}

	n.mu.RLock()
	srcs := make(map[string]HistorySource, len(n.sources))
	for k, v := range n.sources {
		srcs[k] = v
	}
	n.mu.RUnlock()

	if len(srcs) == 0 {
		return nil, fmt.Errorf("no sources registered")
	}

	n.events.emit(Event{Type: "chronicle:started", Message: fmt.Sprintf("%d sources", len(srcs))})

	// Fetch episodes concurrently.
	type result struct {
		name     string
		episodes []Episode
		err      error
	}

	ch := make(chan result, len(srcs))
	for name, src := range srcs {
		go func(nm string, s HistorySource) {
			episodes, err := s.Episodes(ctx)
			ch <- result{name: nm, episodes: episodes, err: err}
		}(name, src)
	}

	var allEpisodes []Episode
	var errs []string
	for range srcs {
		r := <-ch
		if r.err != nil {
			errs = append(errs, fmt.Sprintf("%s: %s", r.name, r.err))
			continue
		}
		allEpisodes = append(allEpisodes, r.episodes...)
	}

	if len(allEpisodes) == 0 && len(errs) > 0 {
		return nil, fmt.Errorf("all sources failed: %w", fmt.Errorf("%s", strings.Join(errs, "; ")))
	}

	// Sort episodes chronologically.
	sort.Slice(allEpisodes, func(i, j int) bool {
		return allEpisodes[i].Timestamp.Before(allEpisodes[j].Timestamp)
	})

	themes := n.extractThemes(allEpisodes)
	arcs := n.constructArcs(allEpisodes, themes)
	summary := n.composeSummary(allEpisodes, themes, arcs)

	chronicle := Chronicle{
		Episodes:     allEpisodes,
		Themes:       themes,
		Arcs:         arcs,
		Summary:      summary,
		ChronicledAt: time.Now(),
	}

	n.mu.Lock()
	n.chronicles = append(n.chronicles, chronicle)
	n.mu.Unlock()

	n.events.emit(Event{
		Type:    "chronicle:completed",
		Message: fmt.Sprintf("%d episodes, %d themes, %d arcs", len(allEpisodes), len(themes), len(arcs)),
	})

	return &chronicle, nil
}

// extractThemes identifies recurring value patterns across episodes.
func (n *Narrative) extractThemes(episodes []Episode) []Theme {
	// Count value occurrences and track which episodes reference them.
	type valueInfo struct {
		episodes []string
		positive int
		negative int
	}
	valueMap := make(map[string]*valueInfo)

	for _, ep := range episodes {
		for _, v := range ep.Values {
			info, ok := valueMap[v]
			if !ok {
				info = &valueInfo{}
				valueMap[v] = info
			}
			info.episodes = append(info.episodes, ep.Name)
			if ep.Outcome == "positive" || ep.Outcome == "success" {
				info.positive++
			} else if ep.Outcome == "negative" || ep.Outcome == "failure" {
				info.negative++
			}
		}
	}

	var themes []Theme
	for value, info := range valueMap {
		if len(info.episodes) < n.minFrequency {
			continue
		}

		sentiment := "neutral"
		if info.positive > info.negative {
			sentiment = "positive"
		} else if info.negative > info.positive {
			sentiment = "negative"
		}

		themes = append(themes, Theme{
			Name:      value,
			Episodes:  info.episodes,
			Frequency: len(info.episodes),
			Sentiment: sentiment,
		})

		n.events.emit(Event{Type: "theme:extracted", Message: value})
	}

	sort.Slice(themes, func(i, j int) bool {
		return themes[i].Frequency > themes[j].Frequency
	})

	return themes
}

// constructArcs groups episodes by domain into narrative arcs.
func (n *Narrative) constructArcs(episodes []Episode, themes []Theme) []Arc {
	// Build theme lookup.
	themesByEpisode := make(map[string][]string)
	for _, th := range themes {
		for _, ep := range th.Episodes {
			themesByEpisode[ep] = append(themesByEpisode[ep], th.Name)
		}
	}

	// Group episodes by domain.
	domainEpisodes := make(map[string][]Episode)
	for _, ep := range episodes {
		domainEpisodes[ep.Domain] = append(domainEpisodes[ep.Domain], ep)
	}

	var arcs []Arc
	for domain, eps := range domainEpisodes {
		if len(arcs) >= n.maxArcs {
			break
		}

		epNames := make([]string, len(eps))
		themeSet := make(map[string]bool)
		var startTime, endTime time.Time
		positiveCount := 0

		for i, ep := range eps {
			epNames[i] = ep.Name
			for _, th := range themesByEpisode[ep.Name] {
				themeSet[th] = true
			}
			if i == 0 || ep.Timestamp.Before(startTime) {
				startTime = ep.Timestamp
			}
			if i == 0 || ep.Timestamp.After(endTime) {
				endTime = ep.Timestamp
			}
			if ep.Outcome == "positive" || ep.Outcome == "success" {
				positiveCount++
			}
		}

		arcThemes := make([]string, 0, len(themeSet))
		for th := range themeSet {
			arcThemes = append(arcThemes, th)
		}
		sort.Strings(arcThemes)

		// Coherence: how consistent are the outcomes within this domain.
		coherence := 0.5
		if len(eps) > 0 {
			ratio := float64(positiveCount) / float64(len(eps))
			// High coherence if outcomes are consistently positive or negative.
			coherence = 2.0 * abs(ratio-0.5)
		}

		if coherence < n.minCoherence {
			continue
		}

		moral := fmt.Sprintf("The %s domain evolved through %d episodes", domain, len(eps))
		if positiveCount > len(eps)/2 {
			moral = fmt.Sprintf("The %s domain shows a pattern of positive outcomes across %d episodes", domain, len(eps))
		} else if positiveCount < len(eps)/2 {
			moral = fmt.Sprintf("The %s domain reveals recurring challenges across %d episodes", domain, len(eps))
		}

		arcs = append(arcs, Arc{
			Title:       fmt.Sprintf("The %s story", domain),
			Description: fmt.Sprintf("Narrative arc covering %d episodes in the %s domain", len(eps), domain),
			Episodes:    epNames,
			Themes:      arcThemes,
			Moral:       moral,
			Coherence:   coherence,
			StartTime:   startTime,
			EndTime:     endTime,
		})

		n.events.emit(Event{Type: "arc:constructed", Message: domain})
	}

	sort.Slice(arcs, func(i, j int) bool {
		return arcs[i].Coherence > arcs[j].Coherence
	})

	return arcs
}

// composeSummary builds a textual summary of the chronicle.
func (n *Narrative) composeSummary(episodes []Episode, themes []Theme, arcs []Arc) string {
	if len(episodes) == 0 {
		return "No episodes recorded."
	}

	var parts []string

	parts = append(parts, fmt.Sprintf("Chronicle of %d episodes", len(episodes)))

	if len(themes) > 0 {
		themeNames := make([]string, 0, len(themes))
		for _, th := range themes {
			themeNames = append(themeNames, th.Name)
		}
		if len(themeNames) > 3 {
			themeNames = themeNames[:3]
			themeNames = append(themeNames, fmt.Sprintf("and %d more", len(themes)-3))
		}
		parts = append(parts, fmt.Sprintf("with themes: %s", strings.Join(themeNames, ", ")))
	}

	if len(arcs) > 0 {
		parts = append(parts, fmt.Sprintf("across %d narrative arcs", len(arcs)))
	}

	return strings.Join(parts, " ") + "."
}

// Chronicles returns all chronicle results.
func (n *Narrative) Chronicles() []Chronicle {
	n.mu.RLock()
	defer n.mu.RUnlock()
	result := make([]Chronicle, len(n.chronicles))
	copy(result, n.chronicles)
	return result
}

// Status returns the narrative engine's current status.
func (n *Narrative) Status() Status {
	n.mu.RLock()
	defer n.mu.RUnlock()

	totalThemes := 0
	totalArcs := 0
	for _, c := range n.chronicles {
		totalThemes += len(c.Themes)
		totalArcs += len(c.Arcs)
	}

	return Status{
		Sources:         len(n.sources),
		TotalChronicles: len(n.chronicles),
		TotalThemes:     totalThemes,
		TotalArcs:       totalArcs,
	}
}

// On subscribes to narrative events. Returns an unsubscribe function.
func (n *Narrative) On(fn func(Event)) func() {
	return n.events.subscribe(fn)
}

func abs(f float64) float64 {
	if f < 0 {
		return -f
	}
	return f
}
