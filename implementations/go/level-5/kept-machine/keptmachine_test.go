package keptmachine

// Tests, and the rules proved in Lean (proofs/lean/Uncode/Level5.lean, kept-machine).

import (
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"sync"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	statemachine "github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

type arrow = statemachine.Transition[string, string, Context]
type state = statemachine.StateConfig[string, string, Context]

var rules = gate.Rules{"free": {}, "money": {Approval: true, Approvers: []string{"person:ana"}}}

func num(c Context, k string) float64 { n, _ := c[k].(float64); return n }

func config() Config {
	return Config{
		Initial: "planning",
		Context: Context{"step": 0, "fails": 0},
		States: map[string]state{
			"planning": {On: map[string]arrow{"PROPOSE": {Target: "acting"}, "FINISH": {Target: "done"}}},
			"acting": {On: map[string]arrow{
				"OK":   {Target: "acting", Action: func(c *Context) { (*c)["fails"] = 0 }},
				"FAIL": {Target: "acting", Guard: func(c Context) bool { return num(c, "fails") < 2 }, Action: func(c *Context) { (*c)["fails"] = num(*c, "fails") + 1 }},
				"NEXT": {Target: "planning", Action: func(c *Context) { (*c)["step"] = num(*c, "step") + 1; (*c)["last"] = nil }},
			}},
			"done": {},
		},
	}
}

func ts(i int) string { return fmt.Sprintf("2026-11-25T10:00:0%dZ", i) }

func fresh(t *testing.T) string {
	t.Helper()
	p := filepath.Join(t.TempDir(), "log.json")
	if err := keeper.Init(p); err != nil {
		t.Fatal(err)
	}
	return p
}

func machine(t *testing.T, p, who, name string) *Machine {
	t.Helper()
	m, err := New(p, rules, who, name, config(), "free")
	if err != nil {
		t.Fatal(err)
	}
	return m
}

// send is Send for tests that expect no trouble: it gives whether the event was accepted.
func send(t *testing.T, m *Machine, event string, key string, at ...string) bool {
	t.Helper()
	_, accepted, _, err := m.Send(event, nil, key, at...)
	if err != nil {
		t.Fatal(err)
	}
	return accepted
}

func logOf(t *testing.T, p string) []chain.Link {
	t.Helper()
	log, err := keeper.Load(p)
	if err != nil {
		t.Fatal(err)
	}
	return log
}

// kept_last_record_is_where_the_machine_is
func TestRuleANewProcessFindsTheMachineWhereItWas(t *testing.T) {
	p := fresh(t)
	m := machine(t, p, "agent:a", "run")
	if s, _ := m.State(); s != "planning" {
		t.Fatalf("starts in %s", s)
	}
	if !send(t, m, "PROPOSE", "") || !send(t, m, "FAIL", "") || !send(t, m, "NEXT", "") {
		t.Fatal("an allowed event was refused")
	}
	again := machine(t, p, "agent:a", "run") // nothing is carried over but the log
	s, _ := again.State()
	c, _ := again.Context()
	if s != "planning" || !reflect.DeepEqual(c, Context{"step": 1.0, "fails": 1.0, "last": nil}) {
		t.Errorf("state %s, context %v", s, c)
	}
	if !send(t, again, "PROPOSE", "") {
		t.Error("the resumed machine refused PROPOSE")
	}
	if s, _ := machine(t, p, "agent:a", "run").State(); s != "acting" {
		t.Errorf("state %s", s)
	}
}

// kept_stopped_and_resumed_is_the_same_log
func TestRuleStoppingAnywhereGivesTheSameLog(t *testing.T) {
	events := []string{"PROPOSE", "FAIL", "nope", "FAIL", "FAIL", "OK", "NEXT", "FINISH"}
	var heads []string
	for _, stops := range [][]int{{}, {3}, {1, 2, 5}, {0, 1, 2, 3, 4, 5, 6, 7}} {
		p := fresh(t)
		m := machine(t, p, "agent:a", "run")
		for i, e := range events {
			for _, s := range stops {
				if s == i {
					m = machine(t, p, "agent:a", "run") // a restart
				}
			}
			send(t, m, e, "", ts(i))
		}
		s, _ := m.State()
		heads = append(heads, s+" "+chain.Head(logOf(t, p)))
	}
	for _, h := range heads {
		if h != heads[0] || !strings.HasPrefix(h, "done ") {
			t.Errorf("logs differ: %v", heads)
		}
	}
}

// kept_refused_event_records_nothing, kept_at_most_one_record_per_event
func TestRuleARefusedEventWritesNothing(t *testing.T) {
	p := fresh(t)
	m := machine(t, p, "agent:a", "run")
	for _, e := range []string{"NEXT", "nope", "OK"} {
		_, accepted, refused, err := m.Send(e, nil, "")
		if err != nil || accepted || refused == nil || len(logOf(t, p)) != 0 {
			t.Errorf("%s: err %v accepted %v refused %v log %d", e, err, accepted, refused, len(logOf(t, p)))
		}
	}
	send(t, m, "PROPOSE", "")
	send(t, m, "FAIL", "")
	send(t, m, "FAIL", "")
	size := len(logOf(t, p))
	if send(t, m, "FAIL", "") || len(logOf(t, p)) != size { // the guard says no the third time
		t.Error("a third FAIL was accepted or written")
	}
	events, _ := m.Events()
	if len(events) != 3 || events[2].N != 2 || events[2].Event != "FAIL" || events[2].State != "acting" || num(events[2].Context, "fails") != 2 {
		t.Errorf("events: %+v", events)
	}
}

// kept_key_twice_is_once
func TestRuleAnEventSentAgainWithItsKeyIsNotSentTwice(t *testing.T) {
	p := fresh(t)
	m := machine(t, p, "agent:a", "run")
	send(t, m, "PROPOSE", "")
	if !send(t, m, "FAIL", "call-7") {
		t.Fatal("FAIL was refused")
	}
	size := len(logOf(t, p))
	if !send(t, machine(t, p, "agent:a", "run"), "FAIL", "call-7") || len(logOf(t, p)) != size {
		t.Error("the same key was recorded twice, or reported as refused")
	}
	if c, _ := m.Context(); num(c, "fails") != 1 {
		t.Errorf("fails %v", c["fails"])
	}
	if _, _, _, err := m.Send("OK", nil, "call-7"); err == nil || !strings.Contains(err.Error(), "different event") {
		t.Errorf("a key used for a different event: %v", err)
	}
}

func TestTwoMachinesDoNotMixWritersLoseNothingAndRefusals(t *testing.T) {
	p := fresh(t)
	a, b := machine(t, p, "agent:a", "run-a"), machine(t, p, "agent:a", "run-b")
	send(t, a, "PROPOSE", "")
	sa, _ := a.State()
	sb, _ := b.State()
	so, _ := machine(t, p, "agent:b", "run-a").State()
	if can, _ := a.Can("NEXT"); sa != "acting" || sb != "planning" || so != "planning" || !can {
		t.Errorf("%s %s %s %v", sa, sb, so, can)
	}
	if pending, _ := keeper.Pending(p, rules); len(pending) != 0 || !keeper.Audit(p, rules).Ok {
		t.Error("a machine's steps must not be left pending, and the log must audit")
	}

	counter := Config{Initial: "count", Context: Context{"n": 0}, States: map[string]state{
		"count": {On: map[string]arrow{"TICK": {Target: "count", Action: func(c *Context) { (*c)["n"] = num(*c, "n") + 1 }}}}}}
	var wg sync.WaitGroup
	for w := 0; w < 4; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			m, _ := New(p, rules, "agent:a", "counter", counter, "free")
			for i := 0; i < 5; i++ {
				if _, accepted, _, err := m.Send("TICK", nil, ""); err != nil || !accepted {
					t.Error(err, accepted)
				}
			}
		}()
	}
	wg.Wait()
	m, _ := New(p, rules, "agent:a", "counter", counter, "free")
	if c, _ := m.Context(); num(c, "n") != 20 {
		t.Errorf("n is %v after 20 ticks from four writers", c["n"])
	}

	for word, err := range map[string]error{
		"rules do not have":  second(New(p, rules, "agent:a", "m", config(), "nope")),
		"waits for a person": second(New(p, rules, "agent:a", "m", config(), "money")),
		"not defined":        second(New(p, rules, "agent:a", "m", Config{Initial: "nowhere", States: config().States}, "free")),
		"name":               second(New(p, rules, "agent:a", "", config(), "free")),
		"plain data":         fourth(a.Send("NEXT", make(chan int), "")),
		"cannot read a log":  second(machine(t, filepath.Join(t.TempDir(), "missing.json"), "agent:a", "run").State()),
	} {
		if err == nil || !strings.Contains(err.Error(), word) {
			t.Errorf("want %q, got %v", word, err)
		}
	}
	smaller, _ := New(p, rules, "agent:a", "run-a", Config{Initial: "planning", States: map[string]state{"planning": {}}}, "free")
	if _, err := smaller.State(); err == nil || !strings.Contains(err.Error(), "does not have") {
		t.Errorf("a recorded state the table no longer has: %v", err)
	}
}

func second[T any](_ T, err error) error                 { return err }
func fourth[A, B, C any](_ A, _ B, _ C, err error) error { return err }

// The log is the same in every language: the same events at the same times give the same head.
func TestSharedHeadTheSameEventsGiveTheSameLogAsInPython(t *testing.T) {
	p := fresh(t)
	m := machine(t, p, "agent:a", "run")
	if !send(t, m, "PROPOSE", "", ts(0)) || !send(t, m, "FAIL", "c1", ts(1)) || !send(t, m, "FAIL", "c1", ts(2)) ||
		!send(t, m, "NEXT", "", ts(3)) || send(t, m, "nope", "", ts(4)) {
		t.Fatal("the events did not go as in the other languages")
	}
	want, _ := os.ReadFile(filepath.Join("..", "..", "..", "..", "specs", "level-5", "kept-machine", "fixture-head-plain.txt"))
	if got := chain.Head(logOf(t, p)); got != strings.TrimSpace(string(want)) {
		t.Errorf("head %s, want %s", got, strings.TrimSpace(string(want)))
	}
}

// A check for a toolbox tool's OnlyIf: the tool is bound to a stage of the workflow.
func TestOnlyInSaysYesInItsStatesAndTheReasonElsewhere(t *testing.T) {
	p := fresh(t)
	m := machine(t, p, "agent:a", "run")
	acting, restOnly := m.OnlyIn("acting"), m.OnlyIn("planning", "done")
	if acting() != "'run' is in 'planning', not in 'acting'" || restOnly() != "" {
		t.Fatalf("in planning: %q %q", acting(), restOnly())
	}
	send(t, m, "PROPOSE", "")
	again := machine(t, p, "agent:a", "run") // after a restart the binding reads the same log
	if acting() != "" || again.OnlyIn("acting")() != "" || restOnly() != "'run' is in 'acting', not in 'planning' or 'done'" {
		t.Fatalf("in acting: %q %q", acting(), restOnly())
	}
}

// A tool's outcome moves the workflow (kept_key_twice_is_once put to use).
func TestSendOutcomeSendsTheMatchingEventOnce(t *testing.T) {
	p := fresh(t)
	m := machine(t, p, "agent:a", "run")
	on := map[string]string{"done": "PROPOSE", "failed": "FINISH"}
	if _, sent, _, err := m.SendOutcome("abc123", "started", on, nil); sent || err != nil || len(logOf(t, p)) != 0 {
		t.Fatalf("nothing to say yet: %v %v", sent, err)
	}
	if state, sent, _, err := m.SendOutcome("abc123", "done", on, nil); state != "acting" || !sent || err != nil {
		t.Fatalf("the outcome: %q %v %v", state, sent, err)
	}
	size := len(logOf(t, p))
	again := machine(t, p, "agent:a", "run") // after a restart
	for _, mm := range []*Machine{m, again} {
		if state, sent, _, err := mm.SendOutcome("abc123", "done", on, nil); state != "acting" || !sent || err != nil || len(logOf(t, p)) != size {
			t.Fatalf("sent again: %q %v %v", state, sent, err)
		}
	}
	events, _ := m.Events()
	if len(events) != 1 || events[0].Key != "outcome:abc123:done" {
		t.Fatalf("events %v", events)
	}
	if _, sent, refused, err := m.SendOutcome("other", "done", on, nil); sent || refused == nil || err != nil || len(logOf(t, p)) != size {
		t.Fatalf("PROPOSE is not accepted in acting: %v %v %v", sent, refused, err)
	}
	if _, _, _, err := m.SendOutcome("", "done", on, nil); err == nil {
		t.Fatal("an outcome without an id was accepted")
	}
}

// A nil slice in the payload of an event (24 Dec 2026): the step is recorded and the machine goes on.
func TestANilSliceInThePayload(t *testing.T) {
	p := fresh(t)
	m := machine(t, p, "agent:a", "run")
	payload := map[string]any{"rows": []any(nil)}
	for i := 0; i < 2; i++ { // the second is the same event under the same key
		if state, accepted, refused, err := m.Send("PROPOSE", payload, "k"); state != "acting" || !accepted || refused != nil || err != nil {
			t.Fatal(state, accepted, refused, err)
		}
	}
	if !send(t, m, "NEXT", "") {
		t.Error("the machine does not go on")
	}
	if v := keeper.Audit(p, rules); !v.Ok || len(logOf(t, p)) != 6 {
		t.Errorf("audit: %+v, %d records", v, len(logOf(t, p)))
	}
}
