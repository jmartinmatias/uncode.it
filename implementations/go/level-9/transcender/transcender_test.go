package transcender

// Rewritten 7 Dec 2026 with the package: the 19 tests before were of another
// brick (elements of two domains compared with each other). These follow the
// rules proved in Lean on a model (Level9.lean, transcender_*).

import (
	"errors"
	"fmt"
	"math"
	"math/rand"
	"reflect"
	"sort"
	"sync"
	"testing"
	"time"
)

// domain builds a spec; a rel is {a, b} for "a builds on b", or {a, b, type}.
func domain(name string, ids []string, rels [][]string, constraints ...string) DomainSpec {
	s := DomainSpec{Name: name, Constraints: constraints}
	for _, id := range ids {
		s.Concepts = append(s.Concepts, Concept{ID: id})
	}
	for _, r := range rels {
		rel := Relationship{From: r[0], To: r[1]}
		if len(r) > 2 {
			rel.Type = r[2]
		}
		s.Relationships = append(s.Relationships, rel)
	}
	return s
}

func cooking() DomainSpec {
	return domain("cooking",
		[]string{"menu", "braise", "sauce", "knife-cut", "heat", "ingredient"},
		[][]string{{"knife-cut", "ingredient"}, {"sauce", "heat"}, {"sauce", "ingredient"},
			{"braise", "sauce"}, {"braise", "knife-cut"}, {"menu", "braise"}, {"menu", "heat"}},
		"Heat must be controlled", "a menu has a price")
}

func mustAnalyze(t *testing.T, tr *Transcender, s DomainSpec) Analysis {
	t.Helper()
	a, err := tr.Analyze(s)
	if err != nil {
		t.Fatalf("Analyze: %v", err)
	}
	return a
}

func layersOf(t *testing.T, s DomainSpec) ([][]string, []string) {
	t.Helper()
	tr := New()
	d := tr.Decompose(mustAnalyze(t, tr, s))
	out := [][]string{}
	for _, l := range d.Layers {
		out = append(out, l.Concepts)
	}
	return out, d.Unlayered
}

func eq(t *testing.T, got, want interface{}, what string) {
	t.Helper()
	if !reflect.DeepEqual(got, want) {
		t.Errorf("%s: got %v, want %v", what, got, want)
	}
}

// --- Layers ---

func TestCookingInLayers(t *testing.T) {
	layers, left := layersOf(t, cooking())
	eq(t, layers, [][]string{{"heat", "ingredient"}, {"sauce", "knife-cut"}, {"braise"}, {"menu"}}, "layers")
	eq(t, left, []string{}, "unlayered")
}

// Until 7 Dec 2026 this package had no layers: it compared two domains.
func TestWhatEverythingBuildsOnIsInLayerZero(t *testing.T) {
	layers, left := layersOf(t, domain("cooking", []string{"heat", "sauce", "stock", "braise", "menu"},
		[][]string{{"sauce", "heat"}, {"stock", "heat"}, {"braise", "heat"}, {"menu", "heat"}}))
	eq(t, layers, [][]string{{"heat"}, {"sauce", "stock", "braise", "menu"}}, "layers")
	eq(t, left, []string{}, "unlayered")
}

func TestLayerNamesAndLevels(t *testing.T) {
	ids, rels := []string{}, [][]string{}
	for i := 0; i < 7; i++ {
		ids = append(ids, fmt.Sprintf("c%d", i))
		if i > 0 {
			rels = append(rels, []string{ids[i], ids[i-1]})
		}
	}
	tr := New()
	d := tr.Decompose(mustAnalyze(t, tr, domain("chain", ids, rels)))
	names := []string{}
	for i, l := range d.Layers {
		names = append(names, l.Name)
		eq(t, l.Level, i, "level")
	}
	eq(t, names, []string{"axioms", "molecules", "organisms", "systems", "intelligence", "layer-5", "layer-6"}, "names")
	eq(t, d.TotalConcepts, 7, "total")
	eq(t, d.Layers[0].Description, "axioms of the chain domain", "description")
}

func TestACircleHasNoLayerAndNeitherHasWhatBuildsOnIt(t *testing.T) {
	layers, left := layersOf(t, domain("d", []string{"free", "a", "b", "above", "self"},
		[][]string{{"a", "b"}, {"b", "a"}, {"above", "a"}, {"above", "free"}, {"self", "self"}}))
	eq(t, layers, [][]string{{"free"}}, "layers")
	eq(t, left, []string{"a", "b", "above", "self"}, "unlayered")
}

func TestOnlyBuildsOnRelationshipsMakeLayers(t *testing.T) {
	layers, left := layersOf(t, domain("d", []string{"a", "b", "c"},
		[][]string{{"a", "b", "enables"}, {"b", "a", "constrains"}, {"c", "a", ""}}))
	eq(t, layers, [][]string{{"a", "b"}, {"c"}}, "layers") // an empty type is builds-on
	eq(t, left, []string{}, "unlayered")
}

func TestAnEmptyDomainHasNoLayer(t *testing.T) {
	tr := New()
	d := tr.Decompose(mustAnalyze(t, tr, domain("nothing", nil, nil)))
	if len(d.Layers) != 0 || len(d.Unlayered) != 0 || d.TotalConcepts != 0 {
		t.Errorf("got %+v", d)
	}
}

func TestAnAnalysisMadeByHand(t *testing.T) {
	a := Analysis{Domain: "d", Concepts: []AnalyzedConcept{
		{ID: "x", BuildsOn: []string{"ghost"}}, {ID: "y"}, {ID: "y", BuildsOn: []string{"x"}}, {ID: "z", BuildsOn: []string{"y"}}}}
	d := New().Decompose(a)
	eq(t, []([]string){d.Layers[0].Concepts, d.Layers[1].Concepts}, [][]string{{"y"}, {"z"}}, "layers")
	eq(t, d.Unlayered, []string{"x"}, "unlayered")
	eq(t, d.TotalConcepts, 3, "total")
}

func checkLayerRules(t *testing.T, s DomainSpec, d Decomposition, a Analysis) {
	t.Helper()
	builds := map[string][]string{}
	for _, c := range a.Concepts {
		builds[c.ID] = c.BuildsOn
	}
	level := map[string]int{}
	all := append([]string{}, d.Unlayered...)
	left := map[string]bool{}
	for _, c := range d.Unlayered {
		left[c] = true
	}
	for _, l := range d.Layers {
		if len(l.Concepts) == 0 {
			t.Fatalf("an empty layer: %+v", d)
		}
		for _, c := range l.Concepts {
			level[c] = l.Level
			all = append(all, c)
		}
	}
	want := []string{}
	for _, c := range s.Concepts {
		want = append(want, c.ID)
	}
	sort.Strings(all)
	sort.Strings(want)
	if !reflect.DeepEqual(all, want) {
		t.Fatalf("not each concept once: %v", all)
	}
	for c, at := range level {
		below := false
		for _, x := range builds[c] {
			lx, ok := level[x]
			if !ok || lx >= at {
				t.Fatalf("%s in layer %d builds on %s, which is not lower: %+v", c, at, x, d)
			}
			below = below || lx == at-1
		}
		if at > 0 && !below {
			t.Fatalf("%s in layer %d builds on nothing in the layer just below: %+v", c, at, d)
		}
	}
	for _, c := range a.Concepts {
		if lv, ok := level[c.ID]; len(c.BuildsOn) == 0 && (!ok || lv != 0) {
			t.Fatalf("%s builds on nothing and is not in layer 0", c.ID)
		}
	}
	for _, c := range d.Unlayered {
		held := false
		for _, x := range builds[c] {
			held = held || left[x]
		}
		if !held {
			t.Fatalf("%s has no layer and builds on nothing that has none: %+v", c, d)
		}
	}
}

func TestTheLayerRulesOnRandomDomains(t *testing.T) {
	rng := rand.New(rand.NewSource(9))
	for k := 0; k < 400; k++ {
		n := rng.Intn(10)
		ids := []string{}
		for i := 0; i < n; i++ {
			ids = append(ids, fmt.Sprintf("c%d", i))
		}
		ordered := rng.Intn(2) == 0
		rels := [][]string{}
		for j := rng.Intn(15); j > 0; j-- {
			a, b := rng.Intn(n+1), rng.Intn(n+1)
			if ordered && a <= b {
				continue
			}
			kind := "builds-on"
			if rng.Intn(3) == 0 {
				kind = "enables"
			}
			rels = append(rels, []string{fmt.Sprintf("c%d", a), fmt.Sprintf("c%d", b), kind})
		}
		s := domain("r", ids, rels)
		tr := New()
		a := mustAnalyze(t, tr, s)
		d := tr.Decompose(a)
		checkLayerRules(t, s, d, a)
		if ordered && len(d.Unlayered) != 0 {
			t.Fatalf("nothing builds in a circle, and %v have no layer", d.Unlayered)
		}
	}
}

// --- Analysis ---

func TestAnalyzeGivesWhatEachConceptBuildsOn(t *testing.T) {
	a := mustAnalyze(t, New(), cooking())
	by := map[string]AnalyzedConcept{}
	ids := []string{}
	for _, c := range a.Concepts {
		by[c.ID] = c
		ids = append(ids, c.ID)
	}
	eq(t, a.Domain, "cooking", "domain")
	eq(t, ids, []string{"menu", "braise", "sauce", "knife-cut", "heat", "ingredient"}, "ids")
	eq(t, by["sauce"].BuildsOn, []string{"heat", "ingredient"}, "sauce builds on")
	eq(t, by["sauce"].Kind, "compound", "sauce kind")
	eq(t, by["heat"].BuildsOn, []string{}, "heat builds on")
	eq(t, by["heat"].Kind, "atomic", "heat kind")
	eq(t, by["heat"].Constraints, []string{"Heat must be controlled"}, "heat constraints") // A to Z are folded
	eq(t, by["menu"].Constraints, []string{"a menu has a price"}, "menu constraints")
	eq(t, by["sauce"].Constraints, []string{}, "sauce constraints")
}

func TestARelationshipGivenTwiceCountsOnce(t *testing.T) {
	a := mustAnalyze(t, New(), domain("d", []string{"a", "b"}, [][]string{{"a", "b"}, {"a", "b"}, {"a", "b", "enables"}}))
	eq(t, a.Concepts[0].BuildsOn, []string{"b"}, "builds on")
	eq(t, len(a.Relationships), 3, "kept")
}

func TestARelationshipToAnUnknownConceptIsDroppedAndListed(t *testing.T) {
	a := mustAnalyze(t, New(), domain("d", []string{"a", "b"}, [][]string{{"a", "ghost"}, {"ghost", "b"}, {"a", "b"}}))
	eq(t, a.Dropped, []Relationship{{From: "a", To: "ghost"}, {From: "ghost", To: "b"}}, "dropped")
	eq(t, a.Relationships, []Relationship{{From: "a", To: "b"}}, "kept")
	eq(t, a.Concepts[0].BuildsOn, []string{"b"}, "a builds on")
	eq(t, a.Concepts[1].BuildsOn, []string{}, "b builds on")
}

func TestAnalyzeRefusesAndKeepsNothing(t *testing.T) {
	cases := []struct {
		spec DomainSpec
		want error
	}{
		{DomainSpec{}, ErrEmptyName},
		{DomainSpec{Name: " \t\n"}, ErrEmptyName},
		{domain("d", []string{"a", ""}, nil), ErrEmptyConceptID},
		{domain("d", []string{"a", "  "}, nil), ErrEmptyConceptID},
		{domain("d", []string{"a", "b", "a"}, nil), ErrConceptTwice},
	}
	tr := New()
	heard := 0
	tr.On("analysis:complete", func(Event) { heard++ })
	for i, c := range cases {
		if _, err := tr.Analyze(c.spec); !errors.Is(err, c.want) {
			t.Errorf("case %d: Analyze gave %v, want %v", i, err, c.want)
		}
		if _, err := tr.GenerateSpec(c.spec); !errors.Is(err, c.want) {
			t.Errorf("case %d: GenerateSpec gave %v, want %v", i, err, c.want)
		}
	}
	if s := tr.Status(); s.Analyses != 0 || s.Specs != 0 || heard != 0 {
		t.Errorf("something was kept: %+v, heard %d", s, heard)
	}
}

// --- Primitives and mappings ---

func TestAddAndRemovePrimitives(t *testing.T) {
	tr := New()
	if err := tr.AddPrimitive(Primitive{Name: "store", Level: 1}); err != nil {
		t.Fatal(err)
	}
	if err := tr.AddPrimitive(Primitive{Name: "store", Level: 2}); !errors.Is(err, ErrDuplicate) {
		t.Errorf("a second store: %v", err)
	}
	if err := tr.AddPrimitive(Primitive{Level: 2}); !errors.Is(err, ErrEmptyName) {
		t.Errorf("no name: %v", err)
	}
	if err := tr.AddPrimitive(Primitive{Name: "  "}); !errors.Is(err, ErrEmptyName) {
		t.Errorf("a blank name: %v", err)
	}
	eq(t, tr.Status().Primitives, 1, "primitives")
	eq(t, tr.RemovePrimitive("store"), true, "first remove")
	eq(t, tr.RemovePrimitive("store"), false, "second remove")
	eq(t, tr.Status().Primitives, 0, "primitives after")
}

func TestTokens(t *testing.T) {
	eq(t, Tokens("Knife-Cut_2 x/knife"), []string{"knife", "cut", "2", "x"}, "words")
	eq(t, Tokens("--  "), []string{}, "no word")
	eq(t, Tokens("crème brûlée"), []string{"crème", "brûlée"}, "accents")
	eq(t, Tokens("É-é"), []string{"É", "é"}, "only A to Z are made small")
}

func TestSimilarityIsSharedWordsOverAllWords(t *testing.T) {
	p := Primitive{Name: "heat-source", Level: 1, Tags: []string{"Fire", "heat control"}}
	eq(t, Similarity("heat", p), 1.0/4, "one of four")
	eq(t, Similarity("HEAT_fire", p), 2.0/4, "two of four")
	eq(t, Similarity("stock", p), 0.0, "nothing shared")
	eq(t, Similarity("--", Primitive{Name: "__"}), 0.0, "no word at all")
	eq(t, Similarity("heat source fire control", p), 1.0, "the same words")
}

func pairs(ms []Mapping) [][2]string {
	out := [][2]string{}
	for _, m := range ms {
		out = append(out, [2]string{m.Concept, m.Primitive})
	}
	return out
}

func TestANameInsideAnotherIsNoMatch(t *testing.T) {
	tr := New(WithMappingStrictness(0))
	_ = tr.AddPrimitive(Primitive{Name: "map", Level: 1})
	out, err := tr.GenerateSpec(domain("d", []string{"roadmap", "road-map"}, nil))
	if err != nil {
		t.Fatal(err)
	}
	eq(t, out.Mappings, []Mapping{{Concept: "road-map", Primitive: "map", PrimitiveLevel: 1, Similarity: 0.5}}, "mappings")
	eq(t, out.Unmapped, []string{"roadmap"}, "unmapped")
}

func TestASimilarityIsNeverAbove1(t *testing.T) {
	tr := New(WithMappingStrictness(0))
	_ = tr.AddPrimitive(Primitive{Name: "process", Level: 1, Tags: []string{"process"}})
	found := tr.MapToPrimitives(mustAnalyze(t, tr, domain("d", []string{"process"}, nil)))
	eq(t, found, []Mapping{{Concept: "process", Primitive: "process", PrimitiveLevel: 1, Similarity: 1}}, "mappings")
}

func TestTheMostSimilarPrimitiveAndTheFirstAmongEquals(t *testing.T) {
	tr := New(WithMappingStrictness(0.2))
	for _, p := range []Primitive{
		{Name: "reducer", Level: 3, Tags: []string{"stock", "liquid"}}, {Name: "stock", Level: 5}, {Name: "stock-twin", Level: 6},
		{Name: "pan", Level: 1, Tags: []string{"sauce"}}, {Name: "pot", Level: 2, Tags: []string{"sauce"}}} {
		_ = tr.AddPrimitive(p)
	}
	a := mustAnalyze(t, tr, domain("d", []string{"sauce", "stock", "menu"}, nil))
	eq(t, tr.MapToPrimitives(a), []Mapping{
		{Concept: "stock", Primitive: "stock", PrimitiveLevel: 5, Similarity: 1},
		{Concept: "sauce", Primitive: "pan", PrimitiveLevel: 1, Similarity: 0.5}}, "mappings")
	tr.RemovePrimitive("pan")
	eq(t, pairs(tr.MapToPrimitives(a)), [][2]string{{"stock", "stock"}, {"sauce", "pot"}}, "after removing pan")
}

func TestMappingsComeMostSimilarFirstAndEqualsInTheOrderOfTheConcepts(t *testing.T) {
	tr := New(WithMappingStrictness(0))
	_ = tr.AddPrimitive(Primitive{Name: "a b c d", Level: 1})
	found := tr.MapToPrimitives(mustAnalyze(t, tr, domain("d", []string{"a x", "b", "a b", "c", "zzz"}, nil)))
	ids, sims := []string{}, []float64{}
	for _, m := range found {
		ids = append(ids, m.Concept)
		sims = append(sims, m.Similarity)
	}
	eq(t, ids, []string{"a b", "b", "c", "a x"}, "order")
	eq(t, sims, []float64{0.5, 0.25, 0.25, 0.2}, "similarities")
}

func TestStrictness(t *testing.T) {
	mapped := func(opts ...Option) []string {
		tr := New(opts...)
		_ = tr.AddPrimitive(Primitive{Name: "a b c d", Level: 1})
		out := []string{}
		for _, m := range tr.MapToPrimitives(mustAnalyze(t, tr, domain("d", []string{"a", "a b", "q"}, nil))) {
			out = append(out, m.Concept)
		}
		return out
	}
	eq(t, mapped(WithMappingStrictness(0)), []string{"a b", "a"}, "0: nothing shared is never a mapping")
	eq(t, mapped(WithMappingStrictness(0.25)), []string{"a b", "a"}, "0.25: at least the strictness")
	eq(t, mapped(WithMappingStrictness(0.26)), []string{"a b"}, "0.26")
	eq(t, mapped(WithMappingStrictness(1)), []string{}, "1")
	eq(t, mapped(), []string{"a b"}, "the default, 0.3")
	for _, bad := range []float64{math.NaN(), -0.1, 1.5, math.Inf(1)} {
		eq(t, mapped(WithMappingStrictness(0), WithMappingStrictness(bad)), []string{"a b"}, fmt.Sprintf("%v counts as the default", bad))
	}
}

func TestNoPrimitiveNoMapping(t *testing.T) {
	out, err := New().GenerateSpec(cooking())
	if err != nil || len(out.Mappings) != 0 || len(out.Unmapped) != 6 {
		t.Errorf("got %v, %+v", err, out)
	}
}

// --- Spec ---

func TestGenerateSpecGivesOneItemForEachLayeredConcept(t *testing.T) {
	tr := New()
	_ = tr.AddPrimitive(Primitive{Name: "heat", Level: 0, Tags: []string{"energy"}})
	s := domain("cooking", []string{"menu", "sauce", "heat", "a", "b"},
		[][]string{{"sauce", "heat"}, {"menu", "sauce"}, {"a", "b"}, {"b", "a"}}, "Heat must be controlled")
	before := time.Now()
	out, err := tr.GenerateSpec(s)
	if err != nil {
		t.Fatal(err)
	}
	eq(t, out.Items, []SpecItem{
		{Concept: "heat", Layer: 0, LayerName: "axioms", ComposedFrom: []string{}, MapsTo: "heat", Constraints: []string{"Heat must be controlled"}, Description: "Concept 'heat' in the axioms of the cooking domain"},
		{Concept: "sauce", Layer: 1, LayerName: "molecules", ComposedFrom: []string{"heat"}, Constraints: []string{}, Description: "Concept 'sauce' in the molecules of the cooking domain"},
		{Concept: "menu", Layer: 2, LayerName: "organisms", ComposedFrom: []string{"sauce"}, Constraints: []string{}, Description: "Concept 'menu' in the organisms of the cooking domain"},
	}, "items")
	eq(t, out.Decomposition.Unlayered, []string{"a", "b"}, "unlayered")
	eq(t, out.Unmapped, []string{"menu", "sauce", "a", "b"}, "unmapped")
	eq(t, out.Domain, "cooking", "domain")
	if out.Timestamp.Before(before) || out.Timestamp.After(time.Now()) {
		t.Errorf("timestamp %v", out.Timestamp)
	}
	level := map[string]int{}
	for _, i := range out.Items {
		level[i.Concept] = i.Layer
	}
	for _, i := range out.Items {
		for _, d := range i.ComposedFrom {
			if level[d] >= i.Layer {
				t.Errorf("%s is composed from %s, which is not lower", i.Concept, d)
			}
		}
	}
	eq(t, tr.Specs(), []SpecOutput{out}, "specs kept")
	eq(t, tr.Analyses(), []Analysis{out.Analysis}, "analyses kept")
	eq(t, tr.Decompositions(), []Decomposition{out.Decomposition}, "decompositions kept")
}

func TestADescriptionGivenIsKept(t *testing.T) {
	out, _ := New().GenerateSpec(DomainSpec{Name: "d", Concepts: []Concept{{ID: "heat", Description: "What cooks"}}})
	eq(t, out.Items[0].Description, "What cooks", "description")
}

func TestEventsInOrder(t *testing.T) {
	tr := New(WithMappingStrictness(0))
	_ = tr.AddPrimitive(Primitive{Name: "heat"})
	heard := []string{}
	tr.On("analysis:complete", func(e Event) { heard = append(heard, e.Type+" "+e.Analysis.Domain) })
	tr.On("decomposition:complete", func(e Event) { heard = append(heard, fmt.Sprintf("%s %d", e.Type, len(e.Decomposition.Layers))) })
	tr.On("mapping:found", func(e Event) { heard = append(heard, e.Type+" "+e.Mapping.Concept) })
	tr.On("spec:generated", func(e Event) { heard = append(heard, fmt.Sprintf("%s %d", e.Type, len(e.Spec.Items))) })
	if _, err := tr.GenerateSpec(domain("d", []string{"heat", "heat lamp"}, nil)); err != nil {
		t.Fatal(err)
	}
	eq(t, heard, []string{"analysis:complete d", "decomposition:complete 1", "mapping:found heat", "mapping:found heat lamp", "spec:generated 2"}, "events")
}

func TestListeners(t *testing.T) {
	tr := New()
	n := 0
	f := func(Event) { n++ }
	stop := tr.On("analysis:complete", f)
	tr.On("analysis:complete", func(Event) { panic("listener fault") })
	tr.On("analysis:complete", f)
	var self func()
	self = tr.On("analysis:complete", func(Event) { self() })
	tr.On("analysis:complete", f)
	stop()
	stop() // twice: removes no other subscription
	mustAnalyze(t, tr, cooking())
	eq(t, n, 2, "a listener that panics or unsubscribes itself stops no other; one unsubscribe removes one")
	mustAnalyze(t, tr, cooking())
	eq(t, n, 4, "second analysis")
}

func TestStatusAndDestroy(t *testing.T) {
	tr := New()
	_ = tr.AddPrimitive(Primitive{Name: "heat"})
	heard := 0
	tr.On("analysis:complete", func(Event) { heard++ })
	a := mustAnalyze(t, tr, cooking())
	tr.Decompose(a)
	tr.Decompose(a)
	if _, err := tr.GenerateSpec(cooking()); err != nil {
		t.Fatal(err)
	}
	eq(t, tr.Status(), Status{Primitives: 1, Analyses: 2, Decompositions: 3, Specs: 1}, "status")
	list := tr.Analyses()
	list[0] = Analysis{}
	eq(t, tr.Analyses()[0].Domain, "cooking", "the lists handed out are copies")
	tr.Destroy()
	tr.Destroy()
	eq(t, tr.Status(), Status{}, "status after destroy")
	out, err := tr.GenerateSpec(cooking())
	if err != nil || len(out.Mappings) != 0 || heard != 2 {
		t.Errorf("after destroy: %v, %d mappings, heard %d", err, len(out.Mappings), heard)
	}
}

func TestAPrimitiveIsCopiedWhenAdded(t *testing.T) {
	tr := New(WithMappingStrictness(0))
	tags := []string{"sauce"}
	_ = tr.AddPrimitive(Primitive{Name: "pan", Tags: tags})
	tags[0] = "nothing"
	eq(t, pairs(tr.MapToPrimitives(mustAnalyze(t, tr, domain("d", []string{"sauce"}, nil)))), [][2]string{{"sauce", "pan"}}, "mapping")
}

func TestManyGoroutines(t *testing.T) {
	tr := New()
	var wg sync.WaitGroup
	for i := 0; i < 16; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			name := fmt.Sprintf("p%d", i)
			_ = tr.AddPrimitive(Primitive{Name: name, Tags: []string{"heat"}})
			stop := tr.On("spec:generated", func(Event) {})
			if _, err := tr.GenerateSpec(cooking()); err != nil {
				t.Error(err)
			}
			tr.Status()
			tr.Specs()
			stop()
			tr.RemovePrimitive(name)
		}(i)
	}
	wg.Wait()
	eq(t, tr.Status(), Status{Analyses: 16, Decompositions: 16, Specs: 16}, "status")
}
