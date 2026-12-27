package keptmachine

// Tests for the kept machine on a keeper log that goes on in new files (SPEC.md, "A log in several
// files"). Until 7 Dec 2026 the Go kept machine read the whole history from one file and refused a
// rolled log. The rules these follow are proved in Lean on a model (`kept_roll_*` in
// proofs/lean/Uncode/Level5.lean); the code is tested against them here. They mirror
// implementations/python/level-5/kept-machine/test_kept_machine_rollover.py.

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
	"sort"
	"strconv"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

var freeRules = gate.Rules{"free": {}}

func when(n int) string {
	return fmt.Sprintf("2026-12-07T%02d:%02d:%02dZ", 10+n/3600, n/60%60, n%60)
}

// The forms of the carry record a log of this test is written in. Until 26 Dec 2026 it named every
// finished request of every file before it; since then, those that ended in the one file before it. "old
// and new": the second and the third file of a log in the old form, the files after them in the new one.
var forms = []string{"new", "old", "old and new"}

func writeForm(t *testing.T, form string) {
	t.Helper()
	keeper.ForTests.Second = func(old []chain.Link) bool {
		return form == "old" || form == "old and new" && number(gate.Carried(old)["file"]) < 2
	}
	t.Cleanup(func() { keeper.ForTests.Second = nil })
}

// inForms runs a test on logs of each form, each time as a process that has read nothing yet.
func inForms(t *testing.T, test func(t *testing.T)) {
	t.Helper()
	for _, form := range forms {
		t.Run(form, func(t *testing.T) { forget(); writeForm(t, form); test(t) })
	}
}

// newest is the newest file of a log, with what looks into the files before it.
func newest(t *testing.T, path string) (*keeper.Past, []chain.Link) {
	t.Helper()
	log, err := keeper.LoadRolled(path)
	if err != nil {
		t.Fatal(err)
	}
	return keeper.NewPast(path), log
}

// forget makes this process as a new one: nothing remembered of any file.
func forget() {
	keeper.Forget()
	seenMu.Lock()
	seenSteps = map[[2]string]*step{}
	seenMu.Unlock()
}

func rollLog(t *testing.T, limit int) string {
	t.Helper()
	return rollLogAt(t, filepath.Join(t.TempDir(), "log.json"), limit)
}

func rollLogAt(t *testing.T, path string, limit int) string {
	t.Helper()
	var err error
	if limit > 0 {
		err = keeper.Init(path, limit)
	} else {
		err = keeper.Init(path)
	}
	if err != nil {
		t.Fatal(err)
	}
	return path
}

// notes is other work in the same log: count finished requests of three records each.
func notes(t *testing.T, path string, count, start int) {
	t.Helper()
	for n := start; n < start+count; n++ {
		id, err := keeper.Request(path, rules, "agent:b", fmt.Sprintf("note-%d", n), "free", map[string]any{"n": n}, when(n))
		if err != nil {
			t.Fatal(err)
		}
		if out, err := keeper.Act(path, rules, id, func(q gate.RequestInfo) (any, error) { return n, nil }, when(n)); err != nil || !out.Ok {
			t.Fatal(out, err)
		}
	}
}

func parts(t *testing.T, path string) [][]chain.Link {
	t.Helper()
	files, err := keeper.Parts(path)
	if err != nil {
		t.Fatal(err)
	}
	return files
}

func files(t *testing.T, path string) int { return len(parts(t, path)) }

func size(t *testing.T, path string) int {
	n := 0
	for _, part := range parts(t, path) {
		n += len(part)
	}
	return n
}

func audited(t *testing.T, path string, r gate.Rules) {
	t.Helper()
	if v := keeper.Audit(path, r); !v.Ok || v.At != -1 || v.Reason != "" {
		t.Fatalf("audit: %+v", v)
	}
}

func same(t *testing.T, what string, got, want any) {
	t.Helper()
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("%s:\n got  %+v\n want %+v", what, got, want)
	}
}

// at gives where the machine is, read from the log.
func at(t *testing.T, m *Machine) (string, Context) {
	t.Helper()
	state, err := m.State()
	if err != nil {
		t.Fatal(err)
	}
	context, err := m.Context()
	if err != nil {
		t.Fatal(err)
	}
	return state, context
}

func events(t *testing.T, m *Machine) []Event {
	t.Helper()
	all, err := m.Events()
	if err != nil {
		t.Fatal(err)
	}
	return all
}

func numbers(all []Event) []int {
	out := []int{}
	for _, e := range all {
		out = append(out, e.N)
	}
	return out
}

func names(all []Event) []string {
	out := []string{}
	for _, e := range all {
		out = append(out, e.Event)
	}
	return out
}

func keysOf(all []Event) []string {
	out := []string{}
	for _, e := range all {
		out = append(out, e.Key)
	}
	return out
}

func can(t *testing.T, m *Machine, event string) bool {
	t.Helper()
	yes, err := m.Can(event)
	if err != nil {
		t.Fatal(err)
	}
	return yes
}

// sendAt sends an event and gives the state and whether it was accepted.
func sendAt(t *testing.T, m *Machine, event string, payload any, key string, n int) (string, bool) {
	t.Helper()
	state, accepted, _, err := m.Send(event, payload, key, when(n))
	if err != nil {
		t.Fatalf("send %s %q: %v", event, key, err)
	}
	return state, accepted
}

// held is what the files before the newest hold of a machine of agent:a: its last step and how many there are.
func held(t *testing.T, path, name string) (last keeper.EndedAt, steps int) {
	t.Helper()
	past, log := newest(t, path)
	last, err := past.LastStep(log, "agent:a", name)
	if err == nil {
		steps, err = past.Steps(log, "agent:a", name)
	}
	if err != nil {
		t.Fatal(err)
	}
	return last, steps
}

// keyed is what they hold under a key of agent:a.
func keyed(t *testing.T, path, key string) []keeper.EndedAt {
	t.Helper()
	past, log := newest(t, path)
	ended, err := past.Keyed(log, "agent:a", key)
	if err != nil {
		t.Fatal(err)
	}
	return ended
}

// ---- where it was (kept_roll_walk_back_finds_the_last_record, kept_roll_step_is_the_step_on_the_whole_log) ----
func TestAMachineWhoseLastStepIsTwoFilesBackIsWhereItWasAfterARestart(t *testing.T) {
	inForms(t, testAMachineWhoseLastStepIsTwoFilesBackIsWhereItWasAfterARestart)
}

func testAMachineWhoseLastStepIsTwoFilesBackIsWhereItWasAfterARestart(t *testing.T) {
	path := rollLog(t, 4)
	m := machine(t, path, "agent:a", "run")
	for n, event := range []string{"PROPOSE", "FAIL", "NEXT"} {
		if _, ok := sendAt(t, m, event, nil, "", n); !ok {
			t.Fatalf("%s was refused", event)
		}
	}
	made := files(t, path)
	notes(t, path, 3, 3)
	if files(t, path) < made+2 { // its last step is at least two files back
		t.Fatalf("%d files, then %d", made, files(t, path))
	}
	for _, cold := range []bool{false, true} { // this process, and one that has read nothing yet
		if cold {
			forget()
		}
		again := machine(t, path, "agent:a", "run")
		state, context := at(t, again)
		if state != "planning" || !reflect.DeepEqual(context, Context{"step": 1.0, "fails": 1.0, "last": nil}) || !can(t, again, "PROPOSE") || can(t, again, "NEXT") {
			t.Fatalf("cold %v: %s %v", cold, state, context)
		}
	}
	again := machine(t, path, "agent:a", "run")
	if _, ok := sendAt(t, again, "PROPOSE", nil, "", 20); !ok {
		t.Fatal("PROPOSE was refused")
	}
	if state, _ := at(t, machine(t, path, "agent:a", "run")); state != "acting" {
		t.Fatalf("it is in %s", state)
	}
	same(t, "the numbers of the steps", numbers(events(t, again)), []int{0, 1, 2, 3})
	same(t, "the steps", names(events(t, again)), []string{"PROPOSE", "FAIL", "NEXT", "PROPOSE"})
	audited(t, path, rules)
}

func TestAMachineThatNeverMovedIsAtItsStartOnARolledLog(t *testing.T) {
	inForms(t, testAMachineThatNeverMovedIsAtItsStartOnARolledLog)
}

func testAMachineThatNeverMovedIsAtItsStartOnARolledLog(t *testing.T) {
	path := rollLog(t, 4)
	notes(t, path, 4, 0)
	if files(t, path) < 3 {
		t.Fatal("the log did not roll")
	}
	m := machine(t, path, "agent:a", "run")
	state, context := at(t, m)
	if state != "planning" || !reflect.DeepEqual(context, Context{"step": 0.0, "fails": 0.0}) || len(events(t, m)) != 0 {
		t.Fatalf("%s %v", state, context)
	}
	if _, ok := sendAt(t, m, "NEXT", nil, "", 29); ok {
		t.Fatal("NEXT was accepted")
	}
	if _, ok := sendAt(t, m, "PROPOSE", nil, "", 30); !ok {
		t.Fatal("PROPOSE was refused")
	}
	if state, _ := at(t, machine(t, path, "agent:a", "run")); state != "acting" {
		t.Fatalf("it is in %s", state)
	}
}

func stored(t *testing.T, dir string) map[string]string {
	t.Helper()
	out := map[string]string{}
	entries, _ := os.ReadDir(dir)
	for _, e := range entries {
		data, err := os.ReadFile(filepath.Join(dir, e.Name()))
		if err != nil {
			t.Fatal(err)
		}
		out[e.Name()] = string(data)
	}
	return out
}

func TestARefusedEventWritesNothingOnARolledLog(t *testing.T) {
	path := rollLog(t, 3)
	m := machine(t, path, "agent:a", "run")
	if _, ok := sendAt(t, m, "PROPOSE", nil, "", 0); !ok { // three records: the file is full
		t.Fatal("PROPOSE was refused")
	}
	before := stored(t, filepath.Dir(path))
	if _, ok := sendAt(t, m, "PROPOSE", nil, "", 1); ok {
		t.Fatal("PROPOSE was accepted twice")
	}
	if after := stored(t, filepath.Dir(path)); !reflect.DeepEqual(after, before) || len(before) != 1 {
		t.Fatalf("a refused event wrote or rolled: %d names in the folder", len(after))
	}
}

// ---- a key ----
func TestAnEventRecordedUnderAKeyInTheFirstFileIsNotSentAgainInTheThird(t *testing.T) {
	inForms(t, testAnEventRecordedUnderAKeyInTheFirstFileIsNotSentAgainInTheThird)
}

func testAnEventRecordedUnderAKeyInTheFirstFileIsNotSentAgainInTheThird(t *testing.T) {
	path := rollLog(t, 4)
	m := machine(t, path, "agent:a", "run")
	if state, ok := sendAt(t, m, "PROPOSE", nil, "go", 0); !ok || state != "acting" {
		t.Fatal(state, ok)
	}
	if state, ok := sendAt(t, m, "NEXT", 1, "next", 1); !ok || state != "planning" {
		t.Fatal(state, ok)
	}
	notes(t, path, 3, 2)
	if files(t, path) < 3 {
		t.Fatal("the log did not roll")
	}
	before := size(t, path)
	for _, cold := range []bool{false, true} {
		if cold {
			forget()
		}
		// accepted, with the state it is in: nothing was sent
		if state, ok := sendAt(t, machine(t, path, "agent:a", "run"), "PROPOSE", nil, "go", 40); !ok || state != "planning" {
			t.Fatalf("cold %v: %s %v", cold, state, ok)
		}
	}
	if size(t, path) != before || len(events(t, m)) != 2 {
		t.Fatalf("the log went from %d to %d records, %d steps", before, size(t, path), len(events(t, m)))
	}
	if _, _, _, err := m.Send("FINISH", nil, "go"); err == nil || !strings.Contains(err.Error(), "already used for a different event") {
		t.Fatalf("a key used for another event: %v", err)
	}
}

func TestSendOutcomeIsSentOnceAcrossFiles(t *testing.T) {
	inForms(t, testSendOutcomeIsSentOnceAcrossFiles)
}

func testSendOutcomeIsSentOnceAcrossFiles(t *testing.T) {
	path := rollLog(t, 4)
	m := machine(t, path, "agent:a", "run")
	sendAt(t, m, "PROPOSE", nil, "", 0)
	id := strings.Repeat("c", 64)
	if state, sent, _, err := m.SendOutcome(id, "done", map[string]string{"done": "NEXT"}, nil, when(1)); err != nil || !sent || state != "planning" {
		t.Fatal(state, sent, err)
	}
	notes(t, path, 3, 2)
	if state, sent, _, err := m.SendOutcome(id, "done", map[string]string{"done": "NEXT"}, nil, when(40)); err != nil || !sent || state != "planning" || len(events(t, m)) != 2 {
		t.Fatal(state, sent, err, len(events(t, m)))
	}
}

// ---- the same answers as on one file ----
func plainEvents(all []Event) []Event {
	out := make([]Event, len(all))
	for i, e := range all {
		e.ID = "" // the ids differ between a log in one file and the same log in several
		out[i] = e
	}
	return out
}

func aLife(t *testing.T, path string) ([]string, []Event, []Event) {
	t.Helper()
	m, other := machine(t, path, "agent:a", "run"), machine(t, path, "agent:a", "other")
	seen := []string{}
	script := []string{"PROPOSE", "FAIL", "NOPE", "FAIL", "FAIL", "OK", "NEXT", "PROPOSE", "NEXT", "FINISH", "PROPOSE"}
	key := func(n int) string {
		if n%2 == 1 {
			return fmt.Sprintf("e-%d", n)
		}
		return ""
	}
	for n, event := range script {
		_, ok := sendAt(t, machine(t, path, "agent:a", "run"), event, map[string]any{"n": n}, key(n), n)
		state, context := at(t, machine(t, path, "agent:a", "run"))
		seen = append(seen, fmt.Sprint(ok, state, context))
		if n%3 == 0 {
			next := "NEXT"
			if state, _ := at(t, other); state == "planning" {
				next = "PROPOSE"
			}
			_, ok := sendAt(t, other, next, nil, "", n)
			seen = append(seen, fmt.Sprint(ok))
		}
	}
	for n, event := range script { // the keyed ones again: nothing is sent twice
		if n%2 == 1 {
			_, ok := sendAt(t, machine(t, path, "agent:a", "run"), event, map[string]any{"n": n}, key(n), 100+n)
			state, _ := at(t, machine(t, path, "agent:a", "run"))
			seen = append(seen, fmt.Sprint(ok, state))
		}
	}
	return seen, plainEvents(events(t, m)), plainEvents(events(t, other))
}

func TestEveryEventIsAnsweredOnARolledLogAsOnALogInOneFile(t *testing.T) {
	inForms(t, testEveryEventIsAnsweredOnARolledLogAsOnALogInOneFile)
}

func testEveryEventIsAnsweredOnARolledLogAsOnALogInOneFile(t *testing.T) {
	for _, limit := range []int{2, 3, 4, 5, 7} {
		dir := t.TempDir()
		one := rollLogAt(t, filepath.Join(dir, "one.json"), 0)
		rolled := rollLogAt(t, filepath.Join(dir, "rolled.json"), limit)
		wantSeen, wantMine, wantOther := aLife(t, one)
		gotSeen, gotMine, gotOther := aLife(t, rolled)
		same(t, fmt.Sprintf("limit %d: what the caller saw", limit), gotSeen, wantSeen)
		same(t, fmt.Sprintf("limit %d: the steps", limit), gotMine, wantMine)
		same(t, fmt.Sprintf("limit %d: the steps of the other machine", limit), gotOther, wantOther)
		if files(t, rolled) < 4 || files(t, one) != 1 || len(gotMine) < 6 {
			t.Fatalf("limit %d: %d files and %d, %d steps", limit, files(t, rolled), files(t, one), len(gotMine))
		}
		audited(t, rolled, rules)
	}
}

func TestOnlyInReadsARolledLog(t *testing.T) {
	path := rollLog(t, 4)
	m := machine(t, path, "agent:a", "run")
	sendAt(t, m, "PROPOSE", nil, "", 0)
	notes(t, path, 3, 1)
	if yes, no := m.OnlyIn("acting")(), m.OnlyIn("planning")(); yes != "" || !strings.Contains(no, "is in 'acting'") {
		t.Fatalf("%q %q", yes, no)
	}
}

// A failed step does not count as a step of a machine: a request with a machine's data that
// failed is neither its last step nor one of its steps, in the file it failed in or after it.
func TestAFailedStepIsNotAStepOfTheMachineInTheNewestFileOrInAnOlderOne(t *testing.T) {
	inForms(t, testAFailedStepIsNotAStepOfTheMachineInTheNewestFileOrInAnOlderOne)
}

func testAFailedStepIsNotAStepOfTheMachineInTheNewestFileOrInAnOlderOne(t *testing.T) {
	got := map[string][]string{}
	dir := t.TempDir()
	for name, limit := range map[string]int{"one.json": 0, "rolled.json": 4} {
		path := rollLogAt(t, filepath.Join(dir, name), limit)
		m := machine(t, path, "agent:a", "run")
		sendAt(t, m, "PROPOSE", nil, "first", 0)
		fail := func(n int, key string) {
			t.Helper()
			id, err := keeper.Request(path, rules, "agent:a", "event", "free", map[string]any{"machine": "run", "n": 7, "event": "FINISH", "payload": nil, "key": key}, when(n))
			if err != nil {
				t.Fatal(err)
			}
			if out, err := keeper.Act(path, rules, id, func(gate.RequestInfo) (any, error) { return nil, errors.New("it did not happen") }, when(n)); err != nil || out.Ok {
				t.Fatal(out, err)
			}
		}
		fail(1, "lost")
		seen := []string{}
		look := func() {
			t.Helper()
			forget()
			state, context := at(t, machine(t, path, "agent:a", "run"))
			seen = append(seen, fmt.Sprint(state, context, numbers(events(t, m)), names(events(t, m))))
		}
		look() // the failed step is in the newest file
		notes(t, path, 3, 2)
		look()                                                   // and now in an older one
		if _, ok := sendAt(t, m, "FAIL", nil, "lost", 20); !ok { // the key of the failed step is free: nothing was recorded under it
			t.Fatal("FAIL was refused")
		}
		look()
		fail(21, "lost-2")
		notes(t, path, 3, 22)
		if _, ok := sendAt(t, m, "NEXT", nil, "", 30); !ok {
			t.Fatal("NEXT was refused")
		}
		look()
		got[name] = seen
		if name == "rolled.json" {
			if _, steps := held(t, path, "run"); files(t, path) < 4 || steps != 2 {
				t.Fatalf("%d files, which hold %d steps", files(t, path), steps)
			}
			audited(t, path, rules)
		}
	}
	same(t, "on a rolled log as on one file", got["rolled.json"], got["one.json"])
	same(t, "the steps at the end", got["one.json"][3], fmt.Sprint("planning", Context{"step": 1.0, "fails": 1.0, "last": nil}, []int{0, 1, 2}, []string{"PROPOSE", "FAIL", "NEXT"}))
}

// ---- what a step reads ----
type readFile struct {
	name    string
	records int
}

// counting notes every file this package reads until the function it gives is called.
func counting(t *testing.T) (*[]readFile, func()) {
	t.Helper()
	read, real := &[]readFile{}, loadFile
	var mu sync.Mutex
	loadFile = func(path string) ([]chain.Link, error) {
		links, err := real(path)
		mu.Lock()
		*read = append(*read, readFile{filepath.Base(path), len(links)})
		mu.Unlock()
		return links, err
	}
	return read, func() { loadFile = real }
}

func namesRead(read []readFile) string {
	seen := map[string]bool{}
	for _, r := range read {
		seen[r.name] = true
	}
	all := []string{}
	for name := range seen {
		all = append(all, name)
	}
	sort.Strings(all)
	return strings.Join(all, " ")
}

func largest(read []readFile) int {
	n := 0
	for _, r := range read {
		if r.records > n {
			n = r.records
		}
	}
	return n
}

// hollow leaves of a file its carry record and its last lines, which is all that a look back reads of it.
func hollow(t *testing.T, from, to string) {
	t.Helper()
	data, err := os.ReadFile(from)
	if err != nil {
		t.Fatal(err)
	}
	end := bytes.Index(data, []byte("\n  }")) + 4
	if end < 4 || end > len(data)-200 {
		t.Fatal(from, "is too short for this test")
	}
	for n := end; n < len(data)-200; n++ {
		data[n] = 'x'
	}
	if err := os.WriteFile(to, data, 0o644); err != nil {
		t.Fatal(err)
	}
}

// hideOlder moves every older file of the log away but those named, and gives the way back. A log of the
// new form keeps of each the carry record it starts with, and nothing else that can be read. What
// a step does with the others out of reach, it does without reading them: this also holds for the
// keeper's own reads, which the counting does not see.
func hideOlder(t *testing.T, path string, keep ...int) func() {
	t.Helper()
	away := filepath.Join(filepath.Dir(path), "away")
	if err := os.MkdirAll(away, 0o755); err != nil {
		t.Fatal(err)
	}
	kept := map[string]bool{}
	for _, n := range keep {
		kept[fmt.Sprintf("%s.%d", filepath.Base(path), n)] = true
	}
	_, log := newest(t, path)
	moved, old := []string{}, gate.NamesAll(gate.Carried(log))
	entries, _ := os.ReadDir(filepath.Dir(path))
	for _, e := range entries {
		rest := strings.TrimPrefix(e.Name(), filepath.Base(path)+".")
		if rest == e.Name() || rest == "" || strings.Trim(rest, "0123456789") != "" || kept[e.Name()] {
			continue
		}
		if err := os.Rename(filepath.Join(filepath.Dir(path), e.Name()), filepath.Join(away, e.Name())); err != nil {
			t.Fatal(err)
		}
		moved = append(moved, e.Name())
		if rest != "1" && !old { // the first file starts with no carry record
			hollow(t, filepath.Join(away, e.Name()), filepath.Join(filepath.Dir(path), e.Name()))
		}
	}
	return func() {
		for _, name := range moved {
			if err := os.Rename(filepath.Join(away, name), filepath.Join(filepath.Dir(path), name)); err != nil {
				t.Fatal(err)
			}
		}
	}
}

// Counted, not timed: once this process has read the older files, a step with a key and a look at
// the state read the newest file and no older file, which are moved away meanwhile.
func TestAStepReadsTheNewestFileAndNoMoreHoweverLongTheHistory(t *testing.T) {
	inForms(t, testAStepReadsTheNewestFileAndNoMoreHoweverLongTheHistory)
}

func testAStepReadsTheNewestFileAndNoMoreHoweverLongTheHistory(t *testing.T) {
	seen := map[string]int{}
	dir := t.TempDir()
	for _, c := range []struct {
		name  string
		count int
	}{{"short", 4}, {"long", 40}} {
		path := rollLogAt(t, filepath.Join(dir, c.name+".json"), 6)
		m := machine(t, path, "agent:a", "run")
		sendAt(t, m, "PROPOSE", nil, "first", 0)
		notes(t, path, c.count, 1)
		at(t, m)
		read, stop := counting(t)
		back := hideOlder(t, path)
		at(t, m)
		if _, ok := sendAt(t, m, "FAIL", nil, "new", 300); !ok {
			t.Fatal("FAIL was refused")
		}
		if state, ok := sendAt(t, m, "PROPOSE", nil, "first", 301); !ok || state != "acting" { // an old key
			t.Fatal(state, ok)
		}
		back()
		stop()
		if namesRead(*read) != c.name+".json" || largest(*read) > 8 { // a step is three records at once
			t.Fatalf("%s: read %+v", c.name, *read)
		}
		seen[c.name] = len(*read)
	}
	if a, b := files(t, filepath.Join(dir, "short.json")), files(t, filepath.Join(dir, "long.json")); a < 3 || b < 21 {
		t.Fatalf("%d files and %d", a, b)
	}
	for name, count := range seen { // the two looks; the keeper's own read of the newest file at a step is not counted here
		if count < 2 || count > 4 {
			t.Fatalf("%s: %d reads", name, count)
		}
	}
}

// wayTo gives the numbers of the older files a process that knows nothing yet reads whole to use records of
// these: the files themselves and, past a carry record of the second form, each file from there down to them.
func wayTo(t *testing.T, path string, numbers ...int) (all []int) {
	t.Helper()
	_, log := newest(t, path)
	end := files(t, path) - 1
	for ; end > 1 && !gate.NamesAll(gate.Carried(log)); end-- {
		var err error
		if log, err = keeper.LoadRolled(fmt.Sprintf("%s.%d", path, end)); err != nil {
			t.Fatal(err)
		}
	}
	on := map[int]bool{}
	for _, number := range numbers {
		on[number] = true
		for n := number; n <= end; n++ {
			on[n] = true
		}
	}
	for n := range on {
		all = append(all, n)
	}
	sort.Ints(all)
	return all
}

// Counted from a cold start, at 20 files. The carry records name every step with its machine, its key and
// the file it was done in. So a new process reads the newest file, the one older file of the last step,
// and for an old key the one older file of that key. Of the others it reads the carry record they start
// with, and no more: the rest of them is out of reach meanwhile. Past a carry record of the second form it
// reads each file down to the one it needs, once: only so is that one known to be the one the log goes on
// from (27 Dec 2026).
func TestTheFirstLookAndTheFirstStepOfANewProcessReadAtMostTheOlderFilesTheCarryRecordNames(t *testing.T) {
	inForms(t, testTheFirstLookAndTheFirstStepOfANewProcessReadAtMostTheOlderFilesTheCarryRecordNames)
}

func testTheFirstLookAndTheFirstStepOfANewProcessReadAtMostTheOlderFilesTheCarryRecordNames(t *testing.T) {
	path := rollLog(t, 6)
	m := machine(t, path, "agent:a", "run")
	if _, ok := sendAt(t, m, "PROPOSE", nil, "first", 0); !ok {
		t.Fatal("PROPOSE was refused")
	}
	n := 0
	for files(t, path) < 9 {
		notes(t, path, 1, n)
		n++
	}
	if _, ok := sendAt(t, m, "FAIL", nil, "second", n); !ok {
		t.Fatal("FAIL was refused")
	}
	for files(t, path) < 20 {
		n++
		notes(t, path, 1, n)
	}
	of, steps := held(t, path, "run")
	last, first, second := of.File, keyed(t, path, "first"), keyed(t, path, "second")
	if files(t, path) != 20 || size(t, path) <= 110 || steps != 2 || last < 8 || last > 10 ||
		len(first) != 1 || first[0].File != 1 || !reflect.DeepEqual(second, []keeper.EndedAt{of}) {
		t.Fatalf("%d files, %d records, the carry records hold %v, %d steps, %v and %v", files(t, path), size(t, path), of, steps, first, second)
	}
	cold := func(what, machineName string, keep []int, use func(m *Machine)) {
		t.Helper()
		forget()
		read, stop := counting(t)
		back := hideOlder(t, path, keep...)
		use(machine(t, path, "agent:a", machineName))
		back()
		stop()
		allowed, times := map[string]bool{"log.json": true}, map[string]int{}
		for _, k := range keep {
			allowed[fmt.Sprintf("log.json.%d", k)] = true
		}
		for _, r := range *read {
			if !allowed[r.name] {
				t.Fatalf("%s: read %s", what, r.name)
			}
			if times[r.name]++; times[r.name] > 1 && r.name != "log.json" {
				t.Fatalf("%s: read %s twice", what, r.name)
			}
		}
		if times["log.json"] > 2 || largest(*read) > 8 { // in the new form at most 32 records, of more than 110
			t.Fatalf("%s: read %+v", what, *read)
		}
	}
	cold("a look", "run", wayTo(t, path, last), func(m *Machine) {
		if state, context := at(t, m); state != "acting" || !reflect.DeepEqual(context, Context{"step": 0.0, "fails": 1.0}) {
			t.Fatalf("a look: %s %v", state, context)
		}
	})
	cold("a machine that never moved", "never", nil, func(m *Machine) {
		if state, _ := at(t, m); state != "planning" {
			t.Fatalf("it is in %s", state)
		}
	})
	cold("an old key", "run", wayTo(t, path, last, 1), func(m *Machine) { // where it is, and what the key was used for
		if state, ok := sendAt(t, m, "PROPOSE", nil, "first", 900); !ok || state != "acting" {
			t.Fatal(state, ok)
		}
	})
	if len(events(t, m)) != 2 {
		t.Fatal("the old key was sent again")
	}
	cold("a refused event", "run", wayTo(t, path, last), func(m *Machine) {
		if _, ok := sendAt(t, m, "PROPOSE", nil, "new", 901); ok {
			t.Fatal("PROPOSE was accepted")
		}
	})
	cold("a step", "run", wayTo(t, path, last), func(m *Machine) {
		if _, ok := sendAt(t, m, "FAIL", nil, "third", 902); !ok {
			t.Fatal("FAIL was refused")
		}
	})
	all := events(t, m)
	same(t, "the numbers", numbers(all), []int{0, 1, 2})
	same(t, "the events", names(all), []string{"PROPOSE", "FAIL", "FAIL"})
	same(t, "the keys", keysOf(all), []string{"first", "second", "third"})
	forget()
	if _, _, _, err := machine(t, path, "agent:a", "run").Send("OK", nil, "second", when(903)); err == nil || !strings.Contains(err.Error(), `the key "second" was already used for a different event`) {
		t.Fatalf("a key used for another event: %v", err)
	}
	audited(t, path, rules)
}

// The carry records name every finished request of an asker under a key, whatever it is: a tool
// call, a step of another machine. A machine takes for its own only its own steps.
func TestAKeyOfAToolCallAndOfAnotherMachineIsNotThisMachines(t *testing.T) {
	inForms(t, testAKeyOfAToolCallAndOfAnotherMachineIsNotThisMachines)
}

func testAKeyOfAToolCallAndOfAnotherMachineIsNotThisMachines(t *testing.T) {
	path := rollLog(t, 6)
	id, err := keeper.Request(path, rules, "agent:a", "note", "free", map[string]any{"tool": "note", "args": 1, "key": "k"}, when(0))
	if err != nil {
		t.Fatal(err)
	}
	if out, err := keeper.Act(path, rules, id, func(gate.RequestInfo) (any, error) { return 1, nil }, when(0)); err != nil || !out.Ok {
		t.Fatal(out, err)
	}
	if _, ok := sendAt(t, machine(t, path, "agent:a", "other"), "PROPOSE", nil, "k", 1); !ok {
		t.Fatal("PROPOSE was refused")
	}
	notes(t, path, 6, 2)
	if named := keyed(t, path, "k"); files(t, path) < 3 || len(named) != 2 {
		t.Fatalf("%d files, the carry records name %v", files(t, path), named)
	}
	forget()
	m := machine(t, path, "agent:a", "run")
	if state, _ := at(t, m); state != "planning" {
		t.Fatalf("it is in %s", state)
	}
	if state, ok := sendAt(t, m, "FINISH", nil, "k", 50); !ok || state != "done" { // the key is new to this machine
		t.Fatal(state, ok)
	}
	same(t, "the numbers", numbers(events(t, m)), []int{0})
	if state, _ := at(t, machine(t, path, "agent:a", "other")); state != "acting" {
		t.Fatalf("the other machine is in %s", state)
	}
}

// forge rewrites the carry record of the newest file and seals the file again.
func forge(t *testing.T, path string, change func(d map[string]any)) {
	t.Helper()
	rewrite(t, path, 1, change)
}

// anew writes a file anew: change is given what each record says, and every seal is made again.
func anew(t *testing.T, path string, change func(d map[string]any)) {
	t.Helper()
	rewrite(t, path, -1, change)
}

// rewrite gives change what the first count records of a file say (all of them: -1) and seals the file again.
func rewrite(t *testing.T, path string, count int, change func(d map[string]any)) {
	t.Helper()
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	var file map[string]any
	if err := json.Unmarshal(data, &file); err != nil {
		t.Fatal(err)
	}
	name := "goes_on"
	for _, other := range []string{"rolled", "log"} {
		if _, is := file[other]; is {
			name = other
		}
	}
	rolled := file[name].([]any)
	for n, item := range rolled {
		if count < 0 || n < count {
			change(item.(map[string]any)["entry"].(map[string]any)["detail"].(map[string]any))
		}
	}
	links, now := chain.Empty(), map[string]string{}
	for _, item := range rolled { // a request of this file has a new id once the carry record has changed
		link := item.(map[string]any)
		entry := link["entry"].(map[string]any)
		if detail, isMap := entry["detail"].(map[string]any); isMap {
			if ref, _ := detail["ref"].(string); now[ref] != "" {
				detail["ref"] = now[ref]
			}
		}
		if links, err = chain.Append(links, entry); err != nil {
			t.Fatal(err)
		}
		now[link["seal"].(string)] = links[len(links)-1].Seal
	}
	list := []any{}
	for _, l := range links {
		list = append(list, map[string]any{"entry": l.Entry, "prev": l.Prev, "seal": l.Seal})
	}
	out, err := json.Marshal(map[string]any{name: list, "head": chain.Head(links), "limit": file["limit"]})
	if err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(path, out, 0o644); err != nil {
		t.Fatal(err)
	}
}

// The kept machine believes the carry record, as every writer does; Audit does not.
func TestACarryRecordThatCallsAnotherRequestAStepStopsTheMachine(t *testing.T) {
	path := rollLog(t, 6)
	sendAt(t, machine(t, path, "agent:a", "run"), "PROPOSE", nil, "", 0)
	notes(t, path, 6, 1)
	if files(t, path) < 3 {
		t.Fatal("the log did not roll")
	}
	forge(t, path, func(d map[string]any) {
		rows := d["ended"].([]any)
		row := rows[len(rows)-1].(map[string]any)
		row["who"], row["machine"] = "agent:a", "run"
	})
	for name, use := range map[string]func(m *Machine) error{
		"a look": func(m *Machine) error { _, err := m.State(); return err },
		"a step": func(m *Machine) error { _, _, _, err := m.Send("FAIL", nil, "", when(60)); return err },
	} {
		forget()
		if err := use(machine(t, path, "agent:a", "run")); err == nil || !strings.Contains(err.Error(), "does not hold the step ") ||
			!strings.Contains(err.Error(), " the carry record names as the last of a machine") {
			t.Fatalf("%s: %v", name, err)
		}
	}
	if v := keeper.Audit(path, rules); v.Ok || !strings.Contains(v.Reason, "alters a finished request of the file before it") {
		t.Fatalf("audit: %+v", v)
	}
}

// The same for one of the old form, which names the last step of every machine.
func TestACarryRecordThatNamesAWrongLastStepStopsTheMachine(t *testing.T) {
	writeForm(t, "old")
	path := rollLog(t, 6)
	m := machine(t, path, "agent:a", "run")
	sendAt(t, m, "PROPOSE", nil, "", 0)
	notes(t, path, 6, 1)
	all, err := keeper.Requests(path, rules)
	if err != nil || files(t, path) < 3 {
		t.Fatal(err, files(t, path))
	}
	note := all[1].ID
	forge(t, path, func(d map[string]any) {
		d["machines"].(map[string]any)["agent:a"].(map[string]any)["run"].(map[string]any)["last"] = note
	})
	forget()
	if _, err := machine(t, path, "agent:a", "run").State(); err == nil || !strings.Contains(err.Error(), "does not hold the step ") ||
		!strings.Contains(err.Error(), " the carry record names as the last of a machine") {
		t.Fatalf("a wrong last step: %v", err)
	}
	if v := keeper.Audit(path, rules); v.Ok || !strings.Contains(v.Reason, "names a last step of a machine that is not its last") {
		t.Fatalf("audit: %+v", v)
	}
}

func TestALogRolledOverInTheFirstFormOfTheCarryRecordIsRefused(t *testing.T) {
	writeForm(t, "old")
	path := rollLog(t, 6)
	m := machine(t, path, "agent:a", "run")
	sendAt(t, m, "PROPOSE", nil, "", 0)
	notes(t, path, 4, 1)
	forge(t, path, func(d map[string]any) { delete(d, "keys"); delete(d, "machines") })
	uses := map[string]func() error{
		"state":  func() error { _, err := m.State(); return err },
		"send":   func() error { _, _, _, err := m.Send("FAIL", nil, "", when(60)); return err },
		"events": func() error { _, err := m.Events(); return err },
	}
	for name, use := range uses {
		if err := use(); err == nil || !strings.Contains(err.Error(), "carry record of the first form") {
			t.Fatalf("%s: %v", name, err)
		}
	}
}

// ---- kills ----
func counter(t *testing.T, log string) *Machine {
	t.Helper()
	m, err := counterMachine(log)
	if err != nil {
		t.Fatal(err)
	}
	return m
}

func counterMachine(log string) (*Machine, error) {
	return New(log, freeRules, "agent:a", "counter", Config{
		Initial: "count",
		Context: Context{"n": 0},
		States: map[string]state{"count": {On: map[string]arrow{
			"TICK": {Target: "count", Action: func(c *Context) { (*c)["n"] = num(*c, "n") + 1 }}}}},
	}, "free")
}

// The child: this test binary, run again with KEPT_ROLL_CHILD=<log>,<first>,<count>. It sends TICK
// under the keys tick-<n>, printing TRY n before each and ACK n <the count> after it. It is
// killed from outside.
func TestKeptRollChild(t *testing.T) {
	spec := strings.Split(os.Getenv("KEPT_ROLL_CHILD"), ",")
	if len(spec) != 3 {
		return
	}
	first, _ := strconv.Atoi(spec[1])
	count, _ := strconv.Atoi(spec[2])
	m, err := counterMachine(spec[0])
	if err != nil {
		os.Exit(9)
	}
	out := bufio.NewWriter(os.Stdout)
	for n := first; n < first+count; n++ {
		fmt.Fprintln(out, "TRY", n)
		out.Flush()
		if _, _, _, err := m.Send("TICK", nil, fmt.Sprintf("tick-%d", n)); err != nil {
			fmt.Fprintln(out, "ERR", err)
			out.Flush()
			os.Exit(9)
		}
		context, _ := m.Context()
		fmt.Fprintln(out, "ACK", n, context["n"])
		out.Flush()
	}
	os.Exit(0)
}

func TestAStateChangedInAnOlderFileIsNotGoneOnFrom(t *testing.T) {
	inForms(t, testAStateChangedInAnOlderFileIsNotGoneOnFrom)
}

func testAStateChangedInAnOlderFileIsNotGoneOnFrom(t *testing.T) {
	// (26 Dec 2026, a second reader) One word of the file the last step is in was changed, its stamps left as they
	// were: the machine went on from the state it then read, and with the word put back the audit was good.
	path := rollLog(t, 4)
	sendAt(t, machine(t, path, "agent:a", "run"), "PROPOSE", nil, "", 0)
	notes(t, path, 6, 1)
	file, word := path+".1", []byte(`"state": "acting"`)
	good, err := os.ReadFile(file)
	if err != nil || bytes.Count(good, word) != 1 {
		t.Fatal(err, "the state is not there once")
	}
	was, _ := os.ReadFile(path)
	os.WriteFile(file, bytes.Replace(good, word, []byte(`"state": "planning"`), 1), 0o644)
	for _, use := range []func(m *Machine) error{
		func(m *Machine) error { _, err := m.State(); return err },
		func(m *Machine) error { _, _, _, err := m.Send("PROPOSE", nil, "", when(20)); return err },
	} {
		forget()
		if err := use(machine(t, path, "agent:a", "run")); err == nil || !strings.Contains(err.Error(), "log.json.1: broken link at record 2: the file was changed") {
			t.Fatal(err)
		}
	}
	if now, _ := os.ReadFile(path); !bytes.Equal(now, was) {
		t.Fatal("something was written")
	}
	os.WriteFile(file, good, 0o644)
	if state, _ := at(t, machine(t, path, "agent:a", "run")); state != "acting" {
		t.Fatalf("it is in %s", state)
	}
}

func TestAStateInAnOlderFileWrittenAnewIsNotGoneOnFrom(t *testing.T) {
	inForms(t, testAStateInAnOlderFileWrittenAnewIsNotGoneOnFrom)
}

func testAStateInAnOlderFileWrittenAnewIsNotGoneOnFrom(t *testing.T) {
	// (27 Dec 2026) Every seal of the file was made again, far behind a carry record of the second form: the machine
	// said it was in a state it never was in, and its next step was written from there. With the old file
	// put back the audit was good.
	path := rollLog(t, 4)
	sendAt(t, machine(t, path, "agent:a", "run"), "PROPOSE", nil, "", 0)
	notes(t, path, 8, 1)
	if files(t, path) < 7 {
		t.Fatal("the log is too short")
	}
	text := func(name string) []byte {
		data, err := os.ReadFile(name)
		if err != nil {
			t.Fatal(err)
		}
		return data
	}
	first, second := path+".1", path+".2"
	good, after, was := text(first), text(second), text(path)
	old, err := keeper.Load(first)
	if err != nil {
		t.Fatal(err)
	}
	seen := 0
	anew(t, first, func(d map[string]any) {
		if result, _ := d["result"].(map[string]any); result["state"] == "acting" {
			result["state"] = "planning"
			seen++
		}
	})
	made, err := keeper.Load(first)
	if err != nil || seen != 1 {
		t.Fatal(err, seen)
	}
	for _, use := range []func(m *Machine) error{
		func(m *Machine) error { _, err := m.State(); return err },
		func(m *Machine) error { _, err := m.Events(); return err },
		func(m *Machine) error { _, _, _, err := m.Send("PROPOSE", nil, "", when(20)); return err },
	} {
		forget()
		if err := use(machine(t, path, "agent:a", "run")); err == nil || !strings.Contains(err.Error(), "log.json.1 does not end at the stamp the file after it names") {
			t.Fatal(err)
		}
	}
	if !bytes.Equal(text(path), was) {
		t.Fatal("something was written")
	}
	// the file after it, made to name the new one and its seals left as they were, does not vouch for it
	os.WriteFile(second, bytes.Replace(after, []byte(chain.Head(old)), []byte(chain.Head(made)), 1), 0o644)
	forget()
	if _, err := machine(t, path, "agent:a", "run").State(); err == nil || !strings.Contains(err.Error(), "log.json.2: broken link at") {
		t.Fatal(err)
	}
	os.WriteFile(first, good, 0o644)
	os.WriteFile(second, after, 0o644)
	if state, _ := at(t, machine(t, path, "agent:a", "run")); state != "acting" {
		t.Fatalf("it is in %s", state)
	}
}

func TestTwoLogsThatBeginAlikeAreTwoForOneProcess(t *testing.T) {
	inForms(t, testTwoLogsThatBeginAlikeAreTwoForOneProcess)
}

func testTwoLogsThatBeginAlikeAreTwoForOneProcess(t *testing.T) {
	// (26 Dec 2026, a second reader) The first steps have the same id, for an id is the stamp of what was asked and of
	// the head of the log: by it alone the second machine was given the context of the first.
	var ids []string
	for _, start := range []int{0, 100} {
		path := rollLog(t, 4)
		m, err := New(path, rules, "agent:a", "counter", Config{Initial: "count", Context: Context{"n": start}, States: map[string]state{"count": {On: map[string]arrow{
			"TICK": {Target: "count", Action: func(c *Context) { (*c)["n"] = num(*c, "n") + 1 }}}}}}, "free")
		if err != nil {
			t.Fatal(err)
		}
		sendAt(t, m, "TICK", nil, "", 0)
		ids = append(ids, events(t, m)[0].ID)
		notes(t, path, 6, 1)
		if _, context := at(t, m); num(context, "n") != float64(start+1) {
			t.Fatalf("a machine begun at %d is at %v", start, context)
		}
	}
	if ids[0] != ids[1] {
		t.Fatal("the logs do not begin alike")
	}
}

func TestStepsKilledFromOutsideWhileTheLogRollsOverAgainAndAgain(t *testing.T) {
	log := filepath.Join(t.TempDir(), "log.json")
	if err := keeper.Init(log, 3); err != nil {
		t.Fatal(err)
	}
	rng, next := rand.New(rand.NewSource(20261207)), 0
	for round := 0; round < 8; round++ {
		c := exec.Command(os.Args[0], "-test.run=^TestKeptRollChild$")
		c.Env = append(os.Environ(), fmt.Sprintf("KEPT_ROLL_CHILD=%s,%d,400", log, next))
		pipe, err := c.StdoutPipe()
		if err != nil {
			t.Fatal(err)
		}
		if err := c.Start(); err != nil {
			t.Fatal(err)
		}
		r := bufio.NewReader(pipe)
		lines := []string{}
		line, _ := r.ReadString('\n')
		lines = append(lines, line)
		time.Sleep(time.Duration(rng.Float64() * 0.08 * float64(time.Second)))
		c.Process.Kill()
		for {
			line, err := r.ReadString('\n')
			if line != "" {
				lines = append(lines, line)
			}
			if err != nil {
				break
			}
		}
		if err := c.Wait(); err == nil || c.ProcessState.ExitCode() != -1 {
			t.Fatalf("round %d: the child was not killed: %v\n%s", round, err, strings.Join(lines, ""))
		}
		tried := -1
		for _, line := range lines {
			if f := strings.Fields(line); len(f) == 2 && f[0] == "TRY" {
				tried, _ = strconv.Atoi(f[1])
			}
		}
		if tried < 0 {
			t.Fatalf("round %d: the child tried nothing: %q", round, lines)
		}
		keeper.ClearDeadLock(log)
		audited(t, log, freeRules)
		next = tried // the next process sends again the step the kill cut short
		forget()
		m := counter(t, log)
		all := events(t, m)
		want := []string{}
		for n := 0; n < next; n++ {
			want = append(want, fmt.Sprintf("tick-%d", n))
		}
		if got := keysOf(all); !reflect.DeepEqual(got, want) && !reflect.DeepEqual(got, append(want, fmt.Sprintf("tick-%d", next))) {
			t.Fatalf("round %d: the steps are %v, the child tried %d", round, got, next)
		}
		if _, context := at(t, m); !reflect.DeepEqual(context, Context{"n": float64(len(all))}) { // every step counted once
			t.Fatalf("round %d: %v after %d steps", round, context, len(all))
		}
		same(t, "the numbers of the steps", numbers(all), numbersTo(len(all)))
	}
	if files(t, log) <= 3 {
		t.Fatal("the log did not roll")
	}
}

func numbersTo(n int) []int {
	out := []int{}
	for i := 0; i < n; i++ {
		out = append(out, i)
	}
	return out
}

// What a kill half way through a roll-over leaves (specs/level-neg2/STORAGE.md, "A log that goes on
// in a new file"), made by hand, since the moments inside the keeper cannot be reached from this
// package (the keeper's own tests kill at each of them): the full file still at the name of the
// log, and beside it `<log>.<n>` as a second name of that very file, or as an earlier length of it
// when a keeper that does not roll has written since. The step that was being written is not in
// the log; the next process sends it again under its key and it is in the log once.
func TestAStepOnALogLeftHalfRolledOverByAKillIsRecordedOnce(t *testing.T) {
	for _, left := range []string{"nothing", "the second name", "an earlier length"} {
		log := rollLog(t, 3)
		m := counter(t, log)
		if _, _, _, err := m.Send("TICK", nil, "tick-0", when(0)); err != nil { // three records: the file is full
			t.Fatal(err)
		}
		switch left {
		case "the second name":
			if err := os.Link(log, log+".1"); err != nil {
				t.Fatal(err)
			}
		case "an earlier length":
			data, err := os.ReadFile(log)
			if err != nil {
				t.Fatal(err)
			}
			if err := os.WriteFile(log+".1", data, 0o644); err != nil {
				t.Fatal(err)
			}
			if _, err := keeper.Update(log, func(links []chain.Link) ([]chain.Link, error) { // a keeper that does not roll
				return gate.Request(freeRules, links, "agent:b", "note", "free", when(1), nil)
			}); err != nil {
				t.Fatal(err)
			}
		}
		forget()
		again := counter(t, log)
		if _, context := at(t, again); !reflect.DeepEqual(context, Context{"n": 1.0}) || files(t, log) != 1 {
			t.Fatalf("%s: %v", left, context)
		}
		for n := 0; n < 3; n++ { // tick-0 again, then two new steps
			if _, ok, _, err := again.Send("TICK", nil, fmt.Sprintf("tick-%d", n), when(10+n)); err != nil || !ok {
				t.Fatalf("%s: tick-%d: %v %v", left, n, ok, err)
			}
		}
		forget()
		all := events(t, counter(t, log))
		same(t, left+": the keys", keysOf(all), []string{"tick-0", "tick-1", "tick-2"})
		same(t, left+": the numbers", numbers(all), []int{0, 1, 2})
		if _, context := at(t, counter(t, log)); !reflect.DeepEqual(context, Context{"n": 3.0}) || files(t, log) < 3 {
			t.Fatalf("%s: %v, %d files", left, context, files(t, log))
		}
		audited(t, log, freeRules)
	}
}
