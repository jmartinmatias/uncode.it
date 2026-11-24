package keeper

// Rules proved in Lean (proofs/lean/Uncode/Level4.lean, keeper).
// The rules are proved on small models; these tests check this code against them.

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"sort"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

func mustLoad(t *testing.T, p string) []chain.Link {
	t.Helper()
	log, err := Load(p)
	if err != nil {
		t.Fatal(err)
	}
	return log
}

func whens(t *testing.T, p string) []string {
	var out []string
	for _, l := range mustLoad(t, p) {
		out = append(out, l.Entry.(map[string]any)["when"].(string))
	}
	return out
}

func slipIDs(t *testing.T, p string) []string {
	var out []string
	for _, l := range mustLoad(t, p) {
		d, _ := l.Entry.(map[string]any)["detail"].(map[string]any)
		data, _ := d["data"].(map[string]any)
		if id, ok := data["slip"].(string); ok {
			out = append(out, id)
		}
	}
	sort.Strings(out)
	return out
}

func statusOf(t *testing.T, p string, r gate.Rules, id string) string {
	t.Helper()
	q, err := Find(p, r, id)
	if err != nil {
		t.Fatal(err)
	}
	return q.Status
}

// keeper_now_never_before_the_last_record, keeper_times_never_go_back,
// keeper_now_is_the_clock_when_it_runs_forward
func TestRuleTimesNeverGoBack(t *testing.T) {
	p, r := fresh(t), rules(t)
	for i, at := range []int{3, 1, 5, 0, 5, 2, 9} {
		if _, err := Request(p, r, "agent:a", fmt.Sprintf("note %d", i), "notes", nil, ts(at)); err != nil {
			t.Fatal(err)
		}
	}
	want := []string{ts(3), ts(3), ts(5), ts(5), ts(5), ts(5), ts(9)}
	if got := whens(t, p); !reflect.DeepEqual(got, want) {
		t.Errorf("times %v, want %v", got, want)
	}
	if v := Audit(p, r); !v.Ok {
		t.Error(v.Reason)
	}
}

// keeper_ingest_only_appends, keeper_ingest_takes_every_slip, keeper_ingest_adds_nothing_else,
// keeper_ingest_takes_no_slip_twice, keeper_ingest_again_changes_nothing
func TestRuleIngestTakesEverySlipOnceAndOnlyAppends(t *testing.T) {
	p, r := fresh(t), rules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	Request(p, r, "agent:a", "first", "notes", nil, ts(0))
	before := mustLoad(t, p)
	var ids []string
	for i := 0; i < 5; i++ {
		id, err := Submit(inbox, "agent:b", fmt.Sprintf("ask %d", i), "notes", map[string]any{"n": i}, ts(1))
		if err != nil {
			t.Fatal(err)
		}
		ids = append(ids, id)
	}
	Submit(inbox, "agent:b", "ask 2", "notes", map[string]any{"n": 2}, ts(1)) // the same slip again: one file
	report, err := Ingest(p, r, inbox, nil, ts(2))
	if err != nil || len(report.Taken) != 5 {
		t.Fatal(err, report)
	}
	after := mustLoad(t, p)
	if !reflect.DeepEqual(after[:len(before)], before) {
		t.Error("what was in the log changed")
	}
	sort.Strings(ids)
	if got := slipIDs(t, p); !reflect.DeepEqual(got, ids) {
		t.Errorf("slips %v, want %v", got, ids)
	}
	for i := 0; i < 5; i++ {
		Submit(inbox, "agent:b", fmt.Sprintf("ask %d", i), "notes", map[string]any{"n": i}, ts(1))
	}
	again, err := Ingest(p, r, inbox, nil, ts(3))
	if err != nil || again.Known != 5 || len(again.Taken) != 0 || len(again.Refused) != 0 {
		t.Error(err, again)
	}
	if !reflect.DeepEqual(mustLoad(t, p), after) {
		t.Error("taking the same slips in again changed the log")
	}
}

// keeper_ingest_in_pieces
func TestRuleSlipsCanArriveInPieces(t *testing.T) {
	r := rules(t)
	run := func(pieces [][]int) []string {
		p := fresh(t)
		for _, piece := range pieces {
			inbox := filepath.Join(t.TempDir(), "inbox")
			for _, i := range piece {
				Submit(inbox, "agent:b", fmt.Sprintf("ask %d", i), "notes", map[string]any{"n": i}, ts(1))
			}
			if _, err := Ingest(p, r, inbox, nil, ts(2)); err != nil {
				t.Fatal(err)
			}
		}
		return slipIDs(t, p)
	}
	all := run([][]int{{0, 1, 2, 3}})
	if !reflect.DeepEqual(all, run([][]int{{0, 1}, {2, 3}})) || !reflect.DeepEqual(all, run([][]int{{0, 1, 2}, {1, 2, 3}})) {
		t.Error("the pieces did not add up to the whole")
	}
}

// A second keeper runs in the middle of the first, on the same inbox.
func TestTwoKeepersOnOneInbox(t *testing.T) {
	p, r := fresh(t), rules(t)
	inbox := filepath.Join(t.TempDir(), "inbox")
	for i := 0; i < 3; i++ {
		Submit(inbox, "agent:b", fmt.Sprintf("ask %d", i), "notes", map[string]any{"n": i}, ts(1))
	}
	var inner *IngestReport
	outer, err := Ingest(p, r, inbox, func(Slip) string {
		if inner == nil {
			rep, _ := Ingest(p, r, inbox, nil, ts(2))
			inner = &rep
		}
		return ""
	}, ts(3))
	if err != nil || len(inner.Taken) != 3 || len(outer.Taken) != 0 || len(outer.Refused) != 0 || outer.Known != 3 {
		t.Errorf("err %v inner %+v outer %+v", err, inner, outer)
	}
	if len(slipIDs(t, p)) != 3 || !Audit(p, r).Ok {
		t.Error("the log does not hold each slip once")
	}
}

// keeper_effect_runs_at_most_once, keeper_started_is_not_run_again,
// keeper_a_death_leaves_it_started, keeper_done_means_the_effect_ran
func TestRuleTheEffectRunsAtMostOnce(t *testing.T) {
	p, r := fresh(t), rules(t)
	runs := 0
	effect := func(gate.RequestInfo) (any, error) { runs++; return 1, nil }
	rid, _ := Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	if out, err := Act(p, r, rid, effect, ts(1)); err != nil || !out.Ok {
		t.Fatal(err, out)
	}
	for i := 0; i < 3; i++ {
		if _, err := Act(p, r, rid, effect, ts(2)); err == nil || !strings.Contains(err.Error(), "not allowed") {
			t.Errorf("a done request was run again: %v", err)
		}
	}
	// A process that died is a request left started: here "start" is written by hand.
	left, _ := Request(p, r, "agent:a", "other", "notes", nil, ts(3))
	if _, err := Update(p, func(log []chain.Link) ([]chain.Link, error) { return gate.Start(r, log, left, ts(4)) }); err != nil {
		t.Fatal(err)
	}
	if _, err := Act(p, r, left, effect, ts(5)); err == nil || !strings.Contains(err.Error(), "will not be run again") {
		t.Errorf("a started request was run again: %v", err)
	}
	if runs != 1 {
		t.Errorf("the effect ran %d times", runs)
	}
	if q, err := Resolve(p, r, left, "person:ana", "it was sent", "", ts(6)); err != nil || q.Status != gate.Done {
		t.Error(err, q.Status)
	}
}

// Found by reading: the effect ran and succeeded, its result could not be written to the log,
// and the request stayed "started" as if the process had died.
func TestAResultThatCannotBeRecordedDoesNotLeaveTheRequestStarted(t *testing.T) {
	p, r := fresh(t), rules(t)
	rid, _ := Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	out, err := Act(p, r, rid, func(gate.RequestInfo) (any, error) { return make(chan int), nil }, ts(1))
	if err != nil || !out.Ok {
		t.Errorf("err %v, out %+v", err, out)
	}
	if s := statusOf(t, p, r, rid); s != gate.Done {
		t.Errorf("status %s, want done", s)
	}
	if v := Audit(p, r); !v.Ok {
		t.Error(v.Reason)
	}
}

// Found by reading: an effect that panicked took the program down and left the request started.
func TestAnEffectThatPanicsIsAFailure(t *testing.T) {
	p, r := fresh(t), rules(t)
	rid, _ := Request(p, r, "agent:a", "note", "notes", nil, ts(0))
	var out Outcome
	var err error
	func() {
		defer func() {
			if x := recover(); x != nil {
				t.Errorf("the panic came out of Act: %v", x)
			}
		}()
		out, err = Act(p, r, rid, func(gate.RequestInfo) (any, error) { panic("no route") }, ts(1))
	}()
	if err != nil || out.Ok || !strings.Contains(out.Reason, "no route") {
		t.Errorf("err %v, out %+v", err, out)
	}
	if s := statusOf(t, p, r, rid); s != gate.Failed {
		t.Errorf("status %s, want failed", s)
	}
}

// Found by reading: a folder that does not exist was reported as "locked by another writer",
// after the full wait.
func TestALogThatCannotBeLockedSaysWhyAtOnce(t *testing.T) {
	missing := filepath.Join(t.TempDir(), "no-such-folder", "log.json")
	began := time.Now()
	_, err := Update(missing, func(log []chain.Link) ([]chain.Link, error) { return log, nil })
	if err == nil || strings.Contains(err.Error(), "locked by another writer") || time.Since(began) > 2*time.Second {
		t.Errorf("after %v: %v", time.Since(began), err)
	}
}

// keeper_lock_loses_no_update: every writer who finished has its record in the file.
func TestRuleWritersAtOnceLoseNoUpdate(t *testing.T) {
	p, r := fresh(t), rules(t)
	var wg sync.WaitGroup
	var mu sync.Mutex
	finished := 0
	for n := 0; n < 4; n++ {
		wg.Add(1)
		go func(n int) {
			defer wg.Done()
			for i := 0; i < 5; i++ {
				if _, err := Request(p, r, fmt.Sprintf("agent:%d", n), fmt.Sprintf("note %d %d", n, i), "notes", nil); err != nil {
					t.Error(err)
					return
				}
				mu.Lock()
				finished++
				mu.Unlock()
			}
		}(n)
	}
	wg.Wait()
	if got := len(mustLoad(t, p)); finished != 20 || got != 20 {
		t.Errorf("finished %d, records %d", finished, got)
	}
	if _, err := os.Stat(p + ".lock"); !errors.Is(err, os.ErrNotExist) {
		t.Error("the lock was left behind")
	}
	if v := Audit(p, r); !v.Ok {
		t.Error(v.Reason)
	}
}
