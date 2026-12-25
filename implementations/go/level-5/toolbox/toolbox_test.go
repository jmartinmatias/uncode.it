package toolbox

// Tests, and the rules proved in Lean (proofs/lean/Uncode/Level5.lean, toolbox).

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

// RFC 8032 test key 1: a published test key, not a secret.
const sk = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"

var fixture = filepath.Join("..", "..", "..", "..", "specs", "level-5", "toolbox")

func ts(i int) string { return fmt.Sprintf("2026-11-25T10:00:0%dZ", i) }

func setup(t *testing.T) (string, gate.Rules) {
	t.Helper()
	rules, err := keeper.ReadRules(filepath.Join(fixture, "fixture-rules.json"))
	if err != nil {
		t.Fatal(err)
	}
	p := filepath.Join(t.TempDir(), "log.json")
	if err := keeper.Init(p); err != nil {
		t.Fatal(err)
	}
	return p, rules
}

// boxWith gives a toolbox whose tools count their runs and fail the first failTimes times.
func boxWith(t *testing.T, p string, rules gate.Rules, who string, ran *int, failTimes int, attempts int) *Toolbox {
	t.Helper()
	var mu sync.Mutex
	note := func(args any) (any, error) {
		mu.Lock()
		defer mu.Unlock()
		*ran++
		if *ran <= failTimes {
			return nil, errors.New("not yet")
		}
		return map[string]any{"did": args}, nil
	}
	box, err := New(p, rules, who, map[string]Tool{"note": {Fn: note, Rule: "free", Attempts: attempts}, "pay": {Fn: note, Rule: "money"}})
	if err != nil {
		t.Fatal(err)
	}
	return box
}

func mustLoad(t *testing.T, p string) []chain.Link {
	t.Helper()
	log, err := keeper.Load(p)
	if err != nil {
		t.Fatal(err)
	}
	return log
}

// toolbox_ask_twice_is_once, toolbox_ask_files_the_key, toolbox_keys_are_never_asked_twice
func TestRuleAskingTwiceWithOneKeyIsOneRequest(t *testing.T) {
	p, rules := setup(t)
	ran := 0
	box := boxWith(t, p, rules, "agent:a", &ran, 0, 1)
	first, _ := box.Ask("note", map[string]any{"n": 1}, "a")
	n := len(mustLoad(t, p))
	again, err := box.Ask("note", map[string]any{"n": 1}, "a")
	if err != nil || again != first || len(mustLoad(t, p)) != n {
		t.Errorf("asking again: %v, same id %v, log grew %v", err, again == first, len(mustLoad(t, p)) != n)
	}
	other, _ := box.Ask("note", map[string]any{"n": 2}, "b")
	x, _ := box.Ask("note", 1, "")
	y, _ := box.Ask("note", 1, "")
	if other == first || x == y {
		t.Error("a new key, or no key, must be a new request")
	}
	if _, err := box.Ask("note", map[string]any{"n": 9}, "a"); err == nil || !strings.Contains(err.Error(), "different call") {
		t.Errorf("a key used for a different call: %v", err)
	}
	b := boxWith(t, p, rules, "agent:b", &ran, 0, 1)
	if id, _ := b.Ask("note", map[string]any{"n": 1}, "a"); id == first {
		t.Error("two askers may use the same key")
	}
}

// toolbox_call_repeated_stays_within_the_tries
func TestRuleACallRepeatedRunsTheToolOnce(t *testing.T) {
	p, rules := setup(t)
	ran := 0
	box := boxWith(t, p, rules, "agent:a", &ran, 0, 1)
	first, err := box.Call("note", map[string]any{"n": 1}, "a")
	if err != nil || first.Status != gate.Done {
		t.Fatal(err, first)
	}
	for i := 0; i < 3; i++ {
		again, err := box.Call("note", map[string]any{"n": 1}, "a")
		if err != nil || !reflect.DeepEqual(again, first) {
			t.Errorf("repeated call differs: %v %+v", err, again)
		}
	}
	if ran != 1 {
		t.Errorf("the tool ran %d times", ran)
	}
}

// toolbox_not_allowed_never_runs
func TestRuleAToolThatIsNotAllowedNeverRuns(t *testing.T) {
	p, rules := setup(t)
	ran := 0
	box := boxWith(t, p, rules, "agent:a", &ran, 0, 1)
	waiting, err := box.Call("pay", map[string]any{"to": "bob"}, "p1")
	if err != nil || waiting.Status != gate.Waiting {
		t.Fatal(err, waiting.Status)
	}
	if _, err := box.Run(waiting.ID); err == nil || !strings.Contains(err.Error(), "not allowed") {
		t.Errorf("running a waiting call: %v", err)
	}
	if _, err := keeper.Answer(p, rules, "deny", waiting.ID, "person:ana", sk); err != nil {
		t.Fatal(err)
	}
	denied, _ := box.Call("pay", map[string]any{"to": "bob"}, "p1")
	if denied.Status != gate.Denied || denied.DeniedBy != "person:ana" || ran != 0 {
		t.Errorf("denied: %+v, ran %d", denied, ran)
	}
}

func TestAnApprovedCallRunsOnTheNextCallAndTriesComeFromTheKeeper(t *testing.T) {
	p, rules := setup(t)
	ran := 0
	box := boxWith(t, p, rules, "agent:a", &ran, 0, 1)
	s, _ := box.Call("pay", map[string]any{"to": "bob"}, "p1")
	keeper.Answer(p, rules, "approve", s.ID, "person:ana", sk)
	done, err := box.Call("pay", map[string]any{"to": "bob"}, "p1")
	if err != nil || done.Status != gate.Done || !reflect.DeepEqual(done.ApprovedBy, []string{"person:ana"}) || ran != 1 {
		t.Errorf("%v %+v ran %d", err, done, ran)
	}
	flaky := 0
	story, _ := boxWith(t, p, rules, "agent:b", &flaky, 2, 3).Call("note", "flaky", "f")
	if story.Status != gate.Done || flaky != 3 {
		t.Errorf("flaky: %s after %d runs", story.Status, flaky)
	}
	broken := 0
	failed, _ := boxWith(t, p, rules, "agent:c", &broken, 9, 2).Call("note", "broken", "g")
	if failed.Status != gate.Failed || failed.Reason != "not yet (after 2 attempts)" || broken != 2 {
		t.Errorf("broken: %+v after %d runs", failed, broken)
	}
}

// toolbox_only_a_death_leaves_it_started. A process that died is a request left started: "start" is written by hand.
func TestRuleACallLeftStartedIsReportedAndNotRunAgain(t *testing.T) {
	p, rules := setup(t)
	ran := 0
	box := boxWith(t, p, rules, "agent:a", &ran, 0, 1)
	id, _ := box.Ask("note", 7, "p")
	if _, err := keeper.Update(p, func(log []chain.Link) ([]chain.Link, error) { return gate.Start(rules, log, id, keeper.Now(log)) }); err != nil {
		t.Fatal(err)
	}
	story, _ := box.Call("note", 7, "p")
	stuck, _ := box.Stuck()
	if story.Status != gate.Started || ran != 0 || len(stuck) != 1 || stuck[0].ID != id {
		t.Errorf("%+v ran %d stuck %d", story, ran, len(stuck))
	}
	keeper.Resolve(p, rules, id, "person:ana", "it was written", "")
	resolved, _ := box.Call("note", 7, "p")
	if left, _ := box.Stuck(); resolved.Status != gate.Done || resolved.ResolvedBy != "person:ana" || len(left) != 0 || ran != 0 {
		t.Errorf("%+v", resolved)
	}
}

// toolbox_never_more_than_the_limit_at_once
func TestRuleRunAllowedNeverMoreThanTheLimitAtOnce(t *testing.T) {
	p, rules := setup(t)
	var mu sync.Mutex
	now, peak := 0, 0
	slow := func(args any) (any, error) {
		mu.Lock()
		now++
		if now > peak {
			peak = now
		}
		mu.Unlock()
		time.Sleep(300 * time.Millisecond) // longer than the keeper's wait for the lock, so two calls do overlap
		mu.Lock()
		now--
		mu.Unlock()
		return args, nil
	}
	box, _ := New(p, rules, "agent:a", map[string]Tool{"slow": {Fn: slow, Rule: "free"}, "pay": {Fn: slow, Rule: "money"}})
	var ids []string
	for n := 0; n < 5; n++ {
		id, _ := box.Ask("slow", n, fmt.Sprintf("s%d", n))
		ids = append(ids, id)
	}
	waiting, _ := box.Ask("pay", 1, "p")
	stories, err := box.RunAllowed(2)
	if err != nil || len(stories) != 5 {
		t.Fatal(err, len(stories))
	}
	for i, s := range stories {
		if s.ID != ids[i] || s.Status != gate.Done {
			t.Errorf("story %d: %+v", i, s)
		}
	}
	if peak != 2 {
		t.Errorf("peak %d, want 2", peak)
	}
	if q, _ := keeper.Find(p, rules, waiting); q.Status != gate.Waiting {
		t.Errorf("the money call is %s", q.Status)
	}
	if again, _ := box.RunAllowed(2); len(again) != 0 {
		t.Error("nothing is left to run, and nothing runs twice")
	}
}

func TestHistoryForAReaderWithoutTheToolsAndWhatIsRefused(t *testing.T) {
	p, rules := setup(t)
	failing := 0
	boxWith(t, p, rules, "agent:a", &failing, 9, 1).Call("note", "x", "fails")
	ran := 0
	b := boxWith(t, p, rules, "agent:b", &ran, 0, 1)
	b.Call("pay", 2, "y")
	foreign, _ := keeper.Request(p, rules, "agent:a", "something else", "free", map[string]any{"not": "a tool call"})
	everyone, err := History(p, rules, "")
	if err != nil || len(everyone) != 2 || everyone[0].Who != "agent:a" || everyone[0].Status != gate.Failed || everyone[0].Reason != "not yet" ||
		everyone[1].Who != "agent:b" || everyone[1].Status != gate.Waiting || everyone[0].StartedAt == "" || everyone[0].EndedAt == "" {
		t.Errorf("%v %+v", err, everyone)
	}
	if only, _ := History(p, rules, "agent:b"); !reflect.DeepEqual(only, everyone[1:]) {
		t.Errorf("one asker's history: %+v", only)
	}
	if mine, _ := b.History(); !reflect.DeepEqual(mine, everyone[1:]) {
		t.Errorf("the toolbox's own history: %+v", mine)
	}
	a := boxWith(t, p, rules, "agent:a", &ran, 0, 1)
	for word, err := range map[string]error{
		"not one of this toolbox": second(a.Run(foreign)),
		"no tool":                 second(a.Ask("fly", nil, "")),
		"plain data":              second(a.Ask("note", make(chan int), "")),
		"needs a function":        second(New(p, rules, "agent:a", map[string]Tool{"x": {Rule: "free"}})),
		"rules do not have":       second(New(p, rules, "agent:a", map[string]Tool{"x": {Fn: func(any) (any, error) { return nil, nil }, Rule: "nope"}})),
		"asker":                   second(New(p, rules, "", nil)),
		"cannot read a log":       second(boxWith(t, filepath.Join(t.TempDir(), "missing.json"), rules, "agent:a", &ran, 0, 1).Ask("note", 1, "")),
	} {
		if err == nil || !strings.Contains(err.Error(), word) {
			t.Errorf("want %q, got %v", word, err)
		}
	}
	if v := keeper.Audit(p, rules); !v.Ok {
		t.Error(v.Reason)
	}
}

func second[T any](_ T, err error) error { return err }

// The log is the same in every language: the same steps at the same times give the same head.
func TestSharedHeadTheSameStepsGiveTheSameLogAsInPythonAndTypeScript(t *testing.T) {
	p, rules := setup(t)
	did := func(args any) (any, error) { return map[string]any{"did": args}, nil }
	box, _ := New(p, rules, "agent:a", map[string]Tool{"note": {Fn: did, Rule: "free"}, "pay": {Fn: did, Rule: "money"}})
	if s, err := box.Call("note", map[string]any{"n": 1}, "a", ts(0)); err != nil || s.Status != gate.Done {
		t.Fatal(err, s)
	}
	id, _ := box.Ask("pay", map[string]any{"to": "bob"}, "p1", ts(1))
	if _, err := keeper.Answer(p, rules, "approve", id, "person:ana", sk, ts(2)); err != nil {
		t.Fatal(err)
	}
	if s, err := box.Call("pay", map[string]any{"to": "bob"}, "p1", ts(3)); err != nil || s.Status != gate.Done {
		t.Fatal(err, s)
	}
	want, _ := os.ReadFile(filepath.Join(fixture, "fixture-head.txt"))
	if got := chain.Head(mustLoad(t, p)); got != strings.TrimSpace(string(want)) {
		t.Errorf("head %s, want %s", got, strings.TrimSpace(string(want)))
	}
}

// toolbox_again_*: a tool declared repeatable.
func leaveStarted(t *testing.T, p string, rules gate.Rules, id string, at ...string) {
	t.Helper()
	if _, err := keeper.Update(p, func(log []chain.Link) ([]chain.Link, error) {
		return gate.Start(rules, log, id, keeper.Now(log, at...))
	}); err != nil {
		t.Fatal(err)
	}
}

func statuses(t *testing.T, b *Toolbox) string {
	t.Helper()
	stories, err := b.History()
	if err != nil {
		t.Fatal(err)
	}
	out := []string{}
	for _, s := range stories {
		out = append(out, s.Status)
	}
	return strings.Join(out, ",")
}

func TestRuleARepeatableCallLeftStartedIsAskedAgainAndRuns(t *testing.T) {
	p, rules := setup(t)
	var mu sync.Mutex
	ran := 0
	slow := func(args any) (any, error) {
		mu.Lock()
		ran++
		mu.Unlock()
		time.Sleep(30 * time.Millisecond)
		return map[string]any{"did": args}, nil
	}
	tools := map[string]Tool{"note": {Fn: slow, Rule: "free", Repeatable: true}}
	box, _ := New(p, rules, "agent:a", tools)
	old, _ := box.Ask("note", 7.0, "k")
	leaveStarted(t, p, rules, old)
	var wg sync.WaitGroup // four callers find it at once: asked again once, run once
	for i := 0; i < 4; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			b, _ := New(p, rules, "agent:a", tools)
			if _, err := b.Call("note", 7.0, "k"); err != nil {
				t.Error(err)
			}
		}()
	}
	wg.Wait()
	stories, _ := box.History()
	if statuses(t, box) != "failed,done" || ran != 1 || stories[0].Reason != LeftStarted || stories[1].ID == old {
		t.Fatalf("stories %s, ran %d", statuses(t, box), ran)
	}
	before, _ := keeper.Load(p)
	again, _ := box.Call("note", 7.0, "k")
	after, _ := keeper.Load(p)
	if again.ID != stories[1].ID || ran != 1 || len(after) != len(before) {
		t.Fatal("a call that is done was touched again")
	}
	if stuck, _ := box.Stuck(); len(stuck) != 0 {
		t.Fatal("still reported as stuck")
	}
}

func TestRuleOnlyARepeatableCallLeftStartedIsAskedAgain(t *testing.T) {
	p, rules := setup(t)
	ran := 0
	plain := boxWith(t, p, rules, "agent:a", &ran, 0, 1)
	old, _ := plain.Ask("note", 1.0, "k")
	leaveStarted(t, p, rules, old)
	if s, err := plain.Call("note", 1.0, "k"); err != nil || s.ID != old || s.Status != gate.Started || ran != 0 {
		t.Fatalf("a tool not declared repeatable: %v %v", s.Status, err)
	}
	box, _ := New(p, rules, "agent:b", map[string]Tool{"pay": {Fn: func(a any) (any, error) { ran++; return a, nil }, Rule: "money", Repeatable: true}})
	id, _ := box.Ask("pay", 9.0, "p")
	if _, err := keeper.Answer(p, rules, "approve", id, "person:ana", sk); err != nil {
		t.Fatal(err)
	}
	leaveStarted(t, p, rules, id)
	if s, err := box.Call("pay", 9.0, "p"); err != nil || s.Status != gate.Waiting || s.ID == id || len(s.ApprovedBy) != 0 || ran != 0 {
		t.Fatalf("under an approval rule a new approval is needed: %v %v", s.Status, err)
	}
}

func TestSharedHeadAskingAgainGivesTheSameLogAsInPythonAndTypeScript(t *testing.T) {
	p, rules := setup(t)
	box, _ := New(p, rules, "agent:a", map[string]Tool{"note": {Fn: func(a any) (any, error) { return map[string]any{"did": a}, nil }, Rule: "free", Repeatable: true}})
	id, _ := box.Ask("note", map[string]any{"n": 1.0}, "a", ts(0))
	leaveStarted(t, p, rules, id, ts(1))
	if s, err := box.Call("note", map[string]any{"n": 1.0}, "a", ts(2)); err != nil || s.Status != gate.Done {
		t.Fatal(s.Status, err)
	}
	log, _ := keeper.Load(p)
	want, _ := os.ReadFile(filepath.Join(fixture, "fixture-head-again.txt"))
	if chain.Head(log) != strings.TrimSpace(string(want)) {
		t.Fatalf("head %s", chain.Head(log))
	}
}

func TestStoryOfGivesOneCallByKeyOrIDAndAsksNothing(t *testing.T) {
	p, rules := setup(t)
	ran := 0
	box := boxWith(t, p, rules, "agent:a", &ran, 0, 1)
	id, _ := box.Ask("pay", 5.0, "p")
	other, _ := box.Ask("note", 1.0, "")
	before, _ := keeper.Load(p)
	if s, err := box.StoryOf("p"); err != nil || s.ID != id || s.Status != gate.Waiting {
		t.Fatalf("by key: %v %v", s.Status, err)
	}
	if s, err := box.StoryOf(other[:12]); err != nil || s.ID != other {
		t.Fatalf("by id: %v", err)
	}
	for _, missing := range []string{"nothing", ""} {
		if _, err := box.StoryOf(missing); err == nil || !strings.Contains(err.Error(), "no call") {
			t.Fatalf("%q: %v", missing, err)
		}
	}
	if after, _ := keeper.Load(p); len(after) != len(before) || ran != 0 {
		t.Fatal("reading a story wrote or ran something")
	}
}

// toolbox_refused_now_*: a tool that may be used only now and then.
func TestRuleAToolRefusedNowRunsNothingAndKeepsItsApproval(t *testing.T) {
	p, rules := setup(t)
	ran, stage := 0, "preparing"
	onlyPublishing := func() string {
		if stage == "publishing" {
			return ""
		}
		return "the release is in " + stage + ", not publishing"
	}
	box, _ := New(p, rules, "agent:a", map[string]Tool{"publish": {Fn: func(a any) (any, error) { ran++; return "out", nil }, Rule: "money", OnlyIf: onlyPublishing}})
	id, err := box.Ask("publish", 1.0, "p") // asking early is allowed: that is how an approval is collected
	if s, callErr := box.Call("publish", 1.0, "p"); err != nil || callErr != nil || s.Status != gate.Waiting {
		t.Fatalf("asking in an earlier stage: %v %v", err, callErr)
	}
	if _, err := keeper.Answer(p, rules, "approve", id, "person:ana", sk); err != nil {
		t.Fatal(err)
	}
	stage = "preparing" // the workflow moved away before the run
	before, _ := keeper.Load(p)
	if _, err := box.Call("publish", 1.0, "p"); err == nil || !strings.Contains(err.Error(), `"publish" is refused now: the release is in preparing, not publishing`) {
		t.Fatalf("refused at the run: %v", err)
	}
	skipped, err := box.RunAllowed(2)
	after, _ := keeper.Load(p)
	if err != nil || len(skipped) != 1 || skipped[0].Status != gate.Allowed || len(skipped[0].ApprovedBy) != 1 || len(after) != len(before) || ran != 0 {
		t.Fatalf("the request must stay allowed with its approval: %v %v", skipped, err)
	}
	stage = "publishing"
	if s, err := box.Call("publish", 1.0, "p"); err != nil || s.Status != gate.Done || ran != 1 {
		t.Fatalf("in its stage: %v %v", s.Status, err)
	}
	stage = "announcing" // a finished call is only read
	if s, err := box.Call("publish", 1.0, "p"); err != nil || s.Status != gate.Done || ran != 1 {
		t.Fatalf("a finished call in a later stage: %v %v", s.Status, err)
	}
}

func TestTimelineIsTheSameAsInPythonAndTypeScript(t *testing.T) {
	_, rules := setup(t)
	got, err := Timeline(filepath.Join(fixture, "fixture-timeline-log.json"), rules)
	if err != nil {
		t.Fatal(err)
	}
	data, _ := os.ReadFile(filepath.Join(fixture, "fixture-timeline.json"))
	var want []map[string]any
	json.Unmarshal(data, &want)
	gotJSON, _ := json.Marshal(got)
	var back []map[string]any
	json.Unmarshal(gotJSON, &back)
	if !reflect.DeepEqual(back, want) {
		t.Fatalf("timeline differs:\n got %s\nwant %s", gotJSON, data)
	}
}

// A nil slice in the args or the result of a call (24 Dec 2026): the call is recorded, is safe to
// repeat, and the log goes on. The seal was made over the nil slice and the file holds null.
func TestANilSliceInTheArgsOrTheResultOfACall(t *testing.T) {
	p, rules := setup(t)
	runs := 0
	box, err := New(p, rules, "agent:a", map[string]Tool{"find": {Rule: "free", Fn: func(any) (any, error) {
		runs++
		var rows []any // nothing found
		return map[string]any{"rows": rows}, nil
	}}})
	if err != nil {
		t.Fatal(err)
	}
	args := map[string]any{"tags": []any(nil)}
	first, err := box.Call("find", args, "k")
	if err != nil || first.Status != gate.Done {
		t.Fatalf("%+v, %v", first, err)
	}
	if again, err := box.Call("find", args, "k"); err != nil || again.ID != first.ID || runs != 1 {
		t.Errorf("again: %+v, %v, %d runs", again, err, runs)
	}
	if other, err := box.Call("find", nil, "k2"); err != nil || other.Status != gate.Done {
		t.Errorf("the next call: %+v, %v", other, err)
	}
	if v := keeper.Audit(p, rules); !v.Ok {
		t.Errorf("audit: %+v", v)
	}
}
