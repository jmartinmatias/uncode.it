package keeper

// The keys and the machines in the carry record (7 Dec 2026, the second form of the carry record;
// specs/level-4/keeper/SPEC.md, "The carry record"). After the tests of the same names in
// implementations/python/level-4/keeper/test_keeper_rollover.py, test for test: the carry record
// names every finished request that was asked with a key, under who asked and the key, with the
// number of the file it ended in; and for each machine its last step, the file that step was done
// in and how many steps there are. A forged one is refused with the words of the Python checker.

import (
	"bytes"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"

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

func openIDs(d map[string]any) string {
	ids := []string{}
	for _, row := range d["open"].([]any) {
		ids = append(ids, row.(map[string]any)["id"].(string))
	}
	return strings.Join(ids, " ")
}

func TestTheCarryRecordNamesTheKeysAndTheMachinesWithTheirFiles(t *testing.T) {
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
// that nothing refers to. The carry record names two keys, in two files, and a machine of two steps.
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
	wantCarry(t, log, 2, map[string]any{"agent:a": map[string]any{"k1": pairs(ids["a1"], 1), "k2": pairs(ids["a2"], 2)}},
		map[string]any{"agent:a": map[string]any{"run": last(ids["s2"], 2, 2)}})
	rulesFile = filepath.Join(filepath.Dir(log), "rules.json")
	os.WriteFile(rulesFile, []byte(rollRulesJSON), 0o644)
	return log, rulesFile, ids
}

func TestAuditRefusesForgedKeysAndMachines(t *testing.T) {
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
		wantCarry(t, log, 1, map[string]any{"agent:a": map[string]any{"k1": pairs(a1, 1, s1, 1)}},
			map[string]any{"agent:a": map[string]any{"run": last(s1, 1, 1)}})
		goodAudit(t, log, rollRules)
		if !bytes.Equal(bytesOf(t, log+".1"), full) {
			t.Fatalf("moment %d: the old file is not the log as it stood", moment)
		}
	}
}

// Found by a planted fault, 7 Dec 2026: counting every finished request of a machine as a step
// went through these tests, and only the comparison with the Lean definition saw it.
func TestAStepThatFailedIsUnderItsKeyAndIsNotCountedAsAStep(t *testing.T) {
	log := rollLog(t, 6)
	failed := askStep(t, log, "agent:a", "other", 0, "kf")
	out, err := Act(log, rollRules, failed, func(q gate.RequestInfo) (any, error) { return nil, fmt.Errorf("it did not work") }, when(0))
	if err != nil || out.Ok {
		t.Fatal(err, out)
	}
	done := step(t, log, "agent:a", "run", 1, nil) // six records: full
	ask(t, log, "last", "notes", nil, 2)
	wantCarry(t, log, 1,
		map[string]any{"agent:a": map[string]any{"kf": pairs(failed, 1)}},
		map[string]any{"agent:a": map[string]any{"run": map[string]any{"last": done, "file": float64(1), "steps": float64(1)}}})
	if v := Audit(log, rollRules); !v.Ok {
		t.Fatal(v.Reason)
	}
}
