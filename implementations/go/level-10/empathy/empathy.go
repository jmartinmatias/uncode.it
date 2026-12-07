// Package empathy is a model of each user, built from what the user was seen
// to do and from nothing else. The engine observes interactions (queries,
// navigations, errors, feedback), keeps the newest of each user, and from
// those works out a profile (expertise, preferences, goals, frustrations),
// the needs the profile points to, most certain first, and one
// recommendation for each of the most certain needs.
//
// Rewritten on 7 Dec 2026 to the design the three languages share
// (specs/level-10/empathy/SPEC.md). Until then this package held another
// brick under the same name: the viewpoints of several agents, the conflicts
// between them and resolutions. The rules are proved in Lean on a model
// (proofs/lean/Uncode/Level10.lean, empathy_*).
//
// Imports no other brick.
package empathy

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

// The kinds of interaction, the complexities of a query, the sentiments of a
// feedback, and the words a profile is written in.
const (
	KindQuery      = "query"
	KindNavigation = "navigation"
	KindError      = "error"
	KindFeedback   = "feedback"

	Simple   = "simple"
	Moderate = "moderate"
	Complex  = "complex"

	Positive = "positive"
	Neutral  = "neutral"
	Negative = "negative"

	Novice       = "novice"
	Intermediate = "intermediate"
	Advanced     = "advanced"
	Expert       = "expert"

	DefaultProfileThreshold   = 3
	DefaultMaxRecommendations = 10
	DefaultProfileDepth       = 200
)

// Interaction is what a user was seen to do. Kind says which of the fields
// below UserID and Timestamp are read: Content and Complexity for a query;
// From, To and Duration for a navigation; ErrorType, Context and Recovered
// for an error; Sentiment and Content for a feedback.
type Interaction struct {
	Kind       string  `json:"kind"`
	UserID     string  `json:"userId"`
	Timestamp  float64 `json:"timestamp"`
	Content    string  `json:"content,omitempty"`
	Complexity string  `json:"complexity,omitempty"`
	From       string  `json:"from,omitempty"`
	To         string  `json:"to,omitempty"`
	Duration   float64 `json:"duration,omitempty"`
	ErrorType  string  `json:"errorType,omitempty"`
	Context    string  `json:"context,omitempty"`
	Recovered  bool    `json:"recovered,omitempty"`
	Sentiment  string  `json:"sentiment,omitempty"`
}

// UserPreference is a preference read from the interactions. Category is
// "navigation" or "query-complexity".
type UserPreference struct {
	Category      string  `json:"category"`
	Value         string  `json:"value"`
	Confidence    float64 `json:"confidence"`
	ObservedCount int     `json:"observedCount"`
}

// UserGoal is a goal read from the interactions.
type UserGoal struct {
	ID                  string  `json:"id"`
	Description         string  `json:"description"`
	Progress            float64 `json:"progress"`
	RelatedInteractions int     `json:"relatedInteractions"`
}

// UserFrustration is a frustration read from repeated errors or negative
// feedback. Severity is "low", "medium" or "high".
type UserFrustration struct {
	ID          string  `json:"id"`
	Description string  `json:"description"`
	Severity    string  `json:"severity"`
	Occurrences int     `json:"occurrences"`
	LastSeen    float64 `json:"lastSeen"`
}

// UserProfile is the profile of a user: what the kept interactions say and
// nothing more.
type UserProfile struct {
	UserID           string            `json:"userId"`
	Expertise        string            `json:"expertise"`
	Preferences      []UserPreference  `json:"preferences"`
	Goals            []UserGoal        `json:"goals"`
	Frustrations     []UserFrustration `json:"frustrations"`
	InteractionCount int               `json:"interactionCount"`
	FirstSeen        float64           `json:"firstSeen"`
	LastSeen         float64           `json:"lastSeen"`
}

// AnticipatedNeed is a need the profile points to. Kind is "guidance",
// "recovery", "advanced" or "simplification".
type AnticipatedNeed struct {
	Kind       string  `json:"kind"`
	UserID     string  `json:"userId"`
	Area       string  `json:"area"`
	Confidence float64 `json:"confidence"`
	Reason     string  `json:"reason"`
}

// AdaptationRecommendation is one recommendation, made from one need.
// Priority is "low", "medium", "high" or "critical".
type AdaptationRecommendation struct {
	ID          string          `json:"id"`
	UserID      string          `json:"userId"`
	Title       string          `json:"title"`
	Description string          `json:"description"`
	Priority    string          `json:"priority"`
	Need        AnticipatedNeed `json:"need"`
}

// Status counts what the engine holds and has made.
type Status struct {
	UsersTracked             int `json:"usersTracked"`
	TotalInteractions        int `json:"totalInteractions"`
	ProfilesBuilt            int `json:"profilesBuilt"`
	NeedsAnticipated         int `json:"needsAnticipated"`
	RecommendationsGenerated int `json:"recommendationsGenerated"`
}

// Event is what a listener gets. Type is "interaction:observed",
// "profile:updated", "need:anticipated" or "recommendation:generated", and
// the field of that kind is set.
type Event struct {
	Type           string
	Interaction    *Interaction
	Profile        *UserProfile
	Need           *AnticipatedNeed
	Recommendation *AdaptationRecommendation
	Time           time.Time
}

// Errors of Observe, BuildProfile, AnticipateNeeds and GenerateRecommendations.
var (
	ErrEmptyUserID   = errors.New("interaction must have a non-empty user id")
	ErrUnknownKind   = errors.New("interaction kind must be query, navigation, error or feedback")
	ErrBadTimestamp  = errors.New("interaction timestamp must be a finite number")
	ErrBadComplexity = errors.New("query complexity must be simple, moderate or complex")
	ErrBadSentiment  = errors.New("feedback sentiment must be positive, neutral or negative")
	ErrUnknownUser   = errors.New("no interactions observed for user")
	ErrNotEnough     = errors.New("not enough interactions for user")
)

// Option configures an Empathy engine.
type Option func(*Empathy)

// WithProfileThreshold sets the fewest kept interactions a user needs to have
// a profile. A number below 1 is ignored.
func WithProfileThreshold(n int) Option {
	return func(e *Empathy) {
		if n >= 1 {
			e.threshold = n
		}
	}
}

// WithMaxRecommendations sets the most recommendations of one call. A number
// below 1 is ignored.
func WithMaxRecommendations(n int) Option {
	return func(e *Empathy) {
		if n >= 1 {
			e.maxRecs = n
		}
	}
}

// WithProfileDepth sets how many interactions are kept for each user, the
// newest. A number below 1 is ignored.
func WithProfileDepth(n int) Option {
	return func(e *Empathy) {
		if n >= 1 {
			e.depth = n
		}
	}
}

// --- Pure helpers ---

// blank reports whether a text is nothing but spaces, tabs and line ends.
func blank(text string) bool {
	return strings.Trim(text, " \t\n\r") == ""
}

// Refusal says why an interaction cannot be observed, or nil when it can.
func Refusal(i Interaction) error {
	if blank(i.UserID) {
		return ErrEmptyUserID
	}
	switch i.Kind {
	case KindQuery, KindNavigation, KindError, KindFeedback:
	default:
		return fmt.Errorf("%w: %q", ErrUnknownKind, i.Kind)
	}
	if math.IsNaN(i.Timestamp) || math.IsInf(i.Timestamp, 0) {
		return ErrBadTimestamp
	}
	if i.Kind == KindQuery && i.Complexity != Simple && i.Complexity != Moderate && i.Complexity != Complex {
		return fmt.Errorf("%w: %q", ErrBadComplexity, i.Complexity)
	}
	if i.Kind == KindFeedback && i.Sentiment != Positive && i.Sentiment != Neutral && i.Sentiment != Negative {
		return fmt.Errorf("%w: %q", ErrBadSentiment, i.Sentiment)
	}
	return nil
}

type count struct {
	text string
	n    int
}

// tally gives the different texts of a list, in the order they first come,
// each with how often it comes.
func tally(xs []string) []count {
	out := []count{}
	at := map[string]int{}
	for _, x := range xs {
		if k, ok := at[x]; ok {
			out[k].n++
			continue
		}
		at[x] = len(out)
		out = append(out, count{x, 1})
	}
	return out
}

// counts of one user's interactions
type counts struct {
	all, errors, simple, complex int
	navs, queries                int
	complexities, destinations   []string
}

func countsOf(ints []Interaction) counts {
	c := counts{all: len(ints)}
	for _, i := range ints {
		switch i.Kind {
		case KindQuery:
			c.queries++
			c.complexities = append(c.complexities, i.Complexity)
			if i.Complexity == Complex {
				c.complex++
			}
			if i.Complexity == Simple {
				c.simple++
			}
		case KindNavigation:
			c.navs++
			c.destinations = append(c.destinations, i.To)
		case KindError:
			c.errors++
		}
	}
	return c
}

func expertiseOf(c counts) string {
	if c.complex > c.simple && c.errors*10 < c.all {
		return Expert
	}
	if c.complex >= c.simple && c.complex > 0 && c.errors*5 < c.all {
		return Advanced
	}
	if c.errors*5 > c.all*2 {
		return Novice
	}
	return Intermediate
}

// InferExpertise gives the expertise the interactions show. Whole numbers
// only, so that every language draws the line at the same place: errors are
// under a tenth of all when errors * 10 < all. Without a complex query nobody
// is advanced or expert: there is nothing to show it.
func InferExpertise(ints []Interaction) string {
	return expertiseOf(countsOf(ints))
}

// ExtractPreferences: a destination gone to at least twice is a preference;
// so is the complexity asked most often.
func ExtractPreferences(ints []Interaction) []UserPreference {
	c := countsOf(ints)
	prefs := []UserPreference{}
	for _, d := range tally(c.destinations) {
		if d.n >= 2 {
			prefs = append(prefs, UserPreference{"navigation", d.text, float64(d.n) / float64(c.navs), d.n})
		}
	}
	best := count{}
	for _, x := range tally(c.complexities) {
		// the first seen among equals
		if x.n > best.n {
			best = x
		}
	}
	if best.n > 0 {
		prefs = append(prefs, UserPreference{"query-complexity", best.text, float64(best.n) / float64(c.queries), best.n})
	}
	return prefs
}

func atMostFive(n int) float64 {
	if n > 5 {
		n = 5
	}
	return float64(n) / 5
}

// InferGoals: three different destinations make an exploring goal; two
// complex queries make a learning goal.
func InferGoals(ints []Interaction) []UserGoal {
	c := countsOf(ints)
	goals := []UserGoal{}
	dests := tally(c.destinations)
	if len(dests) >= 3 {
		goals = append(goals, UserGoal{
			ID:                  "goal:explore",
			Description:         "Exploring multiple areas: " + dests[0].text + ", " + dests[1].text + ", " + dests[2].text,
			Progress:            atMostFive(len(dests)),
			RelatedInteractions: c.navs,
		})
	}
	if c.complex >= 2 {
		goals = append(goals, UserGoal{
			ID:                  "goal:learn",
			Description:         "Deepening understanding through complex queries",
			Progress:            atMostFive(c.complex),
			RelatedInteractions: c.complex,
		})
	}
	return goals
}

func severity(n, high, medium int) string {
	if n >= high {
		return "high"
	}
	if n >= medium {
		return "medium"
	}
	return "low"
}

// DetectFrustrations: an error type seen at least twice is a frustration; so
// is any negative feedback.
func DetectFrustrations(ints []Interaction) []UserFrustration {
	out := []UserFrustration{}
	types := []string{}
	for _, i := range ints {
		if i.Kind == KindError {
			types = append(types, i.ErrorType)
		}
	}
	for _, t := range tally(types) {
		if t.n < 2 {
			continue
		}
		last := math.Inf(-1)
		for _, i := range ints {
			if i.Kind == KindError && i.ErrorType == t.text && i.Timestamp > last {
				last = i.Timestamp
			}
		}
		out = append(out, UserFrustration{
			ID:          "frustration:error:" + t.text,
			Description: fmt.Sprintf("Repeated %s errors (%d occurrences)", t.text, t.n),
			Severity:    severity(t.n, 4, 3),
			Occurrences: t.n,
			LastSeen:    last,
		})
	}
	n, first, last := 0, "", math.Inf(-1)
	for _, i := range ints {
		if i.Kind == KindFeedback && i.Sentiment == Negative {
			if n == 0 {
				first = i.Content
			}
			n++
			if i.Timestamp > last {
				last = i.Timestamp
			}
		}
	}
	if n >= 1 {
		out = append(out, UserFrustration{
			ID:          "frustration:feedback",
			Description: "Negative feedback: " + first,
			Severity:    severity(n, 3, 2),
			Occurrences: n,
			LastSeen:    last,
		})
	}
	return out
}

// ProfileOf gives the profile of a user from the kept interactions, which
// must not be empty.
func ProfileOf(userID string, ints []Interaction) UserProfile {
	first, last := math.Inf(1), math.Inf(-1)
	for _, i := range ints {
		if i.Timestamp < first {
			first = i.Timestamp
		}
		if i.Timestamp > last {
			last = i.Timestamp
		}
	}
	return UserProfile{
		UserID:           userID,
		Expertise:        InferExpertise(ints),
		Preferences:      ExtractPreferences(ints),
		Goals:            InferGoals(ints),
		Frustrations:     DetectFrustrations(ints),
		InteractionCount: len(ints),
		FirstSeen:        first,
		LastSeen:         last,
	}
}

// NeedsOf gives the needs the interactions point to, most certain first;
// equals in the order they are found.
func NeedsOf(userID string, ints []Interaction) []AnticipatedNeed {
	c := countsOf(ints)
	expertise := expertiseOf(c)
	needs := []AnticipatedNeed{}
	if expertise == Novice {
		needs = append(needs, AnticipatedNeed{"guidance", userID, "general", 0.9,
			"User expertise level is novice, likely needs step-by-step guidance"})
	}
	for _, f := range DetectFrustrations(ints) {
		if f.Severity != "low" {
			conf := 0.7
			if f.Severity == "high" {
				conf = 0.9
			}
			needs = append(needs, AnticipatedNeed{"recovery", userID, f.Description, conf,
				"User frustrated by: " + f.Description})
		}
	}
	if (expertise == Expert || expertise == Advanced) && c.complex >= 2 {
		needs = append(needs, AnticipatedNeed{"advanced", userID, "complex-queries", 0.8,
			"User frequently makes complex queries, may benefit from advanced tools"})
	}
	if expertise == Intermediate && c.simple >= 3 {
		needs = append(needs, AnticipatedNeed{"simplification", userID, "interface", 0.6,
			"User makes many simple queries despite intermediate expertise"})
	}
	sort.SliceStable(needs, func(a, b int) bool { return needs[a].Confidence > needs[b].Confidence })
	return needs
}

// PriorityOf gives the priority of a need of that confidence.
func PriorityOf(confidence float64) string {
	switch {
	case confidence >= 0.9:
		return "critical"
	case confidence >= 0.7:
		return "high"
	case confidence >= 0.5:
		return "medium"
	}
	return "low"
}

var titles = map[string]string{
	"guidance":       "Provide guided onboarding",
	"simplification": "Simplify interface for user",
	"advanced":       "Unlock advanced features",
	"recovery":       "Address user frustration",
}

// --- Empathy ---

type listener struct {
	id uint64
	fn func(Event)
}

// Empathy models users from their interactions. Safe for use from several
// goroutines.
type Empathy struct {
	mu        sync.Mutex
	threshold int
	maxRecs   int
	depth     int
	users     []string // in the order they were first seen
	kept      map[string][]Interaction
	needs     int
	recs      int
	listeners map[string][]listener
	nextID    uint64
}

// New creates an Empathy engine with the given options.
func New(opts ...Option) *Empathy {
	e := &Empathy{
		threshold: DefaultProfileThreshold,
		maxRecs:   DefaultMaxRecommendations,
		depth:     DefaultProfileDepth,
		kept:      map[string][]Interaction{},
		listeners: map[string][]listener{},
	}
	for _, opt := range opts {
		opt(e)
	}
	return e
}

// emit calls the listeners of an event in the order they subscribed. A
// listener that panics does not stop the others. Never called with the lock held.
func (e *Empathy) emit(ev Event) {
	ev.Time = time.Now()
	e.mu.Lock()
	fns := append([]listener(nil), e.listeners[ev.Type]...)
	e.mu.Unlock()
	for _, l := range fns {
		func() {
			defer func() { _ = recover() }()
			l.fn(ev)
		}()
	}
}

// On listens to one kind of event. The function returned stops listening;
// calling it twice does nothing more.
func (e *Empathy) On(event string, fn func(Event)) func() {
	e.mu.Lock()
	e.nextID++
	id := e.nextID
	e.listeners[event] = append(e.listeners[event], listener{id, fn})
	e.mu.Unlock()
	return func() {
		e.mu.Lock()
		defer e.mu.Unlock()
		ls := e.listeners[event]
		for i, l := range ls {
			if l.id == id {
				e.listeners[event] = append(append([]listener(nil), ls[:i]...), ls[i+1:]...)
				return
			}
		}
	}
}

// Observe records one interaction. It refuses one that is not well formed;
// nothing is kept of it.
func (e *Empathy) Observe(i Interaction) error {
	if err := Refusal(i); err != nil {
		return err
	}
	e.mu.Lock()
	list, seen := e.kept[i.UserID]
	if !seen {
		e.users = append(e.users, i.UserID)
	}
	list = append(list, i)
	if len(list) > e.depth {
		list = append([]Interaction(nil), list[len(list)-e.depth:]...)
	}
	e.kept[i.UserID] = list
	var profile *UserProfile
	if len(list) >= e.threshold {
		p := ProfileOf(i.UserID, list)
		profile = &p
	}
	e.mu.Unlock()

	e.emit(Event{Type: "interaction:observed", Interaction: &i})
	if profile != nil {
		e.emit(Event{Type: "profile:updated", Profile: profile})
	}
	return nil
}

// profiled gives a copy of the kept interactions of a user who has a
// profile. Called with the lock held.
func (e *Empathy) profiled(userID string) ([]Interaction, error) {
	list := e.kept[userID]
	if len(list) == 0 {
		return nil, fmt.Errorf("%w %q", ErrUnknownUser, userID)
	}
	if len(list) < e.threshold {
		return nil, fmt.Errorf("%w %q (need %d, have %d)", ErrNotEnough, userID, e.threshold, len(list))
	}
	return append([]Interaction(nil), list...), nil
}

// BuildProfile gives the profile of a user. It fails for a user never seen
// and for one with fewer kept interactions than the threshold.
func (e *Empathy) BuildProfile(userID string) (UserProfile, error) {
	e.mu.Lock()
	list, err := e.profiled(userID)
	e.mu.Unlock()
	if err != nil {
		return UserProfile{}, err
	}
	return ProfileOf(userID, list), nil
}

// Profile gives the profile of a user, and false when the user has none.
func (e *Empathy) Profile(userID string) (UserProfile, bool) {
	p, err := e.BuildProfile(userID)
	return p, err == nil
}

// AnticipateNeeds gives the needs of a user, most certain first. It fails
// when the user has no profile.
func (e *Empathy) AnticipateNeeds(userID string) ([]AnticipatedNeed, error) {
	e.mu.Lock()
	list, err := e.profiled(userID)
	if err != nil {
		e.mu.Unlock()
		return nil, err
	}
	needs := NeedsOf(userID, list)
	e.needs += len(needs)
	e.mu.Unlock()
	for k := range needs {
		n := needs[k]
		e.emit(Event{Type: "need:anticipated", Need: &n})
	}
	return needs, nil
}

// GenerateRecommendations gives one recommendation for each of the most
// certain needs. It fails when the user has no profile.
func (e *Empathy) GenerateRecommendations(userID string) ([]AdaptationRecommendation, error) {
	needs, err := e.AnticipateNeeds(userID)
	if err != nil {
		return nil, err
	}
	e.mu.Lock()
	if len(needs) > e.maxRecs {
		needs = needs[:e.maxRecs]
	}
	recs := make([]AdaptationRecommendation, 0, len(needs))
	for _, n := range needs {
		e.recs++
		recs = append(recs, AdaptationRecommendation{
			ID:          fmt.Sprintf("rec-%d", e.recs),
			UserID:      userID,
			Title:       titles[n.Kind],
			Description: n.Reason,
			Priority:    PriorityOf(n.Confidence),
			Need:        n,
		})
	}
	e.mu.Unlock()
	for k := range recs {
		r := recs[k]
		e.emit(Event{Type: "recommendation:generated", Recommendation: &r})
	}
	return recs, nil
}

// Interactions gives the kept interactions of a user, oldest first. A new
// slice each call.
func (e *Empathy) Interactions(userID string) []Interaction {
	e.mu.Lock()
	defer e.mu.Unlock()
	return append([]Interaction{}, e.kept[userID]...)
}

// Profiles gives every profile, the user seen last first; users seen last at
// the same time stay in the order they were first seen.
func (e *Empathy) Profiles() []UserProfile {
	e.mu.Lock()
	out := []UserProfile{}
	for _, u := range e.users {
		if list := e.kept[u]; len(list) >= e.threshold {
			out = append(out, ProfileOf(u, list))
		}
	}
	e.mu.Unlock()
	sort.SliceStable(out, func(a, b int) bool { return out[a].LastSeen > out[b].LastSeen })
	return out
}

// Status counts the users, the kept interactions, the profiles, and the
// needs and recommendations given so far.
func (e *Empathy) Status() Status {
	e.mu.Lock()
	defer e.mu.Unlock()
	s := Status{UsersTracked: len(e.users), NeedsAnticipated: e.needs, RecommendationsGenerated: e.recs}
	for _, list := range e.kept {
		s.TotalInteractions += len(list)
		if len(list) >= e.threshold {
			s.ProfilesBuilt++
		}
	}
	return s
}

// Destroy forgets the users, their interactions, the counts and the
// listeners. The engine can be used again.
func (e *Empathy) Destroy() {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.users = nil
	e.kept = map[string][]Interaction{}
	e.needs = 0
	e.recs = 0
	e.listeners = map[string][]listener{}
}
