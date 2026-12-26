package keeper

// The keys and the machines in the carry record (specs/level-4/keeper/SPEC.md, "The carry record").
// After the tests of the same names in implementations/python/level-4/keeper/test_keeper_rollover.py,
// test for test. (7 Dec 2026) The carry record of the old form names every finished request that was
// asked with a key, under who asked and the key, with the number of the file it ended in; and for each
// machine its last step, the file that step was done in and how many steps there are. (26 Dec 2026) The
// new form says of each request that ended in the one file before whose it was, its key and its machine;
// Past looks both up. A forged one is refused with the words of the Python checker.

import (
	"bytes"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

// keyedCall is one tool call asked with a key and carried out: request, start, done.
func keyedCall(t *testing.T, log, who, key string, n int) string {
	t.Helper()
	id := must(Request(log, rollRules, who, "call", "notes", map[string]any{"tool": "t", "args": n, "key": key}, when(n)))(t)
	if out, err := Act(log, rollRules, id, func(q gate.RequestInfo) (any, error) { return n, nil }, when(n)); err != nil || !out.Ok {
		t.Fatal(err, out)
	}
	return id
}

func askStep(t *testing.T, log, who, machine string, n int, key any) string {
	t.Helper()
	data := map[string]any{"machine": machine, "n": n, "event": "GO", "payload": nil, "key": key}
	return must(Request(log, rollRules, who, "event", "notes", data, when(n)))(t)
}

func doStep(t *testing.T, log, id string, n int) {
	t.Helper()
	effect := func(q gate.RequestInfo) (any, error) {
		return map[string]any{"state": fmt.Sprintf("s%d", n), "context": map[string]any{}}, nil
	}
	if out, err := Act(log, rollRules, id, effect, when(n)); err != nil || !out.Ok {
		t.Fatal(err, out)
	}
}

// step is one step of a machine as the kept machine records it: request, start, done with the state.
func step(t *testing.T, log, who, machine string, n int, key any) string {
	t.Helper()
	id := askStep(t, log, who, machine, n, key)
	doStep(t, log, id, n)
	return id
}

func pairs(x ...any) []any {
	out := []any{}
	for i := 0; i < len(x); i += 2 {
		out = append(out, []any{x[i], float64(x[i+1].(int))})
	}
	return out
}

func last(id string, file, steps int) map[string]any {
	return map[string]any{"last": id, "file": float64(file), "steps": float64(steps)}
}

func wantCarry(t *testing.T, log string, file int, keys, machines map[string]any) map[string]any {
	t.Helper()
	d := carryOf(t, log)
	if d["file"] != float64(file) || !reflect.DeepEqual(d["keys"], keys) || !reflect.DeepEqual(d["machines"], machines) {
		t.Fatalf("the carry record after file %v:\nkeys     %v\nwant     %v\nmachines %v\nwant     %v", d["file"], d["keys"], keys, d["machines"], machines)
	}
	return d
}

// found is what the files before the newest hold, as whoever looks for it finds it: under "asker/key" the
// requests with their files, and under "asker:machine" its last step, its file and how many there are.
func found(t *testing.T, log string, names ...string) map[string]string {
	t.Helper()
	past, newest, out := NewPast(log), must(LoadRolled(log))(t), map[string]string{}
	for _, name := range names {
		if who, key, isKey := strings.Cut(name, "/"); isKey {
			if rows := must(past.Keyed(newest, who, key))(t); len(rows) > 0 {
				out[name] = fmt.Sprint(rows)
			}
		} else if at := strings.LastIndex(name, ":"); at > 0 {
			last, steps := must(past.LastStep(newest, name[:at], name[at+1:]))(t), must(past.Steps(newest, name[:at], name[at+1:]))(t)
			if last != (EndedAt{}) || steps != 0 {
				out[name] = fmt.Sprint(last, steps)
			}
		}
	}
	return out
}

func wantFound(t *testing.T, log string, want map[string]string, none ...string) {
	t.Helper()
	names := append([]string{}, none...)
	for name := range want {
		names = append(names, name)
	}
	if got := found(t, log, names...); !reflect.DeepEqual(got, want) {
		t.Fatalf("the files before hold %v\nwant %v", got, want)
	}
}

// at is one or more requests with the files they ended in, as found tells them.
func at(x ...any) string {
	rows := []EndedAt{}
	for i := 0; i < len(x); i += 2 {
		rows = append(rows, EndedAt{x[i].(string), x[i+1].(int)})
	}
	return fmt.Sprint(rows)
}

func openIDs(d map[string]any) string {
	ids := []string{}
	for _, row := range d["open"].([]any) {
		ids = append(ids, row.(map[string]any)["id"].(string))
	}
	return strings.Join(ids, " ")
}

func TestWhatEndedInTheFileBeforeIsNamedInItsOrderWithKeyMachineAndSlip(t *testing.T) {
	log := rollLog(t, 13)
	inbox := filepath.Join(filepath.Dir(log), "inbox")
	run := func(id string, n int) {
		t.Helper()
		if out, err := Act(log, rollRules, id, func(gate.RequestInfo) (any, error) { return 1, nil }, when(n)); err != nil || !out.Ok {
			t.Fatal(err, out)
		}
	}
	early := must(Request(log, rollRules, "agent:b", "asked first, done last", "notes", map[string]any{"key": "e", "n": 1}, when(0)))(t)
	a := keyedCall(t, log, "agent:a", "k1", 0)
	s := step(t, log, "agent:a", "run", 1, "k1")
	slip := must(Submit(inbox, "agent:far", "from afar", "notes", map[string]any{"key": "inside", "n": 1}, when(1)))(t)
	far := must(Ingest(log, rollRules, inbox, nil, when(2)))(t).Taken[0].ID
	odd := ask(t, log, "odd", "notes", map[string]any{"key": 7, "machine": nil, "slip": "x"}, 3)
	wire := ask(t, log, "wire", "wires", nil, 3)
	must(Answer(log, rollRules, "deny", wire, "person:ana", sk, when(4)))(t)
	run(odd, 4)
	if len(must(Load(log))(t)) != 13 {
		t.Fatal("not full")
	}
	must(UpdateWith(log, rollRules, func(l []chain.Link) ([]chain.Link, error) { return gate.Start(rollRules, l, early, when(5)) }))(t) // rolls over
	row := func(id, who, rule, how string, more ...string) map[string]any {
		out := map[string]any{"id": id, "who": who, "rule": rule, "how": how}
		for i := 0; i < len(more); i += 2 {
			out[more[i]] = more[i+1]
		}
		return out
	}
	d := carryOf(t, log)
	if want := []any{row(a, "agent:a", "notes", "done", "key", "k1"), row(s, "agent:a", "notes", "done", "key", "k1", "machine", "run"), row(odd, "agent:a", "notes", "done"),
		row(wire, "agent:a", "wires", "denied")}; !reflect.DeepEqual(d["ended"], want) || openIDs(d) != early+" "+far {
		t.Fatalf("%v\nwant %v", d, want)
	}
	run(far, 6)
	must(UpdateWith(log, rollRules, func(l []chain.Link) ([]chain.Link, error) { return gate.Finish(rollRules, l, early, when(7)) }))(t)
	for n := 8; n < 12; n++ {
		note(t, log, n)
	}
	d = carryOf(t, log) // the two that were carried open ended in the second file: first, in the order they were asked
	if want := []any{row(early, "agent:b", "notes", "done", "key", "e"), row(far, "agent:far", "notes", "done", "slip", slip)}; d["file"] != 2.0 || !reflect.DeepEqual(d["ended"].([]any)[:2], want) {
		t.Fatalf("%v\nwant %v", d, want)
	}
	goodAudit(t, log, rollRules)
}

func TestTheKeysAndTheMachinesAreFoundWithTheirFiles(t *testing.T) {
	inForms(t, testTheKeysAndTheMachinesAreFoundWithTheirFiles)
}

func testTheKeysAndTheMachinesAreFoundWithTheirFiles(t *testing.T, form string) {
	log := rollLog(t, 6)
	one := func(id string, file, steps int) string { return fmt.Sprint(EndedAt{id, file}, steps) }
	a1 := keyedCall(t, log, "agent:a", "k1", 0)
	s1 := step(t, log, "agent:a", "run", 1, "k1") // six records: full
	b1 := keyedCall(t, log, "agent:b", "k1", 2)   // the second file: the carry record and three
	wantFound(t, log, map[string]string{"agent:a/k1": at(a1, 1, s1, 1), "agent:a:run": one(s1, 1, 1)}, "agent:b/k1", "agent:a/run", "agent:b:run")
	wire := ask(t, log, "pay", "two", map[string]any{"tool": "pay", "args": 1, "key": "k2"}, 3)
	s2 := askStep(t, log, "agent:a", "run", 4, nil) // six records: full, and the step is asked and not done
	doStep(t, log, s2, 4)                           // done in the third file
	if openIDs(carryOf(t, log)) != wire+" "+s2 {
		t.Fatal(carryOf(t, log))
	}
	wantFound(t, log, map[string]string{"agent:a/k1": at(a1, 1, s1, 1), "agent:b/k1": at(b1, 2), "agent:a:run": one(s1, 1, 1)}, "agent:a/k2") // open is not ended, and a step not done is no step yet
	must(Answer(log, rollRules, "deny", wire, "person:ana", "", when(5)))(t)
	failed := ask(t, log, "call", "notes", map[string]any{"tool": "t", "args": 6, "key": "k2"}, 6)
	if out, err := Act(log, rollRules, failed, func(q gate.RequestInfo) (any, error) { return nil, errors.New("no") }, when(6)); err != nil || out.Ok {
		t.Fatal(err, out) // its start fills the third file, its failure is in the fourth
	}
	o1 := step(t, log, "agent:b", "other", 7, nil)
	ask(t, log, "pad", "notes", nil, 8) // six
	ask(t, log, "pad", "notes", nil, 9) // the fifth file
	wantFound(t, log, map[string]string{"agent:a/k1": at(a1, 1, s1, 1), "agent:a/k2": at(wire, 3, failed, 4), "agent:b/k1": at(b1, 2),
		"agent:a:run": one(s2, 3, 2), "agent:b:other": one(o1, 4, 1)}, "agent:a:other", "agent:b/k2") // asked in the second file, done in the third
	past, newest := NewPast(log), must(LoadRolled(log))(t)
	where := []int{must(past.Where(newest, failed))(t), must(past.Where(newest, a1))(t)}
	if want := map[string][]int{"new": {4, 1}, "old": {0, 0}, "old and new": {4, 0}}[form]; !reflect.DeepEqual(where, want) {
		t.Fatal(where, want)
	}
	how := map[string]string{}
	for _, e := range must(past.StartsWith(newest, ""))(t) {
		how[e.ID] = e.How + " " + e.Rule
	}
	if len(how) != 7 || how[wire] != "denied two" || how[failed] != "failed notes" || how[a1] != "done notes" || how[s2] != "done notes" {
		t.Fatal(how)
	}
	goodAudit(t, log, rollRules)
	if len(must(Parts(log))(t)) != 5 {
		t.Fatal(sizes(t, log))
	}
}

func TestTheCarryRecordOfTheOldFormNamesTheKeysAndTheMachinesWithTheirFiles(t *testing.T) {
	writeForm(t, "old")
	obj := func(x ...any) map[string]any {
		out := map[string]any{}
		for i := 0; i < len(x); i += 2 {
			out[x[i].(string)] = x[i+1]
		}
		return out
	}
	log := rollLog(t, 6)
	a1 := keyedCall(t, log, "agent:a", "k1", 0)
	s1 := step(t, log, "agent:a", "run", 1, "k1") // six records: full
	b1 := keyedCall(t, log, "agent:b", "k1", 2)   // the second file: the carry record and three
	wantCarry(t, log, 1, obj("agent:a", obj("k1", pairs(a1, 1, s1, 1))), obj("agent:a", obj("run", last(s1, 1, 1))))
	wire := ask(t, log, "pay", "two", map[string]any{"tool": "pay", "args": 1, "key": "k2"}, 3)
	s2 := askStep(t, log, "agent:a", "run", 4, nil)                                                               // six records: full, and the step is asked and not done
	doStep(t, log, s2, 4)                                                                                         // done in the third file
	d := wantCarry(t, log, 2, obj("agent:a", obj("k1", pairs(a1, 1, s1, 1)), "agent:b", obj("k1", pairs(b1, 2))), // an open request is in `open`, not here
		obj("agent:a", obj("run", last(s1, 1, 1)))) // a step that is not done is no step yet
	if openIDs(d) != wire+" "+s2 {
		t.Fatal(openIDs(d))
	}
	must(Answer(log, rollRules, "deny", wire, "person:ana", "", when(5)))(t)
	failed := ask(t, log, "call", "notes", map[string]any{"tool": "t", "args": 6, "key": "k2"}, 6)
	// its start fills the third file, its failure is in the fourth
	if out, err := Act(log, rollRules, failed, func(q gate.RequestInfo) (any, error) { return nil, errors.New("no") }, when(6)); err != nil || out.Ok {
		t.Fatal(err, out)
	}
	d = wantCarry(t, log, 3, obj("agent:a", obj("k1", pairs(a1, 1, s1, 1), "k2", pairs(wire, 3)), "agent:b", obj("k1", pairs(b1, 2))),
		obj("agent:a", obj("run", last(s2, 3, 2)))) // asked in the second file, done in the third
	if openIDs(d) != failed {
		t.Fatal(openIDs(d))
	}
	o1 := step(t, log, "agent:b", "other", 7, nil)
	ask(t, log, "pad", "notes", nil, 8) // six
	ask(t, log, "pad", "notes", nil, 9) // the fifth file
	wantCarry(t, log, 4, obj("agent:a", obj("k1", pairs(a1, 1, s1, 1), "k2", pairs(wire, 3, failed, 4)), "agent:b", obj("k1", pairs(b1, 2))),
		obj("agent:a", obj("run", last(s2, 3, 2)), "agent:b", obj("other", last(o1, 4, 1))))
	goodAudit(t, log, rollRules)
	if len(must(Parts(log))(t)) != 5 {
		t.Fatal(sizes(t, log))
	}
	rulesFile := filepath.Join(filepath.Dir(log), "rules.json")
	os.WriteFile(rulesFile, []byte(rollRulesJSON), 0o644)
	if code, verdict, ran := pythonChecker(t, log, rulesFile); ran && (code != 0 || verdict["ok"] != true) { // the Python checker computes the same
		t.Fatal(verdict)
	}
}

// rolledWithKeys is a log in three files whose newest holds the carry record and one request
// that nothing refers to. The two files before it hold two keys and a machine of two steps.
func rolledWithKeys(t *testing.T) (log, rulesFile string, ids map[string]string) {
	t.Helper()
	log = rollLog(t, 7)
	ids = map[string]string{}
	ids["a1"] = keyedCall(t, log, "agent:a", "k1", 0)
	ids["s1"] = step(t, log, "agent:a", "run", 1, nil)
	ask(t, log, "pad", "notes", nil, 2) // seven records: full
	ids["a2"] = keyedCall(t, log, "agent:a", "k2", 3)
	ids["s2"] = step(t, log, "agent:a", "run", 4, nil) // the carry record and six: full
	ask(t, log, "last", "notes", nil, 5)
	if sizes(t, log) != "7 7 2" {
		t.Fatal(sizes(t, log))
	}
	goodAudit(t, log, rollRules)
	wantFound(t, log, map[string]string{"agent:a/k1": at(ids["a1"], 1), "agent:a/k2": at(ids["a2"], 2), "agent:a:run": fmt.Sprint(EndedAt{ids["s2"], 2}, 2)})
	rulesFile = filepath.Join(filepath.Dir(log), "rules.json")
	os.WriteFile(rulesFile, []byte(rollRulesJSON), 0o644)
	return log, rulesFile, ids
}

func TestAuditRefusesAFinishedRequestWithAnotherKeyOrMachine(t *testing.T) {
	for name, c := range map[string]struct {
		change func(rows []any, of func(int) map[string]any)
		reason string
	}{
		"a key dropped":                    {func(_ []any, of func(int) map[string]any) { delete(of(0), "key") }, "alters a finished request"},
		"another key":                      {func(_ []any, of func(int) map[string]any) { of(0)["key"] = "k9" }, "alters a finished request"},
		"a key given to a step":            {func(_ []any, of func(int) map[string]any) { of(1)["key"] = "k1" }, "alters a finished request"},
		"a machine dropped":                {func(_ []any, of func(int) map[string]any) { delete(of(1), "machine") }, "alters a finished request"},
		"another machine":                  {func(_ []any, of func(int) map[string]any) { of(1)["machine"] = "ghost" }, "alters a finished request"},
		"the steps given to another asker": {func(_ []any, of func(int) map[string]any) { of(1)["who"] = "agent:z" }, "alters a finished request"},
		"another order":                    {func(rows []any, _ func(int) map[string]any) { rows[0], rows[1] = rows[1], rows[0] }, "does not hold the finished requests in their order"},
	} {
		log, rulesFile, ids := rolledWithKeys(t)
		forge(t, log, func(d map[string]any) {
			rows := d["ended"].([]any)
			of := func(n int) map[string]any { return rows[n].(map[string]any) }
			if len(rows) != 2 || of(0)["id"] != ids["a2"] || of(1)["id"] != ids["s2"] {
				t.Fatal(rows)
			}
			c.change(rows, of)
		})
		if alone := gate.Audit(rollRules, must(LoadRolled(log))(t)); !alone.Ok { // the forged file is a good log taken alone
			t.Fatalf("%s: the forged file does not check out alone: %+v", name, alone)
		}
		if v := bothRefuse(t, log, rulesFile, c.reason, false); !strings.HasSuffix(v.Reason, "(in "+log+")") || v.At != 0 {
			t.Fatalf("%s: %+v", name, v)
		}
	}
}

func TestAuditRefusesForgedKeysAndMachines(t *testing.T) {
	writeForm(t, "old")
	list := func(x any) []any { return x.([]any) }
	obj := func(x any) map[string]any { return x.(map[string]any) }
	mine := func(d map[string]any) map[string]any { return obj(obj(d["keys"])["agent:a"]) }
	run := func(d map[string]any) map[string]any { return obj(obj(obj(d["machines"])["agent:a"])["run"]) }
	f := strings.Repeat("f", 64)
	forgeries := []struct {
		name   string
		change func(d map[string]any, ids map[string]string)
		reason string
	}{
		{"a request under a key moved to another file", func(d map[string]any, ids map[string]string) { list(list(mine(d)["k1"])[0])[1] = 2 },
			"names another file than the one a request ended in"},
		{"a key dropped", func(d map[string]any, ids map[string]string) { delete(mine(d), "k2") },
			"leaves out a request asked with a key"},
		{"every key dropped", func(d map[string]any, ids map[string]string) { d["keys"] = map[string]any{} },
			"leaves out a request asked with a key"},
		{"a key added", func(d map[string]any, ids map[string]string) { mine(d)["k9"] = []any{[]any{f, 1}} },
			"names under a key a request the files before it do not show"},
		{"a step named as a keyed request", func(d map[string]any, ids map[string]string) {
			mine(d)["k1"] = append(list(mine(d)["k1"]), []any{ids["s1"], 1})
		}, "names under a key a request the files before it do not show"},
		{"a request moved under another key", func(d map[string]any, ids map[string]string) {
			mine(d)["k9"] = mine(d)["k2"]
			delete(mine(d), "k2")
		}, "does not hold the keys of the files before it"},
		{"the keys given to another asker", func(d map[string]any, ids map[string]string) {
			d["keys"] = map[string]any{"agent:z": mine(d)}
		}, "does not hold the keys of the files before it"},
		{"a wrong count of steps", func(d map[string]any, ids map[string]string) { run(d)["steps"] = 3 },
			"does not count the steps of a machine rightly"},
		{"a wrong last step", func(d map[string]any, ids map[string]string) { run(d)["last"] = ids["s1"] },
			"names a last step of a machine that is not its last"},
		{"the last step in another file", func(d map[string]any, ids map[string]string) { run(d)["file"] = 1 },
			"names another file than the one the last step of a machine is in"},
		{"a machine dropped", func(d map[string]any, ids map[string]string) { d["machines"] = map[string]any{} },
			"leaves out a machine of the files before it"},
		{"a machine added", func(d map[string]any, ids map[string]string) {
			obj(obj(d["machines"])["agent:a"])["ghost"] = map[string]any{"last": ids["s1"], "file": 1, "steps": 1}
		}, "holds a machine the files before it do not"},
	}
	for _, c := range forgeries {
		log, rulesFile, ids := rolledWithKeys(t)
		forge(t, log, func(d map[string]any) { c.change(d, ids) })
		if alone := gate.Audit(rollRules, must(LoadRolled(log))(t)); !alone.Ok { // the forged file is a good log taken alone
			t.Fatalf("%s: the forged file does not check out alone: %+v", c.name, alone)
		}
		v := bothRefuse(t, log, rulesFile, c.reason, false) // and the Python checker says the very same words
		if !strings.HasSuffix(v.Reason, "(in "+log+")") || v.At != 0 {
			t.Fatalf("%s: %+v", c.name, v)
		}
	}
}

func TestKeysOrMachinesThatAreNotWellFormedAreNotALog(t *testing.T) {
	writeForm(t, "old")
	list := func(x any) []any { return x.([]any) }
	obj := func(x any) map[string]any { return x.(map[string]any) }
	mine := func(d map[string]any) map[string]any { return obj(obj(d["keys"])["agent:a"]) }
	run := func(d map[string]any) map[string]any { return obj(obj(obj(d["machines"])["agent:a"])["run"]) }
	f, e := strings.Repeat("f", 64), strings.Repeat("e", 64)
	for name, change := range map[string]func(d map[string]any){
		"a file the log does not have yet":    func(d map[string]any) { list(list(mine(d)["k1"])[0])[1] = 3 },
		"the files of one key going down":     func(d map[string]any) { mine(d)["k1"] = []any{[]any{f, 2}, []any{e, 1}} },
		"a key with no request":               func(d map[string]any) { mine(d)["k9"] = []any{} },
		"an asker with no key":                func(d map[string]any) { obj(d["keys"])["agent:z"] = map[string]any{} },
		"a pair that is not an id and a file": func(d map[string]any) { mine(d)["k1"] = []any{[]any{"k1", 1}} },
		"true for the file":                   func(d map[string]any) { list(list(mine(d)["k1"])[0])[1] = true },
		"a file written with a fraction":      func(d map[string]any) { list(list(mine(d)["k1"])[0])[1] = 1.5 },
		"a machine of no steps":               func(d map[string]any) { run(d)["steps"] = 0 },
		"a machine with one field more":       func(d map[string]any) { run(d)["state"] = "s9" },
		"the keys as a list":                  func(d map[string]any) { d["keys"] = []any{} },
		"no machines":                         func(d map[string]any) { delete(d, "machines") },
	} {
		log, rulesFile, _ := rolledWithKeys(t)
		forge(t, log, change)
		_, err := LoadRolled(log)
		refused(t, err, "does not hold a log")
		if v := bothRefuse(t, log, rulesFile, "keeper: "+log+" does not hold a log", true); v.At != 0 {
			t.Fatalf("%s: %+v", name, v)
		}
	}
	// a file number written 2.0 where a keeper writes 2 seals alike, and neither keeper takes it
	log, rulesFile, _ := rolledWithKeys(t)
	good := bytesOf(t, log)
	for _, c := range [][2]string{{`"steps":2`, `"steps":2.0`}, {`"file":2,"last"`, `"file":2e0,"last"`}} {
		if !bytes.Contains(good, []byte(c[0])) {
			forge(t, log, func(d map[string]any) {}) // written again by this test, in the spelling it looks for
			good = bytesOf(t, log)
		}
		if !bytes.Contains(good, []byte(c[0])) {
			t.Fatalf("the file does not hold %s", c[0])
		}
		os.WriteFile(log, bytes.Replace(good, []byte(c[0]), []byte(c[1]), 1), 0o644)
		bothRefuse(t, log, rulesFile, "keeper: "+log+" does not hold a log", true)
	}
}

// The carry record gained its keys and machines the day it was made. A log rolled over by the
// keeper of that morning (never in a release) has a carry record without them. It is not read: a
// reader that took it would find no key and no machine in the older files.
func TestALogRolledOverInTheFirstFormOfTheCarryRecordIsRefusedByName(t *testing.T) {
	writeForm(t, "old")
	log, rulesFile, _ := rolledWithKeys(t)
	forge(t, log, func(d map[string]any) {
		delete(d, "keys")
		delete(d, "machines")
	})
	goodAudit(t, log+".1", rollRules) // the first file is a log of its own, as before
	words := `starts with a carry record of the first form, without "keys" and "machines": no released keeper wrote that form, and this keeper does not read it`
	before := bytesOf(t, log)
	_, err := LoadRolled(log)
	refused(t, err, "keeper: "+log+" "+words)
	_, err = Parts(log)
	refused(t, err, words)
	_, err = Pending(log, rollRules)
	refused(t, err, words)
	_, err = Request(log, rollRules, "agent:a", "more", "notes", nil, when(9))
	refused(t, err, words)
	if !bytes.Equal(bytesOf(t, log), before) {
		t.Fatal("the file was written to")
	}
	bothRefuse(t, log, rulesFile, "keeper: "+log+" "+words, true)
}

// A real kill at each moment of a roll-over (the moments of TestRollChild), on a file that holds
// a call under a key and a step of a machine: the carry record the next writer finds, or writes,
// names them, and the files check out.
func TestAWriterKilledAtEachMomentOfARollOverLeavesTheKeysAndMachinesRight(t *testing.T) {
	for moment := 0; moment < 7; moment++ {
		log := rollLog(t, 6)
		a1 := keyedCall(t, log, "agent:a", "k1", 0)
		s1 := step(t, log, "agent:a", "run", 1, "k1")
		full := bytesOf(t, log)
		c, r := rollChild(t, log, 6, 1, 6, moment)
		tried, acked := said(t, r)
		if err := c.Wait(); err == nil || c.ProcessState.ExitCode() != -1 || fmt.Sprint(tried, acked) != "[6] []" {
			t.Fatalf("moment %d: the child was not killed while it saved: %v, tried %v, saved %v", moment, err, tried, acked)
		}
		ClearDeadLock(log)
		rolled, files := moment >= 5, 1
		if rolled {
			files = 2
		}
		goodAudit(t, log, rollRules)
		if len(must(Parts(log))(t)) != files || (!rolled && !bytes.Equal(bytesOf(t, log), full)) {
			t.Fatalf("moment %d: %s", moment, sizes(t, log))
		}
		ask(t, log, "next", "notes", nil, 9) // rolls the log over if the dead writer had not
		wantFound(t, log, map[string]string{"agent:a/k1": at(a1, 1, s1, 1), "agent:a:run": fmt.Sprint(EndedAt{s1, 1}, 1)})
		goodAudit(t, log, rollRules)
		if !bytes.Equal(bytesOf(t, log+".1"), full) {
			t.Fatalf("moment %d: the old file is not the log as it stood", moment)
		}
	}
}

// Found by a planted fault, 7 Dec 2026: counting every finished request of a machine as a step
// went through these tests, and only the comparison with the Lean definition saw it.
func TestAStepThatFailedIsUnderItsKeyAndIsNotCountedAsAStep(t *testing.T) {
	inForms(t, testAStepThatFailedIsUnderItsKeyAndIsNotCountedAsAStep)
}

func testAStepThatFailedIsUnderItsKeyAndIsNotCountedAsAStep(t *testing.T, form string) {
	log := rollLog(t, 6)
	failed := askStep(t, log, "agent:a", "other", 0, "kf")
	out, err := Act(log, rollRules, failed, func(q gate.RequestInfo) (any, error) { return nil, fmt.Errorf("it did not work") }, when(0))
	if err != nil || out.Ok {
		t.Fatal(err, out)
	}
	done := step(t, log, "agent:a", "run", 1, nil) // six records: full
	ask(t, log, "last", "notes", nil, 2)
	wantFound(t, log, map[string]string{"agent:a/kf": at(failed, 1), "agent:a:run": fmt.Sprint(EndedAt{done, 1}, 1)}, "agent:a:other")
	if v := Audit(log, rollRules); !v.Ok {
		t.Fatal(v.Reason)
	}
}
