package discoverer

// Rewritten 7 Dec 2026 with the package: the 19 tests before were of another
// design (domains with few primitives, candidates scored by tags), which the
// spec does not ask for. These follow the rules proved in Lean on a model
// (Level8.lean, discoverer_*) and the TypeScript and Python tests.

import (
	"errors"
	"fmt"
	"math"
	"strings"
	"sync"
	"testing"
)

type reg struct {
	id    string
	prims *[]Primitive
}

func (r reg) ID() string        { return r.id }
func (r reg) List() []Primitive { return append([]Primitive(nil), *r.prims...) }

func P(name string, level int, deps ...string) Primitive {
	return Primitive{Name: name, Level: level, ComposesFrom: deps}
}

func D(t *testing.T, prims []Primitive, opts ...Option) *Discoverer {
	t.Helper()
	d := New(opts...)
	if err := d.AddRegistry(reg{"r", &prims}); err != nil {
		t.Fatal(err)
	}
	return d
}

func pairs(gs []Gap) string {
	out := []string{}
	for _, g := range gs {
		out = append(out, fmt.Sprintf("%s+%s:%d", g.Pair[0], g.Pair[1], g.Frequency))
	}
	return strings.Join(out, " ")
}

func two() []Primitive { return []Primitive{P("x", 1, "a", "b", "c"), P("y", 1, "a", "b", "d")} }

var accept = CouncilFunc(func(Proposal) (Verdict, error) { return Verdict{true, 1.0, "Approved"}, nil })
var reject = CouncilFunc(func(Proposal) (Verdict, error) { return Verdict{false, 0.2, "Not convincing"}, nil })

func want(t *testing.T, got, exp string) {
	t.Helper()
	if got != exp {
		t.Fatalf("got %q, want %q", got, exp)
	}
}

func TestRegistryNeedsAnIDAndOnlyOneOfEach(t *testing.T) {
	d := New()
	none := []Primitive{}
	if d.AddRegistry(nil) == nil || d.AddRegistry(reg{"", &none}) == nil {
		t.Fatal("a registry with no id was taken")
	}
	if err := d.AddRegistry(reg{"r", &none}); err != nil {
		t.Fatal(err)
	}
	if err := d.AddRegistry(reg{"r", &none}); err == nil || !strings.Contains(err.Error(), "already registered") {
		t.Fatalf("a second registry of the same id: %v", err)
	}
	if d.Status().Registries != 1 || !d.RemoveRegistry("r") || d.RemoveRegistry("r") {
		t.Fatal("remove is true exactly when the registry was there")
	}
}

func TestPrimitivesOfEveryRegistryAreCountedTogether(t *testing.T) {
	d := New()
	a, b := []Primitive{two()[0]}, []Primitive{two()[1]}
	_ = d.AddRegistry(reg{"one", &a})
	want(t, pairs(d.Scan()), "")
	_ = d.AddRegistry(reg{"two", &b})
	want(t, pairs(d.Scan()), "a+b:2")
}

func TestGapIsAPairEnoughPrimitivesComposeFrom(t *testing.T) {
	want(t, pairs(D(t, two()).Scan()), "a+b:2")
	want(t, pairs(D(t, two(), WithGapThreshold(3)).Scan()), "")
}

func TestNameListedTwiceIsOneSighting(t *testing.T) {
	want(t, pairs(D(t, []Primitive{P("x", 1, "a", "a", "b", "d")}).Scan()), "")
	want(t, pairs(D(t, []Primitive{P("x", 1, "a", "a", "b", "d"), P("y", 1, "b", "a", "c")}).Scan()), "a+b:2")
}

func TestGapsComeMostFrequentFirstTiesByName(t *testing.T) {
	d := D(t, []Primitive{P("x", 1, "m", "n", "q1"), P("y", 1, "m", "n", "q2"), P("z", 1, "c", "d", "q3"),
		P("w", 1, "c", "d", "q4"), P("v", 1, "c", "d", "q5"), P("u", 1, "a", "b", "q6"), P("t", 1, "b", "a", "q7")})
	for i := 0; i < 20; i++ { // a map inside must not show in the order
		d.Scan()
		want(t, pairs(d.Gaps()), "c+d:3 a+b:2 m+n:2")
	}
}

func TestCoveredPairAndTakenNameAreNoGaps(t *testing.T) {
	want(t, pairs(D(t, append(two(), P("ab", 2, "b", "a", "a"))).Scan()), "")
	want(t, pairs(D(t, append(two(), P("a-b", 2))).Scan()), "")
}

func TestSuggestedLevelIsOneAboveTheHighestOfTheTwo(t *testing.T) {
	g := D(t, append(two(), P("a", 3), P("b", 5), P("b", 2))).Scan()[0]
	if g.SuggestedLevel != 6 || g.SuggestedName != "a-b" {
		t.Fatalf("%+v", g)
	}
	if l := D(t, two()).Scan()[0].SuggestedLevel; l != 1 {
		t.Fatalf("level %d with neither known", l)
	}
}

func TestGapsFollowTheRegistries(t *testing.T) {
	prims := two()
	d := New()
	_ = d.AddRegistry(reg{"r", &prims})
	told := 0
	d.On("gap:detected", func(Event) { told++ })
	want(t, pairs(d.Scan()), "a+b:2")
	prims = append(prims, P("z", 1, "a", "b", "e"))
	want(t, pairs(d.Scan()), "")
	want(t, pairs(d.Gaps()), "a+b:3")
	prims = append(prims, P("ab", 2, "a", "b"))
	d.Scan()
	if len(d.Gaps()) != 0 || d.Status().Gaps != 0 || told != 1 {
		t.Fatalf("gaps %v, told %d", d.Gaps(), told)
	}
}

func TestThresholdBelowOneCountsAsOne(t *testing.T) {
	for _, n := range []int{0, -3} {
		want(t, pairs(D(t, []Primitive{P("x", 1, "a", "b", "c")}, WithGapThreshold(n)).Scan()), "a+b:1 a+c:1 b+c:1")
	}
}

func TestGapGetsOneProposalADraftNumberedByItsDiscoverer(t *testing.T) {
	d := D(t, two(), WithCouncil(reject))
	told := 0
	d.On("proposal:created", func(e Event) {
		if e.Proposal.ID == "proposal-1" {
			told++
		}
	})
	first := d.Propose()
	if len(first) != 1 || first[0].ID != "proposal-1" || first[0].Name != "a-b" || first[0].Level != 1 ||
		first[0].ComposesFrom != [2]string{"a", "b"} || first[0].Status != Draft || told != 1 {
		t.Fatalf("%+v told %d", first, told)
	}
	if _, err := d.Submit("proposal-1"); err != nil {
		t.Fatal(err)
	}
	if len(d.Propose()) != 0 || len(d.Proposals()) != 1 {
		t.Fatal("a rejected gap got a second proposal")
	}
	if D(t, two()).Propose()[0].ID != "proposal-1" {
		t.Fatal("each discoverer numbers its own proposals")
	}
}

func TestWithNoCouncilSubmitIsRefused(t *testing.T) {
	d := D(t, two())
	id := d.Propose()[0].ID
	if _, err := d.Submit(id); !errors.Is(err, ErrNoCouncil) {
		t.Fatalf("no council: %v", err)
	}
	if p := d.Proposals()[0]; p.Status != Draft || p.EvaluationScore != nil {
		t.Fatalf("%+v", p)
	}
	if p, err := d.Submit(id, accept); err != nil || p.Status != Accepted || *p.EvaluationScore != 1.0 {
		t.Fatalf("%+v %v", p, err)
	}
}

func TestCouncilDecidesAndThatIsFinal(t *testing.T) {
	for _, c := range []struct {
		council Council
		other   Council
		status  ProposalStatus
	}{{accept, reject, Accepted}, {reject, accept, Rejected}} {
		d := D(t, two(), WithCouncil(c.council))
		heard := []string{}
		for _, e := range []string{"proposal:submitted", "proposal:accepted", "proposal:rejected"} {
			d.On(e, func(ev Event) { heard = append(heard, ev.Type) })
		}
		d.Propose()
		ps, err := d.SubmitAll()
		if err != nil || len(ps) != 1 || ps[0].Status != c.status {
			t.Fatalf("%+v %v", ps, err)
		}
		want(t, strings.Join(heard, " "), "proposal:submitted proposal:"+string(c.status))
		if _, err := d.Submit(ps[0].ID, c.other); !errors.Is(err, ErrNotDraft) {
			t.Fatalf("second submit: %v", err)
		}
		if d.Proposals()[0].Status != c.status {
			t.Fatal("a decided proposal changed")
		}
		if c.status == Rejected {
			want(t, d.Proposals()[0].RejectionReason, "Not convincing")
		}
	}
}

func TestScoreDecidesWithTheCouncil(t *testing.T) {
	low := CouncilFunc(func(Proposal) (Verdict, error) { return Verdict{Accepted: true, Score: 0.79}, nil })
	d := D(t, two(), WithAcceptanceThreshold(0.8))
	p, _ := d.Submit(d.Propose()[0].ID, low)
	if p.Status != Rejected || *p.EvaluationScore != 0.79 || !strings.Contains(p.RejectionReason, "below threshold") {
		t.Fatalf("%+v", p)
	}
	for _, bad := range []float64{math.NaN(), math.Inf(1)} {
		d := D(t, two())
		p, _ := d.Submit(d.Propose()[0].ID, CouncilFunc(func(Proposal) (Verdict, error) { return Verdict{Accepted: true, Score: bad}, nil }))
		if p.Status != Rejected || p.EvaluationScore != nil || p.RejectionReason != "No score given" {
			t.Fatalf("score %v: %+v", bad, p)
		}
	}
}

func TestCouncilThatFailsDecidesNothing(t *testing.T) {
	d := D(t, two())
	id := d.Propose()[0].ID
	down := errors.New("council is down")
	if _, err := d.Submit(id, CouncilFunc(func(Proposal) (Verdict, error) { return Verdict{}, down })); !errors.Is(err, down) {
		t.Fatalf("%v", err)
	}
	if d.Proposals()[0].Status != Draft {
		t.Fatal("stuck after a failing council")
	}
	if _, err := d.Submit(id, CouncilFunc(func(Proposal) (Verdict, error) { panic("boom") })); err == nil || !strings.Contains(err.Error(), "panicked") {
		t.Fatalf("%v", err)
	}
	if d.Proposals()[0].Status != Draft {
		t.Fatal("stuck after a panicking council")
	}
	if p, err := d.Submit(id, accept); err != nil || p.Status != Accepted {
		t.Fatalf("%+v %v", p, err)
	}
}

func TestUnknownProposal(t *testing.T) {
	if _, err := D(t, two()).Submit("proposal-9", accept); !errors.Is(err, ErrNotFound) {
		t.Fatalf("%v", err)
	}
}

func TestStatusAddsUp(t *testing.T) {
	d := D(t, append(two(), P("z", 1, "c", "d", "q"), P("w", 1, "c", "d", "r")))
	ps := d.Propose()
	_, _ = d.Submit(ps[0].ID, accept)
	if s := d.Status(); s != (Status{Registries: 1, Gaps: 2, Proposals: 2, Draft: 1, Accepted: 1}) {
		t.Fatalf("%+v", s)
	}
	_, _ = d.Submit(ps[1].ID, reject)
	if s := d.Status(); s.Draft+s.Submitted+s.Accepted+s.Rejected != s.Proposals || s.Rejected != 1 {
		t.Fatalf("%+v", s)
	}
}

func TestProposalsAreCopies(t *testing.T) {
	d := D(t, two(), WithCouncil(accept))
	p := d.Propose()[0]
	p.Status = Accepted
	d.Proposals()[0].Status = Rejected
	if d.Proposals()[0].Status != Draft {
		t.Fatal("a caller changed a proposal from outside")
	}
}

func TestListeners(t *testing.T) {
	d := D(t, two())
	calls := 0
	f := func(Event) { calls++ }
	off := d.On("gap:detected", f)
	d.On("gap:detected", f)
	d.On("gap:detected", func(Event) { panic("listener fault") })
	d.On("gap:detected", f)
	off()
	off()
	d.Scan()
	if calls != 2 {
		t.Fatalf("%d calls: one unsubscribe removes one subscription, and a panic stops nobody", calls)
	}
}

func TestDestroyForgetsEverything(t *testing.T) {
	d := D(t, two(), WithCouncil(accept))
	d.Propose()
	_, _ = d.SubmitAll()
	d.Destroy()
	if s := d.Status(); s != (Status{}) || len(d.Propose()) != 0 {
		t.Fatalf("%+v", s)
	}
}

func TestOneProposalPerGapFromManyGoroutines(t *testing.T) {
	d := D(t, two(), WithCouncil(accept))
	var wg sync.WaitGroup
	for i := 0; i < 16; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			d.Propose()
			_, _ = d.SubmitAll()
			d.Status()
		}()
	}
	wg.Wait()
	if ps := d.Proposals(); len(ps) != 1 || ps[0].Status != Accepted {
		t.Fatalf("%+v", ps)
	}
}
