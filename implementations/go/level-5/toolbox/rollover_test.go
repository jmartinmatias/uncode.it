package toolbox

// Tests for the toolbox on a keeper log that goes on in new files (SPEC.md, "A log in several
// files"). Until 7 Dec 2026 the Go toolbox read the whole history from one file and refused a
// rolled log. The rules these follow are proved in Lean on a model (`toolbox_roll_*` in
// proofs/lean/Uncode/Level5.lean); the code is tested against them here. They mirror
// implementations/python/level-5/toolbox/test_toolbox_rollover.py.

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
	"runtime"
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

var rollRules = gate.Rules{"free": {}, "money": {Approval: true, Approvers: []string{"person:ana"}}}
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
	askedMu.Lock()
	askedData = map[string]any{}
	askedMu.Unlock()
}

// ranList is what a tool was run with, in order.
type ranList struct {
	mu   sync.Mutex
	args []any
}

func (r *ranList) add(args any) int {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.args = append(r.args, args)
	return r.countLocked(args)
}

func (r *ranList) countLocked(args any) int {
	n := 0
	for _, a := range r.args {
		if reflect.DeepEqual(a, args) {
			n++
		}
	}
	return n
}

// count says how often the tool was run with these args, as the log holds them (a number is a float64).
func (r *ranList) count(args any) int {
	r.mu.Lock()
	defer r.mu.Unlock()
	return r.countLocked(args)
}

func (r *ranList) len() int {
	r.mu.Lock()
	defer r.mu.Unlock()
	return len(r.args)
}

// rollBox gives a toolbox for agent:a whose tools note what they were run with and fail the first
// failTimes times for each args.
func rollBox(t *testing.T, path string, ran *ranList, failTimes int, repeatable bool) *Toolbox {
	t.Helper()
	note := func(args any) (any, error) {
		if ran.add(args) <= failTimes {
			return nil, errors.New("not yet")
		}
		return map[string]any{"did": args}, nil
	}
	box, err := New(path, rollRules, "agent:a", map[string]Tool{"note": {Fn: note, Rule: "free", Repeatable: repeatable}, "pay": {Fn: note, Rule: "money"}})
	if err != nil {
		t.Fatal(err)
	}
	return box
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

func call(t *testing.T, box *Toolbox, tool string, args any, key string, n int) Story {
	t.Helper()
	s, err := box.Call(tool, args, key, when(n))
	if err != nil {
		t.Fatalf("call %s %v %q: %v", tool, args, key, err)
	}
	return s
}

// fill makes count finished calls under keys of their own: three records each.
func fill(t *testing.T, box *Toolbox, count, start int) {
	t.Helper()
	for n := start; n < start+count; n++ {
		if s := call(t, box, "note", map[string]any{"n": n}, fmt.Sprintf("fill-%d", n), n); s.Status != gate.Done {
			t.Fatalf("fill %d: %s", n, s.Status)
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

func audited(t *testing.T, path string, rules gate.Rules) {
	t.Helper()
	if v := keeper.Audit(path, rules); !v.Ok || v.At != -1 || v.Reason != "" {
		t.Fatalf("audit: %+v", v)
	}
}

func refused(t *testing.T, err error, words string) {
	t.Helper()
	if err == nil || !strings.Contains(err.Error(), words) {
		t.Fatalf("want a refusal with %q, got %v", words, err)
	}
}

func same(t *testing.T, what string, got, want any) {
	t.Helper()
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("%s:\n got  %+v\n want %+v", what, got, want)
	}
}

// dying runs f in a goroutine of its own, which a tool may end with runtime.Goexit: what it wrote
// stays and nothing after it is written, as when a process dies while the tool runs.
func dying(f func()) {
	done := make(chan struct{})
	go func() { defer close(done); f() }()
	<-done
}

func diesBox(t *testing.T, path string, ran *ranList, tool string, repeatable bool) *Toolbox {
	t.Helper()
	box, err := New(path, rollRules, "agent:a", map[string]Tool{tool: {Fn: func(args any) (any, error) {
		ran.add(args)
		runtime.Goexit()
		return nil, nil
	}, Rule: "free", Repeatable: repeatable}})
	if err != nil {
		t.Fatal(err)
	}
	return box
}

func carryKeys(t *testing.T, path, who, key string) []keeper.EndedAt {
	t.Helper()
	past, log := newest(t, path)
	ended, err := past.Keyed(log, who, key)
	if err != nil {
		t.Fatal(err)
	}
	return ended
}

// ---- a keyed call finished before a roll-over is not run again (toolbox_roll_finished_call_is_not_run_again) ----
func TestAKeyedCallFinishedInTheFirstFileAndCalledAgainInTheThirdRunsNothing(t *testing.T) {
	inForms(t, testAKeyedCallFinishedInTheFirstFileAndCalledAgainInTheThirdRunsNothing)
}

func testAKeyedCallFinishedInTheFirstFileAndCalledAgainInTheThirdRunsNothing(t *testing.T) {
	path, ran := rollLog(t, 4), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	first := call(t, box, "note", map[string]any{"n": "once"}, "k", 0)
	if first.Status != gate.Done || !reflect.DeepEqual(first.Result, map[string]any{"did": map[string]any{"n": "once"}}) || files(t, path) != 1 {
		t.Fatalf("the first call: %+v, %d files", first, files(t, path))
	}
	fill(t, box, 3, 1)
	if files(t, path) < 3 || ran.len() != 4 {
		t.Fatalf("%d files, %d runs", files(t, path), ran.len())
	}
	before := size(t, path)
	again := call(t, rollBox(t, path, ran, 0, false), "note", map[string]any{"n": "once"}, "k", 50) // the restart
	same(t, "the call again", again, first)
	if ran.len() != 4 || size(t, path) != before {
		t.Fatalf("it ran %d times, and the log went from %d to %d records", ran.len(), before, size(t, path))
	}
	story, err := box.StoryOf("k")
	if err != nil {
		t.Fatal(err)
	}
	same(t, "the story by key", story, first)
	if id, err := box.Ask("note", map[string]any{"n": "once"}, "k"); err != nil || id != first.ID {
		t.Fatalf("asking again: %v %v", id, err)
	}
	audited(t, path, rollRules)
}

func TestAProcessThatHasReadNothingYetFindsTheOldCallToo(t *testing.T) {
	inForms(t, testAProcessThatHasReadNothingYetFindsTheOldCallToo)
}

func testAProcessThatHasReadNothingYetFindsTheOldCallToo(t *testing.T) {
	path, ran := rollLog(t, 4), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	first := call(t, box, "note", 1, "k", 0)
	fill(t, box, 5, 1)
	if files(t, path) < 4 {
		t.Fatalf("%d files", files(t, path))
	}
	forget()
	same(t, "the call again", call(t, rollBox(t, path, ran, 0, false), "note", 1, "k", 60), first)
	if ran.count(1.0) != 1 {
		t.Fatalf("the tool ran %d times", ran.count(1.0))
	}
}

func TestAKeyUsedInAnOldFileForADifferentCallIsRefused(t *testing.T) {
	inForms(t, testAKeyUsedInAnOldFileForADifferentCallIsRefused)
}

func testAKeyUsedInAnOldFileForADifferentCallIsRefused(t *testing.T) {
	path, ran := rollLog(t, 4), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	call(t, box, "note", 1, "k", 0)
	fill(t, box, 3, 1)
	_, err := box.Call("note", 2, "k")
	refused(t, err, "already used for a different call")
	if ran.count(2.0) != 0 {
		t.Fatal("the other call ran")
	}
}

// ---- the same answers as on one file (toolbox_roll_call_answers_as_on_the_whole_history) ----
func plainStories(all []Story) []Story {
	out := make([]Story, len(all))
	for i, s := range all {
		s.ID = "" // the ids differ between a log in one file and the same log in several
		out[i] = s
	}
	return out
}

func noIDs(items []map[string]any) []map[string]any {
	for _, item := range items {
		delete(item, "id")
	}
	return items
}

// aLife is a run of calls of every kind: every story a caller saw, the final history, what ran.
func aLife(t *testing.T, path string) ([]Story, []Story, []any) {
	t.Helper()
	ran := &ranList{}
	box := rollBox(t, path, ran, 1, true)
	seen := []Story{}
	answer := func(kind, id string, n int) {
		t.Helper()
		if _, err := keeper.Answer(path, rollRules, kind, id, "person:ana", "", when(n)); err != nil {
			t.Fatal(err)
		}
	}
	seen = append(seen, call(t, box, "note", "a", "a", 1)) // fails once: failed
	seen = append(seen, call(t, box, "pay", 5, "p", 2))    // waits for ana
	seen = append(seen, call(t, box, "note", "b", "b", 3)) // fails once: failed
	asked, err := box.Retry("a", when(4))                  // asked once more
	if err != nil {
		t.Fatal(err)
	}
	seen = append(seen, asked)
	seen = append(seen, call(t, box, "note", "a", "a", 5)) // done at the second request
	answer("approve", seen[1].ID, 6)
	seen = append(seen, call(t, box, "pay", 5, "p", 7)) // allowed now: runs, fails once
	seen = append(seen, call(t, box, "note", "c", "", 8))
	seen = append(seen, call(t, box, "pay", 6, "q", 9))
	answer("deny", seen[len(seen)-1].ID, 10)
	seen = append(seen, call(t, box, "pay", 6, "q", 11))    // denied: not run
	seen = append(seen, call(t, box, "note", "a", "a", 12)) // done long ago
	seen = append(seen, call(t, box, "note", "b", "b", 13)) // failed stays failed
	history, err := box.History()
	if err != nil {
		t.Fatal(err)
	}
	return plainStories(seen), plainStories(history), ran.args
}

func TestEveryCallIsAnsweredOnARolledLogAsOnALogInOneFile(t *testing.T) {
	inForms(t, testEveryCallIsAnsweredOnARolledLogAsOnALogInOneFile)
}

func testEveryCallIsAnsweredOnARolledLogAsOnALogInOneFile(t *testing.T) {
	for _, limit := range []int{2, 3, 4, 5, 7} {
		dir := t.TempDir()
		one := rollLogAt(t, filepath.Join(dir, "one.json"), 0)
		rolled := rollLogAt(t, filepath.Join(dir, "rolled.json"), limit)
		wantSeen, wantHistory, wantRan := aLife(t, one)
		gotSeen, gotHistory, gotRan := aLife(t, rolled)
		same(t, fmt.Sprintf("limit %d: the stories the caller saw", limit), gotSeen, wantSeen)
		same(t, fmt.Sprintf("limit %d: the history", limit), gotHistory, wantHistory)
		same(t, fmt.Sprintf("limit %d: what ran", limit), gotRan, wantRan)
		if files(t, rolled) < 3 || files(t, one) != 1 {
			t.Fatalf("limit %d: %d files and %d", limit, files(t, rolled), files(t, one))
		}
		audited(t, rolled, rollRules)
		a, err := History(rolled, rollRules, "")
		b, err2 := History(one, rollRules, "")
		if err != nil || err2 != nil {
			t.Fatal(err, err2)
		}
		same(t, "the history of every asker", plainStories(a), plainStories(b))
		x, err := Timeline(rolled, rollRules)
		y, err2 := Timeline(one, rollRules)
		if err != nil || err2 != nil {
			t.Fatal(err, err2)
		}
		same(t, "the timeline", noIDs(x), noIDs(y))
	}
}

// ---- a retry after a failure, across a roll-over ----
func TestARetryAfterAFailureInAnOlderFile(t *testing.T) {
	inForms(t, testARetryAfterAFailureInAnOlderFile)
}

func testARetryAfterAFailureInAnOlderFile(t *testing.T) {
	path, ran := rollLog(t, 4), &ranList{}
	box := rollBox(t, path, ran, 1, true)
	failed := call(t, box, "note", "x", "k", 0)
	if failed.Status != gate.Failed || ran.len() != 1 {
		t.Fatalf("%+v", failed)
	}
	fill(t, rollBox(t, path, &ranList{}, 0, false), 3, 1)
	if files(t, path) < 3 {
		t.Fatal("the log did not roll")
	}
	same(t, "a failure is final until retry", call(t, box, "note", "x", "k", 40), failed)
	asked, err := box.Retry("k", when(41))
	if err != nil || asked.Status != gate.Allowed || asked.ID == failed.ID || asked.Key != "k" || ran.len() != 1 {
		t.Fatalf("retry: %+v %v", asked, err)
	}
	done := call(t, box, "note", "x", "k", 42)
	if done.Status != gate.Done || done.ID != asked.ID || ran.len() != 2 {
		t.Fatalf("after the retry: %+v, %d runs", done, ran.len())
	}
	_, err = box.Retry("k")
	refused(t, err, "is done, not failed")
	history, _ := box.History()
	var statuses []string
	for _, s := range history {
		if s.Key == "k" {
			statuses = append(statuses, s.Status)
		}
	}
	same(t, "the calls of the key", statuses, []string{"failed", "done"})
	audited(t, path, rollRules)
}

func TestARetryIsRefusedAcrossFilesAsInOne(t *testing.T) {
	inForms(t, testARetryIsRefusedAcrossFilesAsInOne)
}

func testARetryIsRefusedAcrossFilesAsInOne(t *testing.T) {
	path := rollLog(t, 4)
	box := rollBox(t, path, &ranList{}, 1, false) // not repeatable
	call(t, box, "note", "x", "k", 0)
	fill(t, rollBox(t, path, &ranList{}, 0, false), 3, 1)
	_, err := box.Retry("k")
	refused(t, err, "is not repeatable")
	_, err = box.Retry("nope")
	refused(t, err, `no call of this toolbox has the key "nope"`)
}

// ---- a call left started in an older file ----
func TestACallLeftStartedBeforeARollOverIsNotRunAgainAndIsReported(t *testing.T) {
	path, ran := rollLog(t, 4), &ranList{}
	dying(func() { diesBox(t, path, ran, "pay", false).Call("pay", 7, "p", when(0)) })
	fill(t, rollBox(t, path, &ranList{}, 0, false), 3, 1)
	if files(t, path) < 3 {
		t.Fatal("the log did not roll")
	}
	after := diesBox(t, path, ran, "pay", false)
	story := call(t, after, "pay", 7, "p", 40)
	if story.Status != gate.Started || story.StartedAt != when(0) || ran.len() != 1 {
		t.Fatalf("%+v, %d runs", story, ran.len())
	}
	stuck, err := after.Stuck()
	if err != nil {
		t.Fatal(err)
	}
	same(t, "stuck", stuck, []Story{story})
	if _, err := keeper.Resolve(path, rollRules, story.ID, "person:ana", "the money left", "", when(41)); err != nil {
		t.Fatal(err)
	}
	resolved := call(t, after, "pay", 7, "p", 42)
	if resolved.Status != gate.Done || resolved.ResolvedBy != "person:ana" || resolved.StartedAt != when(0) || ran.len() != 1 {
		t.Fatalf("%+v, %d runs", resolved, ran.len())
	}
	if stuck, _ := after.Stuck(); len(stuck) != 0 {
		t.Fatalf("still stuck: %+v", stuck)
	}
}

func TestARepeatableCallLeftStartedBeforeARollOverIsAskedAgainOnce(t *testing.T) {
	inForms(t, testARepeatableCallLeftStartedBeforeARollOverIsAskedAgainOnce)
}

func testARepeatableCallLeftStartedBeforeARollOverIsAskedAgainOnce(t *testing.T) {
	path, ran := rollLog(t, 4), &ranList{}
	dying(func() { diesBox(t, path, ran, "note", true).Call("note", 7, "p", when(0)) })
	fill(t, rollBox(t, path, &ranList{}, 0, false), 3, 1)
	box := rollBox(t, path, ran, 0, true)
	done := call(t, box, "note", 7, "p", 40)
	if done.Status != gate.Done || ran.len() != 2 {
		t.Fatalf("%+v, %d runs", done, ran.len())
	}
	history, _ := box.History()
	var statuses []string
	for _, s := range history {
		if s.Key == "p" {
			statuses = append(statuses, s.Status)
		}
	}
	same(t, "the calls of the key", statuses, []string{"failed", "done"})
	same(t, "the call again", call(t, box, "note", 7, "p", 41), done)
	if ran.len() != 2 {
		t.Fatal("it ran again")
	}
}

func TestAnApprovalGivenAfterARollOverLetsTheCallRunOnce(t *testing.T) {
	path, ran := rollLog(t, 4), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	waiting := call(t, box, "pay", 9, "p", 0)
	if waiting.Status != gate.Waiting {
		t.Fatalf("%+v", waiting)
	}
	fill(t, box, 3, 1)
	if files(t, path) < 3 {
		t.Fatal("the log did not roll")
	}
	same(t, "still waiting", call(t, box, "pay", 9, "p", 40), waiting)
	if _, err := keeper.Answer(path, rollRules, "approve", waiting.ID, "person:ana", "", when(41)); err != nil {
		t.Fatal(err)
	}
	stories, err := box.RunAllowed(2, when(42))
	if err != nil || len(stories) != 1 || stories[0].Status != gate.Done || !reflect.DeepEqual(stories[0].ApprovedBy, []string{"person:ana"}) ||
		stories[0].AskedAt != when(0) || ran.count(9.0) != 1 {
		t.Fatalf("run allowed: %+v %v", stories, err)
	}
	same(t, "the call again", call(t, box, "pay", 9, "p", 43), stories[0])
	if ran.count(9.0) != 1 {
		t.Fatal("it ran again")
	}
}

// ---- what a call reads ----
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
	names := []string{}
	for name := range seen {
		names = append(names, name)
	}
	sort.Strings(names)
	return strings.Join(names, " ")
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
// a call does with the others out of reach, it does without reading them: this also holds for the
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

// Counted, not timed: once this process has read the older files, a call with a new key and a
// call with an old one read the newest file a fixed number of times and no older file but the one
// the old call's story is in. That is what the toolbox reads itself. A call that runs a tool also
// has the keeper check the whole log first (25 Dec 2026): with an older file away it runs nothing.
func TestACallReadsTheNewestFileAndNoMoreHoweverLongTheHistory(t *testing.T) {
	inForms(t, testACallReadsTheNewestFileAndNoMoreHoweverLongTheHistory)
}

func testACallReadsTheNewestFileAndNoMoreHoweverLongTheHistory(t *testing.T) {
	type counts struct{ fresh, old int }
	seen := map[string]counts{}
	dir := t.TempDir()
	for _, c := range []struct {
		name  string
		calls int
	}{{"short", 5}, {"long", 41}} {
		path, ran := rollLogAt(t, filepath.Join(dir, c.name+".json"), 6), &ranList{}
		box := rollBox(t, path, ran, 0, false)
		call(t, box, "note", "first", "first", 0)
		fill(t, box, c.calls, 1)
		read, stop := counting(t)
		back := hideOlder(t, path)
		_, err := box.Call("note", "new", "new-key", when(200))
		back()
		refused(t, err, "the log does not check out, and nothing was run: ")
		refused(t, err, path+".")
		if ran.count("new") != 0 {
			t.Fatal("the tool ran")
		}
		*read = nil
		call(t, box, "note", "new", "new-key", 200)
		fresh := append([]readFile{}, *read...)
		*read = nil
		back = hideOlder(t, path, 1)
		call(t, box, "note", "first", "first", 201)
		back()
		old := append([]readFile{}, *read...)
		stop()
		if namesRead(fresh) != c.name+".json" || largest(fresh) > 7 {
			t.Fatalf("%s: a call with a new key read %+v", c.name, fresh)
		}
		// the old call's story is read from the one file that holds it, the first
		if names := namesRead(old); (names != c.name+".json" && names != c.name+".json "+c.name+".json.1") || largest(old) > 7 {
			t.Fatalf("%s: a call with an old key read %+v", c.name, old)
		}
		seen[c.name] = counts{len(fresh), len(old)}
	}
	if a, b := files(t, filepath.Join(dir, "short.json")), files(t, filepath.Join(dir, "long.json")); a != 4 || b != 26 {
		t.Fatalf("%d files and %d", a, b)
	}
	// the same handful of reads of one small file, after 4 files or after 26
	for name, c := range seen {
		if c.fresh > 8 || c.old > 6 {
			t.Fatalf("%s: %d reads for a new key and %d for an old one", name, c.fresh, c.old)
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

// Counted from a cold start, at 20 files. The carry records name every finished call with its key and
// the file it ended in, so a new process reads the newest file, and for a key whose call ended in an
// older file that one file. Of the others it reads the carry record they start with, and no more: the
// rest of them is out of reach while it calls. Past a carry record of the second form it reads each file down
// to that one, once (27 Dec 2026).
func TestTheFirstCallOfANewProcessReadsTheNewestFileAndAtMostOneOlderFile(t *testing.T) {
	inForms(t, testTheFirstCallOfANewProcessReadsTheNewestFileAndAtMostOneOlderFile)
}

func testTheFirstCallOfANewProcessReadsTheNewestFileAndAtMostOneOlderFile(t *testing.T) {
	path, ran := rollLog(t, 6), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	first := call(t, box, "note", "first", "first", 0)
	n := 1
	for files(t, path) < 9 {
		fill(t, box, 1, n)
		n++
	}
	middle := call(t, box, "note", "middle", "middle", n)
	for files(t, path) < 20 {
		n++
		fill(t, box, 1, n)
	}
	whole := size(t, path)
	atFirst, atMiddle := carryKeys(t, path, "agent:a", "first"), carryKeys(t, path, "agent:a", "middle")
	if files(t, path) != 20 || whole <= 110 {
		t.Fatalf("%d files, %d records", files(t, path), whole)
	}
	if len(atFirst) != 1 || atFirst[0].ID != first.ID || atFirst[0].File != 1 || len(atMiddle) != 1 || atMiddle[0].ID != middle.ID || atMiddle[0].File < 8 || atMiddle[0].File > 10 {
		t.Fatalf("the carry records name %+v and %+v", atFirst, atMiddle)
	}
	for _, c := range []struct {
		key  string
		told Story
		file int
	}{{"first", first, 1}, {"middle", middle, atMiddle[0].File}} {
		forget()
		ran2 := &ranList{}
		read, stop := counting(t)
		way := wayTo(t, path, c.file)
		back := hideOlder(t, path, way...)
		again := call(t, rollBox(t, path, ran2, 0, false), "note", c.key, c.key, 900)
		back()
		stop()
		same(t, "the call again", again, c.told)
		if ran2.len() != 0 {
			t.Fatal("it ran again")
		}
		want := []string{"log.json"}
		for _, n := range way {
			want = append(want, fmt.Sprintf("log.json.%d", n))
		}
		sort.Strings(want)
		if namesRead(*read) != strings.Join(want, " ") || len(*read) > len(way)+7 || largest(*read) > 7 {
			t.Fatalf("the key %q: read %+v, want %s", c.key, *read, want)
		}
	}
	forget()
	ran2 := &ranList{}
	read, stop := counting(t)
	fresh := call(t, rollBox(t, path, ran2, 0, false), "note", "new", "never-used", 901)
	stop()
	if fresh.Status != gate.Done || ran2.len() != 1 {
		t.Fatalf("a new key: %+v", fresh)
	}
	// the toolbox itself read no older file, but for the one this very call filled and left behind it
	if names := namesRead(*read); (names != "log.json" && names != "log.json log.json.20") || len(*read) > 8 || largest(*read) > 7 {
		t.Fatalf("a new key read %+v", *read)
	}
	audited(t, path, rollRules)
}

func TestACallStartedInOneFileAndEndedInALaterOneIsToldWholeToANewProcess(t *testing.T) {
	inForms(t, testACallStartedInOneFileAndEndedInALaterOneIsToldWholeToANewProcess)
}

func testACallStartedInOneFileAndEndedInALaterOneIsToldWholeToANewProcess(t *testing.T) {
	path, ran := rollLog(t, 4), &ranList{}
	dying(func() { diesBox(t, path, ran, "pay", false).Call("pay", 7, "p", when(0)) })
	fill(t, rollBox(t, path, &ranList{}, 0, false), 3, 1)
	started := files(t, path)
	left, err := diesBox(t, path, ran, "pay", false).StoryOf("p")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := keeper.Resolve(path, rollRules, left.ID, "person:ana", "the money left", "", when(41)); err != nil {
		t.Fatal(err)
	}
	fill(t, rollBox(t, path, &ranList{}, 0, false), 6, 50)
	named := carryKeys(t, path, "agent:a", "p")
	if len(named) != 1 || !(1 < started && started <= named[0].File && named[0].File < files(t, path)-2) {
		t.Fatalf("started in file %d, the carry records name %+v, %d files", started, named, files(t, path))
	}
	ended := named[0].File
	forget()
	keep, want := []int{}, []string{"log.json"}
	for n := 1; n <= ended; n++ {
		keep = append(keep, n)
	}
	for _, n := range wayTo(t, path, ended) {
		if n > ended {
			keep = append(keep, n)
		}
	}
	for _, n := range keep {
		want = append(want, fmt.Sprintf("log.json.%d", n))
	}
	sort.Strings(want)
	read, stop := counting(t)
	back := hideOlder(t, path, keep...)
	story := call(t, diesBox(t, path, ran, "pay", false), "pay", 7, "p", 90)
	back()
	stop()
	if story.Status != gate.Done || story.ResolvedBy != "person:ana" || story.StartedAt != when(0) || story.AskedAt != when(0) || story.EndedAt != when(41) || ran.len() != 1 {
		t.Fatalf("%+v, %d runs", story, ran.len())
	}
	// the file it ended in, and back from there to the file that holds its start: the first
	if namesRead(*read) != strings.Join(want, " ") {
		t.Fatalf("read %s, want %s", namesRead(*read), strings.Join(want, " "))
	}
}

func TestAKeyAMachineStepWasRecordedUnderIsRefusedForACallOnARolledLogAsOnOneFile(t *testing.T) {
	inForms(t, testAKeyAMachineStepWasRecordedUnderIsRefusedForACallOnARolledLogAsOnOneFile)
}

func testAKeyAMachineStepWasRecordedUnderIsRefusedForACallOnARolledLogAsOnOneFile(t *testing.T) {
	dir := t.TempDir()
	for name, limit := range map[string]int{"one.json": 0, "rolled.json": 4} {
		path := rollLogAt(t, filepath.Join(dir, name), limit)
		id, err := keeper.Request(path, rollRules, "agent:a", "event", "free", map[string]any{"machine": "run", "n": 0, "event": "GO", "payload": nil, "key": "k"}, when(0))
		if err != nil {
			t.Fatal(err)
		}
		if out, err := keeper.Act(path, rollRules, id, func(gate.RequestInfo) (any, error) {
			return map[string]any{"state": "s", "context": map[string]any{}}, nil
		}, when(0)); err != nil || !out.Ok {
			t.Fatal(out, err)
		}
		ran := &ranList{}
		box := rollBox(t, path, ran, 0, false)
		fill(t, box, 3, 1)
		forget()
		_, err = rollBox(t, path, ran, 0, false).Call("note", 1, "k", when(50))
		refused(t, err, `the key "k" was already used for a different call`)
		if ran.count(1.0) != 0 {
			t.Fatalf("%s: the call ran", name)
		}
	}
	if files(t, filepath.Join(dir, "one.json")) != 1 || files(t, filepath.Join(dir, "rolled.json")) < 3 {
		t.Fatal("the logs are not one in one file and one in several")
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
	var stored map[string]any
	if err := json.Unmarshal(data, &stored); err != nil {
		t.Fatal(err)
	}
	name := "goes_on"
	for _, other := range []string{"rolled", "log"} {
		if _, is := stored[other]; is {
			name = other
		}
	}
	rolled := stored[name].([]any)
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
	out, err := json.Marshal(map[string]any{name: list, "head": chain.Head(links), "limit": stored["limit"]})
	if err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(path, out, 0o644); err != nil {
		t.Fatal(err)
	}
}

// The toolbox believes the carry record, as every writer does; Audit does not. One that names under a
// key a request which the file before it does not hold is found at the first call.
func TestACarryRecordThatNamesARequestItsFileDoesNotHoldStopsTheCall(t *testing.T) {
	path, ran := rollLog(t, 6), &ranList{}
	fill(t, rollBox(t, path, ran, 0, false), 5, 1)
	if files(t, path) < 3 {
		t.Fatal("the log did not roll")
	}
	forge(t, path, func(d map[string]any) {
		row := map[string]any{"id": strings.Repeat("f", 64), "who": "agent:a", "rule": "free", "how": "done", "key": "k"}
		d["ended"] = append(d["ended"].([]any), row)
	})
	forget()
	before := ran.len()
	_, err := rollBox(t, path, ran, 0, false).Call("note", 1, "k", when(60))
	refused(t, err, "does not hold the request ")
	refused(t, err, " the carry record names under a key")
	if ran.len() != before || keeper.Audit(path, rollRules).Ok {
		t.Fatal("the call ran")
	}
}

// The same for one of the old form, which names the file of every key.
func TestACarryRecordThatNamesTheWrongFileForAKeyStopsTheCall(t *testing.T) {
	writeForm(t, "old")
	path, ran := rollLog(t, 6), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	call(t, box, "note", 1, "k", 0)
	fill(t, box, 5, 1)
	if files(t, path) < 3 {
		t.Fatal("the log did not roll")
	}
	forge(t, path, func(d map[string]any) {
		d["keys"].(map[string]any)["agent:a"].(map[string]any)["k"].([]any)[0].([]any)[1] = 2.0
	})
	forget()
	_, err := rollBox(t, path, ran, 0, false).Call("note", 1, "k", when(60))
	refused(t, err, "does not hold the request ")
	refused(t, err, " the carry record names under a key")
	if ran.count(1.0) != 1 {
		t.Fatal("the call ran again")
	}
	if v := keeper.Audit(path, rollRules); v.Ok || !strings.Contains(v.Reason, "names another file than the one a request ended in") {
		t.Fatalf("audit: %+v", v)
	}
}

// The older file must end at the stamp the carry record names. Here the last record of the file,
// how the keyed call ended, is rewritten and the file is made whole again: it reads as a good file,
// and what it says must not be handed back as the result of the call.
func TestAKeyAnOlderFileNoLongerNamesIsNotAskedAnew(t *testing.T) {
	// (26 Dec 2026, a second reader) The carry record that names the key is changed and sealed again, the call
	// made, and the file put back. The call was refused before it ran, but a new request under the key had been
	// written: the next call ran the tool a second time, and the audit had nothing to say.
	path, ran := rollLog(t, 6), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	call(t, box, "note", "first", "first", 0)
	fill(t, box, 9, 1)
	file := path + ".2"
	good, err := os.ReadFile(file)
	var stored map[string]any
	if err != nil || json.Unmarshal(good, &stored) != nil || files(t, path) < 5 {
		t.Fatal(err, files(t, path))
	}
	link := stored["goes_on"].([]any)[0].(map[string]any)
	d, kept := link["entry"].(map[string]any)["detail"].(map[string]any), []any{}
	for _, row := range d["ended"].([]any) {
		if row.(map[string]any)["key"] != "first" {
			kept = append(kept, row)
		}
	}
	d["ended"] = kept
	again, err := chain.Build([]any{link["entry"]})
	if err != nil {
		t.Fatal(err)
	}
	link["seal"] = again[0].Seal
	changed, _ := json.MarshalIndent(stored, "", " ")
	was, _ := os.ReadFile(path)
	os.WriteFile(file, append(changed, '\n'), 0o644)
	words := "log.json.2 does not start with the record the file after it names"
	forget()
	_, err = rollBox(t, path, ran, 0, false).Call("note", "first", "first", when(20))
	refused(t, err, words)
	forget()
	_, err = rollBox(t, path, ran, 0, false).Ask("note", "first", "first", when(20))
	refused(t, err, words)
	if now, _ := os.ReadFile(path); !bytes.Equal(now, was) {
		t.Fatal("something was written")
	}
	os.WriteFile(file, good, 0o644)
	if s := call(t, rollBox(t, path, ran, 0, false), "note", "first", "first", 21); !reflect.DeepEqual(s.Result, map[string]any{"did": "first"}) || ran.count("first") != 1 {
		t.Fatal(s, ran.count("first"))
	}
}

func TestAResultChangedInAnOlderFileIsNotHandedBack(t *testing.T) {
	inForms(t, testAResultChangedInAnOlderFileIsNotHandedBack)
}

func testAResultChangedInAnOlderFileIsNotHandedBack(t *testing.T) {
	path, ran := rollLog(t, 6), &ranList{} // the last stamp of the file is as it was: only its own seals tell
	box := rollBox(t, path, ran, 0, false)
	call(t, box, "note", "first", "first", 0)
	fill(t, box, 9, 1)
	file := path + ".1"
	good, err := os.ReadFile(file)
	if err != nil || bytes.Count(good, []byte(`"did": "first"`)) != 1 {
		t.Fatal(err, "the result is not there once")
	}
	os.WriteFile(file, bytes.Replace(good, []byte(`"did": "first"`), []byte(`"did": "nothing of the kind"`), 1), 0o644)
	forget()
	_, err = rollBox(t, path, ran, 0, false).Call("note", "first", "first", when(20))
	refused(t, err, "log.json.1: broken link at record 2: the file was changed")
	os.WriteFile(file, good, 0o644)
	if s := call(t, rollBox(t, path, ran, 0, false), "note", "first", "first", 21); !reflect.DeepEqual(s.Result, map[string]any{"did": "first"}) || ran.count("first") != 1 {
		t.Fatal(s, ran.count("first"))
	}
}

func TestAResultInAnOlderFileWrittenAnewIsNotHandedBack(t *testing.T) {
	inForms(t, testAResultInAnOlderFileWrittenAnewIsNotHandedBack)
}

func testAResultInAnOlderFileWrittenAnewIsNotHandedBack(t *testing.T) {
	// (27 Dec 2026) Every seal of the file was made again, far behind a carry record of the second form, which gives
	// the number of the file and not its last stamp: the toolbox handed back what the file then said.
	path, ran := rollLog(t, 6), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	call(t, box, "note", "first", "first", 0)
	fill(t, box, 11, 1)
	file := path + ".1"
	good, err := os.ReadFile(file)
	if err != nil || files(t, path) < 7 {
		t.Fatal(err, files(t, path))
	}
	seen := 0
	anew(t, file, func(d map[string]any) {
		if reflect.DeepEqual(d["result"], map[string]any{"did": "first"}) {
			d["result"] = map[string]any{"did": "nothing of the kind"}
			seen++
		}
	})
	if _, err := keeper.Load(file); err != nil || seen != 1 {
		t.Fatal(err, seen)
	}
	for _, use := range []func(b *Toolbox) error{
		func(b *Toolbox) error { _, err := b.Call("note", "first", "first", when(20)); return err },
		func(b *Toolbox) error { _, err := b.StoryOf("first"); return err },
		func(b *Toolbox) error { _, err := b.History(); return err },
	} {
		forget()
		refused(t, use(rollBox(t, path, ran, 0, false)), "log.json.1 does not end at the stamp the file after it names")
	}
	os.WriteFile(file, good, 0o644)
	if s := call(t, rollBox(t, path, ran, 0, false), "note", "first", "first", 21); !reflect.DeepEqual(s.Result, map[string]any{"did": "first"}) || ran.count("first") != 1 {
		t.Fatal(s, ran.count("first"))
	}
}

func TestAProgramThatHasRunACallReadsNoMoreForAFarOne(t *testing.T) {
	inForms(t, testAProgramThatHasRunACallReadsNoMoreForAFarOne)
}

func testAProgramThatHasRunACallReadsNoMoreForAFarOne(t *testing.T) {
	// (27 Dec 2026) The check before a tool runs has gone over every file, so nothing is read again on the way
	// back past a carry record of the second form: only the file the call ended in.
	path, ran := rollLog(t, 6), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	call(t, box, "note", "first", "first", 0)
	fill(t, box, 11, 1)
	forget()
	ran2 := &ranList{}
	call(t, rollBox(t, path, ran2, 0, false), "note", "new", "never-used", 20)
	read, stop := counting(t)
	s := call(t, rollBox(t, path, ran2, 0, false), "note", "first", "first", 21)
	stop()
	if namesRead(*read) != "log.json log.json.1" || !reflect.DeepEqual(s.Result, map[string]any{"did": "first"}) || ran2.len() != 1 {
		t.Fatalf("%+v, read %s", s, namesRead(*read))
	}
}

func TestAnOlderFileThatWasChangedIsRefusedAtACallOfAKeyThatEndedInIt(t *testing.T) {
	inForms(t, testAnOlderFileThatWasChangedIsRefusedAtACallOfAKeyThatEndedInIt)
}

func testAnOlderFileThatWasChangedIsRefusedAtACallOfAKeyThatEndedInIt(t *testing.T) {
	path, ran := rollLog(t, 6), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	fill(t, box, 1, 0)
	call(t, box, "note", "first", "first", 5)
	call(t, box, "note", "later", "later", 10)
	old, err := keeper.LoadRolled(path + ".1")
	if err != nil || len(old) != 6 || files(t, path) != 2 {
		t.Fatal(err, len(old), files(t, path))
	}
	last := old[5].Entry.(map[string]any)
	detail := last["detail"].(map[string]any)
	if !reflect.DeepEqual(detail["result"], map[string]any{"did": "first"}) {
		t.Fatal(detail)
	}
	detail["result"] = map[string]any{"did": "nothing of the kind"}
	changed, err := chain.Append(old[:5:5], last)
	if err != nil {
		t.Fatal(err)
	}
	if err := keeper.Save(path+".1", changed); err != nil {
		t.Fatal(err)
	}
	forget()
	_, err = rollBox(t, path, ran, 0, false).Call("note", "first", "first", when(11))
	refused(t, err, "does not end at the stamp the file after it names")
	if ran.count("first") != 1 {
		t.Fatal("the call ran again")
	}
}

func TestALogRolledOverInTheFirstFormOfTheCarryRecordIsRefused(t *testing.T) {
	writeForm(t, "old")
	path, ran := rollLog(t, 6), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	fill(t, box, 4, 0)
	forge(t, path, func(d map[string]any) { delete(d, "keys"); delete(d, "machines") })
	uses := map[string]func() error{
		"call":    func() error { _, err := box.Call("note", 9, "new", when(60)); return err },
		"story":   func() error { _, err := box.StoryOf("fill-0"); return err },
		"stuck":   func() error { _, err := box.Stuck(); return err },
		"history": func() error { _, err := box.History(); return err },
	}
	for name, use := range uses {
		if err := use(); err == nil || !strings.Contains(err.Error(), "carry record of the first form") {
			t.Fatalf("%s: %v", name, err)
		}
	}
	if ran.count(9.0) != 0 {
		t.Fatal("the call ran")
	}
}

// ---- kills ----
// The child: this test binary, run again with TOOLBOX_ROLL_CHILD set.
//
//	program,<work>,<repeatable>   calls the tool `append` under the keys step-1, step-2, step-3 on a
//	                              log that rolls at every write. The tool ends the process (exit 3)
//	                              the first time it is run for step 2. A step found started: exit 4.
//	calls,<work>,<first>,<count>  calls the tool `mark` under the keys call-<n>, printing TRY n before
//	                              each and END n <status> after it; killed from outside.
func TestToolboxRollChild(t *testing.T) {
	spec := strings.Split(os.Getenv("TOOLBOX_ROLL_CHILD"), ",")
	if len(spec) < 3 {
		return
	}
	work := spec[1]
	log := filepath.Join(work, "log.json")
	note := func(args any) {
		f, err := os.OpenFile(filepath.Join(work, "out.txt"), os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o644)
		if err != nil {
			os.Exit(9)
		}
		fmt.Fprintf(f, "%v\n", args)
		f.Close()
	}
	switch spec[0] {
	case "program":
		if _, err := os.Stat(log); err != nil {
			if err := keeper.Init(log, 2); err != nil {
				os.Exit(9)
			}
		}
		box, err := New(log, freeRules, "agent:a", map[string]Tool{"append": {Fn: func(args any) (any, error) {
			note(args)
			if _, err := os.Stat(filepath.Join(work, "died")); args == 2.0 && err != nil {
				os.WriteFile(filepath.Join(work, "died"), nil, 0o644)
				os.Exit(3)
			}
			return args, nil
		}, Rule: "free", Repeatable: spec[2] == "1"}})
		if err != nil {
			os.Exit(9)
		}
		for n := 1; n <= 3; n++ {
			s, err := box.Call("append", n, fmt.Sprintf("step-%d", n))
			if err != nil {
				fmt.Println(err)
				os.Exit(9)
			}
			if s.Status == gate.Started {
				os.Exit(4)
			}
		}
		os.Exit(0)
	case "calls":
		first, _ := strconv.Atoi(spec[2])
		count, _ := strconv.Atoi(spec[3])
		box, err := New(log, freeRules, "agent:a", map[string]Tool{"mark": {Fn: func(args any) (any, error) { note(args); return args, nil }, Rule: "free"}})
		if err != nil {
			os.Exit(9)
		}
		out := bufio.NewWriter(os.Stdout)
		for n := first; n < first+count; n++ {
			fmt.Fprintln(out, "TRY", n)
			out.Flush()
			s, err := box.Call("mark", n, fmt.Sprintf("call-%d", n))
			if err != nil {
				fmt.Fprintln(out, "ERR", err)
				out.Flush()
				os.Exit(9)
			}
			fmt.Fprintln(out, "END", n, s.Status)
			out.Flush()
		}
		os.Exit(0)
	}
}

func child(spec string) *exec.Cmd {
	c := exec.Command(os.Args[0], "-test.run=^TestToolboxRollChild$")
	c.Env = append(os.Environ(), "TOOLBOX_ROLL_CHILD="+spec)
	return c
}

func exitOf(c *exec.Cmd) int {
	c.Run()
	return c.ProcessState.ExitCode()
}

func ranOut(t *testing.T, work string) []string {
	t.Helper()
	data, err := os.ReadFile(filepath.Join(work, "out.txt"))
	if err != nil && !os.IsNotExist(err) {
		t.Fatal(err)
	}
	return strings.Fields(string(data))
}

func TestARestartInAnotherProcessRepeatsNothingOnALogThatRollsAtEveryWrite(t *testing.T) {
	work := t.TempDir()
	run := func() int { return exitOf(child("program," + work + ",0")) }
	if got := []int{run(), run(), run()}; !reflect.DeepEqual(got, []int{3, 4, 4}) {
		// killed in the middle of step 2; the restart: step 1 is not repeated, step 2 is left started
		t.Fatalf("the three processes ended with %v", got)
	}
	same(t, "what ran", ranOut(t, work), []string{"1", "2"})
	log := filepath.Join(work, "log.json")
	keeper.ClearDeadLock(log)
	if files(t, log) < 3 {
		t.Fatal("the log did not roll")
	}
	audited(t, log, freeRules)
}

func TestARepeatableStepKilledOnALogThatRollsIsAskedAgainAndTheJobEnds(t *testing.T) {
	work := t.TempDir()
	run := func() int { return exitOf(child("program," + work + ",1")) }
	if got := []int{run(), run(), run()}; !reflect.DeepEqual(got, []int{3, 0, 0}) {
		// step 2 asked again and run; step 3 run; and nothing more
		t.Fatalf("the three processes ended with %v", got)
	}
	same(t, "what ran", ranOut(t, work), []string{"1", "2", "2", "3"})
	audited(t, filepath.Join(work, "log.json"), freeRules)
}

func TestCallsKilledFromOutsideWhileTheLogRollsOverAgainAndAgain(t *testing.T) {
	work := t.TempDir()
	log := filepath.Join(work, "log.json")
	if err := keeper.Init(log, 2); err != nil {
		t.Fatal(err)
	}
	rng, at := rand.New(rand.NewSource(20261207)), 0
	for round := 0; round < 8; round++ {
		c := child(fmt.Sprintf("calls,%s,%d,400", work, at))
		pipe, err := c.StdoutPipe()
		if err != nil {
			t.Fatal(err)
		}
		if err := c.Start(); err != nil {
			t.Fatal(err)
		}
		r := bufio.NewReader(pipe)
		firstLine, _ := r.ReadString('\n')
		time.Sleep(time.Duration(rng.Float64() * 0.08 * float64(time.Second)))
		c.Process.Kill()
		lines := []string{firstLine}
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
		at = tried // the next process begins with the call the kill cut short
	}
	ran := ranOut(t, work)
	seen := map[string]bool{}
	for _, n := range ran {
		if seen[n] {
			t.Fatalf("a tool ran twice: %s", n)
		}
		seen[n] = true
	}
	box, err := New(log, freeRules, "agent:a", map[string]Tool{"mark": {Fn: func(a any) (any, error) { return a, nil }, Rule: "free"}})
	if err != nil {
		t.Fatal(err)
	}
	history, err := box.History()
	if err != nil {
		t.Fatal(err)
	}
	keys := map[string]bool{}
	for _, s := range history {
		if keys[s.Key] {
			t.Fatalf("the key %s has two requests", s.Key)
		}
		keys[s.Key] = true
		if s.Status == gate.Done && !seen[strings.TrimPrefix(s.Key, "call-")] { // done means the tool ran
			t.Fatalf("%s is done and its tool did not run", s.Key)
		}
	}
	if files(t, log) <= 3 {
		t.Fatal("the log did not roll")
	}
}

// What a kill half way through a roll-over leaves (specs/level-neg2/STORAGE.md, "A log that goes on
// in a new file"), made by hand, since the moments inside the keeper cannot be reached from this
// package (the keeper's own tests kill at each of them): the full file still at the name of the
// log, and beside it `<log>.<n>` as a second name of that very file, or as an earlier length of it
// when a keeper that does not roll has written since. The toolbox reads the key from the file at
// the name of the log all the same.
func TestACallOnALogLeftHalfRolledOverByAKillFindsItsKeyAndRunsNothing(t *testing.T) {
	for _, left := range []string{"nothing", "the second name", "an earlier length"} {
		path, ran := rollLog(t, 3), &ranList{}
		box := rollBox(t, path, ran, 0, false)
		first := call(t, box, "note", 1, "k", 0) // three records: the file is full
		switch left {
		case "the second name":
			if err := os.Link(path, path+".1"); err != nil {
				t.Fatal(err)
			}
		case "an earlier length":
			data, err := os.ReadFile(path)
			if err != nil {
				t.Fatal(err)
			}
			if err := os.WriteFile(path+".1", data, 0o644); err != nil {
				t.Fatal(err)
			}
			if _, err := keeper.Update(path, func(log []chain.Link) ([]chain.Link, error) { // a keeper that does not roll
				return gate.Request(rollRules, log, "agent:b", "note", "free", when(1), nil)
			}); err != nil {
				t.Fatal(err)
			}
		}
		forget()
		same(t, left+": the call again", call(t, rollBox(t, path, ran, 0, false), "note", 1, "k", 10), first)
		if files(t, path) != 1 || ran.len() != 1 {
			t.Fatalf("%s: %d files, %d runs", left, files(t, path), ran.len())
		}
		_, err := box.Call("note", 2, "k", when(11))
		refused(t, err, "already used for a different call")
		if s := call(t, box, "note", 3, "other", 12); s.Status != gate.Done || files(t, path) < 2 {
			t.Fatalf("%s: the next call: %+v, %d files", left, s, files(t, path))
		}
		same(t, left+": the call after the roll-over", call(t, rollBox(t, path, ran, 0, false), "note", 1, "k", 13), first)
		if ran.count(1.0) != 1 {
			t.Fatalf("%s: the call ran again", left)
		}
		audited(t, path, rollRules)
	}
}

// ---- the limits of what was changed ----
func TestALogInOneFileIsReadAndWrittenAsBefore(t *testing.T) {
	dir := t.TempDir()
	path := rollLogAt(t, filepath.Join(dir, "log.json"), 0)
	fill(t, rollBox(t, path, &ranList{}, 0, false), 6, 0)
	entries, _ := os.ReadDir(dir)
	data, _ := os.ReadFile(path)
	if files(t, path) != 1 || len(entries) != 1 || strings.Contains(string(data), `"limit"`) {
		t.Fatalf("%d files, %d names in the folder", files(t, path), len(entries))
	}
}

func TestStoryByKeyAndByIDAcrossFiles(t *testing.T) {
	inForms(t, testStoryByKeyAndByIDAcrossFiles)
}

func testStoryByKeyAndByIDAcrossFiles(t *testing.T) {
	path := rollLog(t, 4)
	box := rollBox(t, path, &ranList{}, 0, false)
	first := call(t, box, "note", 1, "k", 0)
	fill(t, box, 3, 1)
	byKey, err := box.StoryOf("k")
	byID, err2 := box.StoryOf(first.ID[:10])
	if err != nil || err2 != nil {
		t.Fatal(err, err2)
	}
	same(t, "by key", byKey, first)
	same(t, "by id", byID, first)
	_, err = box.StoryOf("zz")
	refused(t, err, `no call of this toolbox has the key or id "zz"`)
	other, err := New(path, rollRules, "agent:b", map[string]Tool{"note": {Fn: func(a any) (any, error) { return a, nil }, Rule: "free"}})
	if err != nil {
		t.Fatal(err)
	}
	if history, _ := other.History(); len(history) != 0 {
		t.Fatalf("another asker's history: %+v", history)
	}
	if s, err := other.Call("note", 1, "k", when(90)); err != nil || s.ID == first.ID { // a key is an asker's own
		t.Fatalf("another asker's call: %+v %v", s, err)
	}
}

// What another process may leave between this one's look and its write: the call it saw started
// has ended, and the log has rolled over since.
func TestAskingAgainACallThatEndedInAnOlderFileWritesNothing(t *testing.T) {
	inForms(t, testAskingAgainACallThatEndedInAnOlderFileWritesNothing)
}

func testAskingAgainACallThatEndedInAnOlderFileWritesNothing(t *testing.T) {
	path, ran := rollLog(t, 4), &ranList{}
	box := rollBox(t, path, ran, 0, true)
	done := call(t, box, "note", 1, "k", 0)
	fill(t, box, 3, 1)
	before := size(t, path)
	id, err := box.askAgain(done.ID, "note", 1, "k", when(50))
	if err != nil || id != done.ID || size(t, path) != before || ran.count(1.0) != 1 {
		t.Fatalf("asking again: %v %v, %d records then %d, %d runs", id, err, before, size(t, path), ran.count(1.0))
	}
}

// The approval of a call stands in the carry record, put there by hand. Until 25 Dec 2026 the
// toolbox believed it and ran the tool; now the whole log is checked first.
func TestACallRunsNothingOnALogThatDoesNotCheckOut(t *testing.T) {
	inForms(t, testACallRunsNothingOnALogThatDoesNotCheckOut)
}

func testACallRunsNothingOnALogThatDoesNotCheckOut(t *testing.T) {
	path, ran := rollLog(t, 6), &ranList{}
	box := rollBox(t, path, ran, 0, false)
	if s := call(t, box, "pay", 1, "k", 0); s.Status != gate.Waiting {
		t.Fatalf("%+v", s)
	}
	fill(t, box, 3, 5)
	if files(t, path) < 2 {
		t.Fatal("the log did not roll")
	}
	forge(t, path, func(d map[string]any) {
		row := d["open"].([]any)[0].(map[string]any)
		row["status"], row["approvals"] = "allowed", []any{"person:ana"}
	})
	forget()
	ran2 := &ranList{}
	_, err := rollBox(t, path, ran2, 0, false).Call("pay", 1, "k", when(60))
	refused(t, err, "the log does not check out, and nothing was run: the carry record alters an open request")
	if ran2.len() != 0 {
		t.Fatal("the tool ran")
	}
}
