package keeper

import (
	"errors"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
	"time"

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
		"init again":  {why(Init(p)), "never started over"},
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

// Until 29 Nov 2026 a killed writer whose parent had not collected it (a zombie) counted as alive:
// its lock was never cleared and every other writer waited for ever.
func TestALockLeftByAWriterKilledButNotYetCollectedIsDead(t *testing.T) {
	if _, err := os.Stat("/proc/self/stat"); err != nil {
		t.Skip("no /proc here")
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
	for _, f := range []string{p + ".lock." + dead + ".abcdef12", p + ".lock.clearing." + dead + ".12abcdef", p + ".lock." + me + ".0badc0de"} {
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
	os.Remove(p + ".lock." + me + ".0badc0de")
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
