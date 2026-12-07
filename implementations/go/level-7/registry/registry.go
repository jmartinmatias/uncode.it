// Package registry provides a semantic primitive marketplace — the Level 7
// ecosystem primitive that stores locked primitives with composition graphs
// and metadata, supports semantic search, lineage tracking, and breaking
// change detection.
//
// Composes from:
//   - L5 web-service patterns (registry API surface)
//   - L4 data-pipeline patterns (indexing)
//   - L3 store patterns (catalog)
//   - L3 cache patterns (search caching)
//   - L2 matcher patterns (semantic matching)
package registry

import (
	"fmt"
	"sort"
	"strings"
	"sync"
	"time"
	"unicode"
)

// --- Types ---

// PrimitiveMetadata describes a registered primitive.
type PrimitiveMetadata struct {
	Name         string   `json:"name"`
	Level        int      `json:"level"`
	Lang         string   `json:"lang"`
	Version      int      `json:"version"`
	ComposesFrom []string `json:"composes_from"`
	Tags         []string `json:"tags"`
	Description  string   `json:"description"`
	Code         string   `json:"code,omitempty"`
	Score        float64  `json:"score,omitempty"`
	LockedAt     int64    `json:"locked_at,omitempty"`
}

// Entry is a stored primitive with its dependents and status.
type Entry struct {
	Primitive  PrimitiveMetadata `json:"primitive"`
	Dependents []string          `json:"dependents"`
	Deprecated bool              `json:"deprecated"`
}

// BreakingChange describes a detected breaking change.
type BreakingChange struct {
	Primitive string `json:"primitive"`
	Dependent string `json:"dependent"`
	Reason    string `json:"reason"`
}

// Status reports registry state.
type Status struct {
	TotalPrimitives   int `json:"total_primitives"`
	TotalDependencies int `json:"total_dependencies"`
	Deprecated        int `json:"deprecated"`
}

// Event represents a registry lifecycle event.
type Event struct {
	Type    string    `json:"type"`
	Message string    `json:"message"`
	Time    time.Time `json:"time"`
}

// Config configures the registry.
type Config struct {
	MaxResults int // default 10
}

// --- Event Bus (inline L4 pattern) ---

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

// --- Helpers ---

func entryKey(name, lang string) string {
	return lang + ":" + name
}

// tokenize gives the words of a text, in lower case: runs of letters and digits (with the marks
// that belong to a letter, such as an accent written apart), cut at every other character.
// (6 Dec 2026: Go cut at the space character and - _ , . : ; only, Python and TypeScript at any
// white space and those, so "email" was not a word of "(email, url)" nor "key" of "Key/value", and
// the three disagreed on a description with a newline or a tab in it.)
func tokenize(text string) []string {
	return strings.FieldsFunc(strings.ToLower(text), func(r rune) bool {
		return !unicode.IsLetter(r) && !unicode.IsMark(r) && !unicode.IsNumber(r)
	})
}

const prefix = 5

// firstFive gives the first five characters of a word of five or more (runes, not bytes).
func firstFive(word string) (string, bool) {
	n := 0
	for i := range word {
		if n == prefix {
			return word[:i], true
		}
		n++
	}
	return word, n == prefix
}

// matches: a query word matches an entry word when they are equal, or when their first five
// characters are the same (7 Dec 2026: "approve" finds "approval", "valid" finds "validator"). A
// word of fewer than five characters matches whole words only ("id" does not match "identity").
// Until 7 Dec 2026: equal words only.
func matches(a, b string) bool {
	if a == b {
		return true
	}
	fa, oka := firstFive(a)
	fb, okb := firstFive(b)
	return oka && okb && fa == fb
}

func hits(words []string, token string) bool {
	for _, w := range words {
		if matches(token, w) {
			return true
		}
	}
	return false
}

func distinct(words []string) []string {
	seen := map[string]bool{}
	out := []string{}
	for _, w := range words {
		if !seen[w] {
			seen[w] = true
			out = append(out, w)
		}
	}
	return out
}

// scoresOf gives the score of each live entry, in the order given: the sum, over the distinct
// query words that match one of its words, of the word's weight, twice when the word matches a
// word of its name. The weight of a word is the number of live entries divided by the number of
// live entries it matches (whole division), so a rare word weighs more and a word that matches
// nothing weighs nothing. (Until 7 Dec 2026 the score was the number of query words among the
// entry's words: "that" weighed as much as "crash", and a name as much as a word of a description.)
func scoresOf(tokens []string, live []*Entry) []int {
	words := make([][]string, len(live))
	nameWords := make([][]string, len(live))
	for i, e := range live {
		parts := []string{e.Primitive.Name, e.Primitive.Description}
		parts = append(parts, e.Primitive.Tags...)
		parts = append(parts, e.Primitive.ComposesFrom...)
		words[i] = distinct(tokenize(strings.Join(parts, " ")))
		nameWords[i] = tokenize(e.Primitive.Name)
	}
	scores := make([]int, len(live))
	for _, token := range distinct(tokens) {
		hit := []int{}
		for i := range live {
			if hits(words[i], token) {
				hit = append(hit, i)
			}
		}
		if len(hit) == 0 {
			continue
		}
		weight := len(live) / len(hit)
		for _, i := range hit {
			if hits(nameWords[i], token) {
				scores[i] += 2 * weight
			} else {
				scores[i] += weight
			}
		}
	}
	return scores
}

// --- Registry ---

// Registry is the semantic primitive marketplace.
type Registry struct {
	mu          sync.RWMutex
	config      Config
	catalog     map[string]*Entry
	order       []string // the keys in the order they were first published
	searchCache map[string][]*Entry
	events      *eventBus
}

// New creates a Registry with the given configuration.
func New(cfg Config) *Registry {
	if cfg.MaxResults == 0 {
		cfg.MaxResults = 10
	}
	return &Registry{
		config:      cfg,
		catalog:     make(map[string]*Entry),
		searchCache: make(map[string][]*Entry),
		events:      newEventBus(),
	}
}

// The rules proved in Lean (Level7.lean, `registry_*`). Until 29 Nov 2026: a name with ":" or a
// level outside the allowed range got in; a primitive was a dependent only of the entries already published,
// and republishing an entry lost its dependents; Resolve with a language gave deprecated entries;
// the catalog was a map, so ties in a search and the entry Resolve found were in no set order; and
// the registry handed out its own entries, so a caller could change the catalog.

// entries gives the catalog in order. The lock must be held.
func (r *Registry) entries() []*Entry {
	out := make([]*Entry, 0, len(r.order))
	for _, k := range r.order {
		out = append(out, r.catalog[k])
	}
	return out
}

// dependentsOf gives the live entries that compose from name, in order, each once. The lock must be held.
func (r *Registry) dependentsOf(name string) []string {
	out := []string{}
	seen := map[string]bool{}
	for _, e := range r.entries() {
		if e.Deprecated || seen[e.Primitive.Name] {
			continue
		}
		for _, d := range e.Primitive.ComposesFrom {
			if d == name {
				seen[e.Primitive.Name] = true
				out = append(out, e.Primitive.Name)
				break
			}
		}
	}
	return out
}

// copyOf gives a copy of an entry that the catalog does not share. The lock must be held.
func (r *Registry) copyOf(e *Entry) *Entry {
	c := *e
	c.Primitive.ComposesFrom = append([]string(nil), e.Primitive.ComposesFrom...)
	c.Primitive.Tags = append([]string(nil), e.Primitive.Tags...)
	c.Dependents = r.dependentsOf(e.Primitive.Name)
	return &c
}

// Publish registers a primitive in the catalog.
func (r *Registry) Publish(meta PrimitiveMetadata) (*Entry, error) {
	if meta.Name == "" {
		return nil, fmt.Errorf("primitive name must not be empty")
	}
	if strings.Contains(meta.Name, ":") {
		return nil, fmt.Errorf("primitive name must not contain \":\"")
	}
	if meta.Level < 0 || meta.Level > 10 {
		return nil, fmt.Errorf("primitive level must be 0-10, got %d", meta.Level)
	}
	if meta.Lang == "" {
		return nil, fmt.Errorf("primitive lang must not be empty")
	}
	if meta.LockedAt == 0 {
		meta.LockedAt = time.Now().UnixMilli()
	}
	meta.ComposesFrom = append([]string(nil), meta.ComposesFrom...)
	meta.Tags = append([]string(nil), meta.Tags...)

	key := entryKey(meta.Name, meta.Lang)
	r.mu.Lock()
	if _, ok := r.catalog[key]; !ok {
		r.order = append(r.order, key)
	}
	r.catalog[key] = &Entry{Primitive: meta, Dependents: []string{}}
	r.searchCache = make(map[string][]*Entry) // invalidate
	out := r.copyOf(r.catalog[key])
	r.mu.Unlock()

	r.events.emit(Event{Type: "primitive:published", Message: meta.Name})
	return out, nil
}

// Find performs semantic search across the catalog: live entries, by how many of the query's
// words match, best first (ties in catalog order), at most MaxResults.
func (r *Registry) Find(query string) []*Entry {
	if len(query) > 1000 {
		query = query[:1000]
	}
	r.mu.Lock()
	defer r.mu.Unlock()

	if cached, ok := r.searchCache[query]; ok {
		r.events.emit(Event{Type: "search:hit", Message: query})
		out := make([]*Entry, len(cached))
		for i, e := range cached {
			out[i] = r.copyOf(e)
		}
		return out
	}

	type scored struct {
		entry *Entry
		score int
	}
	live := []*Entry{}
	for _, entry := range r.entries() {
		if !entry.Deprecated {
			live = append(live, entry)
		}
	}
	var results []scored
	for i, s := range scoresOf(tokenize(query), live) {
		if s > 0 {
			results = append(results, scored{live[i], s})
		}
	}
	sort.SliceStable(results, func(i, j int) bool { return results[i].score > results[j].score })
	if len(results) > r.config.MaxResults {
		results = results[:r.config.MaxResults]
	}
	found := make([]*Entry, len(results))
	out := make([]*Entry, len(results))
	for i := range results {
		found[i] = results[i].entry
		out[i] = r.copyOf(results[i].entry)
	}
	if len(r.searchCache) >= 1000 {
		r.searchCache = make(map[string][]*Entry)
	}
	r.searchCache[query] = found

	if len(out) > 0 {
		r.events.emit(Event{Type: "search:hit", Message: query})
	} else {
		r.events.emit(Event{Type: "search:miss", Message: query})
	}
	return out
}

// Resolve finds a live primitive by name, in that language when one is given ("" for any).
func (r *Registry) Resolve(name, lang string) *Entry {
	r.mu.RLock()
	defer r.mu.RUnlock()
	for _, e := range r.entries() {
		if e.Primitive.Name == name && !e.Deprecated && (lang == "" || e.Primitive.Lang == lang) {
			return r.copyOf(e)
		}
	}
	return nil
}

// Dependents returns the live primitives that compose from the named primitive.
func (r *Registry) Dependents(name string) []string {
	r.mu.RLock()
	defer r.mu.RUnlock()
	return r.dependentsOf(name)
}

// CheckBreaking gives one change for each dependent of name, when republishing it with
// newComposesFrom would remove something it composes from.
func (r *Registry) CheckBreaking(name string, newComposesFrom []string) []BreakingChange {
	newSet := make(map[string]bool, len(newComposesFrom))
	for _, c := range newComposesFrom {
		newSet[c] = true
	}
	r.mu.RLock()
	var removed []string
	seen := map[string]bool{}
	for _, e := range r.entries() {
		if e.Primitive.Name != name {
			continue
		}
		for _, c := range e.Primitive.ComposesFrom {
			if !newSet[c] && !seen[c] {
				seen[c] = true
				removed = append(removed, c)
			}
		}
	}
	var changes []BreakingChange
	if len(removed) > 0 {
		for _, dep := range r.dependentsOf(name) {
			changes = append(changes, BreakingChange{Primitive: name, Dependent: dep, Reason: "Removed: " + strings.Join(removed, ", ")})
		}
	}
	r.mu.RUnlock()
	if len(changes) > 0 {
		r.events.emit(Event{Type: "breaking:detected", Message: name})
	}
	return changes
}

// Deprecate marks a primitive as deprecated.
func (r *Registry) Deprecate(name string) bool {
	r.mu.Lock()
	found := false
	for _, entry := range r.catalog {
		if entry.Primitive.Name == name {
			entry.Deprecated = true
			found = true
		}
	}
	if found {
		r.searchCache = make(map[string][]*Entry)
	}
	r.mu.Unlock()
	if found {
		r.events.emit(Event{Type: "primitive:deprecated", Message: name})
	}
	return found
}

// List gives every live entry, in catalog order (added 29 Nov 2026).
func (r *Registry) List() []*Entry {
	r.mu.RLock()
	defer r.mu.RUnlock()
	out := []*Entry{}
	for _, e := range r.entries() {
		if !e.Deprecated {
			out = append(out, r.copyOf(e))
		}
	}
	return out
}

// Status returns all entries, the deprecated ones, and the dependencies of the live ones (each
// once per entry).
func (r *Registry) Status() Status {
	r.mu.RLock()
	defer r.mu.RUnlock()
	var totalDeps, deprecated int
	for _, e := range r.entries() {
		if e.Deprecated {
			deprecated++
			continue
		}
		seen := map[string]bool{}
		for _, d := range e.Primitive.ComposesFrom {
			if !seen[d] {
				seen[d] = true
				totalDeps++
			}
		}
	}
	return Status{TotalPrimitives: len(r.catalog), TotalDependencies: totalDeps, Deprecated: deprecated}
}

// On subscribes to registry events.
func (r *Registry) On(fn func(Event)) func() {
	return r.events.subscribe(fn)
}
