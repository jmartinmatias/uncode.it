package philosopher

// Rewritten 8 Dec 2026 with the package: the 20 tests before were of another
// design (assumptions with a confidence read from sources, challenges and
// scenarios scored from them), which loaded no system and simulated no
// structural change. These follow the rules proved in Lean on a model
// (Level9.lean, philosopher_*) and the TypeScript and Python tests.

import (
	"errors"
	"fmt"
	"math/rand"
	"reflect"
	"strings"
	"sync"
	"testing"
)

func P(name string, level int, deps ...string) Primitive {
	return Primitive{Name: name, Level: level, DependsOn: deps}
}

func R(name string, applies ...string) Rule { return Rule{Name: name, AppliesTo: applies} }

func sample() []Primitive {
	id := P("identity", 0)
	id.Essential = true
	return []Primitive{
		id,
		P("compose", 0),
		P("pipe", 1, "identity", "compose"),
		P("map", 1, "identity", "compose"),
		P("filter", 1, "identity"),
		P("router", 2, "pipe"),
		P("pipeline", 2, "map"),
		P("orphan", 3),
	}
}

var sampleRules = []Rule{R("no-orphans", "orphan"), R("valid-deps", "ghost")}

func phil(t *testing.T, prims []Primitive, rules []Rule, opts ...Option) *Philosopher {
	t.Helper()
	ph := New(opts...)
	if err := ph.LoadSystem(System{Name: "s", Primitives: prims, Rules: rules}); err != nil {
		t.Fatal(err)
	}
	return ph
}

func chain(n int) []Primitive {
	out := []Primitive{P("n0", 0)}
	for i := 1; i < n; i++ {
		out = append(out, P(fmt.Sprintf("n%d", i), i, fmt.Sprintf("n%d", i-1)))
	}
	return out
}

func eq(t *testing.T, got, want interface{}, what string) {
	t.Helper()
	if s, ok := got.([]string); ok && len(s) == 0 {
		got = []string{}
	}
	if !reflect.DeepEqual(got, want) {
		t.Errorf("%s: got %v, want %v", what, got, want)
	}
}

func must(t *testing.T) func(Simulation, error) Simulation {
	return func(s Simulation, err error) Simulation {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
		return s
	}
}

func TestInitialStatusAndLoad(t *testing.T) {
	ph := New()
	eq(t, ph.Status(), Status{}, "initial status")
	var seen []string
	ph.On("system:loaded", func(e Event) { seen = append(seen, e.System) })
	if err := ph.LoadSystem(System{Name: "s", Primitives: sample(), Rules: sampleRules}); err != nil {
		t.Fatal(err)
	}
	eq(t, ph.Status(), Status{Loaded: true, SystemName: "s", Primitives: 8, Rules: 2}, "status after load")
	eq(t, seen, []string{"s"}, "system:loaded")
}

func TestNothingWorksBeforeASystemIsLoaded(t *testing.T) {
	ph := New()
	_, e1 := ph.GenerateQuestions()
	_, e2 := ph.SimulateRemoval("a")
	_, e3 := ph.SimulateMerge("a", "b")
	_, e4 := ph.SimulateRestructure("a", 1)
	_, e5 := ph.Propose("t", []Change{{Kind: Removal, Target: "a"}})
	for i, err := range []error{e1, e2, e3, e4, e5} {
		if !errors.Is(err, ErrNoSystem) {
			t.Errorf("call %d: got %v, want ErrNoSystem", i, err)
		}
	}
}

func TestLoadRefusesWhatIsNotASystem(t *testing.T) {
	ph := phil(t, []Primitive{P("a", 0)}, nil)
	bad := []System{
		{Name: ""},
		{Name: "   "},
		{Name: "x", Primitives: []Primitive{P("", 0)}},
		{Name: "x", Primitives: []Primitive{P("a", 0), P("a", 3, "zz")}},
		{Name: "x", Primitives: []Primitive{P("a", -1)}},
	}
	for i, sys := range bad {
		if err := ph.LoadSystem(sys); !errors.Is(err, ErrBadSystem) {
			t.Errorf("system %d: got %v, want ErrBadSystem", i, err)
		}
	}
	eq(t, ph.Status().SystemName, "s", "the system before is still the one loaded")
}

func TestAReloadReplacesTheSystemAndTheCopyIsItsOwn(t *testing.T) {
	prims := []Primitive{P("a", 0), P("b", 1, "a")}
	ph := phil(t, prims, nil)
	prims[1].DependsOn[0] = "zz" // the caller's own slice
	prims[0].Name = "changed"
	eq(t, must(t)(ph.SimulateRemoval("a")).Affected, []string{"b"}, "the philosopher keeps its own copy")
	if err := ph.LoadSystem(System{Name: "s2", Primitives: []Primitive{P("c", 0)}}); err != nil {
		t.Fatal(err)
	}
	if _, err := ph.SimulateRemoval("a"); !errors.Is(err, ErrNotFound) {
		t.Errorf("after a reload: got %v, want ErrNotFound", err)
	}
}

func TestRemovalFollowsTheDependentsNearestFirst(t *testing.T) {
	ph := phil(t, sample(), nil)
	sim := must(t)(ph.SimulateRemoval("identity"))
	eq(t, sim.Affected, []string{"pipe", "map", "filter", "router", "pipeline"}, "affected")
	eq(t, []int{sim.CascadeDepth, sim.BrokenDependencies}, []int{2, 3}, "depth and direct")
	eq(t, sim.Impact, Critical, "5 of 8")
	leaf := must(t)(ph.SimulateRemoval("orphan"))
	eq(t, leaf.Affected, []string{}, "a leaf affects nothing")
	eq(t, leaf.Impact, None, "a leaf has no impact")
	if _, err := ph.SimulateRemoval("ghost"); !errors.Is(err, ErrNotFound) {
		t.Errorf("unknown primitive: got %v", err)
	}
	eq(t, len(ph.Simulations()), 2, "a refused simulation is not kept")
}

func TestTheCascadeStopsAtTheDepth(t *testing.T) {
	eq(t, must(t)(phil(t, chain(30), nil).SimulateRemoval("n0")).Affected, []string{"n1", "n2", "n3", "n4", "n5"}, "default depth 5")
	two := must(t)(phil(t, chain(9), nil, WithMaxSimulationDepth(2)).SimulateRemoval("n0"))
	eq(t, two.Affected, []string{"n1", "n2"}, "depth 2")
	eq(t, two.CascadeDepth, 2, "depth 2")
	eq(t, must(t)(phil(t, chain(9), nil, WithMaxSimulationDepth(50)).SimulateRemoval("n0")).CascadeDepth, 8, "the cascade ends by itself")
	for _, bad := range []int{0, -3} {
		eq(t, must(t)(phil(t, chain(9), nil, WithMaxSimulationDepth(bad)).SimulateRemoval("n0")).CascadeDepth, 5, "a depth below 1 counts as 5")
	}
}

func TestTheTargetIsNeverAmongTheAffected(t *testing.T) {
	ph := phil(t, []Primitive{P("a", 0, "b", "a"), P("b", 0, "a"), P("c", 1, "b")}, nil)
	eq(t, must(t)(ph.SimulateRemoval("a")).Affected, []string{"b", "c"}, "removal of a")
	eq(t, must(t)(ph.SimulateRemoval("b")).Affected, []string{"a", "c"}, "removal of b")
}

func TestImpactLines(t *testing.T) {
	got := []Impact{}
	for a := 0; a < 10; a++ {
		got = append(got, ImpactLevel(a, 10))
	}
	eq(t, got, []Impact{None, Medium, Medium, High, High, High, Critical, Critical, Critical, Critical}, "of 10")
	eq(t, []Impact{ImpactLevel(1, 11), ImpactLevel(0, 0), ImpactLevel(1, 2)}, []Impact{Low, None, High}, "the lines")
	eq(t, CascadeLayers(sample(), "compose", 5), [][]string{{"pipe", "map"}, {"router", "pipeline"}}, "layers")
}

func TestMerge(t *testing.T) {
	ph := phil(t, sample(), nil)
	sim := must(t)(ph.SimulateMerge("pipe", "map"))
	eq(t, []string{string(sim.Kind), sim.Target, sim.Other, sim.MergedName}, []string{"merge", "pipe", "map", "pipe-map"}, "names")
	eq(t, sim.Affected, []string{"router", "pipeline"}, "who refers to the two")
	eq(t, sim.DependsOn, []string{"identity", "compose"}, "what the merged one depends on")
	eq(t, sim.EliminatedDependencies, 0, "eliminated")
	eq(t, sim.Impact, Medium, "2 of 8")
	for _, pair := range [][2]string{{"pipe", "pipe"}, {"pipe", "ghost"}, {"ghost", "pipe"}} {
		if _, err := ph.SimulateMerge(pair[0], pair[1]); err == nil {
			t.Errorf("merge of %v was not refused", pair)
		}
	}
	if _, err := ph.SimulateMerge("pipe", "pipe"); !errors.Is(err, ErrBadChange) {
		t.Errorf("merge with itself: got %v", err)
	}
	eq(t, len(ph.Simulations()), 1, "a refused merge is not kept")
}

func TestMergeTouchesThoseThatReferToTheTwoAndNoOthers(t *testing.T) {
	ph := phil(t, []Primitive{P("a", 0), P("b", 1, "a"), P("c", 2, "b"), P("d", 3, "c")}, nil)
	sim := must(t)(ph.SimulateMerge("a", "b"))
	eq(t, sim.Affected, []string{"c"}, "affected")
	eq(t, sim.DependsOn, []string{}, "depends on")
	eq(t, sim.EliminatedDependencies, 1, "eliminated")
	big := phil(t, append(sample(), P("x", 2, "pipe", "map", "orphan")), nil)
	ab, ba := must(t)(big.SimulateMerge("pipe", "x")), must(t)(big.SimulateMerge("x", "pipe"))
	eq(t, ab.Affected, ba.Affected, "the same whichever is named first")
	eq(t, set(ab.DependsOn), set(ba.DependsOn), "the same dependencies")
	eq(t, []int{ab.EliminatedDependencies, ba.EliminatedDependencies}, []int{1, 1}, "eliminated")
}

func set(xs []string) map[string]bool {
	out := map[string]bool{}
	for _, x := range xs {
		out[x] = true
	}
	return out
}

func TestRestructure(t *testing.T) {
	ph := phil(t, sample(), sampleRules)
	down := must(t)(ph.SimulateRestructure("router", 1))
	eq(t, down.Affected, []string{"pipe"}, "the dependencies it would not be above")
	eq(t, down.Impact, High, "breaking the order is high")
	eq(t, []int{down.FromLevel, down.ToLevel}, []int{2, 1}, "levels")
	eq(t, must(t)(ph.SimulateRestructure("pipe", 0)).Affected, []string{"identity", "compose"}, "to the level of its dependencies")
	eq(t, must(t)(ph.SimulateRestructure("pipe", 2)).Affected, []string{"router"}, "the dependents it would not be below")
	eq(t, must(t)(ph.SimulateRestructure("pipe", 1)).Affected, []string{}, "the level it has")
	eq(t, must(t)(ph.SimulateRestructure("orphan", 0)).Impact, Low, "a clean move")
	eq(t, must(t)(ph.SimulateRestructure("orphan", 3)).Impact, None, "no move")
	eq(t, must(t)(ph.SimulateRestructure("orphan", 1)).Rules, []string{"no-orphans"}, "the rules about the primitive")
	eq(t, must(t)(ph.SimulateRestructure("pipe", 1)).Rules, []string{}, "no rule about pipe")
	before := len(ph.Simulations())
	if _, err := ph.SimulateRestructure("pipe", -1); !errors.Is(err, ErrBadChange) {
		t.Errorf("level -1: got %v", err)
	}
	if _, err := ph.SimulateRestructure("ghost", 1); !errors.Is(err, ErrNotFound) {
		t.Errorf("unknown primitive: got %v", err)
	}
	eq(t, len(ph.Simulations()), before, "a refused move is not kept")
}

func asked(qs []Question, kind QuestionKind) []string {
	out := []string{}
	for _, q := range qs {
		if q.Kind == kind {
			out = append(out, fmt.Sprintf("%s/%s/%d", q.Target, q.Other, q.Weight))
		}
	}
	return out
}

func TestTheKindsOfQuestion(t *testing.T) {
	ph := phil(t, append(sample(), P("lost", 2, "ghost")), sampleRules, WithMaxQuestions(50))
	qs, err := ph.GenerateQuestions()
	if err != nil {
		t.Fatal(err)
	}
	eq(t, asked(qs, Foundation), []string{"identity//5", "compose//4", "pipe//1", "map//1"}, "foundation")
	eq(t, asked(qs, Necessity), []string{"filter//1", "router//1", "pipeline//1", "orphan//1", "lost//1"}, "necessity")
	eq(t, asked(qs, Redundancy), []string{"pipe/map/2"}, "redundancy")
	eq(t, asked(qs, Missing), []string{"lost/ghost/1"}, "missing")
	eq(t, asked(qs, Coherence), []string{"valid-deps/ghost/1"}, "coherence")
	said := map[string]bool{}
	for _, q := range qs {
		said[q.Text] = true
	}
	for _, text := range []string{ // the same words in every language
		"What would break if identity were removed? 5 of 9 primitives rest on it.",
		"Are pipe and map redundant? They share 2 dependencies.",
		"Is filter necessary? Nothing depends on it.",
		"lost depends on ghost, which is not in the system.",
		"Rule \"valid-deps\" applies to ghost, which is not in the system.",
	} {
		if !said[text] {
			t.Errorf("not asked: %s", text)
		}
	}
}

func TestTheQuestionsComeHeaviestFirstAndWithinTheBudget(t *testing.T) {
	big := []Primitive{P("r", 0)}
	for i := 0; i < 40; i++ {
		big = append(big, P(fmt.Sprintf("n%d", i), 1, "r"))
	}
	qs, _ := phil(t, big, nil).GenerateQuestions()
	eq(t, len(qs), 10, "default budget")
	eq(t, asked(qs[:1], Foundation), []string{"r//40"}, "the heaviest first")
	for i := 1; i < len(qs); i++ {
		if qs[i-1].Weight < qs[i].Weight {
			t.Errorf("not heaviest first at %d", i)
		}
	}
	three, _ := phil(t, big, nil, WithMaxQuestions(3)).GenerateQuestions()
	eq(t, len(three), 3, "budget 3")
	zero, _ := phil(t, big, nil, WithMaxQuestions(0)).GenerateQuestions()
	eq(t, len(zero), 10, "a budget of 0 counts as 10")
	four, _ := phil(t, sample(), nil, WithMaxQuestions(4)).GenerateQuestions()
	got := []string{}
	for _, q := range four {
		got = append(got, string(q.Kind)+" "+q.Target)
	}
	eq(t, got, []string{"foundation identity", "foundation compose", "redundancy pipe", "foundation pipe"}, "one weight keeps its order")
}

func TestAskingTwiceDoesNotPileTheQuestionsUp(t *testing.T) {
	ph := phil(t, []Primitive{P("x", 0), P("y", 0), P("a", 1, "x", "y"), P("b", 1, "x", "y")}, nil)
	events := 0
	ph.On("question:generated", func(Event) { events++ })
	first, _ := ph.GenerateQuestions()
	_, _ = ph.GenerateQuestions()
	eq(t, ph.Questions(), first, "questions of the last call")
	eq(t, events, 2*len(first), "question:generated for each")
	eq(t, asked(first, Redundancy), []string{"a/b/2"}, "a pair is asked about once")
	ess := P("a", 0)
	ess.Essential = true
	quiet, _ := phil(t, []Primitive{ess, P("b", 0)}, nil).GenerateQuestions()
	eq(t, asked(quiet, Necessity), []string{"b//1"}, "an essential primitive is not asked whether it is necessary")
	lost, _ := phil(t, []Primitive{P("a", 0, "ghost", "ghost"), P("b", 1, "a"), P("c", 2, "b")}, nil).GenerateQuestions()
	eq(t, asked(lost[:1], Missing), []string{"a/ghost/3"}, "a missing dependency weighs what rests on it")
}

func TestAProposalIsAsBadAsItsWorstChange(t *testing.T) {
	ph := phil(t, sample(), nil)
	var seen []string
	ph.On("simulation:complete", func(e Event) { seen = append(seen, "sim "+string(e.Simulation.Kind)+" "+string(e.Simulation.Impact)) })
	ph.On("proposal:created", func(e Event) { seen = append(seen, "prop "+e.Proposal.ID+" "+string(e.Proposal.Recommendation)) })
	p, err := ph.Propose("tidy", []Change{
		{Kind: Removal, Target: "orphan"},
		{Kind: Merge, Target: "pipe", Other: "map"},
		{Kind: Restructure, Target: "orphan", ToLevel: 0},
	})
	if err != nil {
		t.Fatal(err)
	}
	eq(t, []string{p.ID, p.Title}, []string{"proposal-1", "tidy"}, "id and title")
	eq(t, []Impact{p.Simulations[0].Impact, p.Simulations[1].Impact, p.Simulations[2].Impact}, []Impact{None, Medium, Low}, "each change is simulated")
	eq(t, p.Impact, Medium, "the worst impact")
	eq(t, p.Recommendation, Defer, "medium: defer")
	eq(t, len(ph.Simulations()), 3, "the simulations are kept")
	eq(t, len(ph.Proposals()), 1, "the proposal is kept")
	eq(t, seen, []string{"sim removal none", "sim merge medium", "sim restructure low", "prop proposal-1 defer"}, "events")
}

func TestTheRecommendationFollowsTheImpact(t *testing.T) {
	ph := phil(t, sample(), nil)
	rec := func(c Change) Recommendation {
		p, err := ph.Propose("t", []Change{c})
		if err != nil {
			t.Fatal(err)
		}
		return p.Recommendation
	}
	eq(t, rec(Change{Kind: Removal, Target: "orphan"}), Proceed, "none")
	eq(t, rec(Change{Kind: Restructure, Target: "orphan", ToLevel: 1}), Proceed, "low")
	eq(t, rec(Change{Kind: Merge, Target: "pipe", Other: "map"}), Defer, "medium")
	eq(t, rec(Change{Kind: Restructure, Target: "router", ToLevel: 0}), Reject, "high")
	eq(t, rec(Change{Kind: Removal, Target: "identity"}), Reject, "critical")
	ids := []string{}
	for _, p := range ph.Proposals() {
		ids = append(ids, p.ID)
	}
	eq(t, ids, []string{"proposal-1", "proposal-2", "proposal-3", "proposal-4", "proposal-5"}, "numbered, oldest first")
	eq(t, []Recommendation{Recommend(None), Recommend(Low), Recommend(Medium), Recommend(High), Recommend(Critical)},
		[]Recommendation{Proceed, Proceed, Defer, Reject, Reject}, "Recommend")
	eq(t, []Impact{WorstImpact(nil), WorstImpact([]Impact{Low, High, Medium})}, []Impact{None, High}, "WorstImpact")
}

func TestAProposalThatCannotBeMadeKeepsNothing(t *testing.T) {
	ph := phil(t, sample(), nil)
	bad := [][]Change{
		{},
		{{Kind: Removal, Target: "orphan"}, {Kind: Removal, Target: "ghost"}},
		{{Kind: Merge, Target: "pipe", Other: "pipe"}},
		{{Kind: Restructure, Target: "pipe", ToLevel: -1}},
		{{Kind: "rename", Target: "pipe"}},
	}
	for i, changes := range bad {
		if _, err := ph.Propose("t", changes); err == nil {
			t.Errorf("proposal %d was made", i)
		}
	}
	for _, title := range []string{"", "   "} {
		if _, err := ph.Propose(title, []Change{{Kind: Removal, Target: "orphan"}}); !errors.Is(err, ErrBadChange) {
			t.Errorf("title %q: got %v", title, err)
		}
	}
	eq(t, []int{len(ph.Simulations()), len(ph.Proposals())}, []int{0, 0}, "nothing is kept")
}

func TestWhatIsHandedOutIsACopy(t *testing.T) {
	ph := phil(t, sample(), nil)
	sim := must(t)(ph.SimulateRemoval("identity"))
	sim.Affected[0] = "changed"
	p, _ := ph.Propose("t", []Change{{Kind: Removal, Target: "identity"}})
	p.Simulations[0].Affected[0] = "changed"
	p.Changes[0].Target = "changed"
	p.Recommendation = Proceed
	eq(t, ph.Simulations()[0].Affected[0], "pipe", "a simulation handed out is a copy")
	kept := ph.Proposals()[0]
	eq(t, []string{kept.Simulations[0].Affected[0], kept.Changes[0].Target, string(kept.Recommendation)}, []string{"pipe", "identity", "reject"}, "a proposal handed out is a copy")
}

func TestDestroyAndListeners(t *testing.T) {
	ph := phil(t, sample(), nil)
	heard := 0
	off := ph.On("simulation:complete", func(Event) { heard++ })
	ph.On("simulation:complete", func(Event) { panic("listener fault") })
	later := 0
	ph.On("simulation:complete", func(Event) { later++ })
	must(t)(ph.SimulateRemoval("identity"))
	off()
	off()
	must(t)(ph.SimulateRemoval("compose"))
	eq(t, []int{heard, later}, []int{1, 2}, "unsubscribe touches no one else; a listener that panics stops no one")
	_, _ = ph.GenerateQuestions()
	_, _ = ph.Propose("t", []Change{{Kind: Removal, Target: "orphan"}})
	ph.Destroy()
	eq(t, ph.Status(), Status{}, "destroy forgets everything")
	if _, err := ph.SimulateRemoval("identity"); !errors.Is(err, ErrNoSystem) {
		t.Errorf("after destroy: got %v", err)
	}
	if err := ph.LoadSystem(System{Name: "s", Primitives: sample()}); err != nil {
		t.Fatal(err)
	}
	must(t)(ph.SimulateRemoval("identity"))
	eq(t, later, 3, "destroy forgets the listeners") // two removals and the proposal, before the destroy
	p, _ := ph.Propose("t", []Change{{Kind: Removal, Target: "orphan"}})
	eq(t, p.ID, "proposal-2", "a proposal number is not used twice")
}

func TestManyGoroutines(t *testing.T) {
	ph := phil(t, sample(), nil)
	ph.On("simulation:complete", func(Event) { _ = ph.Status() }) // a listener may call back
	var wg sync.WaitGroup
	for i := 0; i < 16; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			_, _ = ph.SimulateRemoval("identity")
			_, _ = ph.GenerateQuestions()
			_, _ = ph.Propose("t", []Change{{Kind: Merge, Target: "pipe", Other: "map"}})
			if i%4 == 0 {
				_ = ph.LoadSystem(System{Name: "s", Primitives: sample()})
			}
			_ = ph.Proposals()
		}(i)
	}
	wg.Wait()
	st := ph.Status()
	eq(t, []int{st.Simulations, st.Proposals}, []int{32, 16}, "every call was kept")
	ids := map[string]bool{}
	for _, p := range ph.Proposals() {
		ids[p.ID] = true
	}
	eq(t, len(ids), 16, "no id twice")
}

func TestTheRulesHoldOnRandomSystems(t *testing.T) {
	rng := rand.New(rand.NewSource(9))
	for round := 0; round < 400; round++ {
		n := rng.Intn(10)
		names := []string{}
		for i := 0; i < n; i++ {
			names = append(names, fmt.Sprintf("p%d", i))
		}
		pool := append(append([]string{}, names...), "ghost")
		prims := []Primitive{}
		for _, name := range names {
			deps := []string{}
			for k := rng.Intn(4); k > 0; k-- {
				deps = append(deps, pool[rng.Intn(len(pool))])
			}
			prims = append(prims, Primitive{Name: name, Level: rng.Intn(4), DependsOn: deps, Essential: rng.Intn(5) == 0})
		}
		depth := []int{1, 2, 5}[rng.Intn(3)]
		budget := []int{1, 3, 10}[rng.Intn(3)]
		rules := []Rule{R("r", "p0", "ghost")}
		ph := phil(t, prims, rules, WithMaxSimulationDepth(depth), WithMaxQuestions(budget))
		fail := func(what string) {
			t.Fatalf("round %d: %s broken on %+v", round, what, prims)
		}
		impactsSeen := []Impact{}
		for _, p := range prims {
			sim := must(t)(ph.SimulateRemoval(p.Name))
			impactsSeen = append(impactsSeen, sim.Impact)
			got := set(sim.Affected)
			rests := func(q Primitive) bool {
				for _, d := range q.DependsOn {
					if d == p.Name || got[d] {
						return true
					}
				}
				return false
			}
			if got[p.Name] || len(got) != len(sim.Affected) {
				fail("cascade_without_target")
			}
			if sim.CascadeDepth > depth {
				fail("cascade_depth_bounded")
			}
			for _, q := range prims {
				if got[q.Name] && !rests(q) {
					fail("cascade_sound")
				}
				if q.Name != p.Name && has(q.DependsOn, p.Name) && !got[q.Name] {
					fail("cascade_direct")
				}
				if sim.CascadeDepth < depth && rests(q) && q.Name != p.Name && !got[q.Name] {
					fail("cascade_complete")
				}
			}
			if (sim.Impact == None) != (len(got) == 0) {
				fail("impact_none_iff")
			}
			lvl := rng.Intn(4)
			mv := must(t)(ph.SimulateRestructure(p.Name, lvl))
			impactsSeen = append(impactsSeen, mv.Impact)
			want := []string{}
			for _, q := range prims {
				if q.Name != p.Name && ((has(p.DependsOn, q.Name) && q.Level >= lvl) || (has(q.DependsOn, p.Name) && q.Level <= lvl)) {
					want = append(want, q.Name)
				}
			}
			if strings.Join(mv.Affected, ",") != strings.Join(want, ",") {
				fail("restructure_exact")
			}
			wantImpact := None
			if len(want) > 0 {
				wantImpact = High
			} else if lvl != p.Level {
				wantImpact = Low
			}
			if mv.Impact != wantImpact {
				fail("restructure_impact")
			}
		}
		if n >= 2 {
			a := prims[rng.Intn(n)]
			b := prims[rng.Intn(n)]
			if a.Name != b.Name {
				m := must(t)(ph.SimulateMerge(a.Name, b.Name))
				want := []string{}
				for _, q := range prims {
					if q.Name != a.Name && q.Name != b.Name && (has(q.DependsOn, a.Name) || has(q.DependsOn, b.Name)) {
						want = append(want, q.Name)
					}
				}
				if strings.Join(m.Affected, ",") != strings.Join(want, ",") {
					fail("merge_affected_exact")
				}
				union := set(append(append([]string{}, a.DependsOn...), b.DependsOn...))
				delete(union, a.Name)
				delete(union, b.Name)
				if !reflect.DeepEqual(set(m.DependsOn), union) || len(m.DependsOn) != len(union) {
					fail("merge_deps_exact")
				}
			}
		}
		cands := CandidateQuestions(System{Name: "s", Primitives: prims, Rules: rules}, depth)
		qs, _ := ph.GenerateQuestions()
		wantN := len(cands)
		if budget < wantN {
			wantN = budget
		}
		if len(qs) != wantN {
			fail("questions_count")
		}
		in := map[Question]bool{}
		for i, q := range qs {
			in[q] = true
			if q.Weight < 1 || (i > 0 && qs[i-1].Weight < q.Weight) {
				fail("questions_ranked")
			}
		}
		for _, c := range cands {
			if !in[c] && len(qs) > 0 && c.Weight > qs[len(qs)-1].Weight {
				fail("questions_keep_heaviest")
			}
			delete(in, c)
		}
		if len(in) != 0 {
			fail("questions_are_candidates")
		}
		if len(impactsSeen) > 0 {
			picked := []Impact{}
			most := 0
			for k := 1 + rng.Intn(4); k > 0; k-- {
				i := impactsSeen[rng.Intn(len(impactsSeen))]
				picked = append(picked, i)
				if rank(i) > most {
					most = rank(i)
				}
			}
			worst := WorstImpact(picked)
			if rank(worst) != most || (Recommend(worst) == Proceed) != (most <= 1) || (Recommend(worst) == Reject) != (most >= 3) {
				fail("worst and recommendation")
			}
		}
	}
}
