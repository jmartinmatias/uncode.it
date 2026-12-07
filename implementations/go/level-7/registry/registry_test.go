package registry

import (
	"fmt"
	"sort"
	"strings"
	"sync"
	"testing"
)

func prim(name string) PrimitiveMetadata {
	return PrimitiveMetadata{
		Name:        name,
		Level:       0,
		Lang:        "typescript",
		Version:     1,
		Tags:        []string{},
		Description: "The " + name + " primitive",
	}
}

func mustPublish(t *testing.T, r *Registry, meta PrimitiveMetadata) *Entry {
	t.Helper()
	entry, err := r.Publish(meta)
	if err != nil {
		t.Fatalf("Publish(%q) unexpected error: %v", meta.Name, err)
	}
	return entry
}

func TestNew(t *testing.T) {
	r := New(Config{})
	if r.config.MaxResults != 10 {
		t.Errorf("default MaxResults = %d, want 10", r.config.MaxResults)
	}
	s := r.Status()
	if s.TotalPrimitives != 0 {
		t.Errorf("total = %d, want 0", s.TotalPrimitives)
	}
}

func TestPublish(t *testing.T) {
	r := New(Config{})
	entry := mustPublish(t, r, prim("identity"))

	if entry.Primitive.Name != "identity" {
		t.Errorf("name = %q, want identity", entry.Primitive.Name)
	}
	if entry.Deprecated {
		t.Error("should not be deprecated")
	}
	if r.Status().TotalPrimitives != 1 {
		t.Errorf("total = %d, want 1", r.Status().TotalPrimitives)
	}
}

func TestPublish_TracksDependents(t *testing.T) {
	r := New(Config{})
	mustPublish(t, r, prim("identity"))
	mustPublish(t, r, PrimitiveMetadata{
		Name: "pipe", Level: 1, Lang: "typescript", Version: 1,
		ComposesFrom: []string{"identity"}, Description: "pipe",
	})

	deps := r.Dependents("identity")
	if len(deps) != 1 || deps[0] != "pipe" {
		t.Errorf("dependents = %v, want [pipe]", deps)
	}
}

func TestFind_Match(t *testing.T) {
	r := New(Config{})
	mustPublish(t, r, PrimitiveMetadata{
		Name: "validator", Level: 2, Lang: "typescript", Version: 1,
		Tags: []string{"validation", "financial"}, Description: "Validates financial data",
	})
	mustPublish(t, r, prim("identity"))

	results := r.Find("financial validation")
	if len(results) == 0 {
		t.Fatal("expected results")
	}
	if results[0].Primitive.Name != "validator" {
		t.Errorf("first result = %q, want validator", results[0].Primitive.Name)
	}
}

func TestFind_NoMatch(t *testing.T) {
	r := New(Config{})
	mustPublish(t, r, prim("identity"))

	results := r.Find("quantum entanglement")
	if len(results) != 0 {
		t.Errorf("expected no results, got %d", len(results))
	}
}

func TestFind_Cache(t *testing.T) {
	r := New(Config{})
	mustPublish(t, r, prim("identity"))

	r.Find("identity")
	results := r.Find("identity")
	if len(results) != 1 {
		t.Errorf("cached results = %d, want 1", len(results))
	}
}

func TestFind_ExcludesDeprecated(t *testing.T) {
	r := New(Config{})
	mustPublish(t, r, PrimitiveMetadata{
		Name: "old", Level: 0, Lang: "typescript", Version: 1,
		Tags: []string{"validation"}, Description: "old validator",
	})
	r.Deprecate("old")

	results := r.Find("validation")
	if len(results) != 0 {
		t.Errorf("expected no results for deprecated, got %d", len(results))
	}
}

func TestResolve(t *testing.T) {
	r := New(Config{})
	mustPublish(t, r, prim("identity"))

	entry := r.Resolve("identity", "")
	if entry == nil {
		t.Fatal("expected entry")
	}
	if entry.Primitive.Name != "identity" {
		t.Errorf("name = %q, want identity", entry.Primitive.Name)
	}
}

func TestResolve_ByLang(t *testing.T) {
	r := New(Config{})
	mustPublish(t, r, PrimitiveMetadata{Name: "identity", Level: 0, Lang: "typescript", Version: 1, Description: "ts"})
	mustPublish(t, r, PrimitiveMetadata{Name: "identity", Level: 0, Lang: "python", Version: 1, Description: "py"})

	entry := r.Resolve("identity", "python")
	if entry == nil {
		t.Fatal("expected entry")
	}
	if entry.Primitive.Lang != "python" {
		t.Errorf("lang = %q, want python", entry.Primitive.Lang)
	}
}

func TestResolve_NotFound(t *testing.T) {
	r := New(Config{})
	if r.Resolve("nope", "") != nil {
		t.Error("expected nil")
	}
}

func TestCheckBreaking(t *testing.T) {
	r := New(Config{})
	mustPublish(t, r, PrimitiveMetadata{
		Name: "identity", Level: 0, Lang: "typescript", Version: 1,
		ComposesFrom: []string{"core"}, Description: "identity",
	})
	mustPublish(t, r, PrimitiveMetadata{
		Name: "pipe", Level: 1, Lang: "typescript", Version: 1,
		ComposesFrom: []string{"identity"}, Description: "pipe",
	})

	changes := r.CheckBreaking("identity", []string{})
	if len(changes) == 0 {
		t.Fatal("expected breaking changes")
	}
	if changes[0].Dependent != "pipe" {
		t.Errorf("dependent = %q, want pipe", changes[0].Dependent)
	}
}

func TestCheckBreaking_NoDependents(t *testing.T) {
	r := New(Config{})
	mustPublish(t, r, prim("identity"))

	changes := r.CheckBreaking("identity", []string{})
	if len(changes) != 0 {
		t.Errorf("expected no changes, got %d", len(changes))
	}
}

func TestDeprecate(t *testing.T) {
	r := New(Config{})
	mustPublish(t, r, prim("old"))

	if !r.Deprecate("old") {
		t.Error("expected true")
	}
	if r.Deprecate("nope") {
		t.Error("expected false for unknown")
	}
}

func TestEvents(t *testing.T) {
	r := New(Config{})

	var mu sync.Mutex
	var events []Event
	r.On(func(e Event) {
		mu.Lock()
		events = append(events, e)
		mu.Unlock()
	})

	mustPublish(t, r, prim("identity"))

	mu.Lock()
	defer mu.Unlock()
	if len(events) == 0 {
		t.Error("expected events")
	}

	found := false
	for _, e := range events {
		if e.Type == "primitive:published" {
			found = true
		}
	}
	if !found {
		t.Error("expected primitive:published event")
	}
}

func TestOn_Unsubscribe(t *testing.T) {
	r := New(Config{})

	var mu sync.Mutex
	count := 0
	unsub := r.On(func(e Event) {
		mu.Lock()
		count++
		mu.Unlock()
	})

	mustPublish(t, r, prim("a"))
	unsub()
	mustPublish(t, r, prim("b"))

	mu.Lock()
	defer mu.Unlock()
	if count != 1 {
		t.Errorf("count = %d, want 1", count)
	}
}

// --- Found while writing the registry's rules (29 Nov 2026) ---

func TestANameWithAColonIsRefused(t *testing.T) {
	r := New(Config{})
	if _, err := r.Publish(prim("a:b")); err == nil {
		t.Fatal("a name with a colon got in")
	}
	bad := prim("a")
	bad.Level = 11
	if _, err := r.Publish(bad); err == nil {
		t.Fatal("level 11 got in")
	}
}

// 7 Dec 2026 (row 662): the limit was 7, from the time level 7 was the top, so the registry
// refused the bricks of levels 8 to 10 of its own library.
func TestLevels0To10AreTakenAnd11IsRefused(t *testing.T) {
	r := New(Config{})
	for _, level := range []int{0, 7, 8, 9, 10} {
		p := prim(fmt.Sprintf("brick%d", level))
		p.Level = level
		if _, err := r.Publish(p); err != nil {
			t.Fatalf("level %d was refused: %v", level, err)
		}
	}
	for _, level := range []int{11, 12, 99, -1} {
		p := prim("x")
		p.Level = level
		if _, err := r.Publish(p); err == nil {
			t.Fatalf("level %d got in", level)
		}
	}
}

func TestResolveInALanguageSkipsDeprecated(t *testing.T) {
	r := New(Config{})
	mustPublish(t, r, prim("alpha"))
	r.Deprecate("alpha")
	if r.Resolve("alpha", "typescript") != nil {
		t.Fatal("got a deprecated entry")
	}
}

func TestDependentsDoNotDependOnThePublishOrder(t *testing.T) {
	r := New(Config{})
	p := prim("pipe")
	p.ComposesFrom = []string{"identity"}
	mustPublish(t, r, p)
	mustPublish(t, r, prim("identity"))
	if d := r.Dependents("identity"); len(d) != 1 || d[0] != "pipe" {
		t.Fatalf("dependents %v", d)
	}
	again := prim("identity")
	again.Version = 2
	mustPublish(t, r, again)
	if d := r.Resolve("identity", "").Dependents; len(d) != 1 {
		t.Fatalf("republishing lost the dependents: %v", d)
	}
}

func TestTheRegistryHandsOutCopies(t *testing.T) {
	r := New(Config{})
	a := prim("alpha")
	a.Tags = []string{"fast"}
	e := mustPublish(t, r, a)
	e.Primitive.Tags[0] = "slow"
	r.Find("fast")[0].Deprecated = true
	got := r.Resolve("alpha", "")
	if got == nil || got.Primitive.Tags[0] != "fast" {
		t.Fatalf("the catalog was changed from outside: %+v", got)
	}
}

func TestSearchMatchesWholeWords(t *testing.T) {
	r := New(Config{})
	a := prim("identity")
	a.Description = "returns its input"
	mustPublish(t, r, a)
	if got := r.Find("id"); len(got) != 0 {
		t.Fatalf("id matched %d", len(got))
	}
}

func TestTiesComeInPublishOrder(t *testing.T) {
	for k := 0; k < 20; k++ {
		r := New(Config{})
		for _, n := range []string{"e", "d", "c", "b", "a"} {
			p := prim(n)
			p.Tags = []string{"w"}
			mustPublish(t, r, p)
		}
		got := ""
		for _, e := range r.Find("w") {
			got += e.Primitive.Name
		}
		if got != "edcba" {
			t.Fatalf("order %q", got)
		}
		if e := r.List(); len(e) != 5 || e[0].Primitive.Name != "e" {
			t.Fatal("List is not in publish order")
		}
	}
}

func TestAQueryIsCutAt1000Characters(t *testing.T) {
	r := New(Config{})
	long := ""
	for len(long) < 1500 {
		long += "abcdefghij"
	}
	r.Find(long)
	for q := range r.searchCache {
		if len(q) > 1000 {
			t.Fatalf("a query of %d characters was searched", len(q))
		}
	}
}

// 6 Dec 2026: Go cut words at the space character and - _ , . : ; only, so "email" was not a word
// of "(email, url)" nor "key" of "Key/value", and a description with a newline or a tab was read
// differently from Python and TypeScript.
func TestWordsAreCutAtEveryCharacterThatIsNotALetterOrADigit(t *testing.T) {
	r := New(Config{})
	for name, d := range map[string]string{
		"validator":  "Validates input (email, url) against a schema.",
		"cache":      "Key/value store with TTL; evicts least-recently-used entries.",
		"api-client": "HTTP\nclient with\tretries \"quoted\" caf\u00e9+na\u00efve 3x/day [v2]",
	} {
		p := prim(name)
		p.Description = d
		mustPublish(t, r, p)
	}
	names := func(q string) string {
		got := []string{}
		for _, e := range r.Find(q) {
			got = append(got, e.Primitive.Name)
		}
		sort.Strings(got)
		return strings.Join(got, ",")
	}
	for want, qs := range map[string][]string{
		"validator":        {"email", "url", "EMAIL", "(email)"},
		"cache":            {"key", "value", "ttl", "Recently"},
		"api-client":       {"http", "client", "retries", "quoted", "caf\u00e9", "na\u00efve", "3x", "day", "v2", "api"},
		"api-client,cache": {"with"},
		"":                 {"caf", "/", "()"},
	} {
		for _, q := range qs {
			if got := names(q); got != want {
				t.Errorf("Find(%q) = %q, want %q", q, got, want)
			}
		}
	}
}

// --- The search, 7 Dec 2026: the start of a word, rare words, the name ---

func described(t *testing.T, pairs ...string) *Registry {
	t.Helper()
	r := New(Config{})
	for i := 0; i < len(pairs); i += 2 {
		p := prim(pairs[i])
		p.Description = pairs[i+1]
		mustPublish(t, r, p)
	}
	return r
}

func namesOf(r *Registry, q string) string {
	got := []string{}
	for _, e := range r.Find(q) {
		got = append(got, e.Primitive.Name)
	}
	return strings.Join(got, ",")
}

// row 529: "approve" found nothing in a registry whose gate is described with "approval"
func TestAQueryWordMatchesAWordWithTheSameFirstFiveCharacters(t *testing.T) {
	r := described(t, "gate", "Asks for approval before an action runs",
		"validator", "Checks input against a schema", "identity", "Returns its input")
	for _, c := range [][2]string{{"approve", "gate"}, {"approval", "gate"}, {"valid", "validator"}, {"validation", "validator"},
		{"vali", ""}, {"id", ""}, {"ident", "identity"}, {"schematic", "validator"}, {"scheme", "validator"}, {"school", ""},
		{"appro", "gate"}, {"apply", ""}} {
		if got := namesOf(r, c[0]); got != c[1] {
			t.Errorf("Find(%q) = %q, want %q", c[0], got, c[1])
		}
	}
}

// "𝒜" is one letter (two units in UTF-16, four bytes in UTF-8): "𝒜bcd" has four characters
func TestTheFiveCharactersAreCountedAsCharacters(t *testing.T) {
	r := described(t, "one", "\U0001d49cbcdxyz", "two", "naïveté")
	for _, c := range [][2]string{{"\U0001d49cbcd", ""}, {"\U0001d49cbcdx", "one"}, {"naïve", "two"}, {"NAÏVE", "two"}} {
		if got := namesOf(r, c[0]); got != c[1] {
			t.Errorf("Find(%q) = %q, want %q", c[0], got, c[1])
		}
	}
}

// README of examples/catalog-on-registry, point 3: "that" and "a" brought unrelated bricks in
func TestARareWordWeighsMoreThanACommonOne(t *testing.T) {
	r := described(t, "compose", "a function that applies one function after another",
		"constant", "a function that always gives one value",
		"partial", "a function that has some arguments fixed",
		"journal", "survives crash: every write is on disk first")
	// 4 live entries: "that" and "a" are in 3 (weight 1 each), "survives" and "crash" in 1 (weight 4 each)
	for _, q := range []string{"log that survives a crash", "that survives a crash"} { // "log" matches nothing
		if got := namesOf(r, q); got != "journal,compose,constant,partial" {
			t.Errorf("Find(%q) = %q", q, got)
		}
	}
	if got := namesOf(r, "that that that a a a crash"); !strings.HasPrefix(got, "journal,") { // a word twice counts once
		t.Errorf("a repeated word counted more than once: %q", got)
	}
}

// point 4: "retry" listed fallback before retry, both holding the word once
func TestASearchForANameListsThatBrickFirst(t *testing.T) {
	r := described(t, "fallback", "what to do when a retry gives up", "retry", "tries again after a failure",
		"door", "the gateway of a house, with a retry", "api-gateway", "one door for every request")
	for _, c := range [][2]string{{"retry", "retry,fallback,door"}, {"gateway", "api-gateway,door"}} {
		if got := namesOf(r, c[0]); got != c[1] {
			t.Errorf("Find(%q) = %q, want %q", c[0], got, c[1])
		}
	}
	if got := namesOf(r, "api gateway"); !strings.HasPrefix(got, "api-gateway") {
		t.Errorf("Find(api gateway) = %q", got)
	}
}

// the weights are worked out from all live entries, so any change of the catalog changes them
func TestAPublishOrADeprecateMakesEveryCachedSearchStale(t *testing.T) {
	r := described(t, "a1", "red", "b1", "blue")
	if got := namesOf(r, "red blue"); got != "a1,b1" { // 2 and 2: the order of publishing
		t.Errorf("first: %q", got)
	}
	for _, n := range []string{"c1", "d1"} {
		p := prim(n)
		p.Description = "red"
		mustPublish(t, r, p)
	}
	if got := namesOf(r, "red blue"); got != "b1,a1,c1,d1" { // 4 live: blue weighs 4, red 1
		t.Errorf("after two more: %q", got)
	}
	r.Deprecate("c1")
	r.Deprecate("d1")
	if got := namesOf(r, "red blue"); got != "a1,b1" {
		t.Errorf("after the deprecations: %q", got)
	}
}
