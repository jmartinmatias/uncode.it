package mirror

// Rewritten 7 Dec 2026 with the brick: the 24 tests before were of another design (declared
// intents against observed actions, drift, coherence), which the spec does not ask for. These
// follow the rules proved in Lean on a model (Level10.lean, mirror_*) and the TypeScript tests.

import (
	"errors"
	"fmt"
	"math"
	"strings"
	"sync"
	"testing"
	"time"
)

var sample = System{ID: "sys-1", Name: "uncode-core", Domain: "programming-primitives"}

// attached gives a mirror attached to the sample system, with a clock that says 1, 2, 3 and so on.
func attached(t *testing.T, opts ...Option) *Mirror {
	t.Helper()
	n := int64(0)
	m := New(append([]Option{WithClock(func() time.Time { n++; return time.Unix(n, 0) })}, opts...)...)
	if err := m.Attach(sample); err != nil {
		t.Fatal(err)
	}
	return m
}

func step(desc string, confidence float64, evidence ...string) ReasoningStep {
	return ReasoningStep{ID: "step-" + desc, Description: desc, Evidence: evidence, Confidence: confidence}
}

// trace traces a decision of one step.
func trace(t *testing.T, m *Mirror, outcome, first string, evidence []string, alts ...string) TracedDecision {
	t.Helper()
	return traceC(t, m, outcome, first, 0.8, evidence, alts...)
}

func traceC(t *testing.T, m *Mirror, outcome, first string, confidence float64, evidence []string, alts ...string) TracedDecision {
	t.Helper()
	d, err := m.TraceDecision("about "+outcome, outcome, []ReasoningStep{step(first, confidence, evidence...)}, alts...)
	if err != nil {
		t.Fatal(err)
	}
	return d
}

func showBiases(bs []Bias) string {
	xs := []string{}
	for _, b := range bs {
		xs = append(xs, fmt.Sprintf("%s:%s:%d", b.Kind, b.Pattern, b.Frequency))
	}
	return strings.Join(xs, " | ")
}

func showSpots(ss []BlindSpot) string {
	xs := []string{}
	for _, s := range ss {
		xs = append(xs, fmt.Sprintf("%s:%s", s.Kind, s.Subject))
	}
	return strings.Join(xs, " | ")
}

func detect(t *testing.T, m *Mirror) []Bias {
	t.Helper()
	bs, err := m.DetectBiases()
	if err != nil {
		t.Fatal(err)
	}
	return bs
}

func spots(t *testing.T, m *Mirror) []BlindSpot {
	t.Helper()
	ss, err := m.FindBlindSpots()
	if err != nil {
		t.Fatal(err)
	}
	return ss
}

func want(t *testing.T, got, expected string) {
	t.Helper()
	if got != expected {
		t.Fatalf("got %q, want %q", got, expected)
	}
}

// --- Creation and attaching ---

func TestANewMirrorIsAttachedToNothingAndHoldsNothing(t *testing.T) {
	if s := New().Status(); s != (Status{}) {
		t.Fatalf("status %+v", s)
	}
}

func TestEverythingButAttachingIsRefusedBeforeAttaching(t *testing.T) {
	m := New()
	if _, err := m.TraceDecision("d", "o", []ReasoningStep{step("s", 0.5)}); !errors.Is(err, ErrNotAttached) {
		t.Fatal(err)
	}
	if _, err := m.DetectBiases(); !errors.Is(err, ErrNotAttached) {
		t.Fatal(err)
	}
	if _, err := m.FindBlindSpots(); !errors.Is(err, ErrNotAttached) {
		t.Fatal(err)
	}
	if _, err := m.WriteJournal("t"); !errors.Is(err, ErrNotAttached) {
		t.Fatal(err)
	}
}

func TestASystemWithoutIDOrNameIsRefused(t *testing.T) {
	m := New()
	for _, bad := range []System{{Name: "n"}, {ID: "i"}} {
		if err := m.Attach(bad); !errors.Is(err, ErrInvalid) {
			t.Fatalf("%+v: %v", bad, err)
		}
	}
	if m.Status().Attached {
		t.Fatal("attached")
	}
}

func TestAttachingIsToldOfAndASecondAttachIsRefused(t *testing.T) {
	m := New()
	heard := []string{}
	m.On("system:attached", func(e Event) { heard = append(heard, e.System.ID) })
	if err := m.Attach(sample); err != nil {
		t.Fatal(err)
	}
	if err := m.Attach(System{ID: "sys-2", Name: "other"}); !errors.Is(err, ErrAlreadyAttached) {
		t.Fatal(err)
	}
	if s := m.Status(); !s.Attached || s.SystemID != "sys-1" || len(heard) != 1 {
		t.Fatalf("%+v %v", s, heard)
	}
}

// --- Decision tracing ---

func TestADecisionIsKeptAsItWasGivenAndNumbered(t *testing.T) {
	m := attached(t)
	heard := []string{}
	m.On("decision:traced", func(e Event) { heard = append(heard, e.Decision.ID) })
	d, err := m.TraceDecision("Pick framework", "chose React", []ReasoningStep{step("compare", 0.9, "benchmarks"), step("decide", 0.8)}, "Vue", "Svelte")
	if err != nil {
		t.Fatal(err)
	}
	if d.Description != "Pick framework" || d.Outcome != "chose React" || len(d.Chain) != 2 || strings.Join(d.Alternatives, ",") != "Vue,Svelte" || d.SystemID != "sys-1" {
		t.Fatalf("%+v", d)
	}
	if d.ID != "dec-1" || d.Timestamp.Unix() != 1 {
		t.Fatalf("%+v", d)
	}
	if trace(t, m, "x", "look", nil).ID != "dec-2" || trace(t, attached(t), "x", "look", nil).ID != "dec-1" {
		t.Fatal("numbering")
	}
	if strings.Join(heard, ",") != "dec-1,dec-2" || len(m.Decisions()) != 2 || m.Decisions()[1].ID != "dec-2" {
		t.Fatalf("%v", heard)
	}
}

func TestWritingToWhatWasGivenOrHandedOutChangesNothingTraced(t *testing.T) {
	m := attached(t)
	evidence := []string{"e1"}
	chain := []ReasoningStep{{Description: "first", Evidence: evidence, Confidence: 0.5}}
	alts := []string{"a1"}
	d, _ := m.TraceDecision("d", "o", chain, alts...)
	chain[0].Description = "rewritten"
	evidence[0] = "other"
	alts[0] = "other"
	d.Chain[0].Description = "rewritten"
	d.Chain[0].Evidence[0] = "other"
	d.Alternatives[0] = "other"
	m.Decisions()[0].Chain[0].Evidence[0] = "other"
	now := m.Decisions()[0]
	if now.Chain[0].Description != "first" || now.Chain[0].Evidence[0] != "e1" || now.Alternatives[0] != "a1" {
		t.Fatalf("%+v", now)
	}
	for i := 0; i < 3; i++ {
		trace(t, m, "same", "p", nil)
	}
	bs := detect(t, m)
	bs[0].AffectedDecisions[0] = "other"
	if m.Biases()[0].AffectedDecisions[0] == "other" {
		t.Fatal("a bias handed out is the mirror's own")
	}
	e, _ := m.WriteJournal("j")
	e.BiasesFound[0].Pattern = "other"
	if m.Journal()[0].BiasesFound[0].Pattern == "other" {
		t.Fatal("an entry handed out is the mirror's own")
	}
}

func TestWhatIsTracedIsCheckedWhenItIsTraced(t *testing.T) {
	m := attached(t)
	if _, err := m.TraceDecision("d", "o", nil); !errors.Is(err, ErrInvalid) {
		t.Fatal(err)
	}
	for _, c := range []float64{math.NaN(), 1.5, -0.1, math.Inf(1)} {
		if _, err := m.TraceDecision("d", "o", []ReasoningStep{step("s", c)}); !errors.Is(err, ErrInvalid) {
			t.Fatalf("%v: %v", c, err)
		}
	}
	if len(m.Decisions()) != 0 || trace(t, m, "fine", "s", nil).ID != "dec-1" {
		t.Fatal("a refused decision is kept or takes a number")
	}
}

// --- Biases ---

func TestTheKeyOfAnOutcomeIsItsFirstThreeWordsInLowerCase(t *testing.T) {
	want(t, OutcomeKey("Chose Option A now"), "chose option a")
	want(t, OutcomeKey("GO"), "go")
	want(t, OutcomeKey(""), "")
	want(t, OutcomeKey("a  b c"), "a  b")
}

func TestAConfirmationBiasNeedsTheThresholdOfDecisionsOfOneKey(t *testing.T) {
	m := attached(t)
	trace(t, m, "ship it now", "a", nil)
	trace(t, m, "ship it now", "b", nil)
	trace(t, m, "wait", "c", nil)
	want(t, showBiases(detect(t, m)), "")
	trace(t, m, "Ship it NOW please", "d", nil)
	bs := detect(t, m)
	want(t, showBiases(bs), "confirmation:ship it now:3")
	want(t, strings.Join(bs[0].AffectedDecisions, ","), "dec-1,dec-2,dec-4")
}

func TestTheThresholdCanBeTwoAndABadOneCountsAsThree(t *testing.T) {
	two := attached(t, WithBiasThreshold(2))
	trace(t, two, "x", "a", nil)
	trace(t, two, "x", "b", nil)
	want(t, showBiases(detect(t, two)), "confirmation:x:2")
	for _, bad := range []int{1, 0, -3} {
		m := attached(t, WithBiasThreshold(bad))
		trace(t, m, "x", "a", nil)
		trace(t, m, "x", "b", nil)
		want(t, showBiases(detect(t, m)), "")
		trace(t, m, "x", "c", nil)
		want(t, showBiases(detect(t, m)), "confirmation:x:3")
	}
}

func TestEveryPatternIsReportedMostFrequentFirst(t *testing.T) {
	m := attached(t, WithBiasThreshold(2))
	for i, o := range []string{"p", "q", "p", "q", "q"} {
		trace(t, m, o, fmt.Sprintf("step %d", i), nil)
	}
	want(t, showBiases(detect(t, m)), "confirmation:q:3 | confirmation:p:2")
}

func TestAnAnchoringBiasNeedsTheThresholdOfChainsFromOnePremise(t *testing.T) {
	m := attached(t)
	trace(t, m, "o1", "same premise", nil)
	trace(t, m, "o2", "same premise", nil)
	trace(t, m, "o3", "other", nil)
	want(t, showBiases(detect(t, m)), "")
	trace(t, m, "o4", "same premise", nil)
	want(t, showBiases(detect(t, m)), "anchoring:same premise:3")
}

func TestARecencyBiasIsEvidenceInTwoOfTheLastThree(t *testing.T) {
	m := attached(t)
	trace(t, m, "o1", "s1", []string{"old"})
	trace(t, m, "o2", "s2", []string{"x"})
	trace(t, m, "o3", "s3", []string{"y", "z", "y"})
	trace(t, m, "o4", "s4", []string{"z", "y"})
	bs := detect(t, m)
	want(t, showBiases(bs), "recency:y, z:3")
	want(t, strings.Join(bs[0].AffectedDecisions, ","), "dec-2,dec-3,dec-4")
	trace(t, m, "o5", "s5", []string{"w"})
	want(t, showBiases(detect(t, m)), "recency:y, z:3")
	trace(t, m, "o6", "s6", nil)
	trace(t, m, "o7", "s7", nil)
	want(t, showBiases(detect(t, m)), "")
}

func TestTheOrderOfTheBiases(t *testing.T) {
	m := attached(t)
	for i := 0; i < 3; i++ {
		trace(t, m, "same", "premise", []string{"e"})
	}
	want(t, showBiases(detect(t, m)), "confirmation:same:3 | recency:e:3 | anchoring:premise:3")
	trace(t, m, "same", "premise", nil)
	want(t, showBiases(detect(t, m)), "confirmation:same:4 | anchoring:premise:4 | recency:e:3")
	want(t, showBiases(FindBiases(m.Decisions(), 4)), "confirmation:same:4 | anchoring:premise:4 | recency:e:3")
	if len(FindBiases(nil, 3)) != 0 {
		t.Fatal("biases of nothing")
	}
}

func TestWithFewerDecisionsThanTheThresholdThereIsNoBias(t *testing.T) {
	m := attached(t, WithBiasThreshold(5))
	for i := 0; i < 4; i++ {
		trace(t, m, fmt.Sprintf("o%d", i), fmt.Sprintf("s%d", i), []string{"e"})
	}
	want(t, showBiases(detect(t, m)), "")
}

// --- Detections do not pile up ---

func TestABiasIsListedOnceAndToldOfOnce(t *testing.T) {
	m := attached(t)
	told := []string{}
	m.On("bias:detected", func(e Event) { told = append(told, string(e.Bias.Kind)+":"+e.Bias.Pattern) })
	for i := 0; i < 3; i++ {
		trace(t, m, "same", fmt.Sprintf("s%d", i), nil)
	}
	detect(t, m)
	detect(t, m)
	detect(t, m)
	if len(m.Biases()) != 1 || m.Status().BiasesDetected != 1 {
		t.Fatalf("%v", m.Biases())
	}
	want(t, strings.Join(told, ","), "confirmation:same")
	trace(t, m, "same", "s3", nil)
	detect(t, m)
	if len(told) != 1 || m.Biases()[0].Frequency != 4 {
		t.Fatalf("%v %v", told, m.Biases())
	}
	for i := 0; i < 3; i++ {
		trace(t, m, "other thing", fmt.Sprintf("t%d", i), nil)
	}
	detect(t, m)
	want(t, strings.Join(told, ","), "confirmation:same,confirmation:other thing")
}

func TestABlindSpotIsListedOnceAndToldOfOnce(t *testing.T) {
	m := attached(t)
	spotted := []string{}
	m.On("blindspot:found", func(e Event) { spotted = append(spotted, string(e.BlindSpot.Kind)+":"+e.BlindSpot.Subject) })
	traceC(t, m, "a", "guess", 0.1, nil, "b")
	traceC(t, m, "c", "guess", 0.2, nil, "b")
	spots(t, m)
	spots(t, m)
	want(t, showSpots(m.BlindSpots()), "assumed:guess | unexplored:b")
	want(t, strings.Join(spotted, ","), "assumed:guess,unexplored:b")
	if m.Status().BlindSpotsFound != 2 {
		t.Fatal("status")
	}
	trace(t, m, "b", "sure", []string{"proof"})
	spots(t, m)
	want(t, showSpots(m.BlindSpots()), "assumed:guess")
}

// --- Blind spots ---

func TestAnAssumptionIsAStepBelowTheLineWithNoEvidence(t *testing.T) {
	m := attached(t)
	traceC(t, m, "a", "weak with evidence", 0.1, []string{"e"})
	traceC(t, m, "b", "at the line", 0.3, nil)
	traceC(t, m, "c", "just below", 0.29, nil)
	ss := spots(t, m)
	want(t, showSpots(ss), "assumed:just below")
	want(t, ss[0].Severity, "high")
}

func TestAnUnexploredAreaIsAnAlternativeNeverChosen(t *testing.T) {
	m := attached(t)
	trace(t, m, "a", "s", []string{"e"}, "b", "c", "b")
	trace(t, m, "c", "s", []string{"e"}, "a", "d")
	ss := spots(t, m)
	want(t, showSpots(ss), "unexplored:b | unexplored:d")
	if !strings.Contains(ss[0].Reason, "'b'") || ss[0].Severity != "medium" {
		t.Fatalf("%+v", ss[0])
	}
}

func TestANeglectedTopicIsOfTheFirstHalfAndNotOfTheSecond(t *testing.T) {
	m := attached(t)
	trace(t, m, "o1", "security", []string{"e"})
	trace(t, m, "o2", "cost", []string{"e"})
	trace(t, m, "o3", "speed", []string{"e"})
	want(t, showSpots(spots(t, m)), "")
	trace(t, m, "o4", "cost", []string{"e"})
	want(t, showSpots(spots(t, m)), "neglected:security")
	again := attached(t)
	for i, topic := range []string{"security", "cost", "security", "speed", "cost", "speed"} {
		trace(t, again, fmt.Sprintf("o-%d", i), topic, []string{"e"})
	}
	sp := spots(t, again)
	want(t, showSpots(sp), "neglected:security")
	if sp[0].LastConsidered.Unix() != 3 || sp[0].Severity != "low" {
		t.Fatalf("%+v", sp[0])
	}
}

func TestTheBlindSpotsComeMostSevereFirst(t *testing.T) {
	m := attached(t)
	trace(t, m, "o1", "dropped", []string{"e"}, "never")
	trace(t, m, "o2", "kept", []string{"e"})
	trace(t, m, "o3", "kept", []string{"e"})
	traceC(t, m, "o4", "hunch", 0, nil)
	ss := spots(t, m)
	want(t, showSpots(ss), "assumed:hunch | unexplored:never | neglected:dropped")
	want(t, ss[0].Severity+","+ss[1].Severity+","+ss[2].Severity, "high,medium,low")
	want(t, showSpots(FindBlindSpotsIn(m.Decisions())), showSpots(ss))
	if len(FindBlindSpotsIn(nil)) != 0 {
		t.Fatal("blind spots of nothing")
	}
}

// --- Journal ---

func TestAnEntryHoldsWhatWasLastFound(t *testing.T) {
	m := attached(t)
	empty, err := m.WriteJournal("Before anything")
	if err != nil || empty.ID != "jrn-1" || !strings.HasPrefix(empty.Reflection, "No decisions traced yet") || empty.InsightCount != 0 {
		t.Fatalf("%+v %v", empty, err)
	}
	if _, err := m.WriteJournal(""); !errors.Is(err, ErrInvalid) {
		t.Fatal(err)
	}
	for i := 0; i < 4; i++ {
		trace(t, m, "same", "premise", []string{"e"}, fmt.Sprintf("alt%d", i), fmt.Sprintf("more%d", i))
	}
	quiet, _ := m.WriteJournal("Not looked yet")
	if quiet.InsightCount != 0 || !strings.Contains(quiet.Reflection, "4 decision(s)") || !strings.Contains(quiet.Reflection, "none detected") {
		t.Fatalf("%+v", quiet)
	}
	detect(t, m)
	spots(t, m)
	e, _ := m.WriteJournal("Daily reflection")
	if e.Title != "Daily reflection" || e.ID != "jrn-3" || e.Timestamp.Unix() != 7 {
		t.Fatalf("%+v", e)
	}
	if len(e.BiasesFound) != 3 || len(e.BlindSpotsFound) != 8 || e.InsightCount != 11 {
		t.Fatalf("%+v", e)
	}
	want(t, e.Reflection, "Reflected on 4 decision(s). Found 3 bias(es) and 8 blind spot(s). Key patterns: confirmation, anchoring, recency.")
	j := m.Journal()
	if len(j) != 3 || j[0].ID != "jrn-1" || j[2].ID != "jrn-3" || m.Status().JournalEntries != 3 {
		t.Fatalf("%+v", j)
	}
}

func TestTheJournalKeepsTheLastEntriesUpToItsCapacity(t *testing.T) {
	m := attached(t, WithMaxJournalEntries(2))
	heard := 0
	m.On("journal:written", func(Event) { heard++ })
	for _, title := range []string{"Entry 1", "Entry 2", "Entry 3"} {
		if _, err := m.WriteJournal(title); err != nil {
			t.Fatal(err)
		}
	}
	j := m.Journal()
	if len(j) != 2 || j[0].Title != "Entry 2" || j[1].Title != "Entry 3" || heard != 3 {
		t.Fatalf("%+v", j)
	}
	for _, bad := range []int{0, -1} {
		b := attached(t, WithMaxJournalEntries(bad))
		_, _ = b.WriteJournal("a")
		_, _ = b.WriteJournal("b")
		if len(b.Journal()) != 2 {
			t.Fatalf("capacity %d", bad)
		}
	}
}

// --- Listeners and lifecycle ---

func TestAfterDestroyTheMirrorIsAsNew(t *testing.T) {
	m := attached(t)
	heard := 0
	m.On("decision:traced", func(Event) { heard++ })
	for i := 0; i < 3; i++ {
		trace(t, m, "same", "premise", []string{"e"}, "alt")
	}
	detect(t, m)
	spots(t, m)
	_, _ = m.WriteJournal("j")
	m.Destroy()
	if s := m.Status(); s != (Status{}) || len(m.Journal()) != 0 || len(m.Decisions()) != 0 {
		t.Fatalf("%+v", s)
	}
	if err := m.Attach(System{ID: "sys-2", Name: "second"}); err != nil {
		t.Fatal(err)
	}
	told := []string{}
	m.On("bias:detected", func(e Event) { told = append(told, string(e.Bias.Kind)) })
	for i := 0; i < 3; i++ {
		trace(t, m, "same", "premise", nil)
	}
	detect(t, m)
	if heard != 3 || m.Decisions()[0].ID != "dec-1" || m.Decisions()[0].SystemID != "sys-2" || strings.Join(told, ",") != "confirmation,anchoring" {
		t.Fatalf("%d %v", heard, told)
	}
}

func TestOneUnsubscribeCalledTwiceLeavesTheOtherSubscription(t *testing.T) {
	m := attached(t)
	n := 0
	f := func(Event) { n++ }
	u := m.On("decision:traced", f)
	m.On("decision:traced", f)
	u()
	u()
	trace(t, m, "x", "s", nil)
	if n != 1 {
		t.Fatalf("heard %d", n)
	}
}

func TestAListenerThatPanicsDoesNotStopTheOthersOrTheCall(t *testing.T) {
	m := attached(t)
	n := 0
	m.On("decision:traced", func(Event) { panic("listener fault") })
	m.On("decision:traced", func(Event) { n++ })
	trace(t, m, "x", "s", nil)
	if n != 1 || len(m.Decisions()) != 1 {
		t.Fatalf("heard %d", n)
	}
}

func TestAListenerMayCallTheMirror(t *testing.T) {
	m := attached(t)
	seen := 0
	m.On("decision:traced", func(Event) { seen = len(m.Decisions()) })
	trace(t, m, "x", "s", nil)
	if seen != 1 {
		t.Fatalf("saw %d", seen)
	}
}

func TestManyGoroutinesAtOnce(t *testing.T) {
	m := attached(t)
	var wg sync.WaitGroup
	for g := 0; g < 8; g++ {
		wg.Add(1)
		go func(g int) {
			defer wg.Done()
			for i := 0; i < 25; i++ {
				_, _ = m.TraceDecision("d", fmt.Sprintf("o%d", i%3), []ReasoningStep{step("s", 0.2)}, "alt")
				_, _ = m.DetectBiases()
				_, _ = m.FindBlindSpots()
				_, _ = m.WriteJournal("j")
				_ = m.Status()
			}
		}(g)
	}
	wg.Wait()
	ds := m.Decisions()
	ids := map[string]bool{}
	for _, d := range ds {
		ids[d.ID] = true
	}
	if len(ds) != 200 || len(ids) != 200 || len(m.Journal()) != DefaultMaxJournalEntries {
		t.Fatalf("%d decisions, %d ids, %d entries", len(ds), len(ids), len(m.Journal()))
	}
}
