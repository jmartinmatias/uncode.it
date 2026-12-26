package keeper

// A log in several files (specs/level-4/keeper/SPEC.md, "A log in several files"; the rules are
// proved in Lean on a model, `keeper_roll_*` in proofs/lean/Uncode/Level4.lean). Added 7 Dec 2026,
// after implementations/python/level-4/keeper/test_keeper_rollover.py, test for test.
//
// These tests use small limits. They show: the log rolls over and every file checks out; a call
// reads the newest file alone; nothing is done twice across files; what was pending goes on; a
// keeper that rolls answers every call as a keeper with one file; a real kill at each moment of a
// roll-over leaves a log that is not rolled or is rolled, never between; a log with no limit is
// written as it always was; every forged carry record is refused, with the reason the Python
// checker gives; and a log rolled by the Python keeper is continued here and the other way round.

import (
	"bufio"
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"math/rand"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

// RFC 8032 test key 1: a published test key, not a secret.
const rollPK = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"

var rollRules = gate.Rules{
	"notes": {},
	"wires": {Approval: true, Approvers: []string{"person:ana"}, Keys: map[string]string{"person:ana": rollPK}},
	"two":   {Approval: true, Approvers: []string{"person:ana", "person:bo", "person:cy"}, Needs: 2},
}

const rollRulesJSON = `{"notes": {"approval": false},
 "wires": {"approval": true, "approvers": ["person:ana"], "keys": {"person:ana": "` + rollPK + `"}},
 "two": {"approval": true, "approvers": ["person:ana", "person:bo", "person:cy"], "needs": 2}}`

var repoRoot = filepath.Join("..", "..", "..", "..")

func when(n int) string {
	return fmt.Sprintf("2026-12-07T%02d:%02d:%02dZ", 10+n/3600, n/60%60, n%60)
}

func must[T any](v T, err error) func(*testing.T) T {
	return func(t *testing.T) T {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
		return v
	}
}

func rollLog(t *testing.T, limit ...int) string {
	t.Helper()
	p := filepath.Join(t.TempDir(), "log.json")
	if err := Init(p, limit...); err != nil {
		t.Fatal(err)
	}
	return p
}

// The forms of the carry record. Until 26 Dec 2026 it named every finished request of every file before it
// ("rolled"); since then, those that ended in the one file before it ("goes_on"). Logs of both forms are
// read, and one of the first kind goes on in the second.
var forms = []string{"new", "old", "old and new"}

// writeForm: from here to the end of the test this keeper rolls over in the form named; "old and new": the
// second and the third file of a log in the old one, the files after them in the new one.
func writeForm(t *testing.T, form string) {
	t.Helper()
	ForTests.Second = func(old []chain.Link) bool {
		return form == "old" || form == "old and new" && whole(gate.Carried(old)["file"]) < 2
	}
	t.Cleanup(func() { ForTests.Second = nil })
}

// inForms runs a test on logs of each form, or of these only.
func inForms(t *testing.T, test func(t *testing.T, form string), only ...string) {
	t.Helper()
	if len(only) == 0 {
		only = forms
	}
	for _, form := range only {
		t.Run(form, func(t *testing.T) { writeForm(t, form); test(t, form) })
	}
}

// nameIn is the name the records of a file stand under.
func nameIn(stored map[string]any) string {
	for _, name := range []string{"log", "rolled", "goes_on"} {
		if _, has := stored[name]; has {
			return name
		}
	}
	return ""
}

func bytesOf(t *testing.T, file string) []byte {
	t.Helper()
	return must(os.ReadFile(file))(t)
}

func storedOf(t *testing.T, file string) map[string]any {
	t.Helper()
	var out map[string]any
	if err := json.Unmarshal(bytesOf(t, file), &out); err != nil {
		t.Fatal(err)
	}
	return out
}

func namesIn(t *testing.T, dir string) string {
	t.Helper()
	var names []string
	for _, e := range must(os.ReadDir(dir))(t) {
		names = append(names, e.Name())
	}
	sort.Strings(names)
	return strings.Join(names, " ")
}

func ask(t *testing.T, log, what, rule string, data any, n int) string {
	t.Helper()
	return must(Request(log, rollRules, "agent:a", what, rule, data, when(n)))(t)
}

// note is one finished note: request, start, done. Three records.
func note(t *testing.T, log string, n int) string {
	t.Helper()
	id := ask(t, log, "note-"+strconv.Itoa(n), "notes", map[string]any{"n": n}, n)
	out, err := Act(log, rollRules, id, func(q gate.RequestInfo) (any, error) { return q.Data.(map[string]any)["n"], nil }, when(n))
	if err != nil || !out.Ok {
		t.Fatal(err, out)
	}
	return id
}

func whatsOf(t *testing.T, log string) string {
	t.Helper()
	var out []string
	for _, q := range must(Requests(log, rollRules))(t) {
		out = append(out, q.What+"="+q.Status)
	}
	return strings.Join(out, " ")
}

func sizes(t *testing.T, log string) string {
	t.Helper()
	var out []string
	for _, part := range must(Parts(log))(t) {
		out = append(out, strconv.Itoa(len(part)))
	}
	return strings.Join(out, " ")
}

func carryOf(t *testing.T, log string) map[string]any {
	t.Helper()
	d := gate.Carried(must(LoadRolled(log))(t))
	if d == nil {
		t.Fatalf("%s does not start with a carry record", log)
	}
	return d
}

func refused(t *testing.T, err error, part string) {
	t.Helper()
	if err == nil || !strings.Contains(err.Error(), part) {
		t.Fatalf("want a refusal with %q, got %v", part, err)
	}
}

func goodAudit(t *testing.T, log string, rules gate.Rules) {
	t.Helper()
	if v := Audit(log, rules); v != (Verdict{true, -1, ""}) {
		t.Fatalf("audit: %+v", v)
	}
}

// ---- rolling over ----
func TestALogThatPassesItsLimitGoesOnInANewFile(t *testing.T) {
	log := rollLog(t, 6)
	dir := filepath.Dir(log)
	if got := string(bytesOf(t, log)); got != "{\n \"log\": [],\n \"head\": \""+chain.Genesis+"\",\n \"limit\": 6\n}\n" {
		t.Fatalf("a new log with a limit is written as %q", got)
	}
	ended := []any{}
	for n := range 2 { // six records: the file is full
		ended = append(ended, map[string]any{"id": note(t, log, n), "who": "agent:a", "rule": "notes", "how": "done"})
	}
	if namesIn(t, dir) != "log.json" || len(storedOf(t, log)["log"].([]any)) != 6 {
		t.Fatal("the log rolled before it was full")
	}
	full, head := bytesOf(t, log), storedOf(t, log)["head"]
	third := ask(t, log, "note-2", "notes", nil, 2) // the seventh record does not fit
	if namesIn(t, dir) != "log.json log.json.1" || !bytes.Equal(bytesOf(t, log+".1"), full) {
		t.Fatal("the old file is not the log as it stood, to the byte")
	}
	fresh := storedOf(t, log)
	rolled, _ := fresh["goes_on"].([]any)
	if _, has := fresh["log"]; has || len(fresh) != 3 || fresh["limit"] != 6.0 || len(rolled) != 2 {
		t.Fatalf("the new file: %v", fresh)
	}
	link := rolled[0].(map[string]any)
	entry := link["entry"].(map[string]any)
	want := map[string]any{"who": "keeper", "what": "carry", "rule": "carry", "when": when(1), "detail": map[string]any{
		"kind": "carry", "file": 1.0, "from": head, "first": ended[0].(map[string]any)["id"], "records": 6.0, "open": []any{}, "ended": ended}}
	if !reflect.DeepEqual(entry, want) {
		t.Fatalf("the carry record:\n%v\nwant\n%v", entry, want)
	}
	if link["prev"] != chain.Genesis || rolled[1].(map[string]any)["seal"] != third || fresh["head"] != third {
		t.Fatal("the new file is not a chain of its own that ends at the request")
	}
	goodAudit(t, log, rollRules)
	if got := whatsOf(t, log); got != "note-0=done note-1=done note-2=allowed" {
		t.Fatal(got)
	}
	for n := 3; n < 9; n++ { // and on, through more files
		note(t, log, n)
	}
	if namesIn(t, dir) != "log.json log.json.1 log.json.2 log.json.3 log.json.4" || sizes(t, log) != "6 6 6 6 5" {
		t.Fatal(namesIn(t, dir), sizes(t, log))
	}
	goodAudit(t, log, rollRules)
	if reqs := must(Requests(log, rollRules))(t); len(reqs) != 9 || reqs[8].What != "note-8" || reqs[0].What != "note-0" {
		t.Fatalf("%+v", reqs)
	}
}

// The cost of a call is the records it reads. With the log in several files a request reads the
// newest file alone: the older files are moved away, and the request is written all the same.
func TestARequestInARolledLogReadsTheNewestFileAlone(t *testing.T) {
	log := rollLog(t, 10)
	for n := 0; n < 27; n++ {
		note(t, log, n)
	}
	files := len(must(Parts(log))(t))
	if files < 8 {
		t.Fatal(files)
	}
	for n := 1; n < files; n++ {
		if err := os.Rename(fmt.Sprintf("%s.%d", log, n), fmt.Sprintf("%s.away.%d", log, n)); err != nil {
			t.Fatal(err)
		}
	}
	id := ask(t, log, "one more", "notes", nil, 100)
	if open := must(Pending(log, rollRules))(t); len(open) != 1 || open[0].ID != id {
		t.Fatal(open)
	}
	// running it is another matter: Act checks the whole log first (25 Dec 2026)
	ran := 0
	_, err := Act(log, rollRules, id, func(gate.RequestInfo) (any, error) { ran++; return 1, nil }, when(101))
	refused(t, err, "keeper: the log does not check out, and nothing was run: "+log+".")
	refused(t, err, " is missing: the log goes on from it")
	if _, err := Requests(log, rollRules); err == nil || !strings.Contains(err.Error(), "is missing: the log goes on from it") {
		t.Fatal(err) // what reads every file says which one is missing
	}
	for n := 1; n < files; n++ {
		os.Rename(fmt.Sprintf("%s.away.%d", log, n), fmt.Sprintf("%s.%d", log, n))
	}
	if out, err := Act(log, rollRules, id, func(gate.RequestInfo) (any, error) { ran++; return 1, nil }, when(101)); err != nil || !out.Ok || ran != 1 {
		t.Fatal(err, out, ran)
	}
	goodAudit(t, log, rollRules)
}

func TestARequestFinishedInTheFirstFileIsNotDoneTwiceInTheThird(t *testing.T) {
	inForms(t, testARequestFinishedInTheFirstFileIsNotDoneTwiceInTheThird)
}

func testARequestFinishedInTheFirstFileIsNotDoneTwiceInTheThird(t *testing.T, form string) {
	dir := t.TempDir()
	log, twin := filepath.Join(dir, "log.json"), filepath.Join(dir, "twin.json")
	if err := errors.Join(Init(log, 4), Init(twin)); err != nil {
		t.Fatal(err)
	}
	ran, ids, failed := []string{}, map[string]string{}, map[string]string{}
	for _, p := range []string{log, twin} {
		ids[p] = ask(t, p, "pay once", "notes", nil, 0)
		if out, err := Act(p, rollRules, ids[p], func(q gate.RequestInfo) (any, error) { ran = append(ran, q.What); return "paid", nil }, when(1)); err != nil || !out.Ok {
			t.Fatal(err)
		}
		failed[p] = ask(t, p, "fails", "notes", nil, 2)
		if out, err := Act(p, rollRules, failed[p], func(gate.RequestInfo) (any, error) { return nil, errors.New("no") }, when(3)); err != nil || out.Ok {
			t.Fatal(err)
		}
		for n := 4; n < 9; n++ {
			note(t, p, n)
		}
	}
	if len(must(Parts(log))(t)) < 3 || len(must(Parts(twin))(t)) != 1 || len(ran) != 2 {
		t.Fatal(sizes(t, log), sizes(t, twin), ran)
	}
	for _, l := range must(LoadRolled(log))(t)[1:] {
		d, _ := l.Entry.(map[string]any)["detail"].(map[string]any)
		if d["ref"] == ids[log] || l.Seal == ids[log] {
			t.Fatal("the newest file still holds a record of the request")
		}
	}
	again := func(gate.RequestInfo) (any, error) { ran = append(ran, "again"); return nil, nil }
	write := func(p string, change func([]chain.Link) ([]chain.Link, error)) error {
		_, err := UpdateWith(p, rollRules, change)
		return err
	}
	calls := []struct {
		name string
		call func(p string) error
	}{
		{"act", func(p string) error { _, err := Act(p, rollRules, ids[p], again); return err }},
		{"act failed", func(p string) error { _, err := Act(p, rollRules, failed[p], again); return err }},
		{"resolve", func(p string) error { _, err := Resolve(p, rollRules, ids[p], "person:ops", "seen", ""); return err }},
		{"approve", func(p string) error { _, err := Answer(p, rollRules, "approve", ids[p], "person:ana", ""); return err }},
		{"deny failed", func(p string) error { _, err := Answer(p, rollRules, "deny", failed[p], "person:ana", ""); return err }},
		{"check", func(p string) error {
			_, err := Check(p, rollRules, ids[p], "person:ana", func(gate.RequestInfo) (bool, any) { return true, nil }, "")
			return err
		}},
	}
	told := map[string]string{}
	for _, c := range calls {
		a, b := c.call(log), c.call(twin)
		if a == nil || b == nil || a.Error() != b.Error() { // each refusal says what one file would say
			t.Fatalf("%s: %v in several files, %v in one", c.name, a, b)
		}
		told[c.name] = a.Error()
	}
	if len(ran) != 2 {
		t.Fatal("something ran again:", ran)
	}
	for name, want := range map[string]string{"act": "keeper: that request is done, not allowed", "act failed": "keeper: that request is failed, not allowed",
		"approve": "gate: no approval needed", "check": "gate: no check needed"} {
		if told[name] != want {
			t.Fatalf("%s: %q, want %q", name, told[name], want)
		}
	}
	// the gate by itself, asked with the newest file and nothing else, refuses as well: it knows of what
	// ended in the file before, and since 26 Dec 2026 not of what ended before that
	want := map[string]string{"new": "gate: no such request", "old": "gate: not allowed", "old and new": "gate: no"}[form]
	refused(t, write(log, func(l []chain.Link) ([]chain.Link, error) { return gate.Start(rollRules, l, ids[log], when(99)) }), want)
	refused(t, write(log, func(l []chain.Link) ([]chain.Link, error) { return gate.Finish(rollRules, l, ids[log], when(99)) }), want)
	refused(t, write(log, func(l []chain.Link) ([]chain.Link, error) { return gate.Fail(rollRules, l, ids[log], when(99), "x") }), "gate: no")
	// the request is still found, whole, from the older file
	found := must(Find(log, rollRules, ids[log][:8]))(t)
	one := must(Find(twin, rollRules, ids[twin]))(t)
	one.ID = ids[log]
	if found.What != "pay once" || found.Status != gate.Done || found.Who != "agent:a" || found.When != when(0) || !reflect.DeepEqual(found, one) {
		t.Fatalf("%+v\n%+v", found, one)
	}
}

func TestAnApprovalPendingAcrossARollOverStillWorks(t *testing.T) {
	inForms(t, testAnApprovalPendingAcrossARollOverStillWorks)
}

func testAnApprovalPendingAcrossARollOverStillWorks(t *testing.T, form string) {
	log := rollLog(t, 5)
	wire := ask(t, log, "wire 100", "wires", map[string]any{"amount": 100}, 0)
	pair := ask(t, log, "needs two", "two", nil, 1)
	must(Answer(log, rollRules, "approve", pair, "person:bo", "", when(2)))(t) // one of two, before the roll-over
	stuck := ask(t, log, "left started", "notes", nil, 3)
	// the process dies while the effect runs: the start is written and nothing after it
	must(UpdateWith(log, rollRules, func(l []chain.Link) ([]chain.Link, error) { return gate.Start(rollRules, l, stuck, when(4)) }))(t)
	if len(must(Load(log))(t)) != 5 {
		t.Fatal("not five records")
	}
	note(t, log, 5) // rolls over
	if namesIn(t, filepath.Dir(log)) != "log.json log.json.1" {
		t.Fatal(namesIn(t, filepath.Dir(log)))
	}
	carry := carryOf(t, log)
	rows := carry["open"].([]any)
	got := []string{}
	for _, item := range rows {
		row := item.(map[string]any)
		got = append(got, fmt.Sprintf("%v %v %v %v %v", row["id"] == wire, row["id"] == pair, row["id"] == stuck, row["status"], row["approvals"]))
	}
	if strings.Join(got, "|") != "true false false waiting []|false true false waiting [person:bo]|false false true started []" {
		t.Fatal(got)
	}
	if !reflect.DeepEqual(rows[0].(map[string]any)["data"], map[string]any{"amount": 100.0}) || (form == "new" && len(carry["ended"].([]any)) != 0) || (form != "new" && len(carry["finished"].(map[string]any)) != 0) {
		t.Fatal(carry)
	}
	if open := must(Pending(log, rollRules))(t); len(open) != 3 || open[0].ID != wire || open[1].ID != pair || open[2].ID != stuck {
		t.Fatalf("%+v", open)
	}
	// the same person may not approve twice, across the files
	_, err := Answer(log, rollRules, "approve", pair, "person:bo", "", when(6))
	refused(t, err, "already approved by this person")
	_, err = Answer(log, rollRules, "approve", wire, "agent:a", sk, when(6))
	refused(t, err, "self approval")
	_, err = Act(log, rollRules, wire, func(gate.RequestInfo) (any, error) { return "sent", nil }, when(6))
	refused(t, err, "not allowed")
	_, err = Act(log, rollRules, stuck, func(gate.RequestInfo) (any, error) { return "again", nil }, when(6))
	refused(t, err, "it will not be run again")
	if q := must(Answer(log, rollRules, "approve", wire, "person:ana", sk, when(7)))(t); q.Status != gate.Allowed {
		t.Fatal(q)
	}
	note(t, log, 8) // rolls over again: the wire is allowed, in a third file
	if len(must(Parts(log))(t)) != 3 {
		t.Fatal(sizes(t, log))
	}
	out, err := Act(log, rollRules, wire, func(q gate.RequestInfo) (any, error) { return q.Data.(map[string]any)["amount"], nil }, when(9))
	if err != nil || !out.Ok || out.Result != 100.0 {
		t.Fatal(err, out)
	}
	if q := must(Answer(log, rollRules, "approve", pair, "person:cy", "", when(10)))(t); fmt.Sprint(q.Approvals) != "[person:bo person:cy]" {
		t.Fatal(q)
	}
	if q := must(Resolve(log, rollRules, stuck, "person:ops", nil, "nothing was sent", when(11)))(t); q.Status != gate.Failed {
		t.Fatal(q)
	}
	goodAudit(t, log, rollRules)
	by := map[string]gate.RequestInfo{}
	for _, q := range must(Requests(log, rollRules))(t) {
		by[q.ID] = q
	}
	if by[wire].Status != gate.Done || fmt.Sprint(by[wire].Approvals) != "[person:ana]" || by[pair].Status != gate.Allowed || by[stuck].Status != gate.Failed {
		t.Fatalf("%+v", by)
	}
}

// BUGS row 521, for the rows a carry record holds: agent:b files a request whose data names the
// slip of agent:far, and it is still waiting when the log goes on in a new file.
func TestAnOpenRequestThatNamesASlipDoesNotStandForItInTheNextFile(t *testing.T) {
	log := rollLog(t, 4)
	inbox := filepath.Join(filepath.Dir(log), "inbox")
	slip := must(Submit(inbox, "agent:far", "wire from afar", "wires", map[string]any{"n": 2}, when(0)))(t)
	named := map[string]any{"slip": slip, "asked_at": when(0), "payload": map[string]any{"n": 2}}
	must(Request(log, rollRules, "agent:b", "wire from afar", "wires", named, when(1)))(t)
	for n := 2; n < 4; n++ {
		note(t, log, n)
	}
	rows := carryOf(t, log)["open"].([]any)
	if len(rows) != 1 || rows[0].(map[string]any)["data"].(map[string]any)["slip"] != slip {
		t.Fatal(rows)
	}
	report := must(Ingest(log, rollRules, inbox, nil, when(5)))(t)
	if len(report.Taken) != 1 || report.Taken[0].Slip != slip || report.Known != 0 {
		t.Fatalf("%+v", report)
	}
}

func TestASlipTakenInAnOldFileIsNotTakenTwice(t *testing.T) {
	inForms(t, testASlipTakenInAnOldFileIsNotTakenTwice)
}

func testASlipTakenInAnOldFileIsNotTakenTwice(t *testing.T, form string) {
	log := rollLog(t, 4)
	dir := filepath.Dir(log)
	inbox, again := filepath.Join(dir, "inbox"), filepath.Join(dir, "copy")
	doneSlip := must(Submit(inbox, "agent:far", "from afar", "notes", map[string]any{"n": 1}, when(0)))(t)
	openSlip := must(Submit(inbox, "agent:far", "wire from afar", "wires", map[string]any{"n": 2}, when(0)))(t)
	os.Mkdir(again, 0o755) // the same slips come round again later, as after a merge
	for _, e := range must(os.ReadDir(inbox))(t) {
		os.WriteFile(filepath.Join(again, e.Name()), bytesOf(t, filepath.Join(inbox, e.Name())), 0o644)
	}
	report := must(Ingest(log, rollRules, inbox, nil, when(1)))(t)
	by := map[string]string{}
	for _, taken := range report.Taken {
		by[taken.Slip] = taken.ID
	}
	if len(by) != 2 || by[doneSlip] == "" || by[openSlip] == "" {
		t.Fatalf("%+v", report)
	}
	if out, err := Act(log, rollRules, by[doneSlip], func(gate.RequestInfo) (any, error) { return "ok", nil }, when(2)); err != nil || !out.Ok {
		t.Fatal(err)
	}
	for n := 3; n < 8; n++ {
		note(t, log, n)
	}
	if len(must(Parts(log))(t)) < 3 {
		t.Fatal(sizes(t, log))
	}
	carry := carryOf(t, log)
	rows := carry["open"].([]any)
	if (form == "old" && !reflect.DeepEqual(carry["slips"], []any{doneSlip})) || len(rows) != 1 || rows[0].(map[string]any)["data"].(map[string]any)["slip"] != openSlip {
		t.Fatal(carry)
	}
	newest := must(LoadRolled(log))(t)
	if !must(NewPast(log).took(newest, doneSlip))(t) || must(NewPast(log).took(newest, openSlip))(t) || form != "old" && strings.Contains(fmt.Sprint(carry["ended"]), doneSlip) { // it ended further back
		t.Fatal(carry)
	}
	before := bytesOf(t, log)
	report = must(Ingest(log, rollRules, again, nil, when(9)))(t)
	if len(report.Taken) != 0 || len(report.Refused) != 0 || report.Known != 2 || len(report.Skipped) != 0 {
		t.Fatalf("%+v", report)
	}
	if left := must(os.ReadDir(again))(t); len(left) != 0 || !bytes.Equal(bytesOf(t, log), before) {
		t.Fatal("the slips were not dropped as known, or the log grew")
	}
	goodAudit(t, log, rollRules)
}

// keeper_roll_changes_no_answer, on real files: the same calls at the same times on a log that
// rolls every 3 records and on one that never rolls. Every answer, every refusal and every list of
// requests must be the same, request for request (the ids differ: an id is a stamp).
func TestAKeeperThatRollsAnswersEveryCallAsAKeeperWithOneFile(t *testing.T) {
	inForms(t, testAKeeperThatRollsAnswersEveryCallAsAKeeperWithOneFile)
}

func testAKeeperThatRollsAnswersEveryCallAsAKeeperWithOneFile(t *testing.T, form string) {
	dir := t.TempDir()
	paths := map[string]string{"rolls": filepath.Join(dir, "rolls.json"), "one": filepath.Join(dir, "one.json")}
	if err := errors.Join(Init(paths["rolls"], 3), Init(paths["one"])); err != nil {
		t.Fatal(err)
	}
	ids := map[string][]string{}
	type step struct {
		kind string
		at   int
		arg  string
	}
	steps := []step{{"ask", 0, "notes"}, {"ask", 0, "wires"}, {"ask", 0, "two"}, {"act", 0, ""}, {"approve", 1, "person:ana"}, {"approve", 2, "person:bo"},
		{"act", 0, ""}, {"act", 2, ""}, {"ask", 0, "notes"}, {"approve", 2, "person:bo"}, {"approve", 2, "agent:a"}, {"deny", 2, "person:cy"},
		{"act", 1, ""}, {"approve", 2, "person:ana"}, {"ask", 0, "wires"}, {"fail-act", 3, ""}, {"resolve", 3, ""}, {"deny", 4, "person:ana"},
		{"act", 4, ""}, {"approve", 4, "person:ana"}, {"ask", 0, "notes"}, {"die", 5, ""}, {"act", 5, ""}, {"ask", 0, "nothing"}, {"resolve", 5, ""},
		{"act", 1, ""}, {"approve", 1, "person:ana"}, {"ask", 0, "notes"}, {"act", 6, ""}, {"resolve", 0, ""}, {"act", 9, ""}}
	one := func(name string, s step, n int) string {
		path, mine := paths[name], ids[name]
		id := strings.Repeat("f", 64)
		if s.kind != "ask" && s.at < len(mine) {
			id = mine[s.at]
		}
		said := func(v any, err error) string {
			if err != nil {
				return "refused: " + err.Error()
			}
			return fmt.Sprint(v)
		}
		switch s.kind {
		case "ask":
			id, err := Request(path, rollRules, "agent:a", fmt.Sprintf("step %d", n), s.arg, map[string]any{"n": n}, when(n))
			if err == nil {
				ids[name] = append(mine, id)
			}
			return said("asked", err)
		case "approve", "deny":
			secret := ""
			if s.arg == "person:ana" {
				secret = sk
			}
			q, err := Answer(path, rollRules, s.kind, id, s.arg, secret, when(n))
			return said(fmt.Sprint(q.Status, q.Approvals), err)
		case "act":
			return said(Act(path, rollRules, id, func(q gate.RequestInfo) (any, error) { return q.Data, nil }, when(n)))
		case "fail-act":
			return said(Act(path, rollRules, id, func(gate.RequestInfo) (any, error) { return nil, errors.New("division by zero") }, when(n)))
		case "die": // the start is written and nothing after it
			_, err := UpdateWith(path, rollRules, func(l []chain.Link) ([]chain.Link, error) { return gate.Start(rollRules, l, id, when(n)) })
			return said("died", err)
		}
		q, err := Resolve(path, rollRules, id, "person:ops", "seen", "", when(n))
		return said(q.Status, err)
	}
	rows := func(name string) string {
		out := []string{}
		for _, q := range must(Requests(paths[name], rollRules))(t) {
			v := q.Value()
			delete(v, "id")
			out = append(out, fmt.Sprint(v))
		}
		return strings.Join(out, "\n")
	}
	open := func(name string) string {
		out := []int{}
		for _, q := range must(Pending(paths[name], rollRules))(t) {
			for i, id := range ids[name] {
				if id == q.ID {
					out = append(out, i)
				}
			}
		}
		return fmt.Sprint(out)
	}
	for n, s := range steps {
		a, b := one("rolls", s, n), one("one", s, n)
		if a != b {
			t.Fatalf("step %d %v: %q in several files, %q in one", n, s, a, b)
		}
		if rows("rolls") != rows("one") || open("rolls") != open("one") {
			t.Fatalf("step %d %v: the requests differ:\n%s\n\n%s", n, s, rows("rolls"), rows("one"))
		}
	}
	if len(must(Parts(paths["rolls"]))(t)) < 5 || len(must(Parts(paths["one"]))(t)) != 1 {
		t.Fatal(sizes(t, paths["rolls"]))
	}
	goodAudit(t, paths["rolls"], rollRules)
	goodAudit(t, paths["one"], rollRules)
	for i, a := range ids["rolls"] {
		x, y := must(Find(paths["rolls"], rollRules, a))(t), must(Find(paths["one"], rollRules, ids["one"][i]))(t)
		x.ID = y.ID
		if !reflect.DeepEqual(x, y) {
			t.Fatalf("%+v\n%+v", x, y)
		}
	}
}

// keeper_roll_refused_call_changes_no_file: the stamp a user kept stays the last stamp.
func TestACallThatIsRefusedRollsNothing(t *testing.T) {
	log := rollLog(t, 3)
	id := note(t, log, 0)
	full := bytesOf(t, log)
	_, err := Request(log, rollRules, "agent:a", "no such rule", "nothing", nil, when(1))
	refused(t, err, "unknown rule")
	_, err = Act(log, rollRules, id, func(gate.RequestInfo) (any, error) { return 1, nil }, when(1))
	refused(t, err, "done, not allowed")
	if r := must(Ingest(log, rollRules, filepath.Join(filepath.Dir(log), "inbox"), nil))(t); len(r.Taken)+len(r.Refused)+r.Known != 0 {
		t.Fatal(r)
	}
	if !bytes.Equal(bytesOf(t, log), full) || namesIn(t, filepath.Dir(log)) != "log.json" {
		t.Fatal("a refused call changed a file")
	}
}

// ---- the plain functions ----
// A program that reads the whole history from the one file (the toolbox and the kept machine do)
// must be refused, not handed the newest file as if it were everything.
func TestLoadAndUpdateWithoutTheRulesRefuseALogInSeveralFiles(t *testing.T) {
	log := rollLog(t, 3)
	note(t, log, 0)
	plain := func(n int) func([]chain.Link) ([]chain.Link, error) {
		return func(l []chain.Link) ([]chain.Link, error) {
			return gate.Request(rollRules, l, "agent:a", "plain", "notes", when(n), nil)
		}
	}
	must(Update(log, plain(1)))(t) // full, and not rolled
	if namesIn(t, filepath.Dir(log)) != "log.json" || len(must(Load(log))(t)) != 4 {
		t.Fatal("Update rolled the log over")
	}
	ask(t, log, "rolls", "notes", nil, 2)
	if namesIn(t, filepath.Dir(log)) != "log.json log.json.1" {
		t.Fatal(namesIn(t, filepath.Dir(log)))
	}
	_, err := Load(log)
	refused(t, err, "goes on from an older file")
	before := bytesOf(t, log)
	_, err = Update(log, plain(3))
	refused(t, err, "goes on from an older file")
	if _, err := os.Lstat(log + ".lock"); err == nil || !bytes.Equal(bytesOf(t, log), before) {
		t.Fatal("the refused update left something")
	}
	if newest := must(LoadRolled(log))(t); len(newest) != 2 || gate.Carried(newest)["file"] != 1.0 {
		t.Fatal(newest)
	}
	if len(must(Load(log+".1"))(t)) != 4 { // the old file is a whole log of its own
		t.Fatal("the old file")
	}
}

func TestTheLimitIsKeptInTheFileAndOnlyAGoodOneIsTaken(t *testing.T) {
	dir := t.TempDir()
	log := filepath.Join(dir, "log.json")
	for _, bad := range []int{1, -3, 1 << 53} {
		refused(t, Init(log, bad), "a limit is a whole number")
		_, err := OpenLog(log, bad)
		refused(t, err, "a limit is a whole number")
	}
	if namesIn(t, dir) != "" {
		t.Fatal(namesIn(t, dir))
	}
	if made := must(OpenLog(log, 4))(t); !made {
		t.Fatal("not made")
	}
	if made := must(OpenLog(log, 9))(t); made || storedOf(t, log)["limit"] != 4.0 {
		t.Fatal("a log that exists was given another limit")
	}
	ask(t, log, "kept", "notes", nil, 0)
	keys := func() string {
		var order []string
		dec := json.NewDecoder(bytes.NewReader(bytesOf(t, log)))
		dec.Token()
		for dec.More() {
			key, _ := dec.Token()
			order = append(order, key.(string))
			var skip json.RawMessage
			dec.Decode(&skip)
		}
		return strings.Join(order, " ")
	}
	if storedOf(t, log)["limit"] != 4.0 || keys() != "log head limit" {
		t.Fatal(keys())
	}
	if err := SetLimit(log, 0); err != nil { // never
		t.Fatal(err)
	}
	for n := 1; n < 4; n++ {
		note(t, log, n)
	}
	if namesIn(t, dir) != "log.json" || storedOf(t, log)["limit"] != 0.0 || len(must(Load(log))(t)) != 10 {
		t.Fatal("a limit of 0 did not mean never")
	}
	if err := SetLimit(log); err != nil || keys() != "log head" {
		t.Fatal(err, keys())
	}
	refused(t, SetLimit(log, 1), "a limit is a whole number")
	refused(t, Save(log, must(Load(log))(t), 1), "a limit is a whole number")
	good := bytesOf(t, log)
	cut := bytes.TrimSuffix(bytes.TrimSpace(good), []byte("}"))
	for _, bad := range []string{"1", `"4"`, "2.5", "true", "4.0", "4e0", "-2", "9007199254740992"} {
		os.WriteFile(log, append(append([]byte{}, cut...), []byte(`, "limit": `+bad+"}")...), 0o644)
		_, err := Requests(log, rollRules)
		refused(t, err, "cannot read a log")
	}
	for _, fine := range []string{"null", "0", "2", "9007199254740991"} {
		os.WriteFile(log, append(append([]byte{}, cut...), []byte(`, "limit": `+fine+"}")...), 0o644)
		if _, err := Requests(log, rollRules); err != nil {
			t.Fatal(fine, err)
		}
	}
}

func TestSetLimitIsOneWriterAmongTheOthers(t *testing.T) {
	log := rollLog(t)
	ask(t, log, "first", "notes", nil, 0)
	wait, tick := Wait, clock
	defer func() { Wait, clock = wait, tick }()
	// while another writer holds the lock it is refused, and what that writer adds is there after
	Wait = 0
	_, err := UpdateWith(log, rollRules, func(links []chain.Link) ([]chain.Link, error) {
		refused(t, SetLimit(log, 9), "is locked by another writer")
		return gate.Request(rollRules, links, "agent:a", "second", "notes", when(1), nil)
	})
	Wait = wait
	if _, named := storedOf(t, log)["limit"]; err != nil || named || whatsOf(t, log) != "first=allowed second=allowed" {
		t.Fatal(err, named, whatsOf(t, log))
	}
	// another writer that saves just before SetLimit has the lock loses nothing
	clock = func() time.Time {
		clock = tick
		ask(t, log, "third", "notes", nil, 2)
		return tick()
	}
	if err := SetLimit(log, 9); err != nil {
		t.Fatal(err)
	}
	if whatsOf(t, log) != "first=allowed second=allowed third=allowed" || storedOf(t, log)["limit"] != 9.0 {
		t.Fatal(whatsOf(t, log), storedOf(t, log)["limit"])
	}
}

// A log from before this change names no limit. It never rolls over, and every byte the keeper
// writes into it is what the keeper of before wrote: the two names, in their order.
func TestALogWithNoLimitIsWrittenAsItAlwaysWas(t *testing.T) {
	dir := t.TempDir()
	log, r := filepath.Join(dir, "log.json"), rules(t)
	os.WriteFile(log, bytesOf(t, filepath.Join(fixture, "fixture-log.json")), 0o644)
	links := must(Load(log))(t)
	goodAudit(t, log, r)
	must(UpdateWith(log, r, func(l []chain.Link) ([]chain.Link, error) { return l, nil }))(t) // a save that adds nothing
	type link struct {
		Entry any    `json:"entry"`
		Prev  string `json:"prev"`
		Seal  string `json:"seal"`
	}
	before := struct {
		Log  []link `json:"log"`
		Head string `json:"head"`
	}{Head: chain.Head(links)}
	for _, l := range links {
		before.Log = append(before.Log, link{l.Entry, l.Prev, l.Seal})
	}
	want, _ := json.MarshalIndent(before, "", " ")
	if !bytes.Equal(bytesOf(t, log), append(want, '\n')) {
		t.Fatal("a log with no limit is not written as before")
	}
	plain := filepath.Join(dir, "plain.json")
	if err := Init(plain); err != nil || string(bytesOf(t, plain)) != "{\n \"log\": [],\n \"head\": \""+chain.Genesis+"\"\n}\n" {
		t.Fatal(err, string(bytesOf(t, plain)))
	}
	for n := 0; n < 12; n++ {
		note(t, plain, n)
	}
	stored := storedOf(t, plain)
	if namesIn(t, dir) != "log.json plain.json" || len(must(Load(plain))(t)) != 36 || len(stored) != 2 {
		t.Fatal(namesIn(t, dir))
	}
	held := must(Load(plain))(t)
	if rebuilt := must(chain.Build(chain.Entries(held)))(t); !reflect.DeepEqual(rebuilt, held) {
		t.Fatal("the stamps are not those of a plain chain from the start")
	}
}

// What a keeper from before this change does: it asks the file for "log" and "head". A file that
// goes on from another has no "log". And the same links under the old name are not a log.
func TestAFileThatGoesOnFromAnotherHasNoLogAndIsNoLogUnderThatName(t *testing.T) {
	inForms(t, testAFileThatGoesOnFromAnotherHasNoLogAndIsNoLogUnderThatName, "new", "old")
}

func testAFileThatGoesOnFromAnotherHasNoLogAndIsNoLogUnderThatName(t *testing.T, form string) {
	log := rollLog(t, 3)
	note(t, log, 0)
	note(t, log, 1)
	stored := storedOf(t, log)
	own, first := "rolled", storedOf(t, log+".1")
	if form == "new" {
		own = "goes_on"
	}
	if len(stored) != 3 || stored[own] == nil || len(first) != 3 || first["log"] == nil {
		t.Fatal(stored, first)
	}
	as := filepath.Join(filepath.Dir(log), "as-log.json")
	for _, wrong := range []map[string]any{{"log": stored[own]}, {"rolled": stored[own]}, {"goes_on": stored[own]}, {"rolled": first["log"]}, {"goes_on": first["log"]},
		{"log": []any{}, own: stored[own]}, {"rolled": stored[own], "goes_on": stored[own]}, {}} {
		words, head := "does not hold a log", stored["head"]
		if reflect.DeepEqual(wrong[nameIn(wrong)], first["log"]) {
			head = first["head"]
		}
		if len(wrong) != 1 {
			words = "cannot read a log from"
		}
		good := len(wrong) == 1 && nameIn(wrong) == own && head == stored["head"]
		wrong["head"] = head
		os.WriteFile(as, must(json.Marshal(wrong))(t), 0o644)
		if _, err := LoadRolled(as); good && err != nil || !good && (err == nil || !strings.Contains(err.Error(), words)) {
			t.Fatal(own, wrong, err)
		}
	}
}

// ---- real kills at each moment of a roll-over ----
// TestRollChild is the child, and does nothing when the test program is run as usual. It files
// requests named save-<n>, says TRY <n> before each and ACK <n> after. While it files number
// `die`, which is the one that rolls the log over, it kills itself at `moment`:
//
//	0 before the old file gets its second name           4 after the new file's temporary file is synced
//	1 after that name is made, under a name of its own   5 after the new file is renamed over the log
//	2 after it is renamed to <log>.<n>                   6 after the folder is synced the second time
//	3 after the folder is synced
func TestRollChild(t *testing.T) {
	spec := strings.Split(os.Getenv("KEEPER_ROLL_CHILD"), ",")
	if len(spec) != 5 {
		return
	}
	log := spec[0]
	first, _ := strconv.Atoi(spec[1])
	count, _ := strconv.Atoi(spec[2])
	die, _ := strconv.Atoi(spec[3])
	moment, _ := strconv.Atoi(spec[4])
	now, syncs := first, 0
	stop := func(at int) {
		if now == die && moment == at {
			killSelf()
		}
	}
	link, rename, sync := linkFile, renameFile, syncFile
	linkFile = func(from, to string) error {
		if from == log {
			stop(0)
		}
		err := link(from, to)
		if from == log {
			stop(1)
		}
		return err
	}
	renameFile = func(from, to string) error {
		err := rename(from, to)
		if rest := strings.TrimPrefix(to, log+"."); rest != to && strings.Trim(rest, "0123456789") == "" {
			stop(2)
		}
		if to == log {
			stop(5)
		}
		return err
	}
	syncFile = func(f *os.File) error {
		err := sync(f)
		if now == die {
			syncs++
			stop(map[int]int{1: 3, 2: 4, 3: 6}[syncs])
		}
		return err
	}
	out := bufio.NewWriter(os.Stdout)
	for n := first; n < first+count; n++ {
		now, syncs = n, 0
		fmt.Fprintln(out, "TRY", n)
		out.Flush()
		if _, err := Request(log, storageRules, "agent:a", "save-"+strconv.Itoa(n), "notes", nil); err != nil {
			fmt.Fprintln(out, "ERR", err)
			out.Flush()
			os.Exit(3)
		}
		fmt.Fprintln(out, "ACK", n)
		out.Flush()
	}
	os.Exit(0)
}

func rollChild(t *testing.T, log string, first, count, die, moment int) (*exec.Cmd, *bufio.Reader) {
	t.Helper()
	c := exec.Command(os.Args[0], "-test.run=^TestRollChild$")
	c.Env = append(os.Environ(), fmt.Sprintf("KEEPER_ROLL_CHILD=%s,%d,%d,%d,%d", log, first, count, die, moment))
	pipe := must(c.StdoutPipe())(t)
	if err := c.Start(); err != nil {
		t.Fatal(err)
	}
	return c, bufio.NewReader(pipe)
}

func saves(t *testing.T, log string) []int {
	t.Helper()
	got := []int{}
	for _, q := range must(Requests(log, storageRules))(t) {
		n, err := strconv.Atoi(strings.TrimPrefix(q.What, "save-"))
		if err != nil {
			n = -1
		}
		got = append(got, n)
	}
	return got
}

// The table of kill points in specs/level-neg2/STORAGE.md, "A log that goes on in a new file". Up
// to the rename of the new file the log is not rolled; from it on it is rolled and the old file
// is whole. In neither case is anything lost, and the next writer goes on.
func TestAWriterKilledAtEachMomentOfARollOverLeavesALogThatIsRolledOrIsNot(t *testing.T) {
	for moment := 0; moment < 7; moment++ {
		log := rollLog(t, 4)
		dir := filepath.Dir(log)
		for n := 0; n < 4; n++ {
			must(Request(log, storageRules, "agent:a", "save-"+strconv.Itoa(n), "notes", nil))(t)
		}
		full := bytesOf(t, log)
		c, r := rollChild(t, log, 4, 1, 4, moment)
		tried, acked := said(t, r)
		if err := c.Wait(); err == nil || c.ProcessState.ExitCode() != -1 || fmt.Sprint(tried, acked) != "[4] []" {
			t.Fatalf("moment %d: the child was not killed while it saved: %v, tried %v, saved %v", moment, err, tried, acked)
		}
		rolled := moment >= 5
		if !rolled && !bytes.Equal(bytesOf(t, log), full) {
			t.Fatalf("moment %d: a byte of the log changed", moment)
		}
		ClearDeadLock(log) // the dead writer's lock, and the files of its own
		names := namesIn(t, dir)
		if moment < 2 && names != "log.json" {
			t.Fatalf("moment %d: left behind: %s", moment, names)
		}
		if moment >= 2 && (names != "log.json log.json.1" || !bytes.Equal(bytesOf(t, log+".1"), full)) {
			t.Fatalf("moment %d: %s, or the old file is not the log as it stood", moment, names)
		}
		if moment >= 2 && moment < 5 { // a second name, which nothing reads
			if nameIn(storedOf(t, log)) != "log" || !sameFile(log, log+".1") {
				t.Fatalf("moment %d: the log is rolled, or the old name is another file", moment)
			}
		}
		goodAudit(t, log, storageRules)
		want, files := "[0 1 2 3]", 1
		if rolled {
			want, files = "[0 1 2 3 4]", 2
		}
		if got := fmt.Sprint(saves(t, log)); got != want || len(must(Parts(log))(t)) != files {
			t.Fatalf("moment %d: the log holds %s in %s", moment, got, sizes(t, log))
		}
		// the next writer goes on: it rolls the log over if the dead one had not
		must(Request(log, storageRules, "agent:a", "save-next", "notes", nil))(t)
		if namesIn(t, dir) != "log.json log.json.1" || !bytes.Equal(bytesOf(t, log+".1"), full) || sameFile(log, log+".1") {
			t.Fatalf("moment %d: after the next writer: %s", moment, namesIn(t, dir))
		}
		goodAudit(t, log, storageRules)
		got := saves(t, log)
		if len(must(Parts(log))(t)) != 2 || got[len(got)-1] != -1 || len(got) != files+4 {
			t.Fatalf("moment %d: after the next writer the log holds %v in %s", moment, got, sizes(t, log))
		}
	}
}

// Every save is a roll-over or next to one (a limit of 2), and the kill comes from outside.
func TestWritersKilledAtMomentsNobodyChoseWhileTheLogRollsOverAgainAndAgain(t *testing.T) {
	log := rollLog(t, 2)
	held, rng := []int{}, rand.New(rand.NewSource(20261207))
	for i := 0; i < 10; i++ {
		c, r := rollChild(t, log, len(held), 400, -1, -1)
		line, _ := r.ReadString('\n') // it has started its first save
		if strings.TrimSpace(line) != "TRY "+strconv.Itoa(len(held)) {
			t.Fatalf("the child began with %q", line)
		}
		time.Sleep(time.Duration(rng.Intn(50000)) * time.Microsecond)
		_ = c.Process.Kill()
		tried, acked := said(t, r)
		tried = append([]int{len(held)}, tried...)
		if err := c.Wait(); err == nil || c.ProcessState.ExitCode() != -1 {
			t.Fatalf("the child was not killed: %v", err)
		}
		ClearDeadLock(log)
		goodAudit(t, log, storageRules)
		got := saves(t, log)
		old, fresh := fmt.Sprint(append(append([]int{}, held...), acked...)), fmt.Sprint(append(append([]int{}, held...), tried...))
		if s := fmt.Sprint(got); s != old && s != fresh {
			t.Fatalf("neither the old content nor the new: the log holds %v, saved %s, tried %s", got, old, fresh)
		}
		held = got
		files := len(must(Parts(log))(t))
		allowed := map[string]bool{"log.json": true}
		for n := 1; n <= files; n++ { // one name ahead may be left
			allowed[fmt.Sprintf("log.json.%d", n)] = true
		}
		names := strings.Fields(namesIn(t, filepath.Dir(log)))
		for _, name := range names {
			if !allowed[name] {
				t.Fatalf("left beside the log: %v", names)
			}
		}
		if len(names) < files {
			t.Fatalf("a file of the log is gone: %v", names)
		}
	}
	if len(held) <= 10 {
		t.Fatal("the writers wrote too little for this test to mean anything:", held)
	}
}

// The old file's new name must be on disk before the new file takes the name of the log: or a
// power cut could leave the new file with no file before it. So a failed sync there stops the call.
func TestARollOverWhoseFolderSyncFailsWritesNothing(t *testing.T) {
	log := rollLog(t, 3)
	note(t, log, 0)
	full := bytesOf(t, log)
	_, stop := folderSyncAnswers(t, syscall.EIO)
	_, err := Request(log, rollRules, "agent:a", "not written", "notes", nil, when(1))
	stop()
	refused(t, err, "could not be put on disk")
	if !strings.Contains(err.Error(), "nothing was written") || isInPlace(err) {
		t.Fatal(err)
	}
	if !bytes.Equal(bytesOf(t, log), full) || namesIn(t, filepath.Dir(log)) != "log.json log.json.1" || !sameFile(log, log+".1") {
		t.Fatal("the log changed, or the old name is not the log itself:", namesIn(t, filepath.Dir(log)))
	}
	if whatsOf(t, log) != "note-0=done" {
		t.Fatal(whatsOf(t, log))
	}
	ask(t, log, "written", "notes", nil, 1)
	goodAudit(t, log, rollRules)
	if len(must(Parts(log))(t)) != 2 || !bytes.Equal(bytesOf(t, log+".1"), full) {
		t.Fatal(sizes(t, log))
	}
}

func TestAFileInTheWayOfTheOldFileIsReplacedOnlyWhenItIsThisLog(t *testing.T) {
	log := rollLog(t, 3)
	note(t, log, 0)
	full := bytesOf(t, log)
	os.WriteFile(log+".1", []byte("somebody's notes\n"), 0o644)
	_, err := Request(log, rollRules, "agent:a", "stopped", "notes", nil, when(1))
	refused(t, err, "is in the way")
	if !bytes.Equal(bytesOf(t, log), full) || string(bytesOf(t, log+".1")) != "somebody's notes\n" || namesIn(t, filepath.Dir(log)) != "log.json log.json.1" {
		t.Fatal("something was written:", namesIn(t, filepath.Dir(log)))
	}
	// an earlier length of this very log: what a killed roll-over leaves when a keeper that does not roll wrote since
	if err := Save(log+".1", must(Load(log))(t)[:2]); err != nil {
		t.Fatal(err)
	}
	ask(t, log, "goes on", "notes", nil, 1)
	goodAudit(t, log, rollRules)
	if !bytes.Equal(bytesOf(t, log+".1"), full) || len(must(Parts(log))(t)) != 2 {
		t.Fatal(sizes(t, log))
	}
}

// A whole log stands at the name, no longer than this one, and it is not an earlier length of it.
func TestAnotherLogInTheWayOfTheOldFileIsNotReplaced(t *testing.T) {
	log := rollLog(t, 3)
	note(t, log, 0)
	if err := Init(log + ".1"); err != nil {
		t.Fatal(err)
	}
	ask(t, log+".1", "somebody's note", "notes", nil, 0)
	full, theirs := bytesOf(t, log), bytesOf(t, log+".1")
	_, err := Request(log, rollRules, "agent:a", "stopped", "notes", nil, when(1))
	refused(t, err, "is in the way")
	if !bytes.Equal(bytesOf(t, log), full) || !bytes.Equal(bytesOf(t, log+".1"), theirs) || namesIn(t, filepath.Dir(log)) != "log.json log.json.1" {
		t.Fatal("something was written:", namesIn(t, filepath.Dir(log)))
	}
}

// The last guard, for a change made by hand, holds at the save that rolls the log over too.
func TestAChangeThatAddsWhatNoLogMayHoldRollsNothing(t *testing.T) {
	log := rollLog(t, 3)
	note(t, log, 0)
	full := bytesOf(t, log)
	_, err := UpdateWith(log, rollRules, func(links []chain.Link) ([]chain.Link, error) {
		return chain.Append(links, map[string]any{"who": "x", "n": float64(1 << 53)})
	})
	refused(t, err, "whole number beyond")
	if !bytes.Equal(bytesOf(t, log), full) || namesIn(t, filepath.Dir(log)) != "log.json" {
		t.Fatal("something was written:", namesIn(t, filepath.Dir(log)))
	}
}

// ---- the checker: no carry record is believed ----
// rolled3 is a log in three files whose newest holds the carry record and one request that
// nothing refers to, so that a forger can rewrite the carry and seal the file again.
func rolled3(t *testing.T) (log, rulesFile, wire string) {
	t.Helper()
	log = rollLog(t, 5)
	wire = ask(t, log, "wire 100", "wires", map[string]any{"amount": 100}, 0)
	note(t, log, 1)
	ask(t, log, "pad", "notes", nil, 2) // five records: full
	note(t, log, 3)
	ask(t, log, "pad 2", "notes", nil, 4) // the carry record and four: full
	ask(t, log, "last", "notes", nil, 5)
	if sizes(t, log) != "5 5 2" {
		t.Fatal(sizes(t, log))
	}
	goodAudit(t, log, rollRules)
	rulesFile = filepath.Join(filepath.Dir(log), "rules.json")
	os.WriteFile(rulesFile, []byte(rollRulesJSON), 0o644)
	return log, rulesFile, wire
}

func writeLinks(t *testing.T, file, name string, entries []any, limit any) {
	t.Helper()
	links := must(chain.Build(entries))(t)
	list := []any{}
	for _, l := range links {
		list = append(list, map[string]any{"entry": l.Entry, "prev": l.Prev, "seal": l.Seal})
	}
	out := map[string]any{name: list, "head": chain.Head(links)}
	if limit != nil {
		out["limit"] = limit
	}
	os.WriteFile(file, must(json.Marshal(out))(t), 0o644)
}

func entriesOf(t *testing.T, file string) []any {
	t.Helper()
	out, stored := []any{}, storedOf(t, file)
	for _, l := range stored[nameIn(stored)].([]any) {
		out = append(out, l.(map[string]any)["entry"])
	}
	return out
}

// forge rewrites the carry record of the newest file and seals the whole file again, as a
// tamperer who can compute every stamp would.
func forge(t *testing.T, log string, change func(d map[string]any)) {
	t.Helper()
	entries, stored := entriesOf(t, log), storedOf(t, log)
	change(entries[0].(map[string]any)["detail"].(map[string]any))
	writeLinks(t, log, nameIn(stored), entries, stored["limit"])
}

// pythonChecker runs verify/verify.py: the exit code and the verdict, or false where there is no python3.
func pythonChecker(t *testing.T, log, rulesFile string) (int, map[string]any, bool) {
	t.Helper()
	python, err := exec.LookPath("python3")
	if err != nil {
		return 0, nil, false
	}
	c := exec.Command(python, filepath.Join(repoRoot, "verify", "verify.py"), log, rulesFile)
	out, _ := c.Output()
	var verdict map[string]any
	if json.Unmarshal(out, &verdict) != nil {
		t.Fatalf("the Python checker said %q", out)
	}
	return c.ProcessState.ExitCode(), verdict, true
}

// bothRefuse: this keeper's audit refuses the log with this reason, and the Python checker with
// the very same words.
func bothRefuse(t *testing.T, log, rulesFile, reason string, exact bool) Verdict {
	t.Helper()
	v := Audit(log, rollRules)
	if v.Ok || !strings.Contains(v.Reason, reason) || (exact && v.Reason != reason) {
		t.Fatalf("audit: %+v, want %q", v, reason)
	}
	if code, verdict, ran := pythonChecker(t, log, rulesFile); ran && (code != 1 || verdict["ok"] != false || verdict["reason"] != v.Reason || verdict["at"] != float64(v.At)) {
		t.Fatalf("the Python checker says %v, this keeper %+v", verdict, v)
	}
	return v
}

func TestAuditAcceptsALogInSeveralFilesAndSoDoesThePythonChecker(t *testing.T) {
	inForms(t, testAuditAcceptsALogInSeveralFilesAndSoDoesThePythonChecker)
}

func testAuditAcceptsALogInSeveralFilesAndSoDoesThePythonChecker(t *testing.T, form string) {
	log, rulesFile, _ := rolled3(t)
	goodAudit(t, log, rollRules)
	goodAudit(t, log+".1", rollRules) // the old files are logs of their own, and check out alone
	if code, verdict, ran := pythonChecker(t, log, rulesFile); ran {
		want := map[string]any{"checker": "python", "ok": true, "reason": "", "records": 12.0, "head": storedOf(t, log)["head"], "files": 3.0}
		if code != 0 || !reflect.DeepEqual(verdict, want) {
			t.Fatal(code, verdict)
		}
	}
}

func TestAuditRefusesACarryRecordThatIsNotWhatTheOldFileGives(t *testing.T) {
	inForms(t, testAuditRefusesACarryRecordThatIsNotWhatTheOldFileGives, "new", "old")
}

// endedAs is a row of `ended`: a request of agent:a that is done.
func endedAs(id, rule string) map[string]any {
	return map[string]any{"id": id, "who": "agent:a", "rule": rule, "how": "done"}
}

func testAuditRefusesACarryRecordThatIsNotWhatTheOldFileGives(t *testing.T, form string) {
	list := func(x any) []any { return x.([]any) }
	obj := func(x any) map[string]any { return x.(map[string]any) }
	f, a, e := strings.Repeat("f", 64), strings.Repeat("a", 64), strings.Repeat("e", 64)
	row := func(d map[string]any) map[string]any { return obj(list(d["ended"])[0]) }
	type forgery struct {
		name   string
		change func(d map[string]any, wire string)
		reason string
	}
	forgeries := []forgery{
		{"an open request dropped", func(d map[string]any, wire string) { d["open"] = []any{} },
			"drops an open request of the file before it"},
		{"an open request altered: the amount", func(d map[string]any, wire string) { obj(obj(list(d["open"])[0])["data"])["amount"] = 9 },
			"alters an open request of the file before it"},
		{"an open request altered: waiting made allowed", func(d map[string]any, wire string) { obj(list(d["open"])[0])["status"] = "allowed" },
			"alters an open request of the file before it"},
		{"an open request altered: an approval added", func(d map[string]any, wire string) { obj(list(d["open"])[0])["approvals"] = []any{"person:ana"} },
			"alters an open request of the file before it"},
		{"an open request altered: true where the number 1 stood", func(d map[string]any, wire string) { obj(obj(list(d["open"])[0])["data"])["amount"] = true },
			"alters an open request of the file before it"},
		{"an open request nobody asked for", func(d map[string]any, wire string) {
			extra := map[string]any{}
			for key, v := range obj(list(d["open"])[0]) {
				extra[key] = v
			}
			extra["id"], extra["status"] = e, "allowed"
			d["open"] = append(list(d["open"]), extra)
		}, "holds an open request the file before it does not"},
		{"the open requests in another order", func(d map[string]any, wire string) {
			rows := list(d["open"])
			rows[0], rows[1] = rows[1], rows[0]
		}, "does not hold the open requests in their order"},
		{"the count of records changed", func(d map[string]any, wire string) { d["records"] = d["records"].(float64) + 1 },
			"does not count the records before it rightly"},
		{"a name the keeper does not write", func(d map[string]any, wire string) { d["more"] = 1 },
			"the carry record is not the one the file before it gives"},
	}
	of := []forgery{
		{"a finished request the old file does not hold", func(d map[string]any, wire string) { d["ended"] = append(list(d["ended"]), endedAs(f, "notes")) },
			"claims a finished request the file before it does not show"},
		{"an open request moved to the finished: the wire called done", func(d map[string]any, wire string) {
			d["open"], d["ended"] = []any{}, append(list(d["ended"]), endedAs(wire, "wires"))
		}, "claims a finished request the file before it does not show"},
		{"a finished request left out", func(d map[string]any, wire string) { d["ended"] = list(d["ended"])[1:] },
			"leaves out a finished request of the file before it"},
		{"another ending", func(d map[string]any, wire string) { row(d)["how"] = "failed" }, "claims a finished request the file before it does not show"},
		{"another asker", func(d map[string]any, wire string) { row(d)["who"] = "agent:z" }, "alters a finished request of the file before it"},
		{"a key", func(d map[string]any, wire string) { row(d)["key"] = "k1" }, "alters a finished request of the file before it"},
		{"a machine", func(d map[string]any, wire string) { row(d)["machine"] = "run" }, "alters a finished request of the file before it"},
		{"a slip", func(d map[string]any, wire string) { row(d)["slip"] = a }, "alters a finished request of the file before it"},
	}
	if form == "old" {
		of = []forgery{
			{"a finished key the old file does not hold", func(d map[string]any, wire string) {
				notes := obj(obj(d["finished"])["notes"])
				notes["done"] = append(list(notes["done"]), f)
			}, "claims a finished request the file before it does not show"},
			{"an open request moved to finished: the wire called done", func(d map[string]any, wire string) {
				d["open"] = []any{}
				obj(d["finished"])["wires"] = map[string]any{"done": []any{wire}}
			}, "claims a finished request the file before it does not show"},
			{"a finished key left out", func(d map[string]any, wire string) {
				notes := obj(obj(d["finished"])["notes"])
				notes["done"] = list(notes["done"])[1:]
			}, "leaves out a finished request of the file before it"},
			{"a finished request filed under another ending", func(d map[string]any, wire string) {
				notes := obj(obj(d["finished"])["notes"])
				notes["failed"], notes["done"] = list(notes["done"])[:1], list(notes["done"])[1:]
			}, "claims a finished request the file before it does not show"},
			{"a slip claimed as taken", func(d map[string]any, wire string) { d["slips"] = append(list(d["slips"]), a) },
				"does not hold the slips the file before it took"},
		}
	}
	for _, c := range append(forgeries, of...) {
		log, rulesFile, wire := rolled3(t)
		forge(t, log, func(d map[string]any) { c.change(d, wire) })
		if alone := gate.Audit(rollRules, must(LoadRolled(log))(t)); !alone.Ok { // the forged file is a good log taken alone
			t.Fatalf("%s: the forged file does not check out alone: %+v", c.name, alone)
		}
		v := bothRefuse(t, log, rulesFile, c.reason, false)
		if !strings.HasSuffix(v.Reason, "(in "+log+")") || v.At != 0 {
			t.Fatalf("%s: %+v", c.name, v)
		}
	}
}

// Until 25 Dec 2026 Act believed the carry record, and ran a request put there by hand.
func TestActRunsNothingOnALogThatDoesNotCheckOut(t *testing.T) {
	inForms(t, testActRunsNothingOnALogThatDoesNotCheckOut)
}

func testActRunsNothingOnALogThatDoesNotCheckOut(t *testing.T, form string) {
	fake := strings.Repeat("e", 64)
	row := func(d map[string]any) map[string]any { return d["open"].([]any)[0].(map[string]any) }
	for _, c := range []struct {
		name, reason string
		id           func(wire string) string
		change       func(d map[string]any)
	}{
		{"a request nobody asked for", "holds an open request the file before it does not", func(string) string { return fake }, func(d map[string]any) {
			extra := map[string]any{}
			for key, v := range row(d) {
				extra[key] = v
			}
			extra["id"], extra["status"] = fake, "allowed"
			d["open"] = append(d["open"].([]any), extra)
		}},
		{"a waiting request made allowed", "alters an open request of the file before it", func(wire string) string { return wire },
			func(d map[string]any) { row(d)["status"], row(d)["approvals"] = "allowed", []any{"person:ana"} }},
	} {
		log, _, wire := rolled3(t)
		forge(t, log, c.change)
		id, before, dir := c.id(wire), bytesOf(t, log), namesIn(t, filepath.Dir(log))
		if got := must(Find(log, rollRules, id))(t); got.Status != gate.Allowed { // a look still tells what the file says
			t.Fatalf("%s: %+v", c.name, got)
		}
		_, err := Act(log, rollRules, id, func(gate.RequestInfo) (any, error) { t.Errorf("%s: it ran", c.name); return nil, nil }, when(50))
		refused(t, err, "keeper: the log does not check out, and nothing was run: the carry record "+c.reason)
		if !bytes.Equal(before, bytesOf(t, log)) || namesIn(t, filepath.Dir(log)) != dir {
			t.Fatalf("%s: something was written: %s", c.name, namesIn(t, filepath.Dir(log)))
		}
	}
}

// The whole log is checked before the lock is taken. What a roll-over puts first in the new file is
// then not what was checked: this process's own is made from the file that was, and another
// writer's is checked under the lock.
func TestActStillRunsWhenItsStartOrAnotherWriterRollsTheLogOver(t *testing.T) {
	inForms(t, testActStillRunsWhenItsStartOrAnotherWriterRollsTheLogOver)
}

func testActStillRunsWhenItsStartOrAnotherWriterRollsTheLogOver(t *testing.T, form string) {
	log, one := rollLog(t, 4), func(gate.RequestInfo) (any, error) { return 1, nil }
	note(t, log, 0)
	for n := 1; n < 12; n++ { // at every place in a file, the first roll-over among them
		id := ask(t, log, "again", "notes", nil, n)
		if out, err := Act(log, rollRules, id, one, when(n)); err != nil || !out.Ok {
			t.Fatal(n, err, out)
		}
	}
	files, id := len(must(Parts(log))(t)), ask(t, log, "last", "notes", nil, 20)
	still, err := wholeLog(RealPath(log), rollRules)
	if err != nil || files < 8 {
		t.Fatal(files, err)
	}
	for n := 21; n < 26; n++ {
		ask(t, log, "another writer", "notes", n, n)
	}
	if len(must(Parts(log))(t)) == files {
		t.Fatal("the other writer did not roll the log over")
	}
	if err := still(must(LoadRolled(log))(t)); err != nil {
		t.Fatal(err)
	}
	// what is run is what was checked: a log that is not the one in the file
	sound := must(LoadRolled(log))(t)
	other := append([]chain.Link{}, sound...)
	other[0].Seal = strings.Repeat("a", 64)
	refused(t, still(other), "keeper: the log was changed while it was checked, and nothing was run")
	// a file put in the place of the log since then, whole in itself and with a carry record of its own
	forge(t, log, func(d map[string]any) { d["records"] = d["records"].(float64) + 1 })
	refused(t, still(must(LoadRolled(log))(t)), "the log does not check out, and nothing was run: the carry record does not count")
	if _, err := Act(log, rollRules, id, one, when(30)); err == nil {
		t.Fatal("it ran")
	}
}

// An older file that was checked is read again before the next act and compared, not checked again.
func TestAnOlderFileThatWasCheckedAndThenChangedStopsEveryAct(t *testing.T) {
	inForms(t, testAnOlderFileThatWasCheckedAndThenChangedStopsEveryAct)
}

func testAnOlderFileThatWasCheckedAndThenChangedStopsEveryAct(t *testing.T, form string) {
	log, one := rollLog(t, 5), func(gate.RequestInfo) (any, error) { return 1, nil }
	for n := 0; n < 6; n++ {
		note(t, log, n)
	}
	files := len(must(Parts(log))(t))
	if _, err := Act(log, rollRules, ask(t, log, "first", "notes", nil, 9), one, when(9)); err != nil || files < 4 {
		t.Fatal(files, err)
	}
	for number := 1; number < files; number++ {
		id, file := ask(t, log, "again", "notes", number, 20+number), fmt.Sprintf("%s.%d", log, number)
		good, seen := bytesOf(t, file), must(os.Stat(file))(t)
		at := bytes.Index(good, []byte("note-"))
		bad := append([]byte{}, good...)
		bad[at+5] = '9' // the same length, and below the same times
		if err := os.WriteFile(file, bad, 0o600); err != nil || os.Chtimes(file, seen.ModTime(), seen.ModTime()) != nil {
			t.Fatal(err)
		}
		_, err := Act(log, rollRules, id, func(gate.RequestInfo) (any, error) { t.Error("it ran"); return nil, nil }, when(40))
		refused(t, err, "keeper: the log does not check out, and nothing was run: ")
		if Audit(log, rollRules).Ok {
			t.Fatal("the changed file checks out")
		}
		os.Remove(file)
		_, err = Act(log, rollRules, id, func(gate.RequestInfo) (any, error) { t.Error("it ran"); return nil, nil }, when(40))
		refused(t, err, file+" is missing")
		if err := os.WriteFile(file, good, 0o600); err != nil {
			t.Fatal(err)
		}
		if out, err := Act(log, rollRules, id, one, when(40)); err != nil || !out.Ok {
			t.Fatal(out, err)
		}
	}
	goodAudit(t, log, rollRules)
}

// Every file is good under the first rules. Under the second nobody named may approve what was paid.
func TestWhatWasCheckedUnderOneSetOfRulesIsNotBelievedUnderAnother(t *testing.T) {
	log, ran := rollLog(t, 5), 0
	one := func(gate.RequestInfo) (any, error) { ran++; return 1, nil }
	paid := ask(t, log, "pay", "two", nil, 0)
	for _, who := range []string{"person:ana", "person:bo"} {
		if _, err := Answer(log, rollRules, "approve", paid, who, "", when(1)); err != nil {
			t.Fatal(err)
		}
	}
	if _, err := Act(log, rollRules, paid, one, when(2)); err != nil {
		t.Fatal(err)
	}
	for n := 3; n < 8; n++ {
		note(t, log, n)
	}
	other := gate.Rules{"notes": rollRules["notes"], "wires": rollRules["wires"], "two": {Approval: true, Approvers: []string{"person:zoe"}, Needs: 1}}
	id := ask(t, log, "again", "notes", nil, 20)
	if _, err := Act(log, rollRules, id, one, when(21)); err != nil || ran != 2 || len(must(Parts(log))(t)) < 4 {
		t.Fatal(ran, err)
	}
	id = ask(t, log, "once more", "notes", nil, 22)
	_, err := Act(log, other, id, one, when(23))
	refused(t, err, "keeper: the log does not check out, and nothing was run: ")
	if Audit(log, other).Ok || ran != 2 {
		t.Fatal(ran)
	}
	if out, err := Act(log, rollRules, id, one, when(23)); err != nil || !out.Ok {
		t.Fatal(out, err)
	}
}

// Another goroutine changes the rules between the look at one file and the look at the next, and
// changes them back. The second file is a pipe here, so that the check waits for the change. Not the first:
// between its copy of the rules and that file the check takes no lock, and the race detector then sees no order
// between the copy and the change (26 Dec 2026: 69 of 200 runs of this test alone failed for it).
func TestRulesChangedDuringACheckAreNotRememberedAsWhatTheyWere(t *testing.T) {
	log, names := rollLog(t, 5), []string{"person:bo"}
	rules, one := gate.Rules{"notes": {}, "pay": {Approval: true, Approvers: names}}, func(gate.RequestInfo) (any, error) { return 1, nil }
	note(t, log, 0)
	note(t, log, 0) // a sixth record: what follows is in the second file
	paid := must(Request(log, rules, "agent:a", "pay", "pay", nil, when(0)))(t)
	if _, err := Answer(log, rules, "approve", paid, "person:bo", "", when(1)); err != nil {
		t.Fatal(err)
	}
	id := paid
	for n := 2; n < 8; n++ {
		if _, err := Act(log, rules, id, one, when(n)); err != nil {
			t.Fatal(err)
		}
		id = must(Request(log, rules, "agent:a", "again", "notes", n, when(n)))(t)
	}
	names[0] = "person:ana" // under these the second file is not good, and the first is
	second := log + ".2"
	for file, ok := range map[string]bool{log + ".1": true, second: false} {
		if gate.Audit(rules, must(LoadRolled(file))(t)).Ok != ok {
			t.Fatal(file)
		}
	}
	good := bytesOf(t, second)
	if err := errors.Join(os.Remove(second), syscall.Mkfifo(second, 0o600)); err != nil {
		t.Fatal(err)
	}
	changed := make(chan error, 1)
	go func() {
		pipe, err := os.OpenFile(second, os.O_WRONLY, 0) // opens when the check has come to this file
		if err == nil {
			checkedFiles.Lock() // after the look at the first file, for the race detector too
			names[0] = "person:bo"
			checkedFiles.Unlock()
			_, err = pipe.Write(good)
			err = errors.Join(err, pipe.Close())
		}
		changed <- err
	}()
	if allCheckOut(log, rules, false) != "" {
		t.Error("the files were judged by rules that were changed meanwhile")
	}
	select {
	case err := <-changed:
		if err != nil {
			t.Fatal(err)
		}
	case <-time.After(20 * time.Second):
		t.Fatal("the check never came to the second file")
	}
	names[0] = "person:ana"
	if err := errors.Join(os.Remove(second), os.WriteFile(second, good, 0o600)); err != nil {
		t.Fatal(err)
	}
	_, err := Act(log, rules, id, func(gate.RequestInfo) (any, error) { t.Error("it ran"); return nil, nil }, when(21))
	refused(t, err, "not an approver")
}

// The carry record a file starts with is compared with the one the file before gives, not looked
// through again. The text of one is changed here by hand and no stamp is: what says the same passes, and
// what no log may hold is refused though it compares equal.
func TestACarryRecordThatSaysTheSameInOtherWordsIsJudgedAsTheFullCheckJudgesIt(t *testing.T) {
	inForms(t, testACarryRecordThatSaysTheSameInOtherWordsIsJudgedAsTheFullCheckJudgesIt, "new", "old")
}

func testACarryRecordThatSaysTheSameInOtherWordsIsJudgedAsTheFullCheckJudgesIt(t *testing.T, form string) {
	log := rollLog(t, 4)
	ask(t, log, "pay", "two", map[string]any{"n": 1, "f": 0.5}, 0)
	for n := range 8 {
		id := ask(t, log, "note", "notes", map[string]any{"key": fmt.Sprint("k", n), "machine": "m"}, n)
		if _, err := Act(log, rollRules, id, func(gate.RequestInfo) (any, error) { return n, nil }, when(n)); err != nil {
			t.Fatal(err)
		}
	}
	file := log + ".3"
	good := string(bytesOf(t, file))
	judged := func(name, text string, want bool) {
		t.Helper()
		if err := os.WriteFile(file, []byte(text), 0o600); err != nil || (text == good) != (name == "as it was") {
			t.Fatal(name, err)
		}
		if told, _ := audited(log, rollRules); told.Ok != want {
			t.Errorf("%s: the full check says %+v", name, told)
		}
		for turn := range 3 { // and with what was remembered of the others, and of this one
			if turn == 0 {
				checkedFiles.Lock()
				clear(checkedFiles.seals)
				checkedFiles.Unlock()
			}
			if (allCheckOut(log, rollRules, false) != "") != want {
				t.Errorf("%s, turn %d: not as the full check", name, turn)
			}
		}
		if Audit(log, rollRules).Ok != want {
			t.Errorf("%s: Audit", name)
		}
	}
	put := func(want bool, pattern, text string) {
		t.Helper()
		at := regexp.MustCompile(pattern).FindStringSubmatchIndex(good)
		if at == nil {
			t.Fatal(pattern)
		}
		into := regexp.MustCompile(pattern).ExpandString(nil, text, good, at)
		judged(text, good[:at[0]]+string(into)+good[at[1]:], want)
	}
	const records, number = `"records": (\d+)`, `(",\s+)(\d+)(\s+\])` // number: the file a request with a key ended in, in the old form
	judged("as it was", good, true)
	put(true, records, "\"records\":\n${1} ")
	put(true, records, `"r\u0065cords": ${1}`)
	put(true, records, `"records": 7, "records": ${1}`)
	put(true, `"n": 1`, `"n": 1.0`)
	put(true, `"n": 1`, `"n": 1e0`)
	put(true, `"f": 0.5`, `"f": 5e-1`)
	put(false, records, `"records": ${1}.0`)
	put(false, records, `"records": ${1}e0`)
	put(false, records, `"records": "${1}"`)
	put(false, records, `"records": ${1}, "records": 7`)
	put(false, records, `"records": ${1}, "more": null`)
	put(false, `"records": \d+,|,\s+"records": \d+`, ``)
	put(false, `"file": 2`, `"file": 2.0`)
	if form == "old" {
		put(false, number, `${1}${2}.0${3}`)
		put(false, number, `${1}${2}, 1${3}`)
		put(false, `"steps": (\d+)`, `"steps": ${1}.0`)
		put(true, `("records": \d+),(\s+)("slips": \[\])`, `${3},${2}${1}`) // the names in an order that is not that of the alphabet
	} else {
		put(false, `"how": "done"`, `"how": "failed"`)
		put(false, `"machine": "m"`, `"machine": "n"`)
		put(false, `"machine": "m"`, `"machine": "m", "more": 1`)
		put(true, `("how": "done"),(\s+)("id": "[0-9a-f]+")`, `${3},${2}${1}`)
	}
	put(false, `"n": 1`, `"n": true`)
	put(false, `"n": 1`, `"n": 2`)
	put(false, `"n": 1`, `"n": 1, "\ud800": 1`)
	put(false, `"checked": null`, `"checked": false`)
	var small bytes.Buffer
	if err := json.Compact(&small, []byte(good)); err != nil {
		t.Fatal(err)
	}
	judged("small", small.String(), true)
	for _, field := range []string{"prev", "seal"} {
		put(false, `"`+field+`": "[0-9a-f]{64}"`, `"`+field+`": "`+strings.Repeat("a", 64)+`"`)
	}
}

// What was asked lies one level deeper in a carry record than in its own. No keeper takes data as deep as
// this; a forger can write it, and every stamp with it. The request ends in the second file: the carry
// record of the third holds nothing of it.
func TestACarryRecordThatHoldsWhatNoLogMayHoldIsRefusedThoughItFollows(t *testing.T) {
	inForms(t, testACarryRecordThatHoldsWhatNoLogMayHoldIsRefusedThoughItFollows, "new", "old")
}

func testACarryRecordThatHoldsWhatNoLogMayHoldIsRefusedThoughItFollows(t *testing.T, form string) {
	for deep := 105; deep < 108; deep++ {
		var data any = 1.0
		for range deep {
			data = []any{data}
		}
		log := filepath.Join(t.TempDir(), "log.json")
		save := func(name string, links []chain.Link) { // without the look that Save takes first
			if err := writeTo(name, links, nil, nil); err != nil {
				t.Fatal(err)
			}
		}
		asked := map[string]any{"who": "agent:a", "what": "note", "rule": "notes", "when": when(0), "detail": map[string]any{"kind": "request", "data": data}}
		first := must(chain.Build([]any{asked}))(t)
		id := first[0].Seal
		second := must(carry(rollRules, first, form == "old"))(t)
		second = must(gate.Start(rollRules, second, id, when(1)))(t)
		second = must(gate.Finish(rollRules, second, id, when(1)))(t)
		save(log+".1", first)
		save(log+".2", second)
		save(log, must(carry(rollRules, second, form == "old"))(t))
		told, _ := audited(log, rollRules)
		if fits := deep == 105; told.Ok != fits || (allCheckOut(log, rollRules, true) != "") != fits || Audit(log, rollRules).Ok != fits {
			t.Fatal(deep, told)
		}
	}
}

// A record of the old form takes over the lists of the one before. A key used in both files adds to one.
func TestWorkingOutACarryRecordChangesNothingOfTheOldFile(t *testing.T) {
	writeForm(t, "old")
	log := rollLog(t, 4)
	for n := range 4 {
		id := ask(t, log, "note", "notes", map[string]any{"key": "one", "machine": "m"}, n)
		if _, err := Act(log, rollRules, id, func(gate.RequestInfo) (any, error) { return n, nil }, when(n)); err != nil {
			t.Fatal(err)
		}
	}
	for _, old := range must(Parts(log))(t)[1:] {
		ended := gate.Carried(old)["keys"].(map[string]any)["agent:a"].(map[string]any)
		ended["one"] = append(make([]any, 0, 100), ended["one"].([]any)...) // with room behind it
		room := ended["one"].([]any)[:100]
		before := fmt.Sprintf("%#v %v", old, room)
		for _, second := range []bool{true, false} {
			if a, b := must(carry(rollRules, old, second))(t), must(carry(rollRules, old, second))(t); !reflect.DeepEqual(a, b) || fmt.Sprintf("%#v %v", old, room) != before {
				t.Fatal("the old file was changed")
			}
		}
	}
}

// Each file is good by itself, and the newest is the one that follows from the file before it.
func TestAFileInTheMiddleThatWasChangedAndSealedAgainStopsEveryAct(t *testing.T) {
	inForms(t, testAFileInTheMiddleThatWasChangedAndSealedAgainStopsEveryAct, "new", "old")
}

func testAFileInTheMiddleThatWasChangedAndSealedAgainStopsEveryAct(t *testing.T, form string) {
	log := rollLog(t, 4)
	note(t, log, 0)
	var id string
	for n := range 14 {
		id = ask(t, log, "asked", "notes", n, n) // no record names another of its file: it can be sealed again
	}
	file := log + ".3"
	good := bytesOf(t, file)
	goodAudit(t, log, rollRules)
	for turn, change := range []func(map[string]any){
		func(d map[string]any) { d["records"] = d["records"].(float64) + 1 },
		func(d map[string]any) { d["from"] = strings.Repeat("a", 64) },
		func(d map[string]any) {
			if form == "old" {
				d["finished"].(map[string]any)["notes"].(map[string]any)["done"] = []any{strings.Repeat("a", 64)}
			} else {
				d["ended"] = []any{endedAs(strings.Repeat("a", 64), "notes")}
			}
		},
	} {
		forge(t, file, change)
		if changed, _, err := readFile(file); err != nil || !gate.Audit(rollRules, changed).Ok {
			t.Fatal(turn, "the changed file is not good by itself", err)
		}
		if told, _ := audited(log, rollRules); told.Ok || allCheckOut(log, rollRules, turn == 1) != "" {
			t.Fatal(turn, told)
		}
		_, err := Act(log, rollRules, id, func(gate.RequestInfo) (any, error) { t.Error("it ran"); return nil, nil }, when(40))
		refused(t, err, "keeper: the log does not check out, and nothing was run: ")
		if err := os.WriteFile(file, good, 0o600); err != nil {
			t.Fatal(err)
		}
	}
	goodAudit(t, log, rollRules)
}

// saysCarry walks a text along a value. It may say no where the two are the same, and never yes where
// they are not: here against the decoder, on random values written in every way.
func TestATextThatSaysAValueHoldsThatValue(t *testing.T) {
	dice := rand.New(rand.NewSource(8))
	texts := []string{"", "a", "b", "open", "é", "\"", "\\", "\U0001F600", "\u2028", "<", "1"}
	var value func(room int) any
	value = func(room int) any {
		switch n := dice.Intn(9); {
		case n < 2:
			return texts[dice.Intn(len(texts))]
		case n < 4:
			return []float64{0, 1, 2, -1, 0.5, 1e21, 1e-7, 12, 1 << 53}[dice.Intn(9)]
		case n == 4:
			return []any{true, false, nil}[dice.Intn(3)]
		case room == 0:
			return "end"
		case n < 7:
			list := make([]any, dice.Intn(4))
			for i := range list {
				list[i] = value(room - 1)
			}
			return list
		}
		m := map[string]any{}
		for range dice.Intn(4) {
			m[texts[dice.Intn(len(texts))]] = value(room - 1)
		}
		return m
	}
	for text, v := range map[string]any{
		`{"a": 1, "a": 1}`: map[string]any{"a": 1.0, "b": 1.0}, `{"a": 1}`: map[string]any{"a": 1.0, "b": 1.0},
		`{"a": 1, "b": 1}`: map[string]any{"a": 1.0}, `[1, 1]`: []any{1.0}, `[1]`: []any{1.0, 1.0}, `[true]`: []any{1.0},
		`["1"]`: []any{1.0}, `[2]`: []any{"2"}, `[]`: map[string]any{}, `{}`: []any{}, `null`: false, `""`: nil,
	} {
		if _, same := says([]byte(text), v, asked); same {
			t.Errorf("%s is taken for %#v", text, v)
		}
	}
	yes, no := 0, 0
	for range 60000 {
		v := value(3)
		text := must(json.Marshal(v))(t)
		if dice.Intn(3) > 0 { // one byte changed, put in or taken out
			at, with := dice.Intn(len(text)+1), []byte("0123456789.eE+-\",:[]{}\\ntf \n")
			one := with[dice.Intn(len(with))]
			switch rest := append([]byte{}, text[at:]...); {
			case dice.Intn(3) == 0 || len(rest) == 0:
				text = append(append(text[:at:at], one), rest...)
			case dice.Intn(2) == 0:
				text = append(text[:at:at], rest[1:]...)
			default:
				text = append(append(text[:at:at], one), rest[1:]...)
			}
		}
		var read any
		if json.Unmarshal(text, &read) != nil { // linksOf hands over what the decoder has read as JSON
			continue
		}
		rest, same := says(text, v, asked)
		same = same && len(bytes.TrimLeft(rest, space)) == 0
		if same && !reflect.DeepEqual(read, v) {
			t.Fatalf("%s is not %#v", text, v)
		}
		if same {
			yes++
		} else {
			no++
		}
	}
	if yes < 20000 || no < 5000 {
		t.Fatal(yes, no)
	}
}

// A list or a map that a rule gains one day must be copied too, and nothing in it may be a pointer.
func TestACopyOfTheRulesSharesNothingWithThem(t *testing.T) {
	var full gate.Rule
	at := reflect.ValueOf(&full).Elem()
	for i := 0; i < at.NumField(); i++ {
		switch f := at.Field(i); f.Interface().(type) {
		case bool, int, string:
		case []string:
			f.Set(reflect.ValueOf([]string{"person:ana"}))
		case map[string]string:
			f.Set(reflect.ValueOf(map[string]string{"person:ana": rollPK}))
		default:
			t.Fatalf("copyRules does not know the type of %s", at.Type().Field(i).Name)
		}
	}
	rules := gate.Rules{"full": full, "empty": {Approvers: []string{}, Keys: map[string]string{}}, "none": {}}
	own := copyRules(rules)
	if !reflect.DeepEqual(own, rules) || fmt.Sprintf("%#v", own) != fmt.Sprintf("%#v", rules) || copyRules(nil) != nil {
		t.Fatal("the copy says something else")
	}
	copied := reflect.ValueOf(own["full"])
	for i := 0; i < at.NumField(); i++ {
		if k := at.Field(i).Kind(); (k == reflect.Slice || k == reflect.Map) && at.Field(i).Pointer() == copied.Field(i).Pointer() {
			t.Errorf("%s is shared", at.Type().Field(i).Name)
		}
	}
}

func TestAuditRefusesAMissingFile(t *testing.T) {
	log, rulesFile, _ := rolled3(t)
	os.Remove(log + ".1")
	bothRefuse(t, log, rulesFile, "keeper: "+log+".1 is missing: the log goes on from it", true)
	_, err := Requests(log, rollRules)
	refused(t, err, "is missing")
	got := []string{}
	for _, q := range must(Pending(log, rollRules))(t) { // the newest file still answers what is open
		got = append(got, q.What)
	}
	if strings.Join(got, ",") != "wire 100,pad,pad 2,last" {
		t.Fatal(got)
	}
}

func TestAuditRefusesAWrongLink(t *testing.T) {
	log, rulesFile, _ := rolled3(t)
	good := bytesOf(t, log+".2")
	// the file before, cut by one record and sealed again: a good log, with another last stamp
	entries := entriesOf(t, log+".2")
	writeLinks(t, log+".2", "goes_on", entries[:len(entries)-1], nil)
	bothRefuse(t, log, rulesFile, "keeper: "+log+".2 does not end at the stamp the file after it names: it was changed, cut or replaced", true)
	os.WriteFile(log+".2", good, 0o644)
	goodAudit(t, log, rollRules)
	// the carry record itself names another stamp
	forge(t, log, func(d map[string]any) { d["from"] = strings.Repeat("c", 64) })
	bothRefuse(t, log, rulesFile, "does not end at the stamp the file after it names", false)
}

func TestAuditRefusesFilesOutOfTheirOrderAndAChangeInsideAnOldFile(t *testing.T) {
	log, rulesFile, _ := rolled3(t)
	first := storedOf(t, log+".1")["head"]
	forge(t, log, func(d map[string]any) { d["file"], d["from"] = 1, first }) // skips the second file
	bothRefuse(t, log, rulesFile, "the carry record", false)
	log, rulesFile, _ = rolled3(t)
	stored := storedOf(t, log+".1")
	stored["log"].([]any)[0].(map[string]any)["entry"].(map[string]any)["what"] = "wire 999" // seals untouched
	os.WriteFile(log+".1", must(json.Marshal(stored))(t), 0o644)
	if v := bothRefuse(t, log, rulesFile, "broken link (in "+log+".1)", true); v.At != 0 {
		t.Fatal(v)
	}
	// a record inside the second file that the rules refuse, every stamp computed again: the
	// file after it no longer goes on from it
	log, rulesFile, _ = rolled3(t)
	entries := entriesOf(t, log+".2")
	entries[2], entries[3] = entries[3], entries[2] // done before start
	writeLinks(t, log+".2", "goes_on", entries, nil)
	bothRefuse(t, log, rulesFile, "does not end at the stamp the file after it names", false)
}

func TestACarryRecordAnywhereButFirstIsNotAGateRecord(t *testing.T) {
	log, _, _ := rolled3(t)
	links := must(LoadRolled(log))(t)
	again := map[string]any{}
	for key, v := range links[0].Entry.(map[string]any) {
		again[key] = v
	}
	again["when"] = links[len(links)-1].Entry.(map[string]any)["when"]
	twice := must(chain.Append(links, again))(t)
	if c := gate.Audit(rollRules, twice); c.Ok || c.At != 2 || c.Reason != "not a gate record" {
		t.Fatalf("%+v", c)
	}
	if err := SetLimit(log, 2); err != nil { // the newest file, with its two records, is now full
		t.Fatal(err)
	}
	_, err := UpdateWith(log, rollRules, func([]chain.Link) ([]chain.Link, error) { return chain.Empty(), nil })
	refused(t, err, "may only add records")
	bad := entriesOf(t, log)[0].(map[string]any)
	bad["detail"].(map[string]any)["open"].([]any)[0].(map[string]any)["status"] = "done"
	if c := gate.Audit(rollRules, must(chain.Build([]any{bad}))(t)); c.Ok || c.At != 0 || c.Reason != "carry record is not well formed" {
		t.Fatalf("%+v", c)
	}
}

// ---- three gaps the Python tests found by planting faults ----
// A change that returns the log as it was given it must leave one file, and the stamp a user kept
// must stay the last stamp.
func TestAChangeThatAddsNothingToAFullFileRollsNothing(t *testing.T) {
	log := rollLog(t, 3)
	note(t, log, 0)
	head := storedOf(t, log)["head"]
	got := must(UpdateWith(log, rollRules, func(l []chain.Link) ([]chain.Link, error) { return l, nil }))(t)
	if !reflect.DeepEqual(got, must(Load(log))(t)) || namesIn(t, filepath.Dir(log)) != "log.json" || storedOf(t, log)["head"] != head || len(got) != 3 {
		t.Fatal("a change that added nothing rolled the log over")
	}
	ask(t, log, "now it rolls", "notes", nil, 1)
	if namesIn(t, filepath.Dir(log)) != "log.json log.json.1" || sizes(t, log) != "3 2" {
		t.Fatal(sizes(t, log))
	}
}

func TestAFileThatIsNotTheOneItsNumberSaysIsRefused(t *testing.T) {
	log, rulesFile, _ := rolled3(t)
	os.WriteFile(log+".3", bytesOf(t, log+".2"), 0o644)
	forge(t, log, func(d map[string]any) { d["file"] = 3 }) // the link is right: the copy ends at the same stamp
	_, err := Parts(log)
	refused(t, err, "log.json.3 is not file 3 of the log")
	_, err = Requests(log, rollRules)
	refused(t, err, "is not file 3 of the log")
	bothRefuse(t, log, rulesFile, "keeper: "+log+".3 is not file 3 of the log", true)
}

func TestACarryRecordThatNamesARequestTwiceIsNotWellFormed(t *testing.T) {
	inForms(t, testACarryRecordThatNamesARequestTwiceIsNotWellFormed, "new", "old")
}

func testACarryRecordThatNamesARequestTwiceIsNotWellFormed(t *testing.T, form string) {
	log, _, wire := rolled3(t)
	bad := func(change func(d map[string]any)) record_ {
		entry := entriesOf(t, log)[0].(map[string]any)
		change(entry["detail"].(map[string]any))
		c := gate.Audit(rollRules, must(chain.Build([]any{entry}))(t))
		return record_{c.Ok, c.At, c.Reason}
	}
	notWell, good := record_{false, 0, "carry record is not well formed"}, bytesOf(t, log)
	row := func(d map[string]any) map[string]any { return d["open"].([]any)[0].(map[string]any) }
	last := func(d map[string]any) map[string]any { return d["ended"].([]any)[0].(map[string]any) }
	of := map[string]func(d map[string]any){
		"open and finished":         func(d map[string]any) { d["ended"] = append(d["ended"].([]any), endedAs(wire, "wires")) },
		"finished twice":            func(d map[string]any) { d["ended"] = append(d["ended"].([]any), last(d)) },
		"no finished requests":      func(d map[string]any) { delete(d, "ended") },
		"ended is no list":          func(d map[string]any) { d["ended"] = map[string]any{} },
		"both forms at once":        func(d map[string]any) { d["finished"] = map[string]any{} },
		"a row with a name more":    func(d map[string]any) { last(d)["what"] = "note-3" },
		"a row with a name less":    func(d map[string]any) { delete(last(d), "who") },
		"an id that is no id":       func(d map[string]any) { last(d)["id"] = "k1" },
		"a request that goes on":    func(d map[string]any) { last(d)["how"] = "allowed" },
		"a key that is a number":    func(d map[string]any) { last(d)["key"] = 7 },
		"a slip that is no id":      func(d map[string]any) { last(d)["slip"] = "mine" },
		"nobody asked":              func(d map[string]any) { last(d)["who"] = "" },
		"a rule that has no name":   func(d map[string]any) { last(d)["rule"] = "" },
		"a row that is no object":   func(d map[string]any) { d["ended"] = append(d["ended"].([]any), "row") },
		"a machine that is no text": func(d map[string]any) { last(d)["machine"] = nil },
	}
	if form == "old" {
		of = map[string]func(d map[string]any){
			"open and finished":    func(d map[string]any) { d["finished"].(map[string]any)["wires"] = map[string]any{"done": []any{wire}} },
			"both forms at once":   func(d map[string]any) { d["ended"] = []any{} },
			"an empty list of ids": func(d map[string]any) { d["finished"].(map[string]any)["notes"].(map[string]any)["failed"] = []any{} },
			"an ending nobody knows": func(d map[string]any) {
				d["finished"].(map[string]any)["notes"].(map[string]any)["lost"] = []any{strings.Repeat("a", 64)}
			},
			"a rule with no ending": func(d map[string]any) { d["finished"].(map[string]any)["wires"] = map[string]any{} },
			"ids out of their order": func(d map[string]any) {
				ids := d["finished"].(map[string]any)["notes"].(map[string]any)["done"].([]any)
				ids[0], ids[1] = ids[1], ids[0]
			},
			"finished is no object": func(d map[string]any) { d["finished"] = []any{} },
		}
	}
	for name, change := range map[string]func(d map[string]any){
		"an open request twice":  func(d map[string]any) { d["open"] = append(d["open"].([]any), d["open"].([]any)[0]) },
		"an id that is no stamp": func(d map[string]any) { row(d)["id"] = "abc" },
		"a name too many":        func(d map[string]any) { row(d)["more"] = 1 },
		"a name missing":         func(d map[string]any) { delete(row(d), "data") },
		"who is empty":           func(d map[string]any) { row(d)["who"] = "" },
		"when is no time":        func(d map[string]any) { row(d)["when"] = "yesterday" },
		"an approver twice":      func(d map[string]any) { row(d)["approvals"] = []any{"person:ana", "person:ana"} },
		"checked is a number":    func(d map[string]any) { row(d)["checked"] = 1 },
		"open is no list":        func(d map[string]any) { d["open"] = map[string]any{} },
	} {
		of[name] = change
	}
	for name, change := range of {
		if got := bad(change); got != notWell {
			t.Fatalf("%s: %+v", name, got)
		}
		forge(t, log, change)
		if _, err := LoadRolled(log); err == nil && Audit(log, rollRules).Ok {
			t.Fatalf("%s: the keeper takes the file", name)
		}
		os.WriteFile(log, good, 0o644)
	}
	if got := bad(func(map[string]any) {}); !got.ok {
		t.Fatalf("the carry record as it was written: %+v", got)
	}
}

type record_ struct {
	ok     bool
	at     int
	reason string
}

// A carry record whose counts are written 2.0 where a keeper writes 2 seals alike, and the Python
// keeper does not take it for a log: neither does this one.
func TestACountWrittenWithAFractionIsNotACarryRecord(t *testing.T) {
	inForms(t, testACountWrittenWithAFractionIsNotACarryRecord, "new", "old")
}

func testACountWrittenWithAFractionIsNotACarryRecord(t *testing.T, form string) {
	log, rulesFile, _ := rolled3(t)
	good := bytesOf(t, log)
	for _, c := range [][2]string{{`"file": 2,`, `"file": 2.0,`}, {`"records": 10`, `"records": 1e1`}, {`"file": 2,`, `"file": "2",`}} {
		if !bytes.Contains(good, []byte(c[0])) {
			t.Fatalf("the file does not hold %s", c[0])
		}
		os.WriteFile(log, bytes.Replace(good, []byte(c[0]), []byte(c[1]), 1), 0o644)
		bothRefuse(t, log, rulesFile, "keeper: "+log+" does not hold a log", true)
	}
	os.WriteFile(log, good, 0o644)
	goodAudit(t, log, rollRules)
}

// ---- the Python keeper and this one on the same files ----
const pyStory = `
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("keeper_for_go", sys.argv[1])
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
log, rules, first, count = sys.argv[2], json.load(open(sys.argv[3])), int(sys.argv[4]), int(sys.argv[5])
def when(n):
    return "2026-12-07T%02d:%02d:%02dZ" % (10 + n // 3600, n // 60 % 60, n % 60)
form, real = sys.argv[6], k._carry
k._carry = lambda rules, old, second=False: real(rules, old, form == "old" or form == "old and new" and (k.gate.carried(old) or {"file": 0})["file"] < 2)
if len(sys.argv) > 7:
    k.init(log, limit=int(sys.argv[7]))
for n in range(first, first + count):
    if n % 4 == 3:
        k.request(log, rules, "agent:a", "wire-%d" % n, "wires", {"amount": n}, at=when(n))
    elif n % 4 == 1:
        rid = k.request(log, rules, "agent:a", "call-%d" % n, "notes", {"tool": "t", "args": n, "key": "k%d" % (n % 8)}, at=when(n))
        k.act(log, rules, rid, lambda q: q["data"]["args"], at=when(n))
    elif n % 4 == 2:
        data = {"machine": "run", "n": n, "event": "GO", "payload": None, "key": "e%d" % n if n % 8 == 2 else None}
        rid = k.request(log, rules, "agent:b", "event", "notes", data, at=when(n))
        k.act(log, rules, rid, lambda q: {"state": "s%d" % q["data"]["n"], "context": {}}, at=when(n))
    else:
        rid = k.request(log, rules, "agent:a", "note-%d" % n, "notes", {"n": n}, at=when(n))
        k.act(log, rules, rid, lambda q: q["data"]["n"], at=when(n))
print(json.dumps({"audit": k.audit(log, rules), "head": k._chain.head(k.load(log, rolled=True)), "files": len(k.parts(log)),
                  "requests": [[q["what"], q["status"]] for q in k.requests(log, rules)]}))
`

func pythonStory(t *testing.T, log, rulesFile, form string, first, count int, limit ...int) map[string]any {
	t.Helper()
	python, err := exec.LookPath("python3")
	if err != nil {
		t.Skip("python3 is not installed here")
	}
	args := []string{"-B", "-c", pyStory, filepath.Join(repoRoot, "implementations", "python", "level-4", "keeper", "__init__.py"), log, rulesFile,
		strconv.Itoa(first), strconv.Itoa(count), form}
	if len(limit) > 0 {
		args = append(args, strconv.Itoa(limit[0]))
	}
	out, err := exec.Command(python, args...).CombinedOutput()
	var said map[string]any
	if err != nil || json.Unmarshal(out, &said) != nil {
		t.Fatalf("the Python keeper: %v\n%s", err, out)
	}
	return said
}

// goStory is pyStory, call for call, by this keeper.
func goStory(t *testing.T, log string, first, count int) {
	t.Helper()
	for n := first; n < first+count; n++ {
		switch n % 4 {
		case 3:
			ask(t, log, "wire-"+strconv.Itoa(n), "wires", map[string]any{"amount": n}, n)
		case 1: // a tool call asked with a key
			data := map[string]any{"tool": "t", "args": n, "key": "k" + strconv.Itoa(n%8)}
			id := ask(t, log, "call-"+strconv.Itoa(n), "notes", data, n)
			out, err := Act(log, rollRules, id, func(q gate.RequestInfo) (any, error) { return q.Data.(map[string]any)["args"], nil }, when(n))
			if err != nil || !out.Ok {
				t.Fatal(err, out)
			}
		case 2: // a step of a machine, every other one under a key
			var key any
			if n%8 == 2 {
				key = "e" + strconv.Itoa(n)
			}
			data := map[string]any{"machine": "run", "n": n, "event": "GO", "payload": nil, "key": key}
			id := must(Request(log, rollRules, "agent:b", "event", "notes", data, when(n)))(t)
			state := "s" + strconv.Itoa(n)
			out, err := Act(log, rollRules, id, func(q gate.RequestInfo) (any, error) {
				return map[string]any{"state": state, "context": map[string]any{}}, nil
			}, when(n))
			if err != nil || !out.Ok {
				t.Fatal(err, out)
			}
		default:
			note(t, log, n)
		}
	}
}

func TestALogRolledByThePythonKeeperIsContinuedHereAndTheOtherWayRound(t *testing.T) {
	inForms(t, testALogRolledByThePythonKeeperIsContinuedHereAndTheOtherWayRound)
}

func testALogRolledByThePythonKeeperIsContinuedHereAndTheOtherWayRound(t *testing.T, form string) {
	dir := t.TempDir()
	rulesFile := filepath.Join(dir, "rules.json")
	os.WriteFile(rulesFile, []byte(rollRulesJSON), 0o644)
	py, mixed, back, mine := filepath.Join(dir, "py.json"), filepath.Join(dir, "mixed.json"), filepath.Join(dir, "back.json"), filepath.Join(dir, "go.json")
	// Python alone; Python then this keeper; this keeper then Python; this keeper alone: the same
	// calls at the same times, a new file every 4 records
	whole := pythonStory(t, py, rulesFile, form, 0, 14, 4)
	pythonStory(t, mixed, rulesFile, form, 0, 7, 4)
	old := map[string][]byte{}
	for _, e := range must(os.ReadDir(dir))(t) {
		if strings.HasPrefix(e.Name(), "mixed.json.") {
			old[e.Name()] = bytesOf(t, filepath.Join(dir, e.Name()))
		}
	}
	if len(old) < 3 {
		t.Fatal("the Python keeper did not roll the log over:", namesIn(t, dir))
	}
	goodAudit(t, mixed, rollRules) // read and checked here
	goStory(t, mixed, 7, 7)        // and continued, through more files
	for name, was := range old {
		if !bytes.Equal(bytesOf(t, filepath.Join(dir, name)), was) {
			t.Fatalf("%s, written by the Python keeper, was changed", name)
		}
	}
	if err := Init(back, 4); err != nil {
		t.Fatal(err)
	}
	goStory(t, back, 0, 7)
	half := pythonStory(t, back, rulesFile, form, 7, 7) // the Python keeper continues what this one rolled
	if err := Init(mine, 4); err != nil {
		t.Fatal(err)
	}
	goStory(t, mine, 0, 14)
	heads := []any{whole["head"], half["head"], storedOf(t, mixed)["head"], storedOf(t, mine)["head"]}
	for _, head := range heads { // every carry record is the same, to the stamp, whoever computed it
		if head != heads[0] {
			t.Fatalf("the four logs do not end at one stamp: %v", heads)
		}
	}
	for _, log := range []string{py, mixed, back, mine} {
		goodAudit(t, log, rollRules)
		if code, verdict, _ := pythonChecker(t, log, rulesFile); code != 0 || verdict["ok"] != true || verdict["files"] != whole["files"] || verdict["head"] != heads[0] {
			t.Fatalf("the Python checker on %s: %v", log, verdict)
		}
		if len(must(Parts(log))(t)) != whole_(whole["files"]) {
			t.Fatal(log, sizes(t, log))
		}
		got := []any{}
		for _, q := range must(Requests(log, rollRules))(t) {
			got = append(got, []any{q.What, q.Status})
		}
		if !reflect.DeepEqual(got, whole["requests"]) {
			t.Fatalf("%s: %v\nwant %v", log, got, whole["requests"])
		}
	}
	if whole_(whole["files"]) < 6 || half["audit"].(map[string]any)["ok"] != true {
		t.Fatal(whole, half)
	}
	// and the files before the newest hold the same keys and the same machine in all four
	names := []string{"agent:b:run", "agent:b/e2", "agent:b/e10"}
	for n := range 8 {
		names = append(names, "agent:a/k"+strconv.Itoa(n))
	}
	named := found(t, py, names...)
	if past, newest := NewPast(py), must(LoadRolled(py))(t); len(named) < 4 || must(past.Steps(newest, "agent:b", "run"))(t) < 2 || must(past.LastStep(newest, "agent:b", "run"))(t).File < 2 {
		t.Fatalf("the files hold too little for this test: %v", named)
	}
	for _, log := range []string{mixed, back, mine} {
		if got := found(t, log, names...); !reflect.DeepEqual(got, named) {
			t.Fatalf("%s: %v\nwant %v", log, got, named)
		}
	}
}

func whole_(x any) int { return whole(x) }
