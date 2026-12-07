package synthesizer

// Rewritten 7 Dec 2026 with the package: the 19 tests before were of another
// design (sources of concepts fetched concurrently, every concept paired with
// every one that looked alike), which the spec does not ask for. These follow
// the rules proved in Lean on a model (Level9.lean, synthesizer_*) and the
// TypeScript and Python tests.

import (
	"errors"
	"fmt"
	"math"
	"reflect"
	"sort"
	"strings"
	"sync"
	"testing"
)

func P(name string, props ...string) Primitive { return Primitive{Name: name, Properties: props} }

func R(from, to string, typ ...string) Relationship {
	if len(typ) == 0 {
		return Relationship{from, to, "composes"}
	}
	return Relationship{from, to, typ[0]}
}

func D(id string, prims []Primitive, rels ...Relationship) Domain {
	return Domain{ID: id, Name: strings.ToUpper(id), Primitives: prims, Relationships: rels}
}

func music() Domain {
	return D("music", []Primitive{P("melody", "temporal", "sequential", "expressive"),
		P("harmony", "simultaneous", "layered", "expressive"), P("rhythm", "temporal", "periodic", "structural")},
		R("melody", "harmony"), R("rhythm", "melody", "constrains"))
}

func cookingPrims() []Primitive {
	return []Primitive{P("recipe", "sequential", "temporal", "procedural"),
		P("flavor", "layered", "simultaneous", "sensory"), P("timing", "temporal", "periodic", "critical")}
}

func cooking() Domain {
	return D("cooking", cookingPrims(), R("recipe", "flavor"), R("timing", "recipe", "constrains"))
}

// a fusion (x with u), a bridge (y with v) and a gap (z)
func left() Domain  { return D("left", []Primitive{P("x", "p", "q"), P("y", "r", "s"), P("z", "zz")}) }
func right() Domain { return D("right", []Primitive{P("u", "p", "q"), P("v", "r", "s", "m")}) }

func syn(t *testing.T, domains []Domain, opts ...Option) *Synthesizer {
	t.Helper()
	s := New(opts...)
	for _, d := range domains {
		if err := s.AddDomain(d); err != nil {
			t.Fatal(err)
		}
	}
	return s
}

func pairs(isos []Isomorphism) string {
	out := []string{}
	for _, iso := range isos {
		for _, m := range iso.Mappings {
			out = append(out, fmt.Sprintf("%s=%s:%v", m.PrimitiveA, m.PrimitiveB, m.StructuralSimilarity))
		}
	}
	return strings.Join(out, " ")
}

func gapsOf(gs []Gap) string {
	out := []string{}
	for _, g := range gs {
		out = append(out, fmt.Sprintf("%s>%s:%s", g.SourceDomain, g.TargetDomain, g.AnalogousConcept))
	}
	return strings.Join(out, " ")
}

func kinds(as []Abstraction) string {
	out := []string{}
	for _, a := range as {
		out = append(out, fmt.Sprintf("%s:%s:%v", a.Kind, strings.Join(a.SourceConcepts, "="), a.Novelty))
	}
	return strings.Join(out, " ")
}

func want(t *testing.T, got, exp interface{}) {
	t.Helper()
	if !reflect.DeepEqual(got, exp) {
		t.Fatalf("got %v, want %v", got, exp)
	}
}

// --- The worked example ---

func TestTheWorkedExampleIsAnExactIsomorphism(t *testing.T) {
	snap := syn(t, []Domain{music(), cooking()}).Synthesize()
	want(t, len(snap.Isomorphisms), 1)
	iso := snap.Isomorphisms[0]
	want(t, iso.DomainA+">"+iso.DomainB, "music>cooking")
	want(t, pairs(snap.Isomorphisms), "melody=recipe:0.7 harmony=flavor:0.7 rhythm=timing:0.7")
	want(t, iso.Mappings[0].SharedProperties, []string{"temporal", "sequential"})
	want(t, []interface{}{iso.Confidence, iso.Preserved, iso.Exact}, []interface{}{0.7, 2, true})
	want(t, len(snap.Gaps), 0)
	got := []string{}
	for _, a := range snap.Abstractions {
		got = append(got, fmt.Sprintf("%s %s %v %v %v", a.Kind, a.Name, a.Novelty, a.Utility, a.Feasibility))
	}
	want(t, got, []string{"fusion melody-recipe-fusion 0.65 0.7 0.85", "fusion harmony-flavor-fusion 0.65 0.7 0.85",
		"fusion rhythm-timing-fusion 0.65 0.7 0.85"})
	want(t, snap.Abstractions[0].SourceDomains, []string{"music", "cooking"})
}

func TestARelationshipThatIsNotCarriedMakesItNotExact(t *testing.T) {
	turned := D("cooking", cookingPrims(), R("flavor", "recipe"), R("timing", "recipe", "constrains"))
	iso := syn(t, []Domain{music(), turned}).FindIsomorphisms()[0]
	want(t, []interface{}{len(iso.Mappings), iso.Preserved, iso.Exact}, []interface{}{3, 1, false})
}

func TestAPrimitiveLeftOutMakesItNotExact(t *testing.T) {
	more := D("cooking", append(cookingPrims(), P("garnish", "visual")), R("recipe", "flavor"), R("timing", "recipe", "constrains"))
	s := syn(t, []Domain{music(), more})
	want(t, s.FindIsomorphisms()[0].Exact, false)
	want(t, gapsOf(s.IdentifyGaps()), "cooking>music:garnish")
}

// --- The mapping ---

func TestNoPrimitiveIsThePartnerOfTwo(t *testing.T) {
	// Until 7 Dec 2026 this package paired every concept with every one that looked alike.
	s := syn(t, []Domain{D("a", []Primitive{P("x", "p", "q"), P("y", "p", "q")}), D("b", []Primitive{P("u", "p", "q"), P("w", "zz")})})
	want(t, pairs(s.FindIsomorphisms()), "x=u:0.6")
	want(t, gapsOf(s.IdentifyGaps()), "a>b:y b>a:w")
}

func TestAPropertyListedTwiceCountsOnce(t *testing.T) {
	m := syn(t, []Domain{D("a", []Primitive{P("x", "p", "p", "q")}), D("b", []Primitive{P("u", "p", "q")})}).FindIsomorphisms()[0].Mappings[0]
	want(t, m.StructuralSimilarity, 0.6)
	want(t, m.SharedProperties, []string{"p", "q"})
}

func TestAMappedPrimitiveIsNoGap(t *testing.T) {
	a := D("a", []Primitive{P("x", "p", "q", "r", "s", "t")}, R("x", "x"))
	b := D("b", []Primitive{P("u", "p", "z1", "z2", "z3", "z4", "z5")}, R("u", "u"))
	snap := syn(t, []Domain{a, b}).Synthesize()
	want(t, pairs(snap.Isomorphisms), "x=u:0.46")
	want(t, len(snap.Gaps), 0)
	want(t, len(snap.Abstractions), 1)
	q := snap.Abstractions[0]
	want(t, []interface{}{q.Kind, q.Novelty, q.Utility, q.Feasibility}, []interface{}{"bridge", 0.74, 0.638, 0.76})
}

func TestEveryPrimitiveIsMappedOrAGapAndNeverBoth(t *testing.T) {
	snap := syn(t, []Domain{left(), right()}).Synthesize()
	want(t, pairs(snap.Isomorphisms), "x=u:0.6 y=v:0.4")
	want(t, gapsOf(snap.Gaps), "left>right:z")
	g := snap.Gaps[0]
	want(t, g.MissingConcept, "z-in-right")
	if !strings.Contains(g.Reason, "'z'") {
		t.Fatal(g.Reason)
	}
}

func TestAPairBelowTheThresholdIsNotMappedAndAZeroNeverIs(t *testing.T) {
	a, b := D("a", []Primitive{P("x", "p", "q", "r")}), D("b", []Primitive{P("u", "p", "m", "n")}) // one of five: 0.12
	want(t, len(syn(t, []Domain{a, b}).FindIsomorphisms()), 0)
	want(t, pairs(syn(t, []Domain{a, b}, WithSimilarityThreshold(0.12)).FindIsomorphisms()), "x=u:0.12")
	want(t, len(syn(t, []Domain{a, D("b", []Primitive{P("u", "m")})}, WithSimilarityThreshold(0)).FindIsomorphisms()), 0)
}

func TestTheBestFreePartnerIsTakenAndTheFirstOfEquals(t *testing.T) {
	b := D("b", []Primitive{P("half", "p"), P("first", "p", "q"), P("second", "p", "q")})
	want(t, pairs(syn(t, []Domain{D("a", []Primitive{P("x", "p", "q")}), b}).FindIsomorphisms()), "x=first:0.6")
}

func TestConnectionsCountForFourTenths(t *testing.T) {
	a := D("a", []Primitive{P("x"), P("y")}, R("x", "y"), R("x", "y", "feeds"))
	b := D("b", []Primitive{P("u"), P("v")}, R("u", "v"))
	want(t, pairs(syn(t, []Domain{a, b}, WithSimilarityThreshold(0.1)).FindIsomorphisms()), "x=u:0.2 y=v:0.2")
}

// --- The abstractions ---

func TestAbstractionsComeMostNovelFirstAndEqualsKeepTheirOrder(t *testing.T) {
	// Until 7 Dec 2026 this package cut the list at the cap before it ranked it.
	snap := syn(t, []Domain{left(), right()}).Synthesize()
	want(t, kinds(snap.Abstractions), "bridge:y=v:0.8 transpose:z:0.8 fusion:x=u:0.7")
	tr := snap.Abstractions[1]
	want(t, []interface{}{tr.Name, tr.SourceDomains, tr.Utility, tr.Feasibility},
		[]interface{}{"z-transposed-to-right", []string{"left", "right"}, 0.6, 0.5})
}

func TestNoMoreAbstractionsThanTheCapAndTheMostNovelAreKept(t *testing.T) {
	want(t, kinds(syn(t, []Domain{left(), right()}, WithMaxAbstractions(2)).GenerateAbstractions()), "bridge:y=v:0.8 transpose:z:0.8")
	want(t, kinds(syn(t, []Domain{left(), right()}, WithMaxAbstractions(1)).GenerateAbstractions()), "bridge:y=v:0.8")
}

func TestAnAbstractionBelowTheNoveltyThresholdIsLeftOut(t *testing.T) {
	want(t, len(syn(t, []Domain{left(), right()}, WithNoveltyThreshold(0.7)).GenerateAbstractions()), 3)
	want(t, kinds(syn(t, []Domain{left(), right()}, WithNoveltyThreshold(0.75)).GenerateAbstractions()), "bridge:y=v:0.8 transpose:z:0.8")
	want(t, len(syn(t, []Domain{left(), right()}, WithNoveltyThreshold(0.81)).GenerateAbstractions()), 0)
}

func TestAPairScoringTwoTenthsOrLessGivesNoAbstraction(t *testing.T) {
	a, b := D("a", []Primitive{P("x", "p", "q")}), D("b", []Primitive{P("u", "p", "m")}) // one of three: 0.2
	snap := syn(t, []Domain{a, b}, WithSimilarityThreshold(0.1)).Synthesize()
	want(t, pairs(snap.Isomorphisms), "x=u:0.2")
	want(t, len(snap.Gaps)+len(snap.Abstractions), 0)
}

// --- Calls do not pile up ---

func TestSynthesizingTwiceFindsTheSameAndNoMore(t *testing.T) {
	s := syn(t, []Domain{left(), right()})
	first, second, third := s.Synthesize(), s.Synthesize(), s.Synthesize()
	want(t, []int{len(first.Abstractions), len(second.Abstractions), len(third.Abstractions)}, []int{3, 3, 3})
	want(t, second.Abstractions, first.Abstractions)
	want(t, second.Gaps, first.Gaps)
	want(t, s.Status(), Status{Domains: 2, Isomorphisms: 1, Gaps: 1, Abstractions: 3, Snapshots: 3})
}

func TestEachStepLooksAtTheDomainsAsTheyAreNow(t *testing.T) {
	s := syn(t, []Domain{left(), right()})
	want(t, []int{len(s.IdentifyGaps()), len(s.GenerateAbstractions()), len(s.Isomorphisms()), len(s.Gaps()), len(s.Abstractions())}, []int{1, 3, 0, 1, 3})
	s.RemoveDomain("right")
	want(t, []int{len(s.GenerateAbstractions()), len(s.Abstractions()), len(s.Gaps())}, []int{0, 0, 1})
	want(t, len(s.IdentifyGaps())+len(s.FindIsomorphisms()), 0)
}

func TestThreeDomainsAreTakenTwoByTwoInOrder(t *testing.T) {
	s := syn(t, []Domain{D("a", []Primitive{P("x", "p")}), D("b", []Primitive{P("y", "p")}), D("c", []Primitive{P("z", "p"), P("w", "other")})})
	got := []string{}
	for _, i := range s.FindIsomorphisms() {
		got = append(got, i.DomainA+i.DomainB)
	}
	want(t, got, []string{"ab", "ac", "bc"})
	want(t, gapsOf(s.IdentifyGaps()), "c>a:w c>b:w")
}

// --- Domains ---

func TestADomainOfTheSameIDIsReplacedAndKeepsItsPlace(t *testing.T) {
	s := syn(t, []Domain{D("a", []Primitive{P("x", "p")}), D("b", []Primitive{P("y", "p")})})
	if err := s.AddDomain(D("a", []Primitive{P("x2", "p"), P("extra", "e")})); err != nil {
		t.Fatal(err)
	}
	want(t, s.DomainIDs(), []string{"a", "b"})
	isos := s.FindIsomorphisms()
	want(t, isos[0].DomainA+isos[0].DomainB+" "+pairs(isos), "ab x2=y:0.6")
}

func TestADomainThatCannotBeTakenIsRefusedAndNothingChanges(t *testing.T) {
	s := syn(t, []Domain{D("a", []Primitive{P("x", "p")})})
	heard := 0
	s.On("domain:added", func(Event) { heard++ })
	bad := []Domain{
		{ID: "", Name: "A"},
		{ID: "b", Name: ""},
		D("a", []Primitive{P("x", "p"), P("x", "q")}),
		D("b", []Primitive{P("", "p")}),
		D("b", []Primitive{P("x", "p")}, R("ghost", "x")),
		D("b", []Primitive{P("x", "p")}, R("x", "ghost")),
	}
	for _, d := range bad {
		if err := s.AddDomain(d); !errors.Is(err, ErrDomain) {
			t.Fatalf("%+v: got %v", d, err)
		}
	}
	want(t, heard, 0)
	want(t, s.DomainIDs(), []string{"a"})
	want(t, pairs(syn(t, []Domain{D("a", []Primitive{P("x", "p")}), D("b", []Primitive{P("y", "p")})}).FindIsomorphisms()), "x=y:0.6")
}

func TestARelationshipGivenTwiceCountsOnce(t *testing.T) {
	a := D("a", []Primitive{P("x"), P("y")}, R("x", "y"), R("x", "y"))
	b := D("b", []Primitive{P("u"), P("v")}, R("u", "v"))
	isos := syn(t, []Domain{a, b}).FindIsomorphisms()
	want(t, pairs(isos), "x=u:0.4 y=v:0.4")
	want(t, []interface{}{isos[0].Preserved, isos[0].Exact}, []interface{}{1, true})
}

func TestTheDomainIsKeptAsItWasGivenAndWhatIsHandedOutIsACopy(t *testing.T) {
	prims := []Primitive{P("x", "p"), P("spare", "zz")}
	s := syn(t, []Domain{D("a", prims[:1]), D("b", []Primitive{P("u", "p"), P("w", "zz")})})
	prims[0] = P("changed", "zz")
	want(t, pairs(s.FindIsomorphisms()), "x=u:0.6")
	out := s.Synthesize()
	out.Isomorphisms[0].Mappings[0].PrimitiveA = "written"
	out.Abstractions[0].SourceConcepts[0] = "written"
	want(t, pairs(s.Isomorphisms()), "x=u:0.6")
	want(t, strings.Contains(kinds(s.Abstractions())+kinds(s.Snapshots()[0].Abstractions), "written"), false)
}

func TestRemoveSaysWhetherTheDomainWasThere(t *testing.T) {
	s := syn(t, []Domain{left()})
	heard := []string{}
	s.On("domain:removed", func(e Event) { heard = append(heard, e.Domain) })
	s.On("domain:added", func(e Event) { heard = append(heard, "+"+e.Domain) })
	want(t, []bool{s.RemoveDomain("left"), s.RemoveDomain("left")}, []bool{true, false})
	_ = s.AddDomain(right())
	want(t, heard, []string{"left", "+right"})
}

// --- Config ---

func TestAnOptionThatMakesNoSenseIsIgnored(t *testing.T) {
	for _, bad := range []float64{math.NaN(), -0.1, 1.5, math.Inf(1)} {
		s := syn(t, []Domain{left(), right()}, WithSimilarityThreshold(bad), WithNoveltyThreshold(bad))
		want(t, []int{len(s.FindIsomorphisms()[0].Mappings), len(s.GenerateAbstractions())}, []int{2, 3})
	}
	for _, bad := range []int{0, -1} {
		s := syn(t, []Domain{left(), right()}, WithMaxAbstractions(bad), WithMaxSnapshots(bad))
		for i := 0; i < 60; i++ {
			s.Synthesize()
		}
		want(t, []int{len(s.Abstractions()), len(s.Snapshots())}, []int{3, 50})
	}
}

// --- Snapshots, events, destroy ---

func TestTheNewestSnapshotsAreKept(t *testing.T) {
	s := syn(t, []Domain{left()}, WithMaxSnapshots(3))
	made := []Snapshot{}
	for k := 0; k < 5; k++ {
		if k == 3 {
			_ = s.AddDomain(right())
		}
		made = append(made, s.Synthesize())
	}
	kept := s.Snapshots()
	want(t, kept, made[2:])
	want(t, []int{kept[0].DomainsAnalyzed, kept[1].DomainsAnalyzed, kept[2].DomainsAnalyzed}, []int{1, 2, 2})
	if kept[0].Timestamp.IsZero() {
		t.Fatal("no timestamp")
	}
}

func TestEventsComeInOrderOnceEverythingIsInPlace(t *testing.T) {
	s := syn(t, []Domain{left(), right()})
	heard := []string{}
	for _, e := range []string{"isomorphism:found", "gap:identified", "abstraction:generated", "synthesis:complete"} {
		s.On(e, func(ev Event) {
			st := s.Status()
			heard = append(heard, fmt.Sprintf("%s %d %d", ev.Type, st.Abstractions, st.Snapshots))
		})
	}
	var told *Snapshot
	s.On("synthesis:complete", func(ev Event) { told = ev.Snapshot })
	snap := s.Synthesize()
	want(t, heard, []string{"isomorphism:found 3 1", "gap:identified 3 1", "abstraction:generated 3 1",
		"abstraction:generated 3 1", "abstraction:generated 3 1", "synthesis:complete 3 1"})
	want(t, *told, snap)
	n := 0
	stop := s.On("gap:identified", func(Event) { n++ })
	s.IdentifyGaps()
	stop()
	stop()
	s.IdentifyGaps()
	want(t, n, 1)
}

func TestAListenerThatPanicsDoesNotStopTheOthersAndEachSubscriptionIsItsOwn(t *testing.T) {
	s := syn(t, []Domain{left(), right()})
	n := 0
	f := func(Event) { n++ }
	s.On("gap:identified", func(Event) { panic("listener fault") })
	stop := s.On("gap:identified", f)
	s.On("gap:identified", f)
	stop()
	stop()
	want(t, len(s.IdentifyGaps()), 1)
	want(t, n, 1)
}

func TestDestroyForgetsEverything(t *testing.T) {
	s := syn(t, []Domain{left(), right()})
	heard := 0
	s.On("synthesis:complete", func(Event) { heard++ })
	s.Synthesize()
	s.Destroy()
	want(t, s.Status(), Status{})
	want(t, len(s.Snapshots())+len(s.Abstractions())+len(s.DomainIDs()), 0)
	_ = s.AddDomain(left())
	s.Synthesize()
	want(t, []int{heard, s.Status().Snapshots}, []int{1, 1})
}

func TestManyGoroutinesAtOnce(t *testing.T) {
	s := syn(t, []Domain{left(), right()})
	s.On("synthesis:complete", func(Event) { s.Status() })
	var wg sync.WaitGroup
	for i := 0; i < 16; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			for k := 0; k < 20; k++ {
				switch (i + k) % 5 {
				case 0:
					_ = s.AddDomain(D(fmt.Sprintf("d%d", i%3), []Primitive{P("x", "p", "q")}))
				case 1:
					s.RemoveDomain(fmt.Sprintf("d%d", i%3))
				case 2:
					s.Synthesize()
				case 3:
					s.GenerateAbstractions()
					s.Snapshots()
				default:
					s.On("gap:identified", func(Event) {})()
				}
			}
		}(i)
	}
	wg.Wait()
	if len(s.Snapshots()) > 50 {
		t.Fatal("more snapshots than the cap")
	}
}

// --- The rules on many domains (Level9.lean) ---

func someDomains(seed int) []Domain {
	x := (uint64(seed)*2654435761 + 40503) % (1 << 32)
	nxt := func(n int) int {
		x = (x*1103515245 + 12345) % (1 << 31)
		return int(x>>8) % n
	}
	out := []Domain{}
	count := 2 + nxt(2)
	for d := 0; d < count; d++ {
		names := []string{}
		for k, n := 0, nxt(5); k < n; k++ {
			names = append(names, fmt.Sprintf("p%d", k))
		}
		prims := []Primitive{}
		for _, nm := range names {
			props := []string{}
			for k, n := 0, nxt(4); k < n; k++ {
				props = append(props, fmt.Sprintf("q%d", nxt(4)))
			}
			prims = append(prims, P(nm, props...))
		}
		rels := []Relationship{}
		if len(names) > 0 {
			for k, n := 0, nxt(5); k < n; k++ {
				from := names[nxt(len(names))]
				to := names[nxt(len(names))]
				rels = append(rels, R(from, to, fmt.Sprintf("k%d", nxt(2))))
			}
		}
		out = append(out, D(fmt.Sprintf("d%d", d), prims, rels...))
	}
	return out
}

func TestTheRulesHoldOnManyDomains(t *testing.T) {
	exacts := 0
	for seed := 0; seed < 400; seed++ {
		doms := someDomains(seed)
		threshold := []float64{0, 0.1, 0.3, 0.5}[seed%4]
		limit := []int{1, 2, 5, 50}[seed/4%4]
		novelty := []float64{0.2, 0.75}[seed%2]
		opts := []Option{WithSimilarityThreshold(threshold), WithNoveltyThreshold(novelty)}
		snap := syn(t, doms, append(opts, WithMaxAbstractions(limit))...).Synthesize()
		byID := map[string]Domain{}
		for _, d := range doms {
			byID[d.ID] = d
		}
		for _, iso := range snap.Isomorphisms {
			a, b := byID[iso.DomainA], byID[iso.DomainB]
			l, r := map[string]string{}, map[string]bool{}
			for _, m := range iso.Mappings {
				// synthesizer_mapping_one_to_one_left, _right, synthesizer_mapping_within
				if _, twice := l[m.PrimitiveA]; twice || r[m.PrimitiveB] {
					t.Fatalf("seed %d: not one to one: %v", seed, iso.Mappings)
				}
				l[m.PrimitiveA], r[m.PrimitiveB] = m.PrimitiveB, true
				if !(m.StructuralSimilarity > 0 && m.StructuralSimilarity <= 1 && m.StructuralSimilarity >= threshold) {
					t.Fatalf("seed %d: a pair below the threshold: %v", seed, m)
				}
			}
			// synthesizer_mapped_or_gap, synthesizer_gap_exact
			namesA, namesB := []string{}, []string{}
			for k := range l {
				namesA = append(namesA, k)
			}
			for k := range r {
				namesB = append(namesB, k)
			}
			gapsA, gapsB := 0, 0
			for _, g := range snap.Gaps {
				if g.SourceDomain == a.ID && g.TargetDomain == b.ID {
					namesA = append(namesA, g.AnalogousConcept)
					gapsA++
				}
				if g.SourceDomain == b.ID && g.TargetDomain == a.ID {
					namesB = append(namesB, g.AnalogousConcept)
					gapsB++
				}
			}
			all := func(d Domain) []string {
				out := []string{}
				for _, p := range d.Primitives {
					out = append(out, p.Name)
				}
				sort.Strings(out)
				return out
			}
			sort.Strings(namesA)
			sort.Strings(namesB)
			if !reflect.DeepEqual(namesA, all(a)) || !reflect.DeepEqual(namesB, all(b)) {
				t.Fatalf("seed %d: mapped and gaps are not the primitives: %v %v", seed, namesA, namesB)
			}
			// synthesizer_exact_is_isomorphism
			if iso.Exact {
				exacts++
				image, relsB := map[Relationship]bool{}, map[Relationship]bool{}
				for _, q := range a.Relationships {
					image[Relationship{l[q.From], l[q.To], q.Type}] = true
				}
				for _, q := range b.Relationships {
					relsB[q] = true
				}
				if gapsA+gapsB != 0 || !reflect.DeepEqual(image, relsB) {
					t.Fatalf("seed %d: exact, and not an isomorphism", seed)
				}
			}
		}
		// synthesizer_abstractions_ranked, _capped, synthesizer_kept_is_novel_candidate, synthesizer_most_novel_kept
		everything := syn(t, doms, append(opts, WithMaxAbstractions(1000000))...).GenerateAbstractions()
		if len(snap.Abstractions) > limit || !reflect.DeepEqual(snap.Abstractions, everything[:len(snap.Abstractions)]) ||
			(len(snap.Abstractions) < limit && len(snap.Abstractions) != len(everything)) {
			t.Fatalf("seed %d: what is kept is not the head of what there is", seed)
		}
		for i, q := range everything {
			// synthesizer_scores_in_range
			for _, v := range []float64{q.Novelty, q.Utility, q.Feasibility} {
				if v < 0 || v > 1 {
					t.Fatalf("seed %d: a score out of range: %+v", seed, q)
				}
			}
			if q.Novelty < novelty || (i > 0 && everything[i-1].Novelty < q.Novelty) {
				t.Fatalf("seed %d: not ranked, or not novel enough", seed)
			}
		}
	}
	if exacts == 0 {
		t.Fatal("no exact isomorphism among the cases")
	}
}
