package rolledcross

import (
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"strconv"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	statemachine "github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
	keptmachine "github.com/jmartinmatias/uncode.it/implementations/go/level-5/kept-machine"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-5/toolbox"
)

var root = filepath.Join("..", "..")

var rules = gate.Rules{"free": {}, "money": {Approval: true, Approvers: []string{"person:ana"}}}

// A round of work, the same in both languages. Round r (r = 0, 1, 2) first approves and runs the
// call for money that the round before left waiting, then makes three keyed calls of `note`
// (call-<n>) and three steps of the machine `counter` (tick-<n>), n = 3r .. 3r+2, one after the
// other, and at last asks for money under the key pay-<r>, which waits. The log has a limit of 4
// records, so nearly every one of these is in another file than the one before it.
//
// What is read at the end, the same in both languages, with None and "" both written as "":
// every story, every step, where the machine stands, the timeline, the verdict, how many files
// and records; then every key is called and sent once more, which must run and write nothing.
const python = `
import importlib.util, json, os, sys
root, cmd, path, n0 = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(root, "implementations", "python", "level-5", rel, "__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
tb, km = load("cross_toolbox", "toolbox"), load("cross_kept_machine", "kept-machine")
k = tb.keeper
RULES = {"free": {"approval": False}, "money": {"approval": True, "approvers": ["person:ana"]}}
ran = []
def note(args):
    ran.append(args)
    return {"did": args}
def when(n):
    return "2026-12-07T10:%02d:%02dZ" % (n // 60, n % 60)
if cmd == "write" and n0 == 0:
    k.init(path, limit=4)
box = tb.toolbox(path, RULES, "agent:a", {"note": {"fn": note, "rule": "free"}, "pay": {"fn": note, "rule": "money"}})
m = km.kept_machine(path, RULES, "agent:a", "counter", "count",
                    {"count": {"on": {"TICK": {"target": "count", "action": lambda c, p: c.update(n=c["n"] + 1)}}}}, context={"n": 0}, rule="free")
def text(story, names):
    return {name: ("" if value is None and name in names else value) for name, value in story.items()}
STORY = ("key", "denied_by", "started_at", "ended_at", "reason", "resolved_by")
if cmd == "write":
    r, t = n0 // 3, n0 * 10
    if r > 0:
        k.answer(path, RULES, "approve", box.story("pay-%d" % (r - 1))["id"], "person:ana", at=when(t))
        assert [s["status"] for s in box.run_allowed(at=when(t + 1))] == ["done"]
    for i, n in enumerate(range(n0, n0 + 3)):
        assert box.call("note", {"n": n}, key="call-%d" % n, at=when(t + 2 + 2 * i))["status"] == "done"
        assert m.send("TICK", key="tick-%d" % n, at=when(t + 3 + 2 * i))
    assert box.call("pay", r, key="pay-%d" % r, at=when(t + 9))["status"] == "waiting"
else:
    out = {"history": [text(s, STORY) for s in tb.history(path, RULES)], "events": [text(e, ("key",)) for e in m.events()],
           "state": m.state(), "context": m.context(), "timeline": tb.timeline(path, RULES), "audit": k.audit(path, RULES),
           "files": len(k.parts(path)), "records": sum(len(part) for part in k.parts(path))}
    out["again"] = [text(box.call("note", {"n": n}, key="call-%d" % n), STORY) for n in range(n0)]
    out["sent"] = [bool(m.send("TICK", key="tick-%d" % n)) for n in range(n0)]
    out["ran"], out["steps"] = len(ran), len(m.events())
    out["after"] = sum(len(part) for part in k.parts(path))
    print(json.dumps(out))
`

func when(n int) string { return fmt.Sprintf("2026-12-07T10:%02d:%02dZ", n/60, n%60) }

func py(t *testing.T, cmd, path string, n int) []byte {
	t.Helper()
	c := exec.Command("python3", "-B", "-c", python, root, cmd, path, strconv.Itoa(n))
	c.Stderr = os.Stderr
	out, err := c.Output()
	if err != nil {
		t.Fatalf("python %s %d: %v", cmd, n, err)
	}
	return out
}

type bricks struct {
	box *toolbox.Toolbox
	m   *keptmachine.Machine
	ran *int
}

func open(t *testing.T, path string) bricks {
	t.Helper()
	ran := 0
	note := func(args any) (any, error) { ran++; return map[string]any{"did": args}, nil }
	box, err := toolbox.New(path, rules, "agent:a", map[string]toolbox.Tool{"note": {Fn: note, Rule: "free"}, "pay": {Fn: note, Rule: "money"}})
	if err != nil {
		t.Fatal(err)
	}
	m, err := keptmachine.New(path, rules, "agent:a", "counter", keptmachine.Config{
		Initial: "count",
		Context: keptmachine.Context{"n": 0},
		States: map[string]statemachine.StateConfig[string, string, keptmachine.Context]{"count": {On: map[string]statemachine.Transition[string, string, keptmachine.Context]{
			"TICK": {Target: "count", Action: func(c *keptmachine.Context) { n, _ := (*c)["n"].(float64); (*c)["n"] = n + 1 }}}}},
	}, "free")
	if err != nil {
		t.Fatal(err)
	}
	return bricks{box, m, &ran}
}

func goWrite(t *testing.T, path string, n0 int) {
	t.Helper()
	if n0 == 0 {
		if err := keeper.Init(path, 4); err != nil {
			t.Fatal(err)
		}
	}
	b := open(t, path)
	r, at := n0/3, n0*10
	if r > 0 {
		pay, err := b.box.StoryOf(fmt.Sprintf("pay-%d", r-1))
		if err != nil {
			t.Fatal(err)
		}
		if _, err := keeper.Answer(path, rules, "approve", pay.ID, "person:ana", "", when(at)); err != nil {
			t.Fatal(err)
		}
		if ranNow, err := b.box.RunAllowed(2, when(at+1)); err != nil || len(ranNow) != 1 || ranNow[0].Status != gate.Done {
			t.Fatalf("round %d: run allowed: %+v %v", r, ranNow, err)
		}
	}
	for i := 0; i < 3; i++ {
		n := n0 + i
		if s, err := b.box.Call("note", map[string]any{"n": n}, fmt.Sprintf("call-%d", n), when(at+2+2*i)); err != nil || s.Status != gate.Done {
			t.Fatalf("call-%d: %+v %v", n, s, err)
		}
		if _, ok, _, err := b.m.Send("TICK", nil, fmt.Sprintf("tick-%d", n), when(at+3+2*i)); err != nil || !ok {
			t.Fatalf("tick-%d: %v %v", n, ok, err)
		}
	}
	if s, err := b.box.Call("pay", r, fmt.Sprintf("pay-%d", r), when(at+9)); err != nil || s.Status != gate.Waiting {
		t.Fatalf("pay-%d: %+v %v", r, s, err)
	}
}

func story(s toolbox.Story) map[string]any {
	return map[string]any{"id": s.ID, "who": s.Who, "key": s.Key, "tool": s.Tool, "rule": s.Rule, "args": s.Args, "status": s.Status,
		"asked_at": s.AskedAt, "approved_by": s.ApprovedBy, "denied_by": s.DeniedBy, "started_at": s.StartedAt, "ended_at": s.EndedAt,
		"result": s.Result, "reason": s.Reason, "resolved_by": s.ResolvedBy}
}

func goRead(t *testing.T, path string, n0 int) []byte {
	t.Helper()
	must := func(err error) {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
	}
	b := open(t, path)
	size := func() (int, int) {
		parts, err := keeper.Parts(path)
		must(err)
		records := 0
		for _, part := range parts {
			records += len(part)
		}
		return len(parts), records
	}
	out := map[string]any{}
	history, err := toolbox.History(path, rules, "")
	must(err)
	stories := []any{}
	for _, s := range history {
		stories = append(stories, story(s))
	}
	steps := func() []any {
		events, err := b.m.Events()
		must(err)
		list := []any{}
		for _, e := range events {
			list = append(list, map[string]any{"id": e.ID, "n": e.N, "event": e.Event, "payload": e.Payload, "key": e.Key, "when": e.When,
				"state": e.State, "context": e.Context})
		}
		return list
	}
	out["history"], out["events"] = stories, steps()
	out["state"], err = b.m.State()
	must(err)
	out["context"], err = b.m.Context()
	must(err)
	out["timeline"], err = toolbox.Timeline(path, rules)
	must(err)
	v := keeper.Audit(path, rules)
	out["audit"] = map[string]any{"ok": v.Ok, "at": v.At, "reason": v.Reason}
	out["files"], out["records"] = size()
	again, sent := []any{}, []any{}
	for n := 0; n < n0; n++ {
		s, err := b.box.Call("note", map[string]any{"n": n}, fmt.Sprintf("call-%d", n))
		must(err)
		again = append(again, story(s))
	}
	for n := 0; n < n0; n++ {
		_, ok, _, err := b.m.Send("TICK", nil, fmt.Sprintf("tick-%d", n))
		must(err)
		sent = append(sent, ok)
	}
	out["again"], out["sent"], out["ran"], out["steps"] = again, sent, *b.ran, len(steps())
	_, out["after"] = size()
	data, err := json.Marshal(out)
	must(err)
	return data
}

func TestARolledLogWrittenByOneLanguageAndContinuedByTheOtherIsReadTheSameByBoth(t *testing.T) {
	if _, err := exec.LookPath("python3"); err != nil {
		t.Skip("no python3")
	}
	for _, first := range []string{"python", "go"} {
		path := filepath.Join(t.TempDir(), "log.json")
		for round := 0; round < 3; round++ { // one language, then the other, then the first again
			if (first == "python") == (round%2 == 0) {
				py(t, "write", path, 3*round)
			} else {
				goWrite(t, path, 3*round)
			}
		}
		var byGo, byPython map[string]any
		if err := json.Unmarshal(goRead(t, path, 9), &byGo); err != nil {
			t.Fatal(err)
		}
		if err := json.Unmarshal(py(t, "read", path, 9), &byPython); err != nil {
			t.Fatal(err)
		}
		for name, want := range byPython {
			if !reflect.DeepEqual(byGo[name], want) {
				t.Errorf("%s first: %s:\n go     %v\n python %v", first, name, byGo[name], want)
			}
		}
		if len(byGo) != len(byPython) {
			t.Errorf("%s first: Go read %d things and Python %d", first, len(byGo), len(byPython))
		}
		// and what both read is what was written: 9 calls and 9 steps, done once each, on a log that rolled
		audit, _ := byGo["audit"].(map[string]any)
		if audit["ok"] != true || byGo["files"].(float64) < 10 || byGo["ran"] != 0.0 || byGo["steps"] != 9.0 || byGo["after"] != byGo["records"] ||
			byGo["state"] != "count" || !reflect.DeepEqual(byGo["context"], map[string]any{"n": 9.0}) || len(byGo["history"].([]any)) != 12 {
			t.Errorf("%s first: audit %v, %v files, ran %v, %v steps, %v records then %v, %v %v, %d stories", first, audit, byGo["files"], byGo["ran"], byGo["steps"],
				byGo["records"], byGo["after"], byGo["state"], byGo["context"], len(byGo["history"].([]any)))
		}
		for _, item := range byGo["again"].([]any) {
			if s := item.(map[string]any); s["status"] != "done" {
				t.Errorf("%s first: a call again: %v", first, s)
			}
		}
	}
}
