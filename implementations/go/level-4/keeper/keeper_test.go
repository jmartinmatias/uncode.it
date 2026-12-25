package keeper

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
	"os/exec"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

// RFC 8032 test key 1: a published test key, not a secret.
const sk = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"

var fixture = filepath.Join("..", "..", "..", "..", "specs", "level-4", "keeper")

func ts(i int) string { return "2026-11-22T10:00:0" + string(rune('0'+i)) + "Z" }

func rules(t *testing.T) gate.Rules {
	t.Helper()
	r, err := ReadRules(filepath.Join(fixture, "fixture-rules.json"))
	if err != nil {
		t.Fatal(err)
	}
	return r
}

func fresh(t *testing.T) string {
	t.Helper()
	p := filepath.Join(t.TempDir(), "log.json")
	if err := Init(p); err != nil {
		t.Fatal(err)
	}
	return p
}

func why(err error) string {
	if err == nil {
		return "accepted"
	}
	return err.Error()
}

func story(t *testing.T, p string, r gate.Rules) (string, string) {
	t.Helper()
	note, err := Request(p, r, "agent:a", "write a note", "notes", map[string]any{"text": "hi"}, ts(0))
	if err != nil {
		t.Fatal(err)
	}
	if out, err := Act(p, r, note, func(q gate.RequestInfo) (any, error) {
		return map[string]any{"written": q.Data.(map[string]any)["text"]}, nil
	}, ts(1)); err != nil || !out.Ok {
		t.Fatal(err, out)
	}
	wire, _ := Request(p, r, "agent:a", "wire 9000", "wires", map[string]any{"amount": 9000}, ts(2))
	if _, err := Answer(p, r, "approve", wire, "person:ana", sk, ts(3)); err != nil {
		t.Fatal(err)
	}
	return note, wire
}

func TestThisLanguageWritesTheSharedLog(t *testing.T) {
	p, r := fresh(t), rules(t)
	story(t, p, r)
	mine, _ := Load(p)
	theirs, err := Load(filepath.Join(fixture, "fixture-log.json"))
	if err != nil || chain.Head(mine) != chain.Head(theirs) || len(mine) != len(theirs) {
		t.Fatalf("heads differ: %s vs %s (%v)", chain.Head(mine), chain.Head(theirs), err)
	}
}

func TestALogFromAnotherLanguageIsReadCheckedAndContinued(t *testing.T) {
	r := rules(t)
	p := filepath.Join(t.TempDir(), "log.json")
	data, _ := os.ReadFile(filepath.Join(fixture, "fixture-log.json"))
	os.WriteFile(p, data, 0o644)
	if v := Audit(p, r); !v.Ok {
		t.Fatalf("audit: %+v", v)
	}
	open, _ := Pending(p, r)
	if len(open) != 1 || open[0].Status != gate.Allowed || len(open[0].Approvals) != 1 {
		t.Fatalf("pending = %+v", open)
	}
	out, err := Act(p, r, open[0].ID, func(q gate.RequestInfo) (any, error) {
		return map[string]any{"sent": q.Data.(map[string]any)["amount"]}, nil
	}, ts(4))
	want, _ := os.ReadFile(filepath.Join(fixture, "fixture-head-after-act.txt"))
	log, _ := Load(p)
	if err != nil || !out.Ok || chain.Head(log) != strings.TrimSpace(string(want)) || !Audit(p, r).Ok {
		t.Fatalf("head %s, want %s (%v)", chain.Head(log), strings.TrimSpace(string(want)), err)
	}
}

func TestActRunsOnceWithStartOnDiskFirst(t *testing.T) {
	p, r := fresh(t), rules(t)
	rid, _ := Request(p, r, "agent:a", "write a note", "notes", nil, ts(0))
	seen, calls := "", 0
	out, err := Act(p, r, rid, func(q gate.RequestInfo) (any, error) {
		calls++
		now, _ := Find(p, r, rid)
		seen = now.Status
		return "ok", nil
	}, ts(1))
	if err != nil || !out.Ok || seen != gate.Started {
		t.Fatalf("out %+v, seen %s, err %v", out, seen, err)
	}
	if _, err := Act(p, r, rid, func(gate.RequestInfo) (any, error) { calls++; return nil, nil }, ts(2)); !strings.Contains(why(err), "done, not allowed") || calls != 1 {
		t.Fatalf("second act: %v, calls %d", err, calls)
	}
}

func TestFailureIsRecordedAndFinal(t *testing.T) {
	p, r := fresh(t), rules(t)
	rid, _ := Request(p, r, "agent:a", "write a note", "notes", nil, ts(0))
	out, err := Act(p, r, rid, func(gate.RequestInfo) (any, error) { return nil, errors.New("disk full") }, ts(1))
	q, _ := Find(p, r, rid)
	if err != nil || out.Ok || out.Reason != "disk full" || q.Status != gate.Failed || !Audit(p, r).Ok {
		t.Fatalf("out %+v, status %s, err %v", out, q.Status, err)
	}
	if _, err := Act(p, r, rid, func(gate.RequestInfo) (any, error) { return 1, nil }, ts(2)); !strings.Contains(why(err), "failed, not allowed") {
		t.Fatal(err)
	}
}

func TestStartedIsNeverRunAgainAndAPersonResolvesIt(t *testing.T) {
	p, r := fresh(t), rules(t)
	rid, _ := Request(p, r, "agent:a", "write a note", "notes", nil, ts(0))
	Update(p, func(log []chain.Link) ([]chain.Link, error) { return gate.Start(r, log, rid, ts(1)) }) // as if the process died after start
	ran := false
	if _, err := Act(p, r, rid, func(gate.RequestInfo) (any, error) { ran = true; return nil, nil }, ts(2)); !strings.Contains(why(err), "will not be run again") || ran {
		t.Fatalf("act on a started request: %v, ran %v", err, ran)
	}
	q, err := Resolve(p, r, rid, "person:ops", "the note is there", "", ts(3))
	if err != nil || q.Status != gate.Done || !Audit(p, r).Ok {
		t.Fatalf("resolve: %+v %v", q, err)
	}
	if _, err := Resolve(p, r, rid, "person:ops", nil, "x", ts(4)); !strings.Contains(why(err), "only a started one") {
		t.Fatal(err)
	}
}

func TestRefusals(t *testing.T) {
	p, r := fresh(t), rules(t)
	before, _ := os.ReadFile(p)
	_, err := Request(p, r, "agent:a", "x", "made-up", nil, ts(0))
	after, _ := os.ReadFile(p)
	if _, lockErr := os.Stat(p + ".lock"); !strings.Contains(why(err), "unknown rule") || string(before) != string(after) || lockErr == nil {
		t.Fatalf("a refused change must save nothing and leave no lock: %v", err)
	}
	wire, _ := Request(p, r, "agent:a", "wire 9000", "wires", nil, ts(0))
	run := func() error {
		_, err := Act(p, r, wire, func(gate.RequestInfo) (any, error) { return 1, nil }, ts(2))
		return err
	}
	answer := func(kind, secret string) error {
		_, err := Answer(p, r, kind, wire, "person:ana", secret, ts(1))
		return err
	}
	for name, c := range map[string][2]string{
		"waiting":     {why(run()), "waiting, not allowed"},
		"no key":      {why(answer("approve", "")), "bad signature"},
		"wrong key":   {why(answer("approve", strings.Repeat("11", 32))), "bad signature"},
		"not a key":   {why(answer("approve", "nope")), "not a signing key"},
		"bad kind":    {why(answer("maybe", sk)), `"approve" or "deny"`},
		"deny":        {why(answer("deny", sk)), "accepted"},
		"denied":      {why(run()), "denied, not allowed"},
		"init again":  {why(Init(p)), "never started over (OpenLog goes on with it)"},
		"short id":    {why(func() error { _, err := Find(p, r, wire[:5]); return err }()), "request starts with"},
		"unknown id":  {why(func() error { _, err := Find(p, r, "zzzzzzzz"); return err }()), "request starts with"},
		"right id":    {why(func() error { _, err := Find(p, r, wire[:8]); return err }()), "accepted"},
		"clock check": {Now(nil)[19:], "Z"},
	} {
		if !strings.Contains(c[0], c[1]) {
			t.Errorf("%s: got %q, want %q", name, c[0], c[1])
		}
	}
}

func TestClockNeverGoesBackwards(t *testing.T) {
	p, r := fresh(t), rules(t)
	Request(p, r, "agent:a", "one", "notes", nil, "2026-11-22T10:00:09Z")
	Request(p, r, "agent:a", "two", "notes", nil, "2026-11-22T09:00:00Z")
	log, _ := Load(p)
	if w := log[1].Entry.(map[string]any)["when"]; len(log) != 2 || w != "2026-11-22T10:00:09Z" {
		t.Fatalf("second record dated %v", w)
	}
}

func TestTamperingIsFound(t *testing.T) {
	p, r := fresh(t), rules(t)
	story(t, p, r)
	good, _ := os.ReadFile(p)
	os.WriteFile(p, []byte(strings.Replace(string(good), "wire 9000", "wire 90", 1)), 0o644)
	if v := Audit(p, r); v.Ok || !strings.Contains(v.Reason, "broken link") {
		t.Errorf("edited: %+v", v)
	}
	log, _ := Load(filepath.Join(fixture, "fixture-log.json"))
	cut := strings.Replace(string(good), `"head": "`+chain.Head(log)+`"`, `"head": "`+strings.Repeat("0", 64)+`"`, 1)
	os.WriteFile(p, []byte(cut), 0o644)
	if v := Audit(p, r); v.Ok || !strings.Contains(v.Reason, "cut") {
		t.Errorf("changed head: %+v", v)
	}
	if _, err := Request(p, r, "agent:a", "x", "notes", nil, ts(9)); !strings.Contains(why(err), "cut") {
		t.Errorf("a bad log must not be written to: %v", err)
	}
	for _, junk := range []string{"not json", `{"log": [1], "head": "x"}`, `{"log": []}`} {
		os.WriteFile(p, []byte(junk), 0o644)
		if Audit(p, r).Ok {
			t.Errorf("accepted %q", junk)
		}
	}
}

func TestOneWriterAtATime(t *testing.T) {
	p, r := fresh(t), rules(t)
	done := make(chan error, 4)
	for _, name := range []string{"agent:a", "agent:b", "agent:c", "agent:d"} {
		go func(who string) {
			var err error
			for i := 0; i < 15 && err == nil; i++ {
				_, err = Request(p, r, who, "note", "notes", i)
			}
			done <- err
		}(name)
	}
	for i := 0; i < 4; i++ {
		if err := <-done; err != nil {
			t.Fatal(err)
		}
	}
	if log, _ := Load(p); len(log) != 60 || !Audit(p, r).Ok {
		t.Fatalf("%d records", len(log))
	}
}

func TestAStaleLockIsReportedNotBroken(t *testing.T) {
	p := fresh(t)
	os.WriteFile(p+".lock", nil, 0o600)
	Wait = 200 * time.Millisecond
	defer func() { Wait = 5 * time.Second }()
	_, err := Update(p, func(log []chain.Link) ([]chain.Link, error) { return log, nil })
	if _, statErr := os.Stat(p + ".lock"); !strings.Contains(why(err), "locked by another writer") || statErr != nil {
		t.Fatalf("stale lock: %v", err)
	}
}

func checkRules(t *testing.T) gate.Rules {
	t.Helper()
	r, err := ReadRules(filepath.Join(fixture, "fixture-check-rules.json"))
	if err != nil {
		t.Fatal(err)
	}
	return r
}

func TestCheckThenApproveGivesTheSharedHead(t *testing.T) {
	p, r := fresh(t), checkRules(t)
	rid, _ := Request(p, r, "agent:a", "close a task", "closes", map[string]any{"check": "exit 0"}, ts(0))
	if _, err := Answer(p, r, "approve", rid, "person:ana", sk, ts(1)); !strings.Contains(why(err), "not checked") {
		t.Fatalf("approval before the check: %v", err)
	}
	q, err := Check(p, r, rid, "person:ana", func(gate.RequestInfo) (bool, any) { return true, map[string]any{"command": "exit 0", "exit": 0} }, sk, ts(1))
	if err != nil || q.Checked == nil || !*q.Checked || q.Status != gate.Waiting {
		t.Fatalf("check: %+v %v", q, err)
	}
	q, err = Answer(p, r, "approve", rid, "person:ana", sk, ts(2))
	want, _ := os.ReadFile(filepath.Join(fixture, "fixture-check-head.txt"))
	log, _ := Load(p)
	if err != nil || q.Status != gate.Allowed || chain.Head(log) != strings.TrimSpace(string(want)) || !Audit(p, r).Ok {
		t.Fatalf("head %s, want %s (%v)", chain.Head(log), strings.TrimSpace(string(want)), err)
	}
}

func TestAFailedCheckBlocksApprovalAndWhoMayCheck(t *testing.T) {
	p, r := fresh(t), checkRules(t)
	rid, _ := Request(p, r, "agent:a", "close a task", "closes", nil, ts(0))
	pass := func(gate.RequestInfo) (bool, any) { return true, nil }
	for name, c := range map[string][3]string{
		"self":      {"agent:a", sk, "self check"},
		"not named": {"person:eve", sk, "not a checker"},
		"unsigned":  {"person:ana", "", "bad signature"},
		"wrong key": {"person:ana", strings.Repeat("11", 32), "bad signature"},
		"not a key": {"person:ana", "nope", "not a signing key"},
	} {
		if _, err := Check(p, r, rid, c[0], pass, c[1], ts(1)); !strings.Contains(why(err), c[2]) {
			t.Errorf("%s: got %v, want %q", name, err, c[2])
		}
	}
	q, _ := Check(p, r, rid, "person:ana", func(gate.RequestInfo) (bool, any) { return false, "13 lines" }, sk, ts(1))
	if q.Checked == nil || *q.Checked {
		t.Fatalf("a failed check must read failed: %+v", q)
	}
	if _, err := Answer(p, r, "approve", rid, "person:ana", sk, ts(2)); !strings.Contains(why(err), "not checked") {
		t.Fatalf("approval after a failed check: %v", err)
	}
	Check(p, r, rid, "person:ana", pass, sk, ts(3))
	if q, err := Answer(p, r, "approve", rid, "person:ana", sk, ts(4)); err != nil || q.Status != gate.Allowed {
		t.Fatalf("approval after a pass: %+v %v", q, err)
	}
}

func copyInbox(t *testing.T) string {
	t.Helper()
	inbox := filepath.Join(t.TempDir(), "inbox")
	os.MkdirAll(inbox, 0o755)
	files, _ := os.ReadDir(filepath.Join(fixture, "fixture-inbox"))
	for _, f := range files {
		data, _ := os.ReadFile(filepath.Join(fixture, "fixture-inbox", f.Name()))
		os.WriteFile(filepath.Join(inbox, f.Name()), data, 0o644)
	}
	return inbox
}

func TestSlipsFromAnotherLanguageGiveTheSharedHead(t *testing.T) {
	p, r, inbox := fresh(t), rules(t), copyInbox(t)
	report, err := Ingest(p, r, inbox, nil, ts(5))
	left, _ := os.ReadDir(inbox)
	want, _ := os.ReadFile(filepath.Join(fixture, "fixture-slips-head.txt"))
	log, _ := Load(p)
	if err != nil || len(report.Taken) != 2 || len(report.Refused) != 0 || len(left) != 0 || chain.Head(log) != strings.TrimSpace(string(want)) || !Audit(p, r).Ok {
		t.Fatalf("report %+v, head %s, err %v", report, chain.Head(log), err)
	}
}

func TestThisLanguageWritesTheSameSlipFiles(t *testing.T) {
	inbox := filepath.Join(t.TempDir(), "inbox")
	Submit(inbox, "agent:a", "write a note", "notes", map[string]any{"text": "hi"}, ts(0))
	Submit(inbox, "agent:b", "wire 9000", "wires", map[string]any{"amount": 9000}, ts(1))
	Submit(inbox, "agent:a", "write a note", "notes", map[string]any{"text": "hi"}, ts(0))
	mine, _ := os.ReadDir(inbox)
	theirs, _ := os.ReadDir(filepath.Join(fixture, "fixture-inbox"))
	if len(mine) != 2 || mine[0].Name() != theirs[0].Name() || mine[1].Name() != theirs[1].Name() {
		t.Fatalf("slip files differ: %v vs %v", mine, theirs)
	}
}

func TestASlipIsNotTakenTwiceAndBadSlipsAreRefused(t *testing.T) {
	p, r := fresh(t), rules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	note := map[string]any{"text": "hi"}
	a, _ := Submit(inbox, "agent:a", "write a note", "notes", note, ts(0))
	first, _ := Ingest(p, r, inbox, nil, ts(5))
	Submit(inbox, "agent:a", "write a note", "notes", note, ts(0))
	again, _ := Ingest(p, r, inbox, nil, ts(6))
	log, _ := Load(p)
	if len(first.Taken) != 1 || first.Taken[0].Slip != a || again.Known != 1 || len(again.Taken) != 0 || len(log) != 1 {
		t.Fatalf("first %+v, again %+v, %d records", first, again, len(log))
	}
	Submit(inbox, "agent:a", "x", "made-up", nil, ts(2))
	edited, _ := Submit(inbox, "agent:a", "wire 1", "wires", map[string]any{"amount": 1}, ts(3))
	os.WriteFile(filepath.Join(inbox, edited[:16]+".json"), []byte(`{"who":"agent:a","what":"wire 1","rule":"wires","data":{"amount":1000000},"asked_at":"`+ts(3)+`"}`), 0o644)
	os.WriteFile(filepath.Join(inbox, "junk.json"), []byte("not json"), 0o644)
	Submit(inbox, "agent:c", "write a note", "notes", nil, ts(4))
	mixed, err := Ingest(p, r, inbox, func(s Slip) string {
		if s.Who == "agent:c" {
			return "not today"
		}
		return ""
	}, ts(7))
	reasons := ""
	for _, x := range mixed.Refused {
		reasons += x.Reason + " | "
	}
	for _, word := range []string{"unknown rule", "edited", "not a slip", "not today"} {
		if !strings.Contains(reasons, word) {
			t.Errorf("missing refusal %q in %q", word, reasons)
		}
	}
	if err != nil || len(mixed.Taken) != 0 || len(mixed.Refused) != 4 {
		t.Fatalf("mixed %+v %v", mixed, err)
	}
	if _, err := Submit(inbox, "", "x", "notes", nil); !strings.Contains(why(err), "a slip needs") {
		t.Error(err)
	}
}

func TestIngestLeavesABadLogAlone(t *testing.T) {
	r, inbox := rules(t), copyInbox(t)
	bad := filepath.Join(t.TempDir(), "bad.json")
	os.WriteFile(bad, []byte(`{"log": [], "head": "x"}`), 0o644)
	_, err := Ingest(bad, r, inbox, nil, ts(5))
	if left, _ := os.ReadDir(inbox); err == nil || len(left) != 2 {
		t.Fatalf("a bad log must stop ingest and keep the slips: %v", err)
	}
}

// Found by the third outside use (25 Nov 2026): "create the log if it is missing" from several
// starters at once must leave one log that holds everything acknowledged.
func TestStartersTogetherShareOneLogAndLoseNothing(t *testing.T) {
	r := rules(t)
	for round := 0; round < 20; round++ {
		dir := t.TempDir()
		p := filepath.Join(dir, "log.json")
		ids, errs := make(chan string, 18), make(chan error, 18)
		for i := 0; i < 6; i++ {
			go func(who string) {
				if _, err := OpenLog(p); err != nil {
					errs <- err
					return
				}
				for j := 0; j < 3; j++ {
					id, err := Request(p, r, who, "note", "notes", nil)
					if err != nil {
						errs <- err
						return
					}
					ids <- id
				}
				errs <- nil
			}("agent:" + string(rune('a'+i)))
		}
		for i := 0; i < 6; i++ {
			if err := <-errs; err != nil {
				t.Fatalf("round %d: a starter failed: %v", round, err)
			}
		}
		all, err := Requests(p, r)
		if err != nil || len(all) != 18 || len(ids) != 18 {
			t.Fatalf("round %d: %d acknowledged, %d in the log, %v", round, len(ids), len(all), err)
		}
		if left, _ := os.ReadDir(dir); len(left) != 1 {
			t.Fatalf("round %d: files left beside the log: %v", round, left)
		}
	}
}

func TestOpenLogCreatesOnceAndNeverReplaces(t *testing.T) {
	p, r := fresh(t), rules(t)
	id, _ := Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	if made, err := OpenLog(p); made || err != nil {
		t.Fatalf("an existing log: made %v, %v", made, err)
	}
	if all, _ := Requests(p, r); len(all) != 1 || all[0].ID != id {
		t.Fatalf("the log changed: %v", all)
	}
	if err := Init(p); err == nil || !strings.Contains(err.Error(), "never started over") {
		t.Fatalf("init over a log: %v", err)
	}
	if made, err := OpenLog(p + ".fresh"); !made || err != nil {
		t.Fatalf("a missing log: made %v, %v", made, err)
	}
	os.WriteFile(p+".bad", []byte("not a log"), 0o644)
	if _, err := OpenLog(p + ".bad"); err == nil || !strings.Contains(err.Error(), "cannot read a log") {
		t.Fatalf("a file that is not a log: %v", err)
	}
}

// Python and TypeScript read a file as one whole; Go reads value by value, and looks for more.
func TestAFileWithSomethingAfterTheLogIsNotALog(t *testing.T) {
	p, r := fresh(t), rules(t)
	Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	good, _ := os.ReadFile(p)
	for _, more := range []string{"x", "{}", "]", string(good)} {
		os.WriteFile(p, append(append([]byte{}, good...), more...), 0o644)
		if _, err := Load(p); err == nil || !strings.Contains(err.Error(), "cannot read a log") {
			t.Fatalf("%.10q after the log: %v", more, err)
		}
	}
}

func TestALockSaysWhoHoldsIt(t *testing.T) {
	p := fresh(t)
	var seen string
	Update(p, func(log []chain.Link) ([]chain.Link, error) {
		data, _ := os.ReadFile(p + ".lock")
		seen = string(data)
		return log, nil
	})
	host, _ := os.Hostname()
	if !strings.Contains(seen, `"pid":`+strconv.Itoa(os.Getpid())) || !strings.Contains(seen, `"host":"`+host+`"`) {
		t.Fatalf("the lock held %q", seen)
	}
}

func deadPid(t *testing.T) int {
	t.Helper()
	c := exec.Command(os.Args[0], "-test.run=^$")
	if err := c.Run(); err != nil {
		t.Fatal(err)
	}
	return c.Process.Pid
}

func TestALockLeftByADeadWriterIsReportedAtOnceAndCanBeCleared(t *testing.T) {
	p, r := fresh(t), rules(t)
	host, _ := os.Hostname()
	os.WriteFile(p+".lock", []byte(`{"pid":`+strconv.Itoa(deadPid(t))+`,"host":"`+host+`","at":"`+ts(0)+`"}`), 0o600)
	began := time.Now()
	_, err := Request(p, r, "agent:a", "note", "notes", nil)
	if err == nil || !strings.Contains(err.Error(), "locked by another writer") || !strings.Contains(err.Error(), "no longer running") {
		t.Fatalf("a dead writer's lock: %v", err)
	}
	if time.Since(began) > 2*time.Second {
		t.Fatal("it waited for a writer that is gone")
	}
	if _, err := os.Stat(p + ".lock"); err != nil {
		t.Fatal("the lock was broken by itself")
	}
	if !ClearDeadLock(p) || ClearDeadLock(p) {
		t.Fatal("clearing a dead lock: once yes, then nothing to clear")
	}
	if _, err := Request(p, r, "agent:a", "note", "notes", nil); err != nil {
		t.Fatal(err)
	}
}

func TestALockThatMayBeAliveIsNeverCleared(t *testing.T) {
	p := fresh(t)
	old := Wait
	Wait = 200 * time.Millisecond
	defer func() { Wait = old }()
	for _, holder := range []string{"", `{"pid":` + strconv.Itoa(os.Getpid()) + `,"host":"` + func() string { h, _ := os.Hostname(); return h }() + `"}`,
		`{"pid":` + strconv.Itoa(deadPid(t)) + `,"host":"another-machine"}`, `{"pid":"7","host":3}`} {
		os.WriteFile(p+".lock", []byte(holder), 0o600)
		if ClearDeadLock(p) {
			t.Fatalf("cleared a lock that may be alive: %q", holder)
		}
		_, err := Update(p, func(log []chain.Link) ([]chain.Link, error) { return log, nil })
		if err == nil || !strings.Contains(err.Error(), "locked by another writer; if none is running") {
			t.Fatalf("%q: %v", holder, err)
		}
	}
}

func TestResolveTakesExactlyOneOfFoundAndFailed(t *testing.T) {
	p, r := fresh(t), rules(t)
	id, _ := Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	Update(p, func(log []chain.Link) ([]chain.Link, error) { return gate.Start(r, log, id, ts(1)) })
	for _, how := range []struct {
		found  any
		failed string
	}{{"seen at the bank", "it never landed"}, {nil, ""}} {
		if _, err := Resolve(p, r, id, "person:ops", how.found, how.failed); err == nil || !strings.Contains(err.Error(), "say how it ended") {
			t.Fatalf("%+v: %v", how, err)
		}
	}
	if q, err := Find(p, r, id); err != nil || q.Status != gate.Started {
		t.Fatalf("something was recorded: %v %v", q.Status, err)
	}
}

func TestWhoeverAskedCannotResolveItsOwnRequest(t *testing.T) {
	p, r := fresh(t), rules(t)
	id, _ := Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	Update(p, func(log []chain.Link) ([]chain.Link, error) { return gate.Start(r, log, id, ts(1)) })
	if _, err := Resolve(p, r, id, "agent:a", nil, "it did not land"); err == nil || !strings.Contains(err.Error(), "self resolve") {
		t.Fatalf("resolved by the asker: %v", err)
	}
	if q, err := Resolve(p, r, id, "person:ops", nil, "it did not land"); err != nil || q.Status != gate.Failed {
		t.Fatalf("resolved by someone else: %v %v", q.Status, err)
	}
}

// The data 3015666 was searched for (a few seconds of tries), so that both ids start with fbcf12.
// Whoever asks picks the data, so a start of 6 characters must never pick one of them.
func TestTheStartOfAnIdThatFitsTwoRequestsNamesNeither(t *testing.T) {
	p, r := fresh(t), rules(t)
	first, _ := Request(p, r, "agent:a", "note", "notes", map[string]any{"n": 0}, ts(0))
	second, _ := Request(p, r, "agent:a", "note", "notes", map[string]any{"n": 3015666}, ts(1))
	if len(first) != 64 || len(second) != 64 || first[:6] != "fbcf12" || second[:6] != "fbcf12" || first[:7] == second[:7] {
		t.Fatal(first, second)
	}
	if _, err := Find(p, r, first[:6]); !strings.Contains(why(err), "more than one request starts with") {
		t.Fatal(err)
	}
	ran := false
	_, err := Act(p, r, first[:6], func(gate.RequestInfo) (any, error) { ran = true; return nil, nil }, ts(2))
	if !strings.Contains(why(err), "more than one request starts with") || ran {
		t.Fatal(err, ran)
	}
	for _, id := range []string{first, second} {
		if q, err := Find(p, r, id[:7]); err != nil || q.ID != id || q.Status != gate.Allowed {
			t.Fatal(q, err)
		}
	}
}

// Until 29 Nov 2026 a killed writer whose parent had not collected it (a zombie) counted as alive:
// its lock was never cleared and every other writer waited for ever. Until 24 Dec 2026 this was so
// still on a system without /proc (a Mac), and this test was skipped there.
func TestALockLeftByAWriterKilledButNotYetCollectedIsDead(t *testing.T) {
	if _, err := os.Stat("/proc/self/stat"); err != nil {
		if _, err := os.Stat("/bin/ps"); err != nil {
			t.Skip("neither /proc nor ps here")
		}
	}
	p := fresh(t)
	c := exec.Command("sleep", "30")
	if err := c.Start(); err != nil {
		t.Fatal(err)
	}
	c.Process.Kill()
	time.Sleep(200 * time.Millisecond) // ended, not collected: a zombie
	defer c.Wait()
	host, _ := os.Hostname()
	os.WriteFile(p+".lock", []byte(`{"pid":`+strconv.Itoa(c.Process.Pid)+`,"host":"`+host+`","at":"`+ts(0)+`"}`), 0o600)
	if o := LockOwner(p); o == nil || o.Alive == nil || *o.Alive {
		t.Fatalf("a zombie counted as alive: %+v", o)
	}
	if _, _, err := lockOf(p, 100*time.Millisecond); err == nil || !strings.Contains(err.Error(), "no longer running") {
		t.Fatalf("a writer that waits is not told: %v", err)
	}
	if !ClearDeadLock(p) {
		t.Fatal("a zombie's lock was not cleared")
	}
}

// Until 29 Nov 2026 the lock was made empty and its owner written after, and a clearer killed in
// the middle left a file that stopped every clearing after it.
func TestALockNeverAppearsWithoutItsOwnerAndLeftoversOfTheDeadAreSwept(t *testing.T) {
	p := fresh(t)
	dir := filepath.Dir(p)
	dead, me := strconv.Itoa(deadPid(t)), strconv.Itoa(os.Getpid())
	host, _ := os.Hostname()
	owned := `{"pid":` + dead + `,"host":"` + host + `","at":"` + ts(0) + `"}`
	// (6 Dec 2026: the names were <log>.lock.<pid>.<hex>, and this test asserted that such a file is
	// swept when the pid is not running here. That was the fault: the name did not say where the
	// file was made. A writer's own file now ends in a tag of its host and pid namespace.)
	for _, f := range []string{p + ".lock." + dead + ".abcdef12." + tagHere(), p + ".lock.clearing." + dead + ".12abcdef." + tagHere(), p + ".lock." + me + ".0badc0de." + tagHere()} {
		os.WriteFile(f, []byte("{}"), 0o600)
	}
	os.WriteFile(p+".lock.clearing", []byte(owned), 0o600) // a clearer that was killed
	os.WriteFile(p+".lock", []byte(owned), 0o600)
	if !ClearDeadLock(p) {
		t.Fatal("the dead writer's lock was not cleared")
	}
	left, _ := os.ReadDir(dir)
	if len(left) != 2 { // the log, and a live writer's own file
		t.Fatalf("left: %v", left)
	}
	os.Remove(p + ".lock." + me + ".0badc0de." + tagHere())
	var seen string
	Update(p, func(log []chain.Link) ([]chain.Link, error) {
		data, _ := os.ReadFile(p + ".lock")
		seen = string(data)
		return log, nil
	})
	if !strings.Contains(seen, `"pid":`+me) {
		t.Fatalf("the lock held %q", seen)
	}
	if left, _ := os.ReadDir(dir); len(left) != 1 {
		t.Fatalf("left after a write: %v", left)
	}
}

// Running was untested in every language until 29 Nov 2026.
func TestRunningIsTrueOnlyWhileALiveProcessCarriesTheRequestOut(t *testing.T) {
	p, r := fresh(t), rules(t)
	rid, _ := Request(p, r, "agent:a", "write a note", "notes", nil, ts(0))
	if got := Running(p, rid); got == nil || *got {
		t.Fatalf("before: %v", got)
	}
	var during *bool
	if _, err := Act(p, r, rid, func(gate.RequestInfo) (any, error) { during = Running(p, rid); return "ok", nil }, ts(1)); err != nil {
		t.Fatal(err)
	}
	if during == nil || !*during {
		t.Fatalf("during: %v", during)
	}
	if got := Running(p, rid); got == nil || *got {
		t.Fatalf("after: %v", got)
	}

	host, _ := os.Hostname()
	child := exec.Command(os.Args[0], "-test.run=^$")
	if err := child.Run(); err != nil {
		t.Fatal(err)
	}
	marker := runningFile(p, rid)
	if err := os.WriteFile(marker, []byte(`{"pid": `+strconv.Itoa(child.Process.Pid)+`, "host": "`+host+`", "at": "`+ts(2)+`"}`), 0o600); err != nil {
		t.Fatal(err)
	}
	if got := Running(p, rid); got == nil || *got {
		t.Fatalf("a dead process: %v", got)
	}
	if _, err := os.Stat(marker); !os.IsNotExist(err) {
		t.Fatal("the dead process's marker was left")
	}

	if err := os.WriteFile(marker, []byte(`{"pid": 12345, "host": "another-machine.invalid", "at": "`+ts(2)+`"}`), 0o600); err != nil {
		t.Fatal(err)
	}
	if got := Running(p, rid); got != nil {
		t.Fatalf("another machine: %v", *got)
	}
	if _, err := os.Stat(marker); err != nil {
		t.Fatal("another machine's marker was removed")
	}
}

// ---- 6 Dec 2026: the faults a review of the keeper reproduced, one test or more for each ----

func nsHere() string {
	ns, _ := os.Readlink("/proc/self/ns/pid")
	return ns
}

// tagHere is the tag a writer's own file ends in: the same rule in the three languages.
func tagHere() string {
	host, _ := os.Hostname()
	sum := sha256.Sum256([]byte(host + "\n" + nsHere()))
	return hex.EncodeToString(sum[:])[:8]
}

// otherOwner writes an owner file as another holder would have written it.
func otherOwner(t *testing.T, file string, pid int, token, ns string) {
	t.Helper()
	host, _ := os.Hostname()
	data, _ := json.Marshal(map[string]any{"pid": pid, "host": host, "at": ts(0), "ns": ns, "token": token})
	if err := os.WriteFile(file, data, 0o600); err != nil {
		t.Fatal(err)
	}
}

func tokenIn(file string) string {
	var o struct{ Token string }
	data, _ := os.ReadFile(file)
	json.Unmarshal(data, &o)
	return o.Token
}

func beside(t *testing.T, p string) string {
	t.Helper()
	entries, err := os.ReadDir(filepath.Dir(p))
	if err != nil {
		t.Fatal(err)
	}
	names := []string{}
	for _, e := range entries {
		names = append(names, e.Name())
	}
	return strings.Join(names, ",")
}

func deepValue(levels int) any {
	var v any = 1
	for i := 0; i < levels; i++ {
		v = []any{v}
	}
	return v
}

type badValue struct {
	value any
	words string
}

func badValues() []badValue {
	return []badValue{{math.NaN(), "NaN or infinite"}, {math.Inf(1), "NaN or infinite"}, {math.Inf(-1), "NaN or infinite"},
		{int64(1) << 53, "whole number beyond"}, {-(int64(1) << 53), "whole number beyond"}, {uint64(1) << 63, "whole number beyond"},
		{1e300, "whole number beyond"}, {deepValue(101), "nested more than 100"}}
}

// K3. Until 6 Dec 2026 Go wrote data nested deeper than Python reads, and took Python's large
// numbers for a cut log.
func TestValuesAnotherLanguageCannotReadAreRefusedBeforeAnythingIsWritten(t *testing.T) {
	p, r := fresh(t), rules(t)
	c, cr := fresh(t), checkRules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	rid, _ := Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	Update(p, func(log []chain.Link) ([]chain.Link, error) { return gate.Start(r, log, rid, ts(1)) })
	closes, _ := Request(c, cr, "agent:a", "close", "closes", nil, ts(0))
	before, _ := os.ReadFile(p)
	beforeC, _ := os.ReadFile(c)
	for _, bad := range badValues() {
		for _, value := range []any{bad.value, map[string]any{"deep": []any{bad.value}}} {
			raw := value // a stored record may be a little deeper: it wraps what the caller gave
			if strings.HasPrefix(bad.words, "nested") {
				raw = deepValue(120)
			}
			_, e1 := Request(p, r, "agent:a", "note", "notes", value, ts(2))
			_, e2 := Resolve(p, r, rid, "person:ops", value, "", ts(2))
			_, e3 := Check(c, cr, closes, "person:ana", func(gate.RequestInfo) (bool, any) { return true, value }, "", ts(2))
			_, e4 := Submit(inbox, "agent:a", "note", "notes", value, ts(2))
			_, e5 := Update(p, func(log []chain.Link) ([]chain.Link, error) {
				return append(log, chain.Link{Entry: map[string]any{"n": raw}, Prev: chain.Head(log), Seal: "x"}), nil
			})
			e6 := Save(p, append(must(Load(p))(t), chain.Link{Entry: map[string]any{"n": raw}, Prev: chain.Genesis, Seal: "x"}))
			for n, err := range []error{e1, e2, e3, e4, e5, e6} {
				if err == nil || !strings.HasPrefix(err.Error(), "keeper: ") || !strings.Contains(err.Error(), bad.words) {
					t.Fatalf("%v, call %d: %v", bad.words, n+1, err)
				}
			}
		}
	}
	after, _ := os.ReadFile(p)
	afterC, _ := os.ReadFile(c)
	if _, err := os.Stat(inbox); string(after) != string(before) || string(afterC) != string(beforeC) || err == nil || beside(t, p) != "log.json" {
		t.Fatalf("something was written: %s", beside(t, p))
	}
	for _, fine := range []any{int64(1)<<53 - 1, -(int64(1)<<53 - 1), 1.5, 1e-7, deepValue(100)} {
		if _, err := Request(p, r, "agent:a", "note", "notes", fine, ts(3)); err != nil {
			t.Fatalf("%v: %v", fine, err)
		}
	}
	if v := Audit(p, r); !v.Ok {
		t.Fatal(v)
	}
}

// K3, the act result: the effect has run, so the request is done; the note says why the result is not there.
func TestAResultNoLogMayHoldIsRecordedAsANoteAndTheRequestIsDone(t *testing.T) {
	p, r := fresh(t), rules(t)
	for n, bad := range badValues() {
		rid, _ := Request(p, r, "agent:a", fmt.Sprintf("note %d", n), "notes", nil, ts(0))
		out, err := Act(p, r, rid, func(gate.RequestInfo) (any, error) { return bad.value, nil }, ts(1))
		log := mustLoad(t, p)
		detail, _ := log[len(log)-1].Entry.(map[string]any)["detail"].(map[string]any)
		kept, _ := detail["result"].(map[string]any)
		note, _ := kept["result_not_recorded"].(string)
		if err != nil || !out.Ok || statusOf(t, p, r, rid) != "done" || !strings.Contains(note, bad.words) {
			t.Fatalf("%v: %v %+v %q", bad.words, err, out, note)
		}
	}
	if v := Audit(p, r); !v.Ok {
		t.Fatal(v)
	}
}

// K3, slips.
func TestASlipHoldingSuchAValueIsRefusedWithANote(t *testing.T) {
	p, r := fresh(t), rules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	os.MkdirAll(inbox, 0o755)
	texts := [][2]string{{"NaN", "not a slip"}, {"Infinity", "not a slip"}, {"9007199254740993", "whole number beyond"}, {"1e300", "whole number beyond"},
		{strings.Repeat("[", 150) + "1" + strings.Repeat("]", 150), "nested more than 100"}, {strings.Repeat("[", 5000) + "1" + strings.Repeat("]", 5000), "nested more than 100"}}
	for n, text := range texts {
		os.WriteFile(filepath.Join(inbox, fmt.Sprintf("%016d.json", n)), []byte(`{"who":"agent","what":"w","rule":"notes","data":`+text[0]+`,"asked_at":"`+ts(0)+`"}`), 0o644)
	}
	good, _ := Submit(inbox, "agent:a", "a good one", "notes", map[string]any{"n": int64(1)<<53 - 1}, ts(0))
	report, err := Ingest(p, r, inbox, nil, ts(1))
	if err != nil || len(report.Taken) != 1 || report.Taken[0].Slip != good || len(mustLoad(t, p)) != 1 || len(report.Refused) != len(texts) {
		t.Fatalf("%v %+v", err, report)
	}
	for n, refusal := range report.Refused {
		if !strings.Contains(refusal.Reason, texts[n][1]) {
			t.Fatalf("slip %d: %q, want %q", n, refusal.Reason, texts[n][1])
		}
	}
	left, _ := os.ReadDir(inbox)
	for _, e := range left {
		if !strings.HasSuffix(e.Name(), ".refused.json") {
			t.Fatalf("left in the inbox: %s", e.Name())
		}
	}
}

// K3, loading. A log Python wrote before 6 Dec 2026 can hold such a number. Until then this keeper called it cut.
func TestALogThatAlreadyHoldsSuchAValueIsRefusedInPlainWords(t *testing.T) {
	p, r := fresh(t), rules(t)
	Request(p, r, "agent:a", "note", "notes", map[string]any{"n": 1234567}, ts(0))
	good, _ := os.ReadFile(p)
	for _, c := range [][2]string{{"9007199254740993", "record 0: a whole number beyond"}, {strings.Repeat("[", 300) + "1" + strings.Repeat("]", 300), "record 0: data nested more than 100"}} {
		before := strings.Replace(string(good), "1234567", c[0], 1)
		os.WriteFile(p, []byte(before), 0o644)
		_, e1 := Load(p)
		_, e2 := Request(p, r, "agent:a", "another", "notes", nil, ts(1))
		v := Audit(p, r)
		after, _ := os.ReadFile(p)
		if e1 == nil || e2 == nil || !strings.Contains(e1.Error(), c[1]) || !strings.Contains(e2.Error(), c[1]) || v.Ok || !strings.Contains(v.Reason, c[1]) || string(after) != before {
			t.Fatalf("%s: load %v, request %v, audit %+v", c[1], e1, e2, v)
		}
	}
}

// K4 (a). Until 6 Dec 2026 the owner was host name and pid: two containers sharing a folder, with
// the same host name, each took the other's live lock for a dead one and cleared it.
func TestAnOwnerInAnotherPidNamespaceIsNotJudgedAndItsLockIsNeverCleared(t *testing.T) {
	if nsHere() == "" {
		t.Skip("this system does not say which pid namespace a process is in")
	}
	p, r := fresh(t), rules(t)
	rid, _ := Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	marker := p + ".running." + rid[:16]
	otherOwner(t, p+".lock", deadPid(t), "x", "pid:[1]")
	otherOwner(t, marker, deadPid(t), "x", "pid:[1]")
	if o := LockOwner(p); o == nil || o.Alive != nil || ClearDeadLock(p) || Running(p, rid) != nil {
		t.Fatalf("an owner in another namespace was judged: %+v", o)
	}
	if _, err := os.Stat(p + ".lock"); err != nil {
		t.Fatal("the lock was removed")
	}
	if _, err := os.Stat(marker); err != nil {
		t.Fatal("the marker was removed")
	}
	otherOwner(t, p+".lock", deadPid(t), "x", nsHere()) // the same namespace as this process: judged by its pid, as before
	if o := LockOwner(p); o == nil || o.Alive == nil || *o.Alive || !ClearDeadLock(p) {
		t.Fatalf("a dead owner in this namespace: %+v", o)
	}
	var seen map[string]any
	Update(p, func(log []chain.Link) ([]chain.Link, error) {
		data, _ := os.ReadFile(p + ".lock")
		json.Unmarshal(data, &seen)
		return log, nil
	})
	if token, _ := seen["token"].(string); seen["ns"] != nsHere() || len(token) != 32 {
		t.Fatalf("the lock said %v", seen)
	}
}

// K4 (b). Until 6 Dec 2026 the state of the first thread was read: it says Z, a zombie, while the
// other threads of the process run, so a live writer's lock was cleared.
func TestALiveProcessWhoseFirstThreadHasEndedIsNotDead(t *testing.T) {
	if _, err := os.Stat("/proc/self/task"); err != nil {
		t.Skip("no /proc here")
	}
	python, err := exec.LookPath("python3")
	if err != nil {
		t.Skip("no python3 here to make such a process")
	}
	p := fresh(t)
	child := exec.Command(python, "-c", "import ctypes, os, threading, time\ndef work():\n    time.sleep(60)\n    os._exit(0)\nthreading.Thread(target=work).start()\nctypes.CDLL(None).pthread_exit(None)\n")
	if err := child.Start(); err != nil {
		t.Skip("could not start it: " + err.Error())
	}
	defer func() { child.Process.Kill(); child.Wait() }()
	first := func() string {
		data, _ := os.ReadFile(fmt.Sprintf("/proc/%d/stat", child.Process.Pid))
		if i := strings.LastIndex(string(data), ")"); i >= 0 && len(strings.Fields(string(data)[i+1:])) > 0 {
			return strings.Fields(string(data)[i+1:])[0]
		}
		return ""
	}
	for tries := 0; first() != "Z"; tries++ { // until the system shows the first thread as ended
		if tries > 2000 {
			t.Skip("the first thread did not end here")
		}
		time.Sleep(5 * time.Millisecond)
	}
	host, _ := os.Hostname()
	os.WriteFile(p+".lock", []byte(`{"pid":`+strconv.Itoa(child.Process.Pid)+`,"host":"`+host+`","at":"`+ts(0)+`"}`), 0o600)
	if o := LockOwner(p); o == nil || o.Alive == nil || !*o.Alive || ClearDeadLock(p) {
		t.Fatalf("a live process counted as dead: %+v", o)
	}
	if _, err := os.Stat(p + ".lock"); err != nil {
		t.Fatal("the lock of a live writer was cleared")
	}
}

// K4 (c). Until 6 Dec 2026 a writer whose lock had been cleared or deleted while it was alive still
// renamed its file over the log, and its release removed the lock of the writer after it.
func TestAWriterWhoseLockWasTakenAwaySavesNothingAndLeavesTheOtherLock(t *testing.T) {
	p, r := fresh(t), rules(t)
	first, _ := Request(p, r, "agent:a", "first", "notes", nil, ts(0))
	before, _ := os.ReadFile(p)
	_, err := Update(p, func(log []chain.Link) ([]chain.Link, error) {
		os.Remove(p + ".lock")                                            // someone deleted the lock of this live writer ...
		otherOwner(t, p+".lock", os.Getpid(), "another-holder", nsHere()) // ... and another writer took it
		return gate.Start(r, log, first, ts(1))
	})
	after, _ := os.ReadFile(p)
	if err == nil || !strings.Contains(err.Error(), "was taken from this writer before it saved") || string(after) != string(before) {
		t.Fatalf("the writer saved, or said: %v", err)
	}
	if tokenIn(p+".lock") != "another-holder" || beside(t, p) != "log.json,log.json.lock" {
		t.Fatalf("the other writer's lock: %q; beside: %s", tokenIn(p+".lock"), beside(t, p))
	}
}

// K5. Until 6 Dec 2026 a clearer that found a dead clearer's file removed whatever stood at that
// name and took it. This is the moment between its look and its removal: another clearer has taken
// the dead one's place meanwhile. The dead clearer's file is a pipe here, so that the keeper's read
// of it ends only when the other clearer has done that.
func TestTwoClearersCannotBothTakeOverADeadClearersFile(t *testing.T) {
	p := fresh(t)
	clearing := p + ".lock.clearing"
	otherOwner(t, p+".lock", deadPid(t), "dead-writer", nsHere())
	if err := syscall.Mkfifo(clearing, 0o600); err != nil {
		t.Skip("no named pipes here: " + err.Error())
	}
	host, _ := os.Hostname()
	dead, _ := json.Marshal(map[string]any{"pid": deadPid(t), "host": host, "at": ts(0), "ns": nsHere(), "token": "dead-clearer"})
	other := make(chan error, 1)
	go func() {
		pipe, err := os.OpenFile(clearing, os.O_WRONLY, 0) // waits until the keeper opens it to read
		if err != nil {
			other <- err
			return
		}
		pipe.Write(dead)
		os.Remove(clearing) // the other clearer removed the dead one's file ...
		live, _ := json.Marshal(map[string]any{"pid": os.Getpid(), "host": host, "at": ts(0), "ns": nsHere(), "token": "the-other-clearer"})
		err = os.WriteFile(clearing, live, 0o600) // ... and made its own: it is at work now
		pipe.Close()                              // only now does the keeper's read of the dead one's file end
		other <- err
	}()
	cleared := ClearDeadLock(p)
	if err := <-other; err != nil {
		t.Fatal(err)
	}
	if cleared || tokenIn(clearing) != "the-other-clearer" || tokenIn(p+".lock") != "dead-writer" || beside(t, p) != "log.json,log.json.lock,log.json.lock.clearing" {
		t.Fatalf("cleared %v; the clearer's file says %q, the lock %q; beside: %s", cleared, tokenIn(clearing), tokenIn(p+".lock"), beside(t, p))
	}
	otherOwner(t, clearing, deadPid(t), "dead-clearer", nsHere()) // a clearer that is alone still takes a dead one's place
	if !ClearDeadLock(p) || beside(t, p) != "log.json" {
		t.Fatalf("a dead clearer's file stopped the clearing; beside: %s", beside(t, p))
	}
}

// K6, K11 (viii). Until 6 Dec 2026 the sweep judged `<log>.tmp.<pid>.<hex>` by the pid alone and
// deleted the temporary file of a live writer on another machine; `<log>.new.*` was never swept;
// and a stray `<log>.running.<x>` made ClearDeadLock panic.
func TestTheSweepRemovesOnlyFilesMadeOnThisHostAndNamespace(t *testing.T) {
	p := fresh(t)
	dead, tag := strconv.Itoa(deadPid(t)), tagHere()
	elsewhere := []string{"log.json.tmp." + dead + ".abcdef12.00000000", "log.json.lock." + dead + ".abcdef12.00000000", "log.json.tmp." + dead + ".abcdef12",
		"log.json.running.bak", "log.json.running.0123456789abcdef.x"}
	ours := []string{"log.json.tmp." + dead + ".abcdef12." + tag, "log.json.new." + dead + ".abcdef12." + tag, "log.json.lock." + dead + ".abcdef12." + tag,
		"log.json.running.0123456789abcdef." + dead + ".abcdef12." + tag}
	alive := "log.json.new." + strconv.Itoa(os.Getpid()) + ".abcdef12." + tag
	for _, name := range append(append(append([]string{}, elsewhere...), ours...), alive) {
		os.WriteFile(filepath.Join(filepath.Dir(p), name), nil, 0o600)
	}
	if ClearDeadLock(p) { // there is no lock; the sweep ran
		t.Fatal("cleared a lock that was not there")
	}
	want := append([]string{"log.json", alive}, elsewhere...)
	sort.Strings(want)
	if got := beside(t, p); got != strings.Join(want, ",") {
		t.Fatalf("left: %s\nwant: %s", got, strings.Join(want, ","))
	}
}

// K8. Until 6 Dec 2026 the error was dropped: the slip was deleted with no note, reported as refused
// to a file that did not exist, and a temporary file was left in the inbox.
func TestAFolderAtTheNameOfARefusedNoteSkipsThatSlipAndTheRestAreTaken(t *testing.T) {
	p, r := fresh(t), rules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	os.MkdirAll(filepath.Join(inbox, "0000.refused.json", "x"), 0o755)
	os.WriteFile(filepath.Join(inbox, "0000.json"), []byte("not json"), 0o644)
	a, _ := Submit(inbox, "agent:a", "one", "notes", nil, ts(0))
	b, _ := Submit(inbox, "agent:a", "two", "notes", nil, ts(0))
	for run := 0; run < 2; run++ {
		report, err := Ingest(p, r, inbox, nil, ts(1))
		if err != nil || len(report.Refused) != 0 || len(report.Taken) != 2-2*run { // what the report says of the skipped slip: see the last tests
			t.Fatalf("run %d: %v %+v", run, err, report)
		}
		left, _ := os.ReadDir(inbox)
		if len(left) != 2 || left[0].Name() != "0000.json" || left[1].Name() != "0000.refused.json" {
			t.Fatalf("run %d: the inbox holds %v", run, left)
		}
	}
	got, want := slipIDs(t, p), []string{a, b}
	sort.Strings(got)
	sort.Strings(want)
	if strings.Join(got, ",") != strings.Join(want, ",") {
		t.Fatalf("taken: %v", got)
	}
}

// K9. Until 6 Dec 2026 one wait for the lock: a writer that held it longer left the request started
// with the acting process alive. The other writer here lets go after four of those waits, however
// long the machine takes over them.
func TestAnOutcomeThatCannotBeSavedAtOnceIsTriedAgain(t *testing.T) {
	p, r := fresh(t), rules(t)
	old := Wait
	Wait = 100 * time.Millisecond
	defer func() { Wait = old }()
	rid, _ := Request(p, r, "agent:a", "send it once", "notes", nil, ts(0))
	effects := 0
	gone := make(chan struct{})
	out, err := Act(p, r, rid, func(gate.RequestInfo) (any, error) {
		effects++
		otherOwner(t, p+".lock", os.Getpid(), "another-holder", nsHere())
		go func() {
			time.Sleep(4 * Wait)
			os.Remove(p + ".lock")
			close(gone)
		}()
		return "sent", nil
	}, ts(1))
	<-gone
	if err != nil || !out.Ok || out.Result != "sent" || effects != 1 || statusOf(t, p, r, rid) != "done" || beside(t, p) != "log.json" {
		t.Fatalf("%v %+v, %d effect(s), %s, beside: %s", err, out, effects, statusOf(t, p, r, rid), beside(t, p))
	}
}

// K10. Until 6 Dec 2026 Go decided "taken" or "known" by comparing the length of the log with a
// copy read before the lock was taken. Here another keeper holds the lock when this one comes to
// the slip, takes the slip in itself, and lets go. The pause gives this keeper time to read its
// copy and start waiting for the lock; the fixed code gives the right answer however long it takes.
func TestTakenOrKnownIsDecidedInsideTheLock(t *testing.T) {
	p, r := fresh(t), rules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	sid, _ := Submit(inbox, "agent:a", "pay the supplier", "notes", map[string]any{"amount": 5}, ts(0))
	asked := make(chan struct{})
	type result struct {
		report IngestReport
		err    error
	}
	done := make(chan result, 1)
	otherOwner(t, p+".lock", os.Getpid(), "another-keeper", nsHere())
	go func() {
		report, err := Ingest(p, r, inbox, func(Slip) string { close(asked); return "" }, ts(2))
		done <- result{report, err}
	}()
	<-asked
	time.Sleep(300 * time.Millisecond)
	log, err := gate.Request(r, mustLoad(t, p), "agent:a", "pay the supplier", "notes", ts(1), map[string]any{"slip": sid, "asked_at": ts(0), "payload": map[string]any{"amount": 5}})
	if err != nil {
		t.Fatal(err)
	}
	theirs := chain.Head(log)
	if err := Save(p, log); err != nil {
		t.Fatal(err)
	}
	os.Remove(p + ".lock")
	got := <-done
	if got.err != nil || got.report.Known != 1 || len(got.report.Taken) != 0 {
		t.Fatalf("the slip the other keeper took was reported as %+v (%v); the other keeper's request is %s", got.report, got.err, theirs[:12])
	}
	if ids := slipIDs(t, p); len(ids) != 1 {
		t.Fatalf("the log holds %v", ids)
	}
}

// K11 (ii). Until 6 Dec 2026 a log its owner had made 0600 was 0644 after the next save.
func TestASaveKeepsTheModeOfTheLog(t *testing.T) {
	p, r := fresh(t), rules(t)
	os.Chmod(p, 0o600)
	Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	old := syscall.Umask(0)
	Request(p, r, "agent:a", "note", "notes", nil, ts(1))
	syscall.Umask(old)
	if st, _ := os.Stat(p); st.Mode().Perm() != 0o600 {
		t.Fatalf("the mode is now %o", st.Mode().Perm())
	}
}

// K11 (iii). Until 6 Dec 2026 the first save replaced the link by a regular file, and the file it
// pointed to kept the old log.
func TestALogPathThatIsALinkStaysALinkAndTheRealFileIsWritten(t *testing.T) {
	p, r := fresh(t), rules(t)
	link := filepath.Join(filepath.Dir(p), "link.json")
	if err := os.Symlink(p, link); err != nil {
		t.Skip("no links here: " + err.Error())
	}
	rid, _ := Request(link, r, "agent:a", "note", "notes", nil, ts(0))
	out, err := Act(link, r, rid, func(gate.RequestInfo) (any, error) { return *Running(link, rid), nil }, ts(1))
	if err != nil || out.Result != true {
		t.Fatalf("%v %+v", err, out)
	}
	if err := Save(link, mustLoad(t, link)); err != nil {
		t.Fatal(err)
	}
	one := false
	Update(link, func(log []chain.Link) ([]chain.Link, error) {
		_, err := os.Stat(p + ".lock")
		a, b := LockOwner(link), LockOwner(p)
		one = err == nil && a != nil && b != nil && a.Pid == os.Getpid() && b.Pid == os.Getpid()
		return log, nil
	})
	if fi, _ := os.Lstat(link); fi.Mode()&os.ModeSymlink == 0 || len(mustLoad(t, p)) != 3 || len(mustLoad(t, link)) != 3 || !one || beside(t, p) != "link.json,log.json" {
		t.Fatalf("link still a link %v, records %d, one lock %v, beside: %s", fi.Mode()&os.ModeSymlink != 0, len(mustLoad(t, p)), one, beside(t, p))
	}
}

// K11 (iv). Until 6 Dec 2026 Go matched the names in the file whatever their case, so it read as a
// log, and wrote on, a file the other two keepers refuse.
func TestLoadRefusesNamesInTheWrongCase(t *testing.T) {
	p, r := fresh(t), rules(t)
	Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	good, _ := os.ReadFile(p)
	for _, c := range [][2]string{{`"log"`, `"LOG"`}, {`"head"`, `"HEAD"`}, {`"head"`, `"Head"`}, {`"entry"`, `"Entry"`}, {`"seal"`, `"SEAL"`}} {
		before := strings.Replace(string(good), c[0], c[1], 1)
		os.WriteFile(p, []byte(before), 0o644)
		_, e1 := Load(p)
		_, e2 := Request(p, r, "agent:a", "another", "notes", nil, ts(1))
		after, _ := os.ReadFile(p)
		// A record with no "entry" is not seen by Load, which checks the head, in any of the three
		// keepers; the audit, and so every write, refuses it.
		if (e1 == nil && c[0] != `"entry"`) || e2 == nil || Audit(p, r).Ok || string(after) != before {
			t.Fatalf("%s for %s: load %v, request %v", c[1], c[0], e1, e2)
		}
	}
	os.WriteFile(p, good, 0o644)
	if _, err := Load(p); err != nil {
		t.Fatal(err)
	}
}

// (24 Dec 2026) Four files Go's reader made whole and the other two keepers refuse: a byte that is not
// text, half of a pair of escapes, and a seal or prev said again as null.
func TestLoadRefusesWhatIsNotJSONText(t *testing.T) {
	p, r := fresh(t), rules(t)
	Request(p, r, "agent:a", "odd \uFFFD here \\ud800 and \U0001F600", "notes", nil, ts(0))
	good, _ := os.ReadFile(p)
	last := mustLoad(t, p)[0].Seal
	pair := strings.Replace(string(good), "\U0001F600", `\ud83d\ude00`, 1)
	if os.WriteFile(p, []byte(pair), 0o644); pair == string(good) || len(mustLoad(t, p)) != 1 {
		t.Fatal("a whole pair of escapes is the character it stands for")
	}
	// beside the records it is a remark, as in Python and TypeScript
	if os.WriteFile(p, []byte(strings.Replace(string(good), "{", `{"\ud800": "\udc00", `, 1)), 0o644); len(mustLoad(t, p)) != 1 || !Audit(p, r).Ok {
		t.Fatal("half of a pair in a remark beside the records")
	}
	Request(p, r, "agent:a", "a second record", "notes", nil, ts(1))
	two, _ := os.ReadFile(p)
	if os.WriteFile(p, []byte(strings.Replace(string(two), "a second record", `a second \udfff`, 1)), 0o644); Audit(p, r).Ok {
		t.Fatal("half of a pair in a later record")
	} else if _, err := Load(p); err == nil || !strings.Contains(err.Error(), "cannot read a log from") {
		t.Fatalf("half of a pair in a later record: %v", err)
	}
	for _, c := range [][2]string{{"\uFFFD", "\xff"}, {"\uFFFD", `\ud800`}, {"\uFFFD", `\udc00`}, {"\U0001F600", `\ude00\ud83d`},
		{`"` + last + `"`, `"` + last + `", "seal": null`}, {`"` + chain.Genesis + `"`, `"` + chain.Genesis + `", "prev": null`}} {
		bad := strings.Replace(string(good), c[0], c[1], 1)
		os.WriteFile(p, []byte(bad), 0o644)
		_, err := Load(p)
		if bad == string(good) || (err == nil && c[0] != `"`+chain.Genesis+`"`) || Audit(p, r).Ok {
			t.Errorf("%q for %q: %v, audit %+v", c[1], c[0], err, Audit(p, r))
		}
	}
}

// K11 (v). Until 6 Dec 2026 any request whose data said {"slip": <id>} made that slip vanish as
// "known" before it was ever taken.
func TestOnlyARequestMadeFromTheSlipMakesItKnown(t *testing.T) {
	p, r := fresh(t), rules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	sid, _ := Submit(inbox, "agent:a", "pay the supplier", "notes", map[string]any{"amount": 5}, ts(0))
	Request(p, r, "agent:m", "nothing to see", "notes", map[string]any{"slip": sid}, ts(1))
	Request(p, r, "agent:m", "nothing to see", "notes", map[string]any{"slip": sid, "asked_at": ts(0), "payload": map[string]any{"amount": 5}}, ts(1))
	report, err := Ingest(p, r, inbox, nil, ts(2))
	if err != nil || len(report.Taken) != 1 || report.Taken[0].Slip != sid || report.Known != 0 || len(mustLoad(t, p)) != 3 {
		t.Fatalf("%v %+v", err, report)
	}
	Submit(inbox, "agent:a", "pay the supplier", "notes", map[string]any{"amount": 5}, ts(0)) // it comes round again
	if again, err := Ingest(p, r, inbox, nil, ts(3)); err != nil || again.Known != 1 || len(again.Taken) != 0 || len(again.Refused) != 0 {
		t.Fatalf("again: %v %+v", err, again)
	}
}

// K11 (vi). Until 6 Dec 2026 a slip of any size was taken, and every later write paid for it.
func TestASlipLargerThan1MBIsRefusedWithANote(t *testing.T) {
	p, r := fresh(t), rules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	os.MkdirAll(inbox, 0o755)
	big := strings.Repeat("x", 1<<20)
	if _, err := Submit(inbox, "agent:a", big, "notes", nil, ts(0)); err == nil || !strings.Contains(err.Error(), "a slip larger than 1 MB") {
		t.Fatalf("submit: %v", err)
	}
	if left, _ := os.ReadDir(inbox); len(left) != 0 {
		t.Fatalf("submit left %v", left)
	}
	slip := Slip{"agent:a", big, "notes", nil, ts(0)}
	id, _ := hash.Hash(slip.value())
	body, _ := json.Marshal(slip.value())
	os.WriteFile(filepath.Join(inbox, id[:16]+".json"), body, 0o644)
	report, err := Ingest(p, r, inbox, nil, ts(1))
	if err != nil || len(report.Refused) != 1 || report.Refused[0].Reason != "a slip larger than 1 MB is not taken" || len(mustLoad(t, p)) != 0 {
		t.Fatalf("%v %+v", err, report)
	}
	if note, _ := os.ReadFile(report.Refused[0].File); !strings.Contains(string(note), `"slip": null`) {
		t.Fatalf("the note: %.80s", note)
	}
}

// K11 (vii). The rule, the same in the three: a text that is not empty refuses the slip, with that
// reason; nothing, or an empty text, takes it. (Python and TypeScript differed until 6 Dec 2026;
// Go, where accept can only give a text, already did this.)
func TestAcceptRefusesWithAReasonAndTakesWithAnEmptyText(t *testing.T) {
	p, r := fresh(t), rules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	Submit(inbox, "agent:a", "note 0", "notes", nil, ts(0))
	Submit(inbox, "agent:b", "note 1", "notes", nil, ts(0))
	report, err := Ingest(p, r, inbox, func(s Slip) string {
		if s.Who == "agent:b" {
			return "not today"
		}
		return ""
	}, ts(1))
	if err != nil || len(report.Taken) != 1 || len(report.Refused) != 1 || report.Refused[0].Reason != "not today" {
		t.Fatalf("%v %+v", err, report)
	}
}

// K11 (x). Until 6 Dec 2026 every error but three known sentences was a reason to refuse the slip,
// so a lock that could not be made refused a good slip for good. Here the name of the log is so
// long that the lock's own file cannot be made beside it.
func TestALockThatCannotBeMadeDoesNotRefuseAGoodSlip(t *testing.T) {
	short, r := fresh(t), rules(t)
	p := filepath.Join(filepath.Dir(short), strings.Repeat("l", 245)+".json")
	if err := os.Rename(short, p); err != nil {
		t.Skip("no such long names here: " + err.Error())
	}
	inbox := filepath.Join(t.TempDir(), "inbox")
	sid, _ := Submit(inbox, "agent:a", "note", "notes", nil, ts(0))
	report, err := Ingest(p, r, inbox, nil, ts(1))
	if err == nil || !strings.Contains(err.Error(), "cannot take the lock") || len(report.Refused) != 0 {
		t.Fatalf("%v %+v", err, report)
	}
	if left, _ := os.ReadDir(inbox); len(left) != 1 || left[0].Name() != sid[:16]+".json" {
		t.Fatalf("the inbox holds %v", left)
	}
	os.Rename(p, short)
	if report, err := Ingest(short, r, inbox, nil, ts(2)); err != nil || len(report.Taken) != 1 || report.Taken[0].Slip != sid {
		t.Fatalf("afterwards: %v %+v", err, report)
	}
}

// The record brick refuses text that is not valid Unicode (6 Dec 2026); the keeper passes it on as
// its own error and writes nothing.
func TestWhatTheBricksBelowRefuseComesBackAsAnError(t *testing.T) {
	p, r := fresh(t), rules(t)
	for _, data := range []any{map[string]any{"a\xff": 1, "a\xfe": 2}, func() {}, map[string]any{"c": make(chan int)}} {
		if _, err := Request(p, r, "agent:a", "note", "notes", data, ts(0)); err == nil {
			t.Fatalf("%T was accepted", data)
		}
	}
	if len(mustLoad(t, p)) != 0 || beside(t, p) != "log.json" {
		t.Fatalf("something was written: %s", beside(t, p))
	}
}

// ---- the tests below reach the keeper through names that are new on 6 Dec 2026 (OutcomeWait, and
// the clock, sleep and syncFile it now goes through), so they cannot be built against older code ----

// K9. The one other way a request stays started: say it in plain words, and leave no marker. The
// clock here moves only when the keeper waits.
func TestAnOutcomeThatCanNeverBeSavedSaysTheEffectRan(t *testing.T) {
	p, r := fresh(t), rules(t)
	now := time.Date(2026, 12, 6, 0, 0, 0, 0, time.UTC)
	oldClock, oldSleep := clock, sleep
	clock, sleep = func() time.Time { return now }, func(d time.Duration) { now = now.Add(d) }
	defer func() { clock, sleep = oldClock, oldSleep }()
	for n, how := range []string{"returns", "fails", "panics"} {
		rid, _ := Request(p, r, "agent:a", fmt.Sprintf("send it once %d", n), "notes", nil, ts(0))
		effects, began := 0, now
		effect := func(gate.RequestInfo) (any, error) {
			effects++
			otherOwner(t, p+".lock", os.Getpid(), "another-holder", nsHere())
			switch how {
			case "fails":
				return nil, errors.New("no route")
			case "panics":
				panic("no route")
			}
			return "sent", nil
		}
		_, err := Act(p, r, rid, effect, ts(1))
		if err == nil || !strings.Contains(err.Error(), "the effect ran and its outcome is not recorded") || !strings.Contains(err.Error(), "locked by another writer") {
			t.Fatalf("%s: %v", how, err)
		}
		if waited := now.Sub(began); waited < OutcomeWait || waited > OutcomeWait+10*time.Second || effects != 1 {
			t.Fatalf("%s: waited %v with %d effect(s)", how, waited, effects)
		}
		os.Remove(p + ".lock")
		if run := Running(p, rid); statusOf(t, p, r, rid) != "started" || run == nil || *run || beside(t, p) != "log.json" {
			t.Fatalf("%s: %s, beside: %s", how, statusOf(t, p, r, rid), beside(t, p))
		}
		if _, err := Act(p, r, rid, effect, ts(2)); err == nil || !strings.Contains(err.Error(), "will not be run again") {
			t.Fatalf("%s, a second act: %v", how, err)
		}
		if _, err := Resolve(p, r, rid, "person:ops", "it was sent", "", ts(3)); err != nil {
			t.Fatal(err)
		}
	}
}

// K8, what the report says: the slip that was left in place is listed as skipped, with the reason.
func TestASlipWhoseNoteCannotBeWrittenIsReportedAsSkipped(t *testing.T) {
	p, r := fresh(t), rules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	os.MkdirAll(filepath.Join(inbox, "0000.refused.json", "x"), 0o755)
	os.WriteFile(filepath.Join(inbox, "0000.json"), []byte("not json"), 0o644)
	report, err := Ingest(p, r, inbox, nil, ts(1))
	if err != nil || len(report.Skipped) != 1 || report.Skipped[0].File != filepath.Join(inbox, "0000.json") || len(report.Refused) != 0 ||
		!strings.Contains(report.Skipped[0].Reason, "could not be written") || !strings.Contains(report.Skipped[0].Reason, "not a slip") {
		t.Fatalf("%v %+v", err, report)
	}
}

// K11 (i). Until 6 Dec 2026 only the log's new file was synced: not the folder after the rename,
// and not a slip or a refused note at all.
func TestTheFolderIsSyncedAfterARenameAndSlipsAndNotesAreSynced(t *testing.T) {
	p, r := fresh(t), rules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	var synced []string
	old := syncFile
	syncFile = func(f *os.File) error {
		kind := "file"
		if st, err := f.Stat(); err == nil && st.IsDir() {
			kind = "folder"
		}
		synced = append(synced, kind)
		return old(f)
	}
	defer func() { syncFile = old }()
	seen := []string{}
	next := func() { seen = append(seen, strings.Join(synced, ",")); synced = nil }
	Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	next()
	Submit(inbox, "agent:a", "note", "notes", nil, ts(0))
	next()
	os.WriteFile(filepath.Join(inbox, "0000.json"), []byte("not a slip"), 0o644)
	Ingest(p, r, inbox, func(Slip) string { return "not today" }, ts(1))
	next()
	Init(p + ".second")
	next()
	// (8 Dec 2026: the inbox is new, so the folder above it is synced first.)
	if got := strings.Join(seen, " | "); got != "file,folder | folder,file,folder | file,folder,file,folder | file,folder" {
		t.Fatalf("synced: %s", got)
	}
}
