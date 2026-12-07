package narrative

// Rewritten 7 Dec 2026 with the brick: the 25 tests before were of another
// brick under the same name (episodes read from sources, themes counted from
// the values they named, one arc for each domain), which the spec does not ask
// for. These follow the rules proved in Lean on a model (Level10.lean,
// narrative_*).

import (
	"errors"
	"fmt"
	"math"
	"reflect"
	"strings"
	"sync"
	"testing"
)

func milestone(id string, t float64) ChronicleEvent {
	return ChronicleEvent{Kind: Milestone, ID: id, Timestamp: t, Title: "Event " + id}
}

func shift(id string, t float64) ChronicleEvent {
	return ChronicleEvent{Kind: Shift, ID: id, Timestamp: t, Title: "Event " + id}
}

func mustChronicle(t *testing.T, n *Narrative, events ...ChronicleEvent) {
	t.Helper()
	for _, e := range events {
		if err := n.Chronicle(e); err != nil {
			t.Fatalf("chronicle %s: %v", e.ID, err)
		}
	}
}

func withEvents(t *testing.T, count int, opts ...Option) *Narrative {
	t.Helper()
	n := New(opts...)
	for i := 1; i <= count; i++ {
		mustChronicle(t, n, milestone(fmt.Sprintf("e%d", i), float64(i)))
	}
	return n
}

func mustTrack(t *testing.T, n *Narrative, name, origin, destination string) Arc {
	t.Helper()
	a, err := n.TrackArc(name, origin, destination)
	if err != nil {
		t.Fatalf("track %s: %v", name, err)
	}
	return a
}

func mustAdvance(t *testing.T, n *Narrative, arcID, eventID, trajectory string) Arc {
	t.Helper()
	a, err := n.AdvanceArc(arcID, eventID, trajectory)
	if err != nil {
		t.Fatalf("advance %s with %s: %v", arcID, eventID, err)
	}
	return a
}

func eventIDs(events []ChronicleEvent) []string {
	out := []string{}
	for _, e := range events {
		out = append(out, e.ID)
	}
	return out
}

func idsOf(n *Narrative) [][]string {
	out := [][]string{}
	for _, c := range n.Chapters() {
		out = append(out, eventIDs(c.Events))
	}
	return out
}

func same(t *testing.T, what string, got, want interface{}) {
	t.Helper()
	if !reflect.DeepEqual(got, want) {
		t.Errorf("%s: got %v, want %v", what, got, want)
	}
}

// --- Chronicle ---

func TestChronicle_OrderAndRefusals(t *testing.T) {
	n := New()
	mustChronicle(t, n, milestone("e1", 5), ChronicleEvent{Kind: Incident, ID: "e2", Timestamp: 3, Title: "Outage", Severity: "high"})
	same(t, "events", eventIDs(n.Events()), []string{"e1", "e2"})
	heard := 0
	n.On("event:chronicled", func(Event) { heard++ })
	bad := []struct {
		event ChronicleEvent
		want  error
	}{
		{milestone("e1", 9), ErrDuplicate},
		{milestone("", 1), ErrEmptyID},
		{milestone("  \t", 1), ErrEmptyID},
		{ChronicleEvent{Kind: Milestone, ID: "e3", Timestamp: 1, Title: " "}, ErrEmptyTitle},
		{ChronicleEvent{Kind: "party", ID: "e3", Timestamp: 1, Title: "t"}, ErrUnknownKind},
		{ChronicleEvent{ID: "e3", Timestamp: 1, Title: "t"}, ErrUnknownKind},
		{milestone("e3", math.NaN()), ErrBadTimestamp},
		{milestone("e3", math.Inf(1)), ErrBadTimestamp},
	}
	for _, b := range bad {
		if err := n.Chronicle(b.event); !errors.Is(err, b.want) {
			t.Errorf("chronicle %+v: got %v, want %v", b.event, err, b.want)
		}
	}
	if len(n.Events()) != 2 || n.Status().EventsChronicled != 2 || heard != 0 {
		t.Errorf("a refused event changed something: %d events, %d heard", len(n.Events()), heard)
	}
	mustChronicle(t, n, milestone("e3", 1))
	if heard != 1 {
		t.Errorf("event:chronicled heard %d times, want 1", heard)
	}
}

func TestEvents_ACopyIsHandedOut(t *testing.T) {
	n := withEvents(t, 2)
	got := n.Events()
	got[0].ID = "changed"
	same(t, "events", eventIDs(n.Events()), []string{"e1", "e2"})
}

// --- Chapters ---

func TestChapters_NoEventNoChapter(t *testing.T) {
	if c := New().Chapters(); len(c) != 0 {
		t.Errorf("got %d chapters", len(c))
	}
}

func TestChapters_NoShiftOneChapter(t *testing.T) {
	n := withEvents(t, 12)
	cs := n.Chapters()
	if len(cs) != 1 || len(cs[0].Events) != 12 {
		t.Fatalf("got %v", idsOf(n))
	}
	c := cs[0]
	if c.ID != "ch-1" || c.Title != "Chapter 1" || !c.Open || c.StartTime != 1 || c.EndTime != 12 {
		t.Errorf("chapter: %+v", c)
	}
	if c.Theme != "Progress and Achievement" || c.Summary != "12 events chronicled: 12 milestone(s)." {
		t.Errorf("theme %q, summary %q", c.Theme, c.Summary)
	}
}

func TestChapters_AShiftStartsAChapterWhenTheOneBeforeIsLongEnough(t *testing.T) {
	n := New(WithChapterMinEvents(2))
	mustChronicle(t, n, milestone("a", 1), milestone("b", 2), shift("s", 3), milestone("c", 4))
	same(t, "chapters", idsOf(n), [][]string{{"a", "b"}, {"s", "c"}})
	cs := n.Chapters()
	if cs[0].Open || !cs[1].Open || cs[0].ID != "ch-1" || cs[1].ID != "ch-2" {
		t.Errorf("open and ids: %+v", cs)
	}
	if cs[1].Theme != "Transition and Change" {
		t.Errorf("theme among equals: %q", cs[1].Theme)
	}
}

func TestChapters_AShiftJoinsAChapterThatIsTooShort(t *testing.T) {
	n := New(WithChapterMinEvents(3))
	mustChronicle(t, n, milestone("a", 1), milestone("b", 2), shift("s", 3), milestone("c", 4))
	same(t, "chapters", idsOf(n), [][]string{{"a", "b", "s", "c"}})
	mustChronicle(t, n, shift("s2", 5))
	same(t, "chapters", idsOf(n), [][]string{{"a", "b", "s", "c"}, {"s2"}})
}

func TestChapters_AFirstShiftLeavesNoEmptyChapter(t *testing.T) {
	n := New(WithChapterMinEvents(1))
	mustChronicle(t, n, shift("s1", 1))
	same(t, "chapters", idsOf(n), [][]string{{"s1"}})
	mustChronicle(t, n, shift("s2", 2), shift("s3", 3))
	same(t, "chapters", idsOf(n), [][]string{{"s1"}, {"s2"}, {"s3"}})
}

func TestChapters_FollowTheTimes(t *testing.T) {
	n := New(WithChapterMinEvents(1))
	mustChronicle(t, n, milestone("late", 9), shift("s", 5), milestone("early", 1), milestone("tie1", 5), milestone("tie0", 1))
	same(t, "chapters", idsOf(n), [][]string{{"early", "tie0"}, {"s", "tie1", "late"}})
	mustChronicle(t, n, milestone("more", 10))
	if got := len(n.Chapters()[1].Events); got != 4 {
		t.Errorf("chapters are not current after a chronicle: %d events", got)
	}
}

func TestFormChapters_EmitsAndChaptersDoesNot(t *testing.T) {
	n := New(WithChapterMinEvents(1))
	mustChronicle(t, n, milestone("a", 1), shift("s", 2))
	heard := []string{}
	n.On("chapter:formed", func(e Event) { heard = append(heard, e.Chapter.ID) })
	n.Chapters()
	if len(heard) != 0 {
		t.Errorf("Chapters emitted %v", heard)
	}
	same(t, "formed", n.FormChapters(), n.Chapters())
	same(t, "heard", heard, []string{"ch-1", "ch-2"})
}

func TestOptions_ABadValueIsNotTaken(t *testing.T) {
	for _, bad := range []int{0, -1} {
		n := withEvents(t, 9, WithChapterMinEvents(bad))
		mustChronicle(t, n, shift("s1", 10))
		one := len(n.Chapters())
		mustChronicle(t, n, shift("s2", 11))
		if one != 1 || len(n.Chapters()) != 2 {
			t.Errorf("a least of %d did not count as 10", bad)
		}
	}
	for _, bad := range []float64{-0.1, 1.5, math.NaN()} {
		if driftsAt(t, "one two three four five six x y z", WithDriftThreshold(bad)) != 1 ||
			driftsAt(t, "one two three four five six seven x y z", WithDriftThreshold(bad)) != 0 {
			t.Errorf("a threshold of %v did not count as 0.3", bad)
		}
	}
}

// --- Words ---

func TestTokens(t *testing.T) {
	same(t, "tokens", Tokens("Fast, reliable DATABASE. fast!"), []string{"fast", "reliable", "database"})
	same(t, "blank", Tokens("  "), []string{})
	same(t, "no word", Tokens("?!"), []string{})
	same(t, "only A to Z", Tokens("É é"), []string{"É", "é"})
}

func TestStrayWordsAndDeviation(t *testing.T) {
	same(t, "stray", StrayWords("fast database", "reliable database", "Fast ice-cream, fast"), []string{"ice", "cream"})
	same(t, "deviation", Deviation("fast database", "reliable database", "fast ice cream"), 2.0/3)
	same(t, "no word", Deviation("a", "b", "?!"), 0.0)
	same(t, "once", Deviation("a", "b", "c c c a"), 0.5)
}

// --- Arcs ---

func TestTrackArc(t *testing.T) {
	n := withEvents(t, 2)
	a := mustTrack(t, n, "speed", "a slow database", "a fast database")
	if a.ID != "arc-1" || a.Status != Active || a.Trajectory != "a slow database" || len(a.Events) != 0 || a.Coherence != 1 {
		t.Errorf("new arc: %+v", a)
	}
	if b := mustTrack(t, n, "other", "x", "y"); b.ID != "arc-2" {
		t.Errorf("second arc: %s", b.ID)
	}
	for _, bad := range [][3]string{{" ", "x", "y"}, {"n", "", "y"}, {"n", "x", "\n"}} {
		if _, err := n.TrackArc(bad[0], bad[1], bad[2]); err == nil {
			t.Errorf("track %q was not refused", bad)
		}
	}
	if len(n.Arcs()) != 2 {
		t.Errorf("a refused arc was kept")
	}
}

func TestAdvanceArc(t *testing.T) {
	n := withEvents(t, 4)
	a := mustTrack(t, n, "speed", "a slow database", "a fast database")
	b := mustAdvance(t, n, a.ID, "e1", "a faster database, cached")
	if b.Trajectory != "a faster database, cached" || b.Coherence != 0.5 {
		t.Errorf("advanced: %+v", b)
	}
	same(t, "events", b.Events, []string{"e1"})
	same(t, "steps", b.Steps, []ArcStep{{EventID: "e1", Trajectory: "a faster database, cached"}})
	refused := []struct {
		arc, event, heading string
		want                error
	}{
		{a.ID, "e1", "again", ErrEventOnArc},
		{a.ID, "nope", "x", ErrEventNotFound},
		{"arc-9", "e2", "x", ErrArcNotFound},
		{a.ID, "e2", "  ", ErrEmptyHeading},
	}
	for _, r := range refused {
		if _, err := n.AdvanceArc(r.arc, r.event, r.heading); !errors.Is(err, r.want) {
			t.Errorf("advance %s %s %q: got %v, want %v", r.arc, r.event, r.heading, err, r.want)
		}
	}
	same(t, "after refusals", n.Arcs()[0].Events, []string{"e1"})
	mustTrack(t, n, "other", "x", "y")
	mustAdvance(t, n, "arc-2", "e1", "x y")
	same(t, "one event on two arcs", n.Arcs()[1].Events, []string{"e1"})
}

func TestClosedArc_StaysAsItIs(t *testing.T) {
	n := withEvents(t, 3)
	a := mustTrack(t, n, "a", "x", "y")
	b := mustTrack(t, n, "b", "x", "y")
	mustAdvance(t, n, a.ID, "e1", "x")
	heard := 0
	n.On("arc:updated", func(Event) { heard++ })
	done, err := n.CompleteArc(a.ID)
	if err != nil || done.Status != Completed {
		t.Fatalf("complete: %+v %v", done, err)
	}
	if gone, err := n.AbandonArc(b.ID); err != nil || gone.Status != Abandoned {
		t.Fatalf("abandon: %+v %v", gone, err)
	}
	for _, id := range []string{a.ID, b.ID} {
		if _, err := n.CompleteArc(id); !errors.Is(err, ErrArcNotActive) {
			t.Errorf("complete a closed arc: %v", err)
		}
		if _, err := n.AbandonArc(id); !errors.Is(err, ErrArcNotActive) {
			t.Errorf("abandon a closed arc: %v", err)
		}
		if _, err := n.AdvanceArc(id, "e2", "x"); !errors.Is(err, ErrArcNotActive) {
			t.Errorf("advance a closed arc: %v", err)
		}
	}
	same(t, "the closed arc", n.Arcs()[0], done)
	if heard != 2 {
		t.Errorf("arc:updated heard %d times, want 2", heard)
	}
	if _, err := n.CompleteArc("arc-9"); !errors.Is(err, ErrArcNotFound) {
		t.Errorf("complete an arc that is not there: %v", err)
	}
	if _, err := n.AbandonArc("arc-9"); !errors.Is(err, ErrArcNotFound) {
		t.Errorf("abandon an arc that is not there: %v", err)
	}
}

// --- Drift ---

func TestDrift_TheLifeOfADrift(t *testing.T) {
	n := withEvents(t, 6)
	a := mustTrack(t, n, "db", "fast database", "reliable database")
	if d := n.DetectDrift(); len(d) != 0 {
		t.Errorf("a new arc drifts: %+v", d)
	}
	mustAdvance(t, n, a.ID, "e1", "Fast, reliable database.")
	if d := n.DetectDrift(); len(d) != 0 {
		t.Errorf("punctuation and capitals made a drift: %+v", d)
	}
	mustAdvance(t, n, a.ID, "e2", "selling ice cream")
	d := n.DetectDrift()
	if len(d) != 1 || d[0].ArcID != a.ID || d[0].Deviation != 1 || d[0].Severity != "high" {
		t.Fatalf("drift after one event off: %+v", d)
	}
	same(t, "direction", d[0].Direction, []string{"selling", "ice", "cream"})
	same(t, "causes", d[0].Causes, []string{"e2"})
	mustAdvance(t, n, a.ID, "e3", "ice cream and a database")
	d = n.DetectDrift()
	same(t, "causes of the run", d[0].Causes, []string{"e2", "e3"})
	if d[0].Deviation != 0.8 || d[0].Severity != "medium" {
		t.Errorf("4/5: %+v", d[0])
	}
	n.DetectDrift()
	if n.Status().ArcsDrifting != 1 || len(n.DetectDrift()) != 1 {
		t.Errorf("detecting twice counted a drift twice")
	}
	mustAdvance(t, n, a.ID, "e4", "reliable database")
	if len(n.DetectDrift()) != 0 || n.Status().ArcsDrifting != 0 {
		t.Errorf("an arc back on its mission still drifts")
	}
	mustAdvance(t, n, a.ID, "e5", "database of ice")
	same(t, "causes after coming back", n.DetectDrift()[0].Causes, []string{"e5"})
	heard := []string{}
	n.On("drift:detected", func(e Event) { heard = append(heard, e.Drift.ArcID) })
	n.DetectDrift()
	same(t, "heard", heard, []string{a.ID})
	if _, err := n.CompleteArc(a.ID); err != nil {
		t.Fatal(err)
	}
	if len(n.DetectDrift()) != 0 {
		t.Errorf("a closed arc is among the drifts")
	}
}

func TestDrift_AShiftEventOnMissionIsNoDrift(t *testing.T) {
	n := withEvents(t, 1)
	mustChronicle(t, n, shift("s", 4))
	a := mustTrack(t, n, "db", "fast database", "reliable database")
	mustAdvance(t, n, a.ID, "s", "reliable database")
	if d := n.DetectDrift(); len(d) != 0 {
		t.Errorf("got %+v", d)
	}
}

func driftsAt(t *testing.T, heading string, opts ...Option) int {
	t.Helper()
	n := withEvents(t, 1, opts...)
	a := mustTrack(t, n, "a", "one two three", "four five six seven eight nine ten")
	mustAdvance(t, n, a.ID, "e1", heading)
	return len(n.DetectDrift())
}

func TestDrift_TheThreshold(t *testing.T) {
	if driftsAt(t, "one two three four five six seven x y z", WithDriftThreshold(0.3)) != 0 {
		t.Errorf("3/10 is above 0.3")
	}
	if driftsAt(t, "one two three four five six x y z", WithDriftThreshold(0.3)) != 1 {
		t.Errorf("3/9 is not above 0.3")
	}
	if driftsAt(t, "one two three x", WithDriftThreshold(0)) != 1 || driftsAt(t, "one two three", WithDriftThreshold(0)) != 0 {
		t.Errorf("threshold 0")
	}
	if driftsAt(t, "x y z", WithDriftThreshold(1)) != 0 {
		t.Errorf("threshold 1")
	}
}

func TestDrift_TheSeverity(t *testing.T) {
	sev := func(heading string) string {
		n := withEvents(t, 1, WithDriftThreshold(0))
		a := mustTrack(t, n, "a", "one two", "three four")
		mustAdvance(t, n, a.ID, "e1", heading)
		return n.DetectDrift()[0].Severity
	}
	got := []string{sev("one two x y z"), sev("one x y"), sev("one two x y z v w"), sev("one a b c d e")}
	same(t, "severities", got, []string{"low", "medium", "medium", "high"})
}

// --- Report ---

func TestReport_AnEmptyPeriodHasAnUnknownValue(t *testing.T) {
	n := New()
	r, err := n.GenerateReport("nothing yet", 0, 10)
	if err != nil {
		t.Fatal(err)
	}
	if r.Value != "unknown" || r.CoherenceScore != 0 || r.EventsReviewed != 0 || !strings.HasPrefix(r.ValueAssessment, "Unknown value") {
		t.Errorf("report: %+v", r)
	}
	same(t, "insights", r.Insights, []string{"Nothing was chronicled in the period"})
}

func TestReport_ABadReportIsRefusedAndNotCounted(t *testing.T) {
	n := New()
	bad := []struct {
		title      string
		start, end float64
		want       error
	}{
		{"", 0, 1, ErrEmptyTitle},
		{" ", 0, 1, ErrEmptyTitle},
		{"r", 5, 5, ErrBadPeriod},
		{"r", 6, 5, ErrBadPeriod},
		{"r", math.NaN(), math.NaN(), ErrBadPeriod},
		{"r", 0, math.NaN(), ErrBadPeriod},
		{"r", math.Inf(-1), 0, ErrBadPeriod},
	}
	for _, b := range bad {
		if _, err := n.GenerateReport(b.title, b.start, b.end); !errors.Is(err, b.want) {
			t.Errorf("report %q %v %v: got %v, want %v", b.title, b.start, b.end, err, b.want)
		}
	}
	if n.Status().ReportsGenerated != 0 {
		t.Errorf("a refused report was counted")
	}
}

func mustReport(t *testing.T, n *Narrative, title string, start, end float64) Report {
	t.Helper()
	r, err := n.GenerateReport(title, start, end)
	if err != nil {
		t.Fatalf("report %s: %v", title, err)
	}
	return r
}

func TestReport_CoherenceAndValue(t *testing.T) {
	n := withEvents(t, 10, WithChapterMinEvents(2))
	a := mustTrack(t, n, "db", "fast database", "reliable database")
	for i := 1; i <= 7; i++ {
		mustAdvance(t, n, a.ID, fmt.Sprintf("e%d", i), "fast database")
	}
	r := mustReport(t, n, "all", 1, 10)
	if r.ID != "rpt-1" || r.Title != "all" || r.Start != 1 || r.End != 10 || r.Timestamp.IsZero() {
		t.Errorf("report: %+v", r)
	}
	if r.EventsReviewed != 10 || r.CoherenceScore != 0.7 || r.Value != "high" {
		t.Errorf("7 of 10: %+v", r)
	}
	same(t, "unaligned", r.Unaligned, []string{"e8", "e9", "e10"})
	if r.ChaptersReviewed != 1 || r.ArcsTracked != 1 || r.DriftsDetected != 0 {
		t.Errorf("counts: %+v", r)
	}
	same(t, "insights", r.Insights, []string{"10 milestone(s) achieved in period", "3 event(s) of the period fit no arc"})
	part := mustReport(t, n, "part", 5, 9)
	if part.EventsReviewed != 5 || part.CoherenceScore != 0.6 || part.Value != "moderate" || part.ChaptersReviewed != 0 {
		t.Errorf("part: %+v", part)
	}
	if tail := mustReport(t, n, "tail", 7.5, 20); tail.Value != "low" {
		t.Errorf("tail: %+v", tail)
	}
	if _, err := n.AbandonArc(a.ID); err != nil {
		t.Fatal(err)
	}
	after := mustReport(t, n, "all", 1, 10)
	if after.CoherenceScore != 0 || after.Value != "low" || len(after.Unaligned) != 10 || after.ArcsTracked != 0 {
		t.Errorf("an abandoned arc aligns something: %+v", after)
	}
	if n.Status().ReportsGenerated != 4 || after.ID != "rpt-4" {
		t.Errorf("reports counted %d, last %s", n.Status().ReportsGenerated, after.ID)
	}
}

func TestReport_OneUnalignedEventOf200IsNotACoherenceOf1(t *testing.T) {
	n := withEvents(t, 200)
	a := mustTrack(t, n, "db", "fast database", "reliable database")
	for i := 1; i < 200; i++ {
		mustAdvance(t, n, a.ID, fmt.Sprintf("e%d", i), "fast database")
	}
	r := mustReport(t, n, "r", 0, 1000)
	if r.CoherenceScore != 199.0/200 {
		t.Errorf("coherence %v", r.CoherenceScore)
	}
	same(t, "unaligned", r.Unaligned, []string{"e200"})
}

func TestReport_TheInsights(t *testing.T) {
	n := New(WithChapterMinEvents(1))
	mustChronicle(t, n,
		ChronicleEvent{Kind: Incident, ID: "i1", Timestamp: 1, Title: "t"},
		ChronicleEvent{Kind: Incident, ID: "i2", Timestamp: 2, Title: "t", Resolved: true},
		ChronicleEvent{Kind: Incident, ID: "i3", Timestamp: 3, Title: "t"},
		shift("s", 4),
		ChronicleEvent{Kind: Discovery, ID: "d", Timestamp: 5, Title: "t"})
	a := mustTrack(t, n, "a", "fast database", "reliable database")
	for _, id := range []string{"i1", "i2", "i3", "s", "d"} {
		mustAdvance(t, n, a.ID, id, "ice cream")
	}
	b := mustTrack(t, n, "b", "x", "y")
	if _, err := n.CompleteArc(b.ID); err != nil {
		t.Fatal(err)
	}
	heard := []string{}
	n.On("report:generated", func(e Event) { heard = append(heard, e.Report.ID) })
	r := mustReport(t, n, "r", 0, 9)
	same(t, "insights", r.Insights, []string{"2 unresolved incident(s) require attention", "1 narrative arc(s) completed", "1 arc(s) drifting -- review mission alignment"})
	if r.DriftsDetected != 1 || r.ArcsTracked != 2 || r.ChaptersReviewed != 2 || r.Value != "high" {
		t.Errorf("counts: %+v", r)
	}
	same(t, "heard", heard, []string{r.ID})
	calm := New()
	mustChronicle(t, calm, ChronicleEvent{Kind: Discovery, ID: "d", Timestamp: 1, Title: "t"})
	mustAdvance(t, calm, mustTrack(t, calm, "a", "x", "y").ID, "d", "x")
	same(t, "calm", mustReport(t, calm, "r", 0, 2).Insights, []string{"System is operating within expected narrative bounds"})
}

// --- Status and destroy ---

func TestStatusAndDestroy(t *testing.T) {
	n := withEvents(t, 3, WithChapterMinEvents(1))
	mustChronicle(t, n, shift("s", 9))
	a := mustTrack(t, n, "a", "fast database", "reliable database")
	mustAdvance(t, n, a.ID, "e1", "ice")
	mustReport(t, n, "r", 0, 1)
	same(t, "status", n.Status(), Status{EventsChronicled: 4, ChaptersFormed: 2, ArcsTracked: 1, ArcsDrifting: 1, ReportsGenerated: 1})
	heard := 0
	n.On("event:chronicled", func(Event) { heard++ })
	n.Destroy()
	same(t, "after destroy", n.Status(), Status{})
	n.Destroy()
	mustChronicle(t, n, milestone("e1", 1))
	if heard != 0 || len(n.Events()) != 1 {
		t.Errorf("after destroy: heard %d, %d events", heard, len(n.Events()))
	}
	if b := mustTrack(t, n, "b", "x", "y"); b.ID != "arc-2" {
		t.Errorf("an id was given twice: %s", b.ID)
	}
	if r := mustReport(t, n, "r", 0, 1); r.ID != "rpt-2" {
		t.Errorf("a report id was given twice: %s", r.ID)
	}
	if first := mustTrack(t, New(), "a", "x", "y"); first.ID != "arc-1" {
		t.Errorf("another narrative does not number its own arcs: %s", first.ID)
	}
}

// --- The rules, on generated stories ---

type rnd struct{ seed int64 }

func (r *rnd) n(k int) int {
	r.seed = (r.seed*1103515245 + 12345) % 2147483648
	return int(r.seed/65536) % k
}

func (r *rnd) words(top int) string {
	out := []string{}
	for i := r.n(5); i >= 0; i-- {
		out = append(out, fmt.Sprintf("w%d", r.n(top)+1))
	}
	return strings.Join(out, " ")
}

func TestRulesOnGeneratedStories(t *testing.T) {
	r := &rnd{seed: 20261207}
	kinds := []string{Milestone, Incident, Shift, Shift, Discovery}
	thresholds := []float64{0, 0.1, 0.3, 1.0 / 3, 0.5, 0.8, 1}
	for round := 0; round < 300; round++ {
		least := 1 + r.n(4)
		threshold := thresholds[r.n(7)]
		n := New(WithChapterMinEvents(least), WithDriftThreshold(threshold))
		closed := map[string]Arc{}
		arcs := 0
		for step := r.n(40); step > 0; step-- {
			what := r.n(10)
			switch {
			case what < 4:
				_ = n.Chronicle(ChronicleEvent{Kind: kinds[r.n(5)], ID: fmt.Sprintf("e%d", r.n(12)+1), Timestamp: float64(r.n(10)), Title: "t"})
			case what < 5:
				if _, err := n.TrackArc("arc", r.words(8), r.words(8)); err == nil {
					arcs++
				}
			case what < 9:
				top := 14
				arc, event := fmt.Sprintf("arc-%d", r.n(arcs+1)+1), fmt.Sprintf("e%d", r.n(13)+1)
				if r.n(2) == 0 {
					top = 8
				}
				_, _ = n.AdvanceArc(arc, event, r.words(top))
			case r.n(2) == 0:
				_, _ = n.CompleteArc(fmt.Sprintf("arc-%d", r.n(arcs+1)+1))
			default:
				_, _ = n.AbandonArc(fmt.Sprintf("arc-%d", r.n(arcs+1)+1))
			}
			for _, a := range n.Arcs() {
				if was, ok := closed[a.ID]; ok && !reflect.DeepEqual(was, a) {
					t.Fatalf("round %d: a closed arc changed: %+v to %+v", round, was, a)
				}
				if a.Status != Active {
					closed[a.ID] = a
				}
			}
		}
		// the chapters hold every event, in the order of time
		chapters := n.Chapters()
		flat := []ChronicleEvent{}
		for i, c := range chapters {
			flat = append(flat, c.Events...)
			if len(c.Events) == 0 || c.Open != (i == len(chapters)-1) {
				t.Fatalf("round %d: chapter %d is empty or wrongly open", round, i)
			}
			if i > 0 && c.Events[0].Kind != Shift {
				t.Fatalf("round %d: chapter %d does not start with a shift", round, i)
			}
			if i < len(chapters)-1 && len(c.Events) < least {
				t.Fatalf("round %d: closed chapter %d is too short", round, i)
			}
			for k, e := range c.Events {
				if k >= least && e.Kind == Shift {
					t.Fatalf("round %d: a shift inside chapter %d after %d events", round, i, k)
				}
			}
		}
		if len(flat) != len(n.Events()) || (len(flat) > 0 && !reflect.DeepEqual(flat, ByTime(n.Events()))) {
			t.Fatalf("round %d: the chapters do not hold the events in the order of time", round)
		}
		for i := 1; i < len(flat); i++ {
			if flat[i-1].Timestamp > flat[i].Timestamp {
				t.Fatalf("round %d: the chapters are not in the order of time", round)
			}
		}
		// an event is on an arc once, and was chronicled
		known := map[string]bool{}
		for _, e := range n.Events() {
			if known[e.ID] {
				t.Fatalf("round %d: event %s chronicled twice", round, e.ID)
			}
			known[e.ID] = true
		}
		drifts := map[string]Drift{}
		found := n.DetectDrift()
		for _, d := range found {
			drifts[d.ArcID] = d
		}
		onArc := map[string]bool{}
		for _, a := range n.Arcs() {
			seen := map[string]bool{}
			for _, id := range a.Events {
				if seen[id] || !known[id] {
					t.Fatalf("round %d: arc %s holds %s twice or it was not chronicled", round, a.ID, id)
				}
				seen[id] = true
				if a.Status != Abandoned {
					onArc[id] = true
				}
			}
			// the drifts are exactly the active arcs above the threshold
			dev := Deviation(a.Origin, a.Destination, a.Trajectory)
			if dev < 0 || dev > 1 || math.Abs(dev+a.Coherence-1) > 1e-12 {
				t.Fatalf("round %d: deviation %v, coherence %v", round, dev, a.Coherence)
			}
			d, drifting := drifts[a.ID]
			if drifting != (a.Status == Active && dev > threshold) {
				t.Fatalf("round %d: arc %s drifting %v with deviation %v, threshold %v, status %s", round, a.ID, drifting, dev, threshold, a.Status)
			}
			if drifting {
				from := 0
				for i, s := range a.Steps {
					if !(Deviation(a.Origin, a.Destination, s.Trajectory) > threshold) {
						from = i + 1
					}
				}
				if len(d.Causes) == 0 || !reflect.DeepEqual(d.Causes, a.Events[from:]) {
					t.Fatalf("round %d: causes %v, want %v", round, d.Causes, a.Events[from:])
				}
				if d.Deviation != dev || !reflect.DeepEqual(d.Direction, StrayWords(a.Origin, a.Destination, a.Trajectory)) {
					t.Fatalf("round %d: drift %+v", round, d)
				}
			}
		}
		// the report follows the period
		lo := float64(r.n(8))
		hi := lo + 1 + float64(r.n(8))
		rep := mustReport(t, n, "r", lo, hi)
		total := 0
		unaligned := []string{}
		for _, e := range n.Events() {
			if e.Timestamp >= lo && e.Timestamp <= hi {
				total++
				if !onArc[e.ID] {
					unaligned = append(unaligned, e.ID)
				}
			}
		}
		aligned := total - len(unaligned)
		value, coherence := "low", 0.0
		switch {
		case total == 0:
			value = "unknown"
		case 10*aligned >= 7*total:
			value = "high"
		case 10*aligned >= 4*total:
			value = "moderate"
		}
		if total > 0 {
			coherence = float64(aligned) / float64(total)
		}
		if rep.EventsReviewed != total || !reflect.DeepEqual(rep.Unaligned, unaligned) || rep.Value != value || rep.CoherenceScore != coherence || rep.DriftsDetected != len(found) {
			t.Fatalf("round %d: report %+v, want %d events, unaligned %v, value %s", round, rep, total, unaligned, value)
		}
	}
}

// --- Listeners ---

func TestOn_OneUnsubscribeCalledTwiceLeavesTheOtherSubscription(t *testing.T) {
	n := New()
	heard := 0
	f := func(Event) { heard++ }
	u := n.On("event:chronicled", f)
	n.On("event:chronicled", f)
	u()
	u()
	mustChronicle(t, n, milestone("e1", 1))
	if heard != 1 {
		t.Errorf("heard %d, want 1", heard)
	}
}

func TestOn_AListenerThatPanicsDoesNotStopTheOthers(t *testing.T) {
	n := New()
	heard := 0
	n.On("event:chronicled", func(Event) { panic("listener fault") })
	n.On("event:chronicled", func(Event) { heard++ })
	mustChronicle(t, n, milestone("e1", 1))
	if heard != 1 || len(n.Events()) != 1 {
		t.Errorf("heard %d, %d events", heard, len(n.Events()))
	}
}

func TestOn_AListenerThatUnsubscribesItselfDoesNotMakeTheNextOneSkipped(t *testing.T) {
	n := New()
	heard := 0
	var u func()
	u = n.On("event:chronicled", func(Event) { u() })
	n.On("event:chronicled", func(Event) { heard++ })
	mustChronicle(t, n, milestone("e1", 1), milestone("e2", 2))
	if heard != 2 {
		t.Errorf("heard %d, want 2", heard)
	}
}

func TestOn_AListenerMayCallTheNarrative(t *testing.T) {
	n := New()
	chapters := 0
	n.On("event:chronicled", func(Event) { chapters = len(n.Chapters()) })
	mustChronicle(t, n, milestone("e1", 1))
	if chapters != 1 {
		t.Errorf("a listener could not read the chapters: %d", chapters)
	}
}

// --- Several goroutines ---

func TestConcurrentUse(t *testing.T) {
	n := New(WithChapterMinEvents(2))
	a := mustTrack(t, n, "a", "fast database", "reliable database")
	n.On("arc:updated", func(Event) {})
	var wg sync.WaitGroup
	for g := 0; g < 8; g++ {
		wg.Add(1)
		go func(g int) {
			defer wg.Done()
			for i := 0; i < 25; i++ {
				id := fmt.Sprintf("e%d-%d", g, i)
				kind := Milestone
				if i%5 == 0 {
					kind = Shift
				}
				_ = n.Chronicle(ChronicleEvent{Kind: kind, ID: id, Timestamp: float64(i), Title: "t"})
				_, _ = n.AdvanceArc(a.ID, id, "fast ice")
				n.Chapters()
				n.DetectDrift()
				n.Status()
				_, _ = n.GenerateReport("r", 0, 30)
			}
		}(g)
	}
	wg.Wait()
	if got := len(n.Events()); got != 200 {
		t.Errorf("%d events, want 200", got)
	}
	if got := len(n.Arcs()[0].Events); got != 200 {
		t.Errorf("%d events on the arc, want 200", got)
	}
	if n.Status().ReportsGenerated != 200 {
		t.Errorf("%d reports, want 200", n.Status().ReportsGenerated)
	}
}
