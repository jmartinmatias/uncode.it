package gate

// A log that starts with a carry record (specs/level-3/gate/SPEC.md; 7 Dec 2026). The keeper of
// level 4 may go on in a new file; the first record of that file says what the gate had read from
// the files before it. The rules are proved in Lean on a model (`keeper_roll_*`); this code is
// tested against them, with the keeper's own tests on real files. The record has two forms: the older
// one names every finished request of every file before it, the one of 26 Dec 2026 those that ended in
// the file before. What the gate answers is the same for both, on what they name.

import (
	"fmt"
	"reflect"
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
)

// ended is `ended` of a carry record after this log: what ended in it, in the order Requests gives it.
func ended(t *testing.T, log []chain.Link) []any {
	t.Helper()
	out := []any{}
	for _, q := range must2(t)(Requests(rules, log)) {
		if isEnded(q.Status) {
			out = append(out, map[string]any{"id": q.ID, "who": q.Who, "rule": q.Rule, "how": q.Status})
		}
	}
	return out
}

func inForms(t *testing.T, test func(t *testing.T, form string)) {
	for _, form := range []string{"new", "old"} {
		t.Run(form, func(t *testing.T) { test(t, form) })
	}
}

// carried is a history with one request in each state, and the log that goes on from it.
func carriedLogs(t *testing.T, form string) (whole, fresh []chain.Link, ids map[string]string) {
	t.Helper()
	m, at := must(t), 0
	when := func() string { at++; return fmt.Sprintf("2026-12-07T10:00:%02dZ", at) }
	ids = map[string]string{}
	ask := func(name, rule string) {
		whole = m(Request(rules, whole, bot, name, rule, when(), map[string]any{"n": at}))
		ids[name] = chain.Head(whole)
	}
	ask("done", "refunds-under-50")
	whole = m(Finish(rules, whole, ids["done"], when()))
	ask("failed", "refunds-under-50")
	whole = m(Start(rules, whole, ids["failed"], when()))
	whole = m(Fail(rules, whole, ids["failed"], when(), "it broke"))
	ask("denied", "refunds-over-50")
	whole = m(Deny(rules, whole, "person:ben", ids["denied"], when()))
	ask("waiting", "refunds-over-50")
	ask("allowed", "refunds-over-50")
	whole = m(Approve(rules, whole, "person:ana", ids["allowed"], when()))
	ask("started", "refunds-under-50")
	whole = m(Start(rules, whole, ids["started"], when()))
	state, err := CarryState(rules, whole)
	if err != nil {
		t.Fatal(err)
	}
	d := map[string]any{"kind": "carry", "open": state["open"], "finished": state["finished"]}
	if form == "new" {
		delete(d, "finished")
		d["ended"] = ended(t, whole)
	}
	r, err := record.Make("keeper", "carry", "carry", when(), d)
	if err != nil {
		t.Fatal(err)
	}
	fresh = m(record.Add(chain.Empty(), r))
	return whole, fresh, ids
}

func TestTheStateIsTakenFromACarryRecordThatStandsFirst(t *testing.T) {
	inForms(t, testTheStateIsTakenFromACarryRecordThatStandsFirst)
}

func testTheStateIsTakenFromACarryRecordThatStandsFirst(t *testing.T, form string) {
	whole, fresh, ids := carriedLogs(t, form)
	if c := Audit(rules, fresh); !c.Ok {
		t.Fatalf("%+v", c)
	}
	detail := Carried(fresh)
	want := map[string]any{"refunds-under-50": map[string]any{"done": []any{ids["done"]}, "failed": []any{ids["failed"]}},
		"refunds-over-50": map[string]any{"denied": []any{ids["denied"]}}}
	if form == "old" && !reflect.DeepEqual(detail["finished"], want) || NamesAll(detail) != (form == "old") || Carried(whole) != nil || Carried(nil) != nil {
		t.Fatalf("%v", detail["finished"])
	}
	if rows := []any{map[string]any{"id": ids["done"], "who": bot, "rule": "refunds-under-50", "how": Done}, map[string]any{"id": ids["failed"], "who": bot, "rule": "refunds-under-50", "how": Failed},
		map[string]any{"id": ids["denied"], "who": bot, "rule": "refunds-over-50", "how": Denied}}; form == "new" && !reflect.DeepEqual(detail["ended"], rows) {
		t.Fatalf("%v", detail["ended"])
	}
	for name, id := range ids {
		a, _ := Status(rules, whole, id)
		b, _ := Status(rules, fresh, id)
		if a != b || a != name {
			t.Fatalf("%s is %s in the whole history and %s after the carry record", name, a, b)
		}
	}
	// the open requests are told in full, oldest first, and the finished ones are not in the list
	open, all := must2(t)(Requests(rules, fresh)), must2(t)(Requests(rules, whole))
	if len(open) != 3 || !reflect.DeepEqual(open, []RequestInfo{all[3], all[4], all[5]}) {
		t.Fatalf("%+v", open)
	}
	if got, _ := Approvals(rules, fresh, ids["allowed"]); fmt.Sprint(got) != "[person:ana]" {
		t.Fatal(got)
	}
	// a carry record written after the new file holds what the first one held, and what was added
	next := must(t)(Finish(rules, fresh, ids["started"], "2026-12-07T11:00:00Z"))
	if form == "new" { // of this file alone: what ended in the one before is named by its own carry record
		if rows := ended(t, next); len(rows) != 1 || rows[0].(map[string]any)["id"] != ids["started"] {
			t.Fatal(rows)
		}
		// and the list of the older form cannot be made from it
		if _, err := CarryState(rules, next); fmt.Sprint(err) != "gate: the carry record this log starts with does not name every finished request" {
			t.Fatal(err)
		}
		return
	}
	state, _ := CarryState(rules, next)
	if got := state["finished"].(map[string]any)["refunds-under-50"].(map[string]any)["done"].([]any); len(got) != 2 || got[0].(string) >= got[1].(string) || len(state["open"].([]any)) != 2 {
		t.Fatalf("%v", state)
	}
}

func must2(t *testing.T) func([]RequestInfo, error) []RequestInfo {
	return func(rows []RequestInfo, err error) []RequestInfo {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
		return rows
	}
}

// keeper_roll_carry_reads_as_the_whole_history: every call is answered after the carry record as
// it is with the whole history in one log: accepted, or refused with the same reason.
func TestEveryCallIsAnsweredAfterACarryRecordAsWithTheWholeHistory(t *testing.T) {
	inForms(t, testEveryCallIsAnsweredAfterACarryRecordAsWithTheWholeHistory)
}

func testEveryCallIsAnsweredAfterACarryRecordAsWithTheWholeHistory(t *testing.T, form string) {
	whole, fresh, ids := carriedLogs(t, form)
	const late = "2026-12-07T12:00:00Z"
	raw := func(log []chain.Link, who, kind, ref string) string { // a record written past the gate's own functions
		_, q, _ := find(rules, log, ref)
		r, _ := record.Make(who, words[kind], q.rule, late, map[string]any{"kind": kind, "ref": ref})
		next, _ := record.Add(log, r)
		c := Audit(rules, next)
		return c.Reason
	}
	seen := map[string]bool{}
	for name, id := range ids {
		calls := map[string]func(log []chain.Link) string{
			"approve":       func(log []chain.Link) string { return why(Approve(rules, log, "person:ana", id, late)) },
			"approve again": func(log []chain.Link) string { return why(Approve(rules, log, "person:ben", id, late)) },
			"self approve":  func(log []chain.Link) string { return why(Approve(rules, log, bot, id, late)) },
			"deny":          func(log []chain.Link) string { return why(Deny(rules, log, "person:ana", id, late)) },
			"check":         func(log []chain.Link) string { return why(Checked(rules, log, "person:ana", id, late, true, nil)) },
			"start":         func(log []chain.Link) string { return why(Start(rules, log, id, late)) },
			"done":          func(log []chain.Link) string { return why(Finish(rules, log, id, late)) },
			"fail":          func(log []chain.Link) string { return why(Fail(rules, log, id, late, "x")) },
			"raw start":     func(log []chain.Link) string { return raw(log, "someone:else", "start", id) },
			"raw done":      func(log []chain.Link) string { return raw(log, "someone:else", "done", id) },
			"raw failure":   func(log []chain.Link) string { return raw(log, "someone:else", "failure", id) },
		}
		for call, run := range calls {
			a, b := run(whole), run(fresh)
			if a != b {
				t.Fatalf("%s on the %s request: %q with the whole history, %q after the carry record", call, name, a, b)
			}
			seen[a] = true
		}
	}
	for _, reason := range []string{"accepted", "gate: no approval needed", "gate: already decided", "gate: not allowed", "gate: not started",
		"gate: self approval", "gate: no check needed", "wrong actor", "not allowed", "not started"} {
		if !seen[reason] {
			t.Fatalf("no call was answered %q: %v", reason, seen)
		}
	}
	if got := why(Start(rules, fresh, strings.Repeat("f", 64), late)); got != "gate: no such request" {
		t.Fatal(got)
	}
}

func TestACarryRecordIsRefusedAnywhereButFirstAndWhenItIsNotWellFormed(t *testing.T) {
	inForms(t, testACarryRecordIsRefusedAnywhereButFirstAndWhenItIsNotWellFormed)
}

func testACarryRecordIsRefusedAnywhereButFirstAndWhenItIsNotWellFormed(t *testing.T, form string) {
	_, fresh, ids := carriedLogs(t, form)
	entry := fresh[0].Entry.(map[string]any)
	again := map[string]any{"who": "keeper", "what": "carry", "rule": "carry", "when": "2026-12-07T13:00:00Z", "detail": entry["detail"]}
	twice, _ := chain.Append(fresh, again)
	if c := Audit(rules, twice); c.Ok || c.At != 1 || c.Reason != "not a gate record" {
		t.Fatalf("%+v", c)
	}
	audit := func(who string, change func(d map[string]any)) record.Check {
		d := map[string]any{}
		for key, v := range entry["detail"].(map[string]any) {
			d[key] = v
		}
		change(d)
		log, _ := chain.Build([]any{map[string]any{"who": who, "what": "carry", "rule": "carry", "when": entry["when"], "detail": d}})
		return Audit(rules, log)
	}
	if c := audit("keeper", func(map[string]any) {}); !c.Ok {
		t.Fatalf("%+v", c)
	}
	row := func(id, how string, more ...any) map[string]any {
		out := map[string]any{"id": id, "who": bot, "rule": "refunds-under-50", "how": how}
		for i := 0; i < len(more); i += 2 {
			if out[more[i].(string)] = more[i+1]; more[i+1] == nil {
				delete(out, more[i].(string))
			}
		}
		return out
	}
	with := func(rows ...any) record.Check {
		return audit("keeper", func(d map[string]any) { delete(d, "finished"); d["ended"] = rows })
	}
	for name, c := range map[string]record.Check{
		"ended and finished": audit("keeper", func(d map[string]any) { d["finished"], d["ended"] = map[string]any{}, []any{} }),
		"ended is no list":   audit("keeper", func(d map[string]any) { delete(d, "finished"); d["ended"] = map[string]any{} }),
		"ended and open":     with(row(ids["waiting"], Done)),
		"ended twice":        with(row(ids["done"], Done), row(ids["done"], Done)),
		"a row is a text":    with("row"),
		"it did not end":     with(row(ids["done"], Started)),
		"no id":              with(row("k1", Done)),
		"nobody":             with(row(ids["done"], Done, "who", "")),
		"no rule":            with(row(ids["done"], Done, "rule", nil)),
		"a key of 7":         with(row(ids["done"], Done, "key", 7)),
		"a slip of no id":    with(row(ids["done"], Done, "slip", "mine")),
		"a name too many":    with(row(ids["done"], Done, "what", "x")),
	} {
		if c.Ok || c.At != 0 || c.Reason != "carry record is not well formed" {
			t.Fatalf("%s: %+v", name, c)
		}
	}
	if c := with(row(ids["done"], Done, "key", "k", "machine", "m", "slip", ids["failed"])); !c.Ok {
		t.Fatalf("%+v", c)
	}
	for name, c := range map[string]record.Check{
		"written by another": audit("agent:a", func(map[string]any) {}),
		"no open":            audit("keeper", func(d map[string]any) { delete(d, "open") }),
		"no finished":        audit("keeper", func(d map[string]any) { delete(d, "finished"); delete(d, "ended") }),
		"finished and open": audit("keeper", func(d map[string]any) {
			d["finished"] = map[string]any{"x": map[string]any{"done": []any{ids["waiting"]}}}
		}),
		"a finished id twice": audit("keeper", func(d map[string]any) {
			d["finished"] = map[string]any{"x": map[string]any{"done": []any{ids["done"], ids["done"]}}}
		}),
		"under two rules": audit("keeper", func(d map[string]any) {
			d["finished"] = map[string]any{"x": map[string]any{"done": []any{ids["done"]}}, "y": map[string]any{"failed": []any{ids["done"]}}}
		}),
		"an open row is a text":  audit("keeper", func(d map[string]any) { d["open"] = []any{"row"} }),
		"an ending is no object": audit("keeper", func(d map[string]any) { d["finished"] = map[string]any{"x": []any{}} }),
	} {
		if c.Ok || c.At != 0 || c.Reason != "carry record is not well formed" {
			t.Fatalf("%s: %+v", name, c)
		}
	}
}

// 25 Dec 2026: the keeper works out the carry record a file must start with, compares, and hands on its own.
func TestACarryRecordTheCallerWorkedOutIsTakenAsItIsAndTheRestIsChecked(t *testing.T) {
	inForms(t, testACarryRecordTheCallerWorkedOutIsTakenAsItIsAndTheRestIsChecked)
}

func testACarryRecordTheCallerWorkedOutIsTakenAsItIsAndTheRestIsChecked(t *testing.T, form string) {
	_, fresh, ids := carriedLogs(t, form)
	m, at := must(t), "2026-12-07T11:00:00Z"
	log := m(Request(rules, m(Approve(rules, fresh, "person:ana", ids["waiting"], at)), bot, "w", "refunds-under-50", at, nil))
	all, err := Requests(rules, log)
	if err != nil || len(log) != 3 || len(all) != 4 {
		t.Fatal(len(log), len(all), err)
	}
	if rows, err := Requests(rules, log, 1); err != nil || !reflect.DeepEqual(rows, all) {
		t.Fatal(rows, err)
	}
	r, err := record.Make(bot, "start", "refunds-under-50", at, map[string]any{"kind": "start", "ref": strings.Repeat("0", 64)})
	if err != nil {
		t.Fatal(err)
	}
	changed := append([]chain.Link{}, log...)
	changed[2].Entry = log[1].Entry
	for _, wrong := range [][]chain.Link{changed, m(chain.Append(log, r.Value()))} {
		_, full := Requests(rules, wrong)
		if _, err := Requests(rules, wrong, 1); full == nil || err == nil || err.Error() != full.Error() {
			t.Fatal(err, full)
		}
	}
}

// carriedOn is the new file a keeper starts after log: the carry record alone.
func carriedOn(t *testing.T, rules Rules, log []chain.Link, at string) []chain.Link {
	t.Helper()
	state, err := CarryState(rules, log)
	if err != nil {
		t.Fatal(err)
	}
	r, err := record.Make("keeper", "carry", "carry", at, map[string]any{"kind": "carry", "open": state["open"], "finished": state["finished"]})
	if err != nil {
		t.Fatal(err)
	}
	next, err := record.Add(chain.Empty(), r)
	if err != nil {
		t.Fatal(err)
	}
	return next
}

// 27 Dec 2026: the new file passed the audit, and what was approved under a rule could still be
// started after the rule was taken away. A single file refuses the request itself.
func TestACarriedRequestWhoseRuleIsGoneIsRefusedAsInASingleFile(t *testing.T) {
	const at, bot = "2026-12-27T10:00:00Z", "agent:bot"
	for _, stamped := range []bool{false, true} {
		good := Rules{"x": {Approval: true, Approvers: []string{"person:anabel"}, Stamped: stamped}, "y": {}}
		gone := Rules{"y": {}}
		must := func(log []chain.Link, err error) []chain.Link {
			t.Helper()
			if err != nil {
				t.Fatal(err)
			}
			return log
		}
		want := "unknown rule"
		if stamped {
			want = "rule does not match its stamp"
		}
		waiting := must(Request(good, chain.Empty(), bot, "w", "x", at, nil))
		id := waiting[0].Seal
		approved := must(Approve(good, waiting, "person:anabel", id, at))
		started := must(Start(good, approved, id, at))
		for i, log := range [][]chain.Link{waiting, approved, started} {
			next := carriedOn(t, good, log, at)
			if found := Audit(good, next); !found.Ok {
				t.Fatalf("%v %d: refused under its own rule: %v", stamped, i, found)
			}
			if found := Audit(gone, log); found.Ok || found.At != 0 || found.Reason != "unknown rule" {
				t.Errorf("%v %d: one file: %v", stamped, i, found)
			}
			if found := Audit(gone, next); found.Ok || found.At != 0 || found.Reason != want {
				t.Errorf("%v %d: new file: %v", stamped, i, found)
			}
			_, a := Approve(gone, next, "person:anabel", id, at)
			_, b := Start(gone, next, id, at)
			_, c := Finish(gone, next, id, at)
			_, d := Request(gone, next, bot, "w", "y", at, nil) // nothing else goes on in this log either
			for k, err := range []error{a, b, c, d} {
				if fmt.Sprint(err) != "gate: the log does not check out" {
					t.Errorf("%v %d, call %d: %v", stamped, i, k, err)
				}
			}
		}
		// What has finished needs its rule no more.
		if found := Audit(gone, carriedOn(t, good, must(Finish(good, started, id, at)), at)); !found.Ok {
			t.Errorf("%v: a finished request: %v", stamped, found)
		}
	}
}

// 27 Dec 2026: the new file passed the audit under a rule that is there and is not well formed, and
// what was approved under it before could be started. A single file refuses the request itself.
func TestACarriedRequestUnderARuleThatIsNotWellFormedIsRefused(t *testing.T) {
	const at, bot = "2026-12-27T10:00:00Z", "agent:bot"
	ana := []string{"person:anabel"}
	plain, stamped := Rule{Approval: true, Approvers: ana}, Rule{Approval: true, Approvers: ana, Stamped: true}
	for _, c := range []struct {
		name     string
		was, now Rule
		want     string
	}{
		{"a count too large", plain, Rule{Approval: true, Approvers: ana, Needs: int(maxCount + 1)}, "rule is not well formed"},
		{"a log on a rule without a stamp", plain, Rule{Approval: true, Approvers: ana, Log: "payments"}, "rule is not well formed"},
		{"a log that is no name", plain, Rule{Approval: true, Approvers: ana, Stamped: true, Log: "a\uFFFD"}, "rule is not well formed"},
		// The stamp leaves out a log that is no name, so the stamp of the two rules is one.
		{"a log that is no name, and the stamp fits", stamped, Rule{Approval: true, Approvers: ana, Stamped: true, Log: "a\uFFFD"}, "rule does not match its stamp"},
	} {
		good, bad := Rules{"x": c.was, "y": {}}, Rules{"x": c.now, "y": {}}
		waiting, _ := Request(good, chain.Empty(), bot, "w", "x", at, nil)
		id := waiting[0].Seal
		approved, _ := Approve(good, waiting, "person:anabel", id, at)
		started, err := Start(good, approved, id, at)
		if err != nil {
			t.Fatal(err)
		}
		for i, log := range [][]chain.Link{waiting, approved, started} {
			next := carriedOn(t, good, log, at)
			if found := Audit(good, next); !found.Ok {
				t.Fatalf("%s %d: refused under its own rule: %v", c.name, i, found)
			}
			if found := Audit(bad, log); found.Ok || found.At != 0 || found.Reason != "rule is not well formed" {
				t.Errorf("%s %d: one file: %v", c.name, i, found)
			}
			if found := Audit(bad, next); found.Ok || found.At != 0 || found.Reason != c.want {
				t.Errorf("%s %d: new file: %v", c.name, i, found)
			}
			_, a := Approve(bad, next, "person:anabel", id, at)
			_, b := Start(bad, next, id, at)
			_, d := Finish(bad, next, id, at)
			for k, err := range []error{a, b, d} {
				if fmt.Sprint(err) != "gate: the log does not check out" {
					t.Errorf("%s %d, call %d: %v", c.name, i, k, err)
				}
			}
		}
		done, _ := Finish(good, started, id, at)
		if found := Audit(bad, carriedOn(t, good, done, at)); !found.Ok {
			t.Errorf("%s: a finished request: %v", c.name, found)
		}
	}
}
