package empathy

// Rewritten 7 Dec 2026 with the package: the 23 tests before were of another
// brick (the viewpoints of several agents and the conflicts between them).
// These follow the design the three languages share and the rules proved in
// Lean on a model (Level10.lean, empathy_*).

import (
	"errors"
	"fmt"
	"math"
	"math/rand"
	"reflect"
	"sort"
	"strings"
	"sync"
	"testing"
)

var clock float64 = 1000

func tick() float64 { clock++; return clock }

func q(user, complexity string) Interaction {
	return Interaction{Kind: KindQuery, UserID: user, Timestamp: tick(), Content: "query", Complexity: complexity}
}

func nav(user, to string) Interaction {
	return Interaction{Kind: KindNavigation, UserID: user, Timestamp: tick(), From: "/", To: to, Duration: 500}
}

func fail(user, errorType string) Interaction {
	return Interaction{Kind: KindError, UserID: user, Timestamp: tick(), ErrorType: errorType, Context: "ctx"}
}

func fb(user, sentiment, content string) Interaction {
	return Interaction{Kind: KindFeedback, UserID: user, Timestamp: tick(), Sentiment: sentiment, Content: content}
}

func at(i Interaction, ts float64) Interaction { i.Timestamp = ts; return i }

func times(i Interaction, n int) []Interaction {
	out := make([]Interaction, n)
	for k := range out {
		out[k] = i
	}
	return out
}

func feed(t *testing.T, e *Empathy, ints ...Interaction) {
	t.Helper()
	for _, i := range ints {
		if err := e.Observe(i); err != nil {
			t.Fatalf("Observe(%+v): %v", i, err)
		}
	}
}

// troubled is a medium frustration (three of one error) and a high one
// (three negative feedbacks).
func troubled(user string) []Interaction {
	return []Interaction{fail(user, "crash"), fail(user, "crash"), fail(user, "crash"),
		fb(user, Negative, "bad"), fb(user, Negative, "worse"), fb(user, Negative, "worst")}
}

func mustProfile(t *testing.T, e *Empathy, user string) UserProfile {
	t.Helper()
	p, err := e.BuildProfile(user)
	if err != nil {
		t.Fatalf("BuildProfile(%q): %v", user, err)
	}
	return p
}

// --- Creation and observation ---

func TestNewIsEmpty(t *testing.T) {
	e := New()
	if s := e.Status(); s != (Status{}) {
		t.Fatalf("status of a new engine = %+v", s)
	}
	if ps := e.Profiles(); ps == nil || len(ps) != 0 {
		t.Fatalf("profiles of a new engine = %#v", ps)
	}
	if got := e.Interactions("nobody"); got == nil || len(got) != 0 {
		t.Fatalf("interactions of a user never seen = %#v", got)
	}
}

func TestObserveKeepsByUser(t *testing.T) {
	e := New()
	feed(t, e, q("ana", Simple), nav("ana", "/docs"), q("ben", Moderate))
	if len(e.Interactions("ana")) != 2 || len(e.Interactions("ben")) != 1 {
		t.Fatalf("kept %d and %d", len(e.Interactions("ana")), len(e.Interactions("ben")))
	}
	if s := e.Status(); s.UsersTracked != 2 || s.TotalInteractions != 3 {
		t.Fatalf("status = %+v", s)
	}
}

func TestObserveRefusesWhatIsNotWellFormed(t *testing.T) {
	cases := []struct {
		name string
		i    Interaction
		want error
	}{
		{"empty user", Interaction{Kind: KindQuery, Complexity: Simple}, ErrEmptyUserID},
		{"blank user", Interaction{Kind: KindQuery, UserID: " \t\n", Complexity: Simple}, ErrEmptyUserID},
		{"no kind", Interaction{UserID: "ana"}, ErrUnknownKind},
		{"unknown kind", Interaction{Kind: "search", UserID: "ana"}, ErrUnknownKind},
		{"unknown complexity", Interaction{Kind: KindQuery, UserID: "ana", Complexity: "hard"}, ErrBadComplexity},
		{"no complexity", Interaction{Kind: KindQuery, UserID: "ana"}, ErrBadComplexity},
		{"unknown sentiment", Interaction{Kind: KindFeedback, UserID: "ana", Sentiment: "angry"}, ErrBadSentiment},
		{"time not a number", Interaction{Kind: KindError, UserID: "ana", Timestamp: math.NaN()}, ErrBadTimestamp},
		{"time without end", Interaction{Kind: KindError, UserID: "ana", Timestamp: math.Inf(-1)}, ErrBadTimestamp},
	}
	for _, c := range cases {
		e := New(WithProfileThreshold(1))
		heard := 0
		e.On("interaction:observed", func(Event) { heard++ })
		if err := e.Observe(c.i); !errors.Is(err, c.want) {
			t.Errorf("%s: err = %v, want %v", c.name, err, c.want)
		}
		if s := e.Status(); s != (Status{}) || heard != 0 {
			t.Errorf("%s: something was kept or emitted: %+v, %d events", c.name, s, heard)
		}
	}
}

func TestDepthKeepsTheNewest(t *testing.T) {
	e := New(WithProfileDepth(3), WithProfileThreshold(1))
	for k := 0; k < 5; k++ {
		i := q("ana", Simple)
		i.Content = fmt.Sprintf("q%d", k)
		feed(t, e, i)
	}
	feed(t, e, q("ben", Simple))
	got := []string{}
	for _, i := range e.Interactions("ana") {
		got = append(got, i.Content)
	}
	if strings.Join(got, ",") != "q2,q3,q4" {
		t.Fatalf("kept %v", got)
	}
	if p := mustProfile(t, e, "ana"); p.InteractionCount != 3 {
		t.Fatalf("the profile counts %d", p.InteractionCount)
	}
	if len(e.Interactions("ben")) != 1 {
		t.Fatal("the depth is for each user")
	}
}

func TestInteractionsIsACopy(t *testing.T) {
	e := New()
	feed(t, e, q("ana", Complex))
	got := e.Interactions("ana")
	got[0].Complexity = Simple
	if e.Interactions("ana")[0].Complexity != Complex {
		t.Fatal("changing what Interactions gave changed what is kept")
	}
}

// --- Profile ---

func TestNoProfileBelowTheThreshold(t *testing.T) {
	e := New(WithProfileThreshold(5))
	feed(t, e, times(q("ana", Moderate), 4)...)
	if _, ok := e.Profile("ana"); ok {
		t.Fatal("a profile below the threshold")
	}
	if _, err := e.BuildProfile("ana"); !errors.Is(err, ErrNotEnough) {
		t.Fatalf("BuildProfile err = %v", err)
	}
	if _, err := e.AnticipateNeeds("ana"); !errors.Is(err, ErrNotEnough) {
		t.Fatalf("AnticipateNeeds err = %v", err)
	}
	if _, err := e.GenerateRecommendations("ana"); !errors.Is(err, ErrNotEnough) {
		t.Fatalf("GenerateRecommendations err = %v", err)
	}
	if e.Status().ProfilesBuilt != 0 {
		t.Fatal("counted as a profile")
	}
	feed(t, e, q("ana", Moderate))
	if p, ok := e.Profile("ana"); !ok || p.InteractionCount != 5 || e.Status().ProfilesBuilt != 1 {
		t.Fatalf("at the threshold: %+v %v", p, ok)
	}
}

func TestUnknownUser(t *testing.T) {
	e := New()
	if _, ok := e.Profile("nobody"); ok {
		t.Fatal("a profile of a user never seen")
	}
	if _, err := e.BuildProfile("nobody"); !errors.Is(err, ErrUnknownUser) {
		t.Fatalf("BuildProfile err = %v", err)
	}
	if _, err := e.AnticipateNeeds("nobody"); !errors.Is(err, ErrUnknownUser) {
		t.Fatalf("AnticipateNeeds err = %v", err)
	}
	if _, err := e.GenerateRecommendations("nobody"); !errors.Is(err, ErrUnknownUser) {
		t.Fatalf("GenerateRecommendations err = %v", err)
	}
}

func TestProfileFollowsWhatIsObserved(t *testing.T) {
	e := New()
	feed(t, e, fail("ana", "syntax"), fail("ana", "syntax"), q("ana", Simple))
	if p := mustProfile(t, e, "ana"); p.Expertise != Novice {
		t.Fatalf("expertise = %s", p.Expertise)
	}
	feed(t, e, times(q("ana", Complex), 20)...)
	p := mustProfile(t, e, "ana")
	if p.Expertise != Expert || p.InteractionCount != 23 {
		t.Fatalf("after twenty complex queries: %s, %d", p.Expertise, p.InteractionCount)
	}
	needs, _ := e.AnticipateNeeds("ana")
	for _, n := range needs {
		if n.Kind == "guidance" {
			t.Fatal("guidance for a user who is no longer a novice")
		}
	}
}

func TestFirstAndLastSeen(t *testing.T) {
	e := New(WithProfileThreshold(1))
	feed(t, e, at(q("ana", Simple), 50), at(q("ana", Simple), 90), at(q("ana", Simple), 20))
	if p := mustProfile(t, e, "ana"); p.FirstSeen != 20 || p.LastSeen != 90 {
		t.Fatalf("first %v, last %v", p.FirstSeen, p.LastSeen)
	}
}

func TestProfilesOrder(t *testing.T) {
	e := New(WithProfileThreshold(1))
	feed(t, e, at(q("early", Simple), 100), at(q("late", Simple), 300), at(q("middle", Simple), 200), at(q("also-late", Simple), 300))
	order := func() string {
		ids := []string{}
		for _, p := range e.Profiles() {
			ids = append(ids, p.UserID)
		}
		return strings.Join(ids, ",")
	}
	if got := order(); got != "late,also-late,middle,early" {
		t.Fatalf("profiles = %s", got)
	}
	feed(t, e, at(q("early", Simple), 400))
	if got := order(); got != "early,late,also-late,middle" {
		t.Fatalf("profiles = %s", got)
	}
}

// --- Expertise ---

func TestExpertise(t *testing.T) {
	ten := func(errs int) []Interaction {
		return append(times(fail("u", "x"), errs), times(q("u", Complex), 10-errs)...)
	}
	cases := []struct {
		name string
		ints []Interaction
		want string
	}{
		{"five complex", times(q("u", Complex), 5), Expert},
		{"as many complex as simple", []Interaction{q("u", Complex), q("u", Simple)}, Advanced},
		{"three errors in five", []Interaction{q("u", Simple), fail("u", "a"), fail("u", "a"), fail("u", "b"), q("u", Simple)}, Novice},
		{"simple only", times(q("u", Simple), 3), Intermediate},
		{"no query at all", []Interaction{nav("u", "/a"), nav("u", "/b"), nav("u", "/c")}, Intermediate},
		{"no complex query", times(q("u", Moderate), 2), Intermediate},
		{"none in ten", ten(0), Expert},
		{"one in ten is not under a tenth", ten(1), Advanced},
		{"two in ten is not under a fifth", ten(2), Intermediate},
		{"four in ten is not over two fifths", ten(4), Intermediate},
		{"five in ten", ten(5), Novice},
	}
	for _, c := range cases {
		if got := InferExpertise(c.ints); got != c.want {
			t.Errorf("%s: %s, want %s", c.name, got, c.want)
		}
	}
}

// --- Preferences and goals ---

func TestPreferencesAndGoals(t *testing.T) {
	e := New(WithProfileThreshold(1))
	feed(t, e, nav("u", "/docs"), nav("u", "/api"), nav("u", "/docs"), nav("u", "/blog"),
		q("u", Moderate), q("u", Complex), q("u", Complex), q("u", Moderate))
	p := mustProfile(t, e, "u")
	wantPrefs := []UserPreference{{"navigation", "/docs", 0.5, 2}, {"query-complexity", Moderate, 0.5, 2}}
	if !reflect.DeepEqual(p.Preferences, wantPrefs) {
		t.Fatalf("preferences = %+v", p.Preferences)
	}
	wantGoals := []UserGoal{
		{"goal:explore", "Exploring multiple areas: /docs, /api, /blog", 0.6, 4},
		{"goal:learn", "Deepening understanding through complex queries", 0.4, 2},
	}
	if !reflect.DeepEqual(p.Goals, wantGoals) {
		t.Fatalf("goals = %+v", p.Goals)
	}
	if again := mustProfile(t, e, "u"); !reflect.DeepEqual(again, p) {
		t.Fatal("two readings of the same interactions differ")
	}
	for k := 0; k < 8; k++ {
		feed(t, e, nav("u", fmt.Sprintf("/d%d", k)), q("u", Complex))
	}
	for _, g := range mustProfile(t, e, "u").Goals {
		if g.Progress != 1 {
			t.Fatalf("progress = %v, want it to stop at 1", g.Progress)
		}
	}
}

func TestEmptyProfileListsAreNotNil(t *testing.T) {
	e := New(WithProfileThreshold(1))
	feed(t, e, fb("u", Positive, "nice"))
	p := mustProfile(t, e, "u")
	if p.Preferences == nil || p.Goals == nil || p.Frustrations == nil {
		t.Fatalf("a nil list in %+v", p)
	}
	if needs, err := e.AnticipateNeeds("u"); err != nil || needs == nil || len(needs) != 0 {
		t.Fatalf("needs = %#v, %v", needs, err)
	}
	if recs, err := e.GenerateRecommendations("u"); err != nil || recs == nil || len(recs) != 0 {
		t.Fatalf("recommendations = %#v, %v", recs, err)
	}
}

// --- Frustrations ---

func TestFrustrations(t *testing.T) {
	ints := []Interaction{at(fail("u", "crash"), 70), at(fail("u", "once"), 99), at(fail("u", "crash"), 40),
		at(fb("u", Negative, "first"), 80), at(fb("u", Positive, "nice"), 95), at(fb("u", Negative, "second"), 60)}
	want := []UserFrustration{
		{"frustration:error:crash", "Repeated crash errors (2 occurrences)", "low", 2, 70},
		{"frustration:feedback", "Negative feedback: first", "medium", 2, 80},
	}
	if got := DetectFrustrations(ints); !reflect.DeepEqual(got, want) {
		t.Fatalf("frustrations = %+v", got)
	}
	sev := func(i Interaction, n int) string {
		fs := DetectFrustrations(times(i, n))
		if len(fs) == 0 {
			return "none"
		}
		return fs[0].Severity
	}
	for n, want := range map[int]string{1: "none", 2: "low", 3: "medium", 4: "high", 9: "high"} {
		if got := sev(fail("u", "x"), n); got != want {
			t.Errorf("%d errors: %s, want %s", n, got, want)
		}
	}
	for n, want := range map[int]string{1: "low", 2: "medium", 3: "high", 7: "high"} {
		if got := sev(fb("u", Negative, "no"), n); got != want {
			t.Errorf("%d negative feedbacks: %s, want %s", n, got, want)
		}
	}
	if got := sev(fb("u", Neutral, "hm"), 5); got != "none" {
		t.Errorf("neutral feedback: %s", got)
	}
}

// --- Needs and recommendations ---

func kindsOf(needs []AnticipatedNeed) string {
	out := []string{}
	for _, n := range needs {
		out = append(out, fmt.Sprintf("%s:%v", n.Kind, n.Confidence))
	}
	return strings.Join(out, ",")
}

func TestNeedsComeMostCertainFirst(t *testing.T) {
	needs := NeedsOf("u", troubled("u"))
	if got := kindsOf(needs); got != "guidance:0.9,recovery:0.9,recovery:0.7" {
		t.Fatalf("needs = %s", got)
	}
	if !strings.HasPrefix(needs[1].Area, "Negative feedback") || !strings.HasPrefix(needs[2].Area, "Repeated crash") {
		t.Fatalf("the high frustration does not come before the medium one: %+v", needs)
	}
	if needs[1].Reason != "User frustrated by: "+needs[1].Area || needs[1].UserID != "u" {
		t.Fatalf("need = %+v", needs[1])
	}
}

func TestNeedsByKind(t *testing.T) {
	low := append([]Interaction{fail("u", "x"), fail("u", "x"), fb("u", Negative, "no")}, times(q("u", Moderate), 4)...)
	cases := []struct {
		name string
		ints []Interaction
		want string
	}{
		{"low frustrations", low, ""},
		{"two complex", times(q("u", Complex), 2), "advanced:0.8"},
		{"one complex", times(q("u", Complex), 1), ""},
		{"three simple", times(q("u", Simple), 3), "simplification:0.6"},
		{"two simple", times(q("u", Simple), 2), ""},
	}
	for _, c := range cases {
		if got := kindsOf(NeedsOf("u", c.ints)); got != c.want {
			t.Errorf("%s: %q, want %q", c.name, got, c.want)
		}
	}
}

func TestRecommendationsAreForTheMostCertainNeeds(t *testing.T) {
	e := New(WithProfileThreshold(1), WithMaxRecommendations(1))
	feed(t, e, append(troubled("u"), times(q("u", Moderate), 3)...)...)
	needs, _ := e.AnticipateNeeds("u")
	if got := kindsOf(needs); got != "recovery:0.9,recovery:0.7" {
		t.Fatalf("needs = %s", got)
	}
	recs, err := e.GenerateRecommendations("u")
	if err != nil || len(recs) != 1 {
		t.Fatalf("recs = %+v, %v", recs, err)
	}
	r := recs[0]
	if r.Priority != "critical" || !strings.HasPrefix(r.Need.Area, "Negative feedback") || r.Title != "Address user frustration" ||
		r.Description != r.Need.Reason || r.UserID != "u" || r.ID != "rec-1" {
		t.Fatalf("recommendation = %+v", r)
	}
}

func TestRecommendationIDsAreCountedInEachEngine(t *testing.T) {
	make := func() string {
		e := New(WithProfileThreshold(1))
		feed(t, e, troubled("u")...)
		ids := []string{}
		for k := 0; k < 2; k++ {
			recs, _ := e.GenerateRecommendations("u")
			for _, r := range recs {
				ids = append(ids, r.ID)
			}
		}
		return strings.Join(ids, ",")
	}
	if a, b := make(), make(); a != "rec-1,rec-2,rec-3,rec-4,rec-5,rec-6" || a != b {
		t.Fatalf("ids = %s and %s", a, b)
	}
}

func TestOptionsBelowOneAreIgnored(t *testing.T) {
	e := New(WithProfileThreshold(0), WithMaxRecommendations(-1), WithProfileDepth(0))
	feed(t, e, troubled("u")[:2]...)
	if _, ok := e.Profile("u"); ok {
		t.Fatal("the threshold is not 3")
	}
	feed(t, e, troubled("u")[2:]...)
	if recs, _ := e.GenerateRecommendations("u"); len(recs) != 3 || len(e.Interactions("u")) != 6 {
		t.Fatalf("%d recommendations, %d kept", len(recs), len(e.Interactions("u")))
	}
}

func TestPriorityFollowsConfidence(t *testing.T) {
	want := map[float64]string{0.9: "critical", 0.8: "high", 0.7: "high", 0.6: "medium", 0.5: "medium", 0.4: "low"}
	for c, p := range want {
		if got := PriorityOf(c); got != p {
			t.Errorf("PriorityOf(%v) = %s, want %s", c, got, p)
		}
	}
}

// --- Status, events, destroy ---

func TestStatusCounts(t *testing.T) {
	e := New(WithProfileThreshold(2))
	feed(t, e, append(troubled("u"), q("v", Simple))...)
	_, _ = e.AnticipateNeeds("u")
	_, _ = e.GenerateRecommendations("u")
	want := Status{UsersTracked: 2, TotalInteractions: 7, ProfilesBuilt: 1, NeedsAnticipated: 6, RecommendationsGenerated: 3}
	if got := e.Status(); got != want {
		t.Fatalf("status = %+v", got)
	}
}

func TestEvents(t *testing.T) {
	e := New(WithProfileThreshold(2), WithMaxRecommendations(1))
	order := []string{}
	var last UserProfile
	e.On("interaction:observed", func(ev Event) {
		if ev.Interaction == nil || ev.Time.IsZero() {
			t.Errorf("event = %+v", ev)
		}
		order = append(order, "observed")
	})
	e.On("profile:updated", func(ev Event) { order = append(order, "updated"); last = *ev.Profile })
	e.On("need:anticipated", func(ev Event) { order = append(order, "need:"+ev.Need.Kind) })
	e.On("recommendation:generated", func(ev Event) { order = append(order, ev.Recommendation.ID) })
	feed(t, e, troubled("u")[:3]...)
	if got := strings.Join(order, ","); got != "observed,observed,updated,observed,updated" {
		t.Fatalf("order = %s", got)
	}
	if !reflect.DeepEqual(last, mustProfile(t, e, "u")) || len(order) != 5 {
		t.Fatal("the profile emitted is not the profile, or BuildProfile emitted")
	}
	feed(t, e, troubled("u")[3:]...)
	order = nil
	_, _ = e.GenerateRecommendations("u")
	if got := strings.Join(order, ","); got != "need:guidance,need:recovery,need:recovery,rec-1" {
		t.Fatalf("order = %s", got)
	}
}

func TestListeners(t *testing.T) {
	e := New()
	n := 0
	f := func(Event) { n++ }
	first := e.On("interaction:observed", f)
	e.On("interaction:observed", func(Event) { panic("listener fault") })
	e.On("interaction:observed", f)
	first()
	first()
	feed(t, e, q("ana", Simple))
	if n != 1 {
		t.Fatalf("heard %d times, want 1: one unsubscribe called twice removes one subscription, and a panic stops no one", n)
	}
	var self func()
	self = e.On("profile:updated", func(Event) { self() })
	e.On("profile:updated", f)
	feed(t, e, q("ana", Simple), q("ana", Simple))
	if n != 4 {
		t.Fatalf("heard %d times, want 4: a listener that unsubscribes itself does not make the next one skipped", n)
	}
}

func TestDestroy(t *testing.T) {
	e := New(WithProfileThreshold(1))
	heard := 0
	e.On("interaction:observed", func(Event) { heard++ })
	feed(t, e, troubled("u")...)
	_, _ = e.GenerateRecommendations("u")
	heard = 0
	e.Destroy()
	e.Destroy()
	if s := e.Status(); s != (Status{}) || len(e.Profiles()) != 0 {
		t.Fatalf("after destroy: %+v", s)
	}
	feed(t, e, troubled("u")...)
	recs, err := e.GenerateRecommendations("u")
	if err != nil || recs[0].ID != "rec-1" || heard != 0 {
		t.Fatalf("after destroy the engine is not as new: %v, %+v, %d", err, recs, heard)
	}
}

func TestConcurrentUse(t *testing.T) {
	e := New(WithProfileThreshold(1), WithProfileDepth(50))
	e.On("profile:updated", func(Event) {})
	var wg sync.WaitGroup
	for w := 0; w < 8; w++ {
		wg.Add(1)
		go func(w int) {
			defer wg.Done()
			user := fmt.Sprintf("u%d", w%3)
			for k := 0; k < 100; k++ {
				_ = e.Observe(Interaction{Kind: KindError, UserID: user, Timestamp: float64(k), ErrorType: "x"})
				_, _ = e.GenerateRecommendations(user)
				_ = e.Profiles()
				_ = e.Status()
				_ = e.Interactions(user)
			}
		}(w)
	}
	wg.Wait()
	s := e.Status()
	if s.UsersTracked != 3 || s.TotalInteractions != 150 {
		t.Fatalf("status = %+v", s)
	}
	recs, _ := e.GenerateRecommendations("u0")
	seen := map[string]bool{}
	for _, r := range recs {
		seen[r.ID] = true
	}
	if len(seen) != len(recs) || s.RecommendationsGenerated == 0 {
		t.Fatal("recommendation ids repeat")
	}
}

// --- The rules proved in Lean, on random runs ---

var rank = map[string]int{Novice: 0, Intermediate: 1, Advanced: 2, Expert: 3}

func some(rng *rand.Rand, user string) Interaction {
	ts := float64(rng.Intn(50))
	switch k := rng.Intn(8); {
	case k < 3:
		return Interaction{Kind: KindQuery, UserID: user, Timestamp: ts, Complexity: []string{Simple, Moderate, Complex}[rng.Intn(3)]}
	case k < 5:
		return Interaction{Kind: KindNavigation, UserID: user, Timestamp: ts, To: fmt.Sprintf("/d%d", rng.Intn(5))}
	case k < 7:
		return Interaction{Kind: KindError, UserID: user, Timestamp: ts, ErrorType: fmt.Sprintf("t%d", rng.Intn(3))}
	}
	return Interaction{Kind: KindFeedback, UserID: user, Timestamp: ts, Sentiment: []string{Positive, Neutral, Negative}[rng.Intn(3)], Content: "said"}
}

func TestRulesProvedInLeanOnRandomRuns(t *testing.T) {
	rng := rand.New(rand.NewSource(20261207))
	for run := 0; run < 300; run++ {
		depth := []int{1, 2, 3, 5, 8, 200}[rng.Intn(6)]
		th := 1 + rng.Intn(4)
		limit := []int{1, 2, 10}[rng.Intn(3)]
		e := New(WithProfileDepth(depth), WithProfileThreshold(th), WithMaxRecommendations(limit))
		users := []string{"a", "b", "c"}[:1+rng.Intn(3)]
		all := map[string][]Interaction{}
		for n := rng.Intn(40); n > 0; n-- {
			u := users[rng.Intn(len(users))]
			before := map[string][]Interaction{}
			for _, v := range users {
				before[v] = e.Interactions(v)
			}
			x := some(rng, u)
			feed(t, e, x)
			all[u] = append(all[u], x)
			for _, v := range users {
				if v != u && !reflect.DeepEqual(e.Interactions(v), before[v]) {
					t.Fatalf("empathy_users_apart: observing %s changed %s", u, v)
				}
			}
			if kept := e.Interactions(u); kept[len(kept)-1] != x {
				t.Fatal("empathy_observed_is_newest")
			}
		}
		for _, u := range users {
			kept := e.Interactions(u)
			from := len(all[u]) - depth
			if from < 0 {
				from = 0
			}
			if len(kept) > depth || !reflect.DeepEqual(kept, append([]Interaction{}, all[u][from:]...)) {
				t.Fatalf("empathy_kept_bounded, empathy_kept_are_newest: %d kept at depth %d", len(kept), depth)
			}
			p, has := e.Profile(u)
			if has != (len(kept) >= th) {
				t.Fatalf("empathy_profiles_exact: %d kept, threshold %d, profile %v", len(kept), th, has)
			}
			if !has {
				continue
			}
			complexN, simple, queries, errs, navs, negative := 0, 0, 0, 0, 0, 0
			dests, types, cxs := map[string]int{}, map[string]int{}, map[string]int{}
			first, last := math.Inf(1), math.Inf(-1)
			for _, i := range kept {
				first, last = math.Min(first, i.Timestamp), math.Max(last, i.Timestamp)
				switch i.Kind {
				case KindQuery:
					queries++
					cxs[i.Complexity]++
					if i.Complexity == Complex {
						complexN++
					}
					if i.Complexity == Simple {
						simple++
					}
				case KindNavigation:
					navs++
					dests[i.To]++
				case KindError:
					errs++
					types[i.ErrorType]++
				case KindFeedback:
					if i.Sentiment == Negative {
						negative++
					}
				}
			}
			expert := complexN > simple && errs*10 < len(kept)
			if (p.Expertise == Expert) != expert {
				t.Fatalf("empathy_expert_iff: %s with %d complex, %d simple, %d errors of %d", p.Expertise, complexN, simple, errs, len(kept))
			}
			if (p.Expertise == Novice) != (errs*5 > len(kept)*2) {
				t.Fatalf("empathy_novice_iff: %s with %d errors of %d", p.Expertise, errs, len(kept))
			}
			if (p.Expertise == Advanced) != (!expert && complexN >= simple && complexN > 0 && errs*5 < len(kept)) {
				t.Fatalf("empathy_advanced_iff: %s", p.Expertise)
			}
			if complexN == 0 && rank[p.Expertise] > 1 {
				t.Fatal("empathy_no_complex_query_not_advanced")
			}
			if p.FirstSeen != first || p.LastSeen != last {
				t.Fatalf("empathy_last_seen_is_upper, empathy_first_seen_is_lower: %v-%v, want %v-%v", p.FirstSeen, p.LastSeen, first, last)
			}
			navPrefs, cxPrefs := 0, 0
			for _, x := range p.Preferences {
				if x.Category == "navigation" {
					navPrefs++
					if dests[x.Value] != x.ObservedCount || x.ObservedCount < 2 || x.Confidence != float64(x.ObservedCount)/float64(navs) || x.Confidence > 1 {
						t.Fatalf("empathy_navigation_preference_exact: %+v", x)
					}
					dests[x.Value] = -1 // once only
				} else {
					cxPrefs++
					for _, n := range cxs {
						if n > x.ObservedCount {
							t.Fatalf("empathy_complexity_is_most_asked: %+v, %v", x, cxs)
						}
					}
					if cxs[x.Value] != x.ObservedCount || x.ObservedCount == 0 {
						t.Fatalf("empathy_complexity_is_most_asked: %+v, %v", x, cxs)
					}
				}
			}
			twice := 0
			for _, n := range dests {
				if n >= 2 {
					twice++
				}
			}
			if twice != 0 || (cxPrefs == 1) != (queries > 0) || cxPrefs > 1 {
				t.Fatalf("empathy_navigation_preference_exact, empathy_complexity_none_iff: %+v", p.Preferences)
			}
			explore, learn := false, false
			for _, g := range p.Goals {
				explore = explore || g.ID == "goal:explore"
				learn = learn || g.ID == "goal:learn"
				if g.Progress < 0.4 || g.Progress > 1 || g.Progress*5 > float64(g.RelatedInteractions)+1e-9 {
					t.Fatalf("empathy_goal_progress_in_range: %+v", g)
				}
			}
			if explore != (len(dests) >= 3) || learn != (complexN >= 2) || len(p.Goals) > 2 {
				t.Fatalf("empathy_explore_goal_iff, empathy_learn_goal_iff: %+v", p.Goals)
			}
			byError, byFeedback, strong := 0, 0, []string{}
			for _, f := range p.Frustrations {
				if f.LastSeen > p.LastSeen {
					t.Fatalf("empathy_frustration_seen_before_user: %+v", f)
				}
				if f.Severity != "low" {
					conf := 0.7
					if f.Severity == "high" {
						conf = 0.9
					}
					strong = append(strong, fmt.Sprintf("%s:%v", f.Description, conf))
				}
				if f.ID == "frustration:feedback" {
					byFeedback++
					if f.Occurrences != negative || f.Severity != severity(negative, 3, 2) {
						t.Fatalf("empathy_feedback_frustration_counts: %+v", f)
					}
					continue
				}
				byError++
				ty := strings.TrimPrefix(f.ID, "frustration:error:")
				if types[ty] != f.Occurrences || f.Occurrences < 2 || f.Severity != severity(f.Occurrences, 4, 3) {
					t.Fatalf("empathy_error_frustration_counts: %+v", f)
				}
				types[ty] = -1 // once only
			}
			for _, n := range types {
				if n >= 2 {
					t.Fatalf("empathy_error_frustration_iff, empathy_one_frustration_per_source: %+v", p.Frustrations)
				}
			}
			if (byFeedback == 1) != (negative >= 1) || byFeedback > 1 {
				t.Fatalf("empathy_feedback_frustration_iff: %+v", p.Frustrations)
			}
			needs, err := e.AnticipateNeeds(u)
			if err != nil {
				t.Fatal(err)
			}
			kinds, recoveries := map[string]int{}, []string{}
			for k, n := range needs {
				kinds[n.Kind]++
				if k > 0 && needs[k-1].Confidence < n.Confidence {
					t.Fatalf("empathy_needs_ranked: %s", kindsOf(needs))
				}
				if n.Confidence < 0.6 || n.Confidence > 0.9 || PriorityOf(n.Confidence) == "low" {
					t.Fatalf("empathy_confidence_in_range, empathy_priority_never_low: %+v", n)
				}
				if n.Kind == "recovery" {
					recoveries = append(recoveries, fmt.Sprintf("%s:%v", n.Area, n.Confidence))
				}
			}
			sort.Strings(strong)
			sort.Strings(recoveries)
			if !reflect.DeepEqual(strong, recoveries) && len(strong)+len(recoveries) > 0 {
				t.Fatalf("empathy_recovery_exact, empathy_recovery_confidence: %v, want %v", recoveries, strong)
			}
			if (kinds["guidance"] == 1) != (p.Expertise == Novice) ||
				(kinds["advanced"] == 1) != (rank[p.Expertise] >= 2 && complexN >= 2) ||
				(kinds["simplification"] == 1) != (p.Expertise == Intermediate && simple >= 3) ||
				kinds["guidance"]+kinds["advanced"]+kinds["simplification"] > 1 {
				t.Fatalf("empathy_guidance_iff_novice, empathy_advanced_need_iff, empathy_simplification_need_iff, empathy_one_need_from_expertise: %s for %s", kindsOf(needs), p.Expertise)
			}
			recs, err := e.GenerateRecommendations(u)
			if err != nil {
				t.Fatal(err)
			}
			want := len(needs)
			if want > limit {
				want = limit
			}
			if len(recs) != want {
				t.Fatalf("empathy_recommendations_capped: %d of %d needs at a cap of %d", len(recs), len(needs), limit)
			}
			for k, r := range recs {
				if r.Need != needs[k] || r.Priority != PriorityOf(r.Need.Confidence) {
					t.Fatalf("empathy_recommendations_are_needs: %+v", r)
				}
				for _, n := range needs[want:] {
					if n.Confidence > r.Need.Confidence {
						t.Fatal("empathy_recommendations_keep_most_certain")
					}
				}
			}
		}
		ps := e.Profiles()
		ids := map[string]bool{}
		for k, p := range ps {
			ids[p.UserID] = true
			if k > 0 && ps[k-1].LastSeen < p.LastSeen {
				t.Fatal("empathy_profiles_ranked")
			}
		}
		if len(ids) != len(ps) {
			t.Fatal("empathy_one_profile_per_user")
		}
	}
}
