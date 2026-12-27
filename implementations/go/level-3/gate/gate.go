// Package gate lets an action run only when its rule allows it. A rule may demand an approval
// from someone other than the requester. Every request, approval, denial and completion is a
// level 2 record (specs/level-3/gate/SPEC.md; proofs in proofs/lean/Uncode/Level3.lean).
package gate

import (
	"errors"
	"slices"
	"sort"
	"strings"
	"unicode/utf8"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
)

// Rule says whether an action needs an approval and who may give it.
// An empty Approvers list means anyone other than the requester.
// Keys maps an approver to a public key; when given, every approval or denial must be signed
// by a listed approver.
type Rule struct {
	Approval  bool
	Approvers []string
	Keys      map[string]string
	// Needs is how many different people must approve; 0 and 1 both mean one.
	Needs int
	// Check is true when someone other than the requester must record a passing check first.
	// Checkers lists who may; empty means anyone else.
	Check    bool
	Checkers []string
	// Askers maps an asker to a public key (13 Dec 2026). When given, only the people listed may
	// ask under the rule, and every request is signed by its asker for its place in the log, the
	// seal of the record before it. Whoever holds the asker's key may then not approve, deny or
	// check that request under any name the rule lists a key for. Empty is the same as none.
	Askers map[string]string
	// Stamped (24 Dec 2026): every request under the rule carries the stamp of the rule, and is
	// refused when that is not the stamp of the rule it is judged by. A request that carries a
	// stamp is held to it under any rule.
	Stamped bool
	// Log (25 Dec 2026) is the name of the one log the rule is for; only with Stamped. It is part of
	// the stamp, so a request asked in one log is refused under rules that name another. Rules that
	// name two logs are refused together. Empty means the rule names none.
	Log string
}

// maxCount is the largest whole number every language reads back as it was written.
const maxCount = int64(1)<<53 - 1

// RuleStamp is the stamp of a rule: the level 0 hash of what the gate reads of it, each part in
// one form (a list as it is written, a table by its names, Needs as the count it means).
func RuleStamp(rule Rule) string {
	listed := func(xs []string) []any {
		out := make([]any, 0, len(xs))
		for _, x := range xs {
			out = append(out, x)
		}
		return out
	}
	table := func(t map[string]string) map[string]any {
		out := map[string]any{}
		for k, v := range t {
			out[k] = v
		}
		return out
	}
	parts := map[string]any{
		"approval": rule.Approval, "approvers": listed(rule.Approvers), "askers": table(rule.Askers),
		"check": rule.Check, "checkers": listed(rule.Checkers), "keys": table(rule.Keys),
		"needs": rule.count(), "stamped": rule.Stamped}
	if name := rule.logName(); name != "" { // left out when the rule names none: the stamp is then what it was
		parts["log"] = name
	}
	stamp, _ := hash.Hash([]any{"uncode-gate", "rule", parts})
	return stamp
}

// StampFor is the stamp a request under this rule must carry, or "" when the rule asks for none.
func StampFor(rules Rules, rule string) string {
	if r, known := rules[rule]; known && r.Stamped && r.wellFormed() {
		return RuleStamp(r)
	}
	return ""
}

// RequestMessage is what an asker signs: the place in the log the request is asked at (the seal
// of the record before it), who they are, what they ask, under which rule, when, and the data of
// the request. A signature made for one place is good at no other, so a signed request copied to
// another place is refused. The first place of every log is the same (64 zeros): what tells two
// logs apart is `log` in the rule. stamp: the stamp of the rule, for a request that carries one;
// the asker then signs it too.
func RequestMessage(after, who, what, rule, when string, data any, stamp ...any) []any {
	message := []any{"uncode-gate", "request", after, who, what, rule, when, data}
	if len(stamp) > 0 && stamp[0] != nil {
		message = append(message, stamp[0])
	}
	return message
}

// logName is the log the rule names, or "". A text that holds U+FFFD, or a byte that is not UTF-8, is
// not a name: the hash and Go's JSON reader read what is not valid text as U+FFFD, so two such names
// could have one stamp.
func (r Rule) logName() string {
	if strings.ContainsRune(r.Log, utf8.RuneError) {
		return ""
	}
	return r.Log
}

// wellFormed: a log is a name, on a stamped rule; a name no stamp covers would promise what it does
// not give. (24 Dec 2026) And a count above the largest whole number every language reads back as
// written is refused: the stamp of such a rule differed between the languages. The other fields are
// typed and cannot be badly formed.
func (r Rule) wellFormed() bool {
	return int64(r.Needs) <= maxCount && (r.Log == "" || r.Stamped && r.logName() != "")
}

// ownKey says whether who, deciding on a request, holds the key its asker asked with.
func (r Rule) ownKey(who, asker string) bool {
	mine, listed := r.Keys[who]
	theirs, asks := r.Askers[asker]
	return listed && asks && mine == theirs
}

// keyUsed says whether the key listed for who is the key of someone who has approved already: two
// names with one key are one party, and count once (25 Dec 2026).
func (r Rule) keyUsed(who string, approved []string) bool {
	mine, listed := r.Keys[who]
	for _, a := range approved {
		if theirs, has := r.Keys[a]; listed && has && mine == theirs {
			return true
		}
	}
	return false
}

// CheckMessage is what a checker signs: the request, who they are, when, whether it passed, and what they saw.
func CheckMessage(id, who, when string, passed bool, evidence any) []any {
	return []any{"uncode-gate", "check", id, who, when, passed, evidence}
}

func (r Rule) count() int {
	if r.Needs > 1 {
		return r.Needs
	}
	return 1
}

// ApprovalMessage is what an approver signs: the decision ("approval" or "denial"), the request
// it answers, who they are, and when. until (27 Dec 2026): the last time an approval is good, for
// one that has an end; it is signed too.
func ApprovalMessage(kind, id, who, when string, until ...string) []any {
	message := []any{"uncode-gate", kind, id, who, when}
	if len(until) > 0 && until[0] != "" {
		message = append(message, until[0])
	}
	return message
}

// Rules maps a rule id to its rule.
type Rules map[string]Rule

// The statuses a request can have.
const (
	Allowed = "allowed"
	Waiting = "waiting"
	Denied  = "denied"
	Started = "started"
	Done    = "done"
	Failed  = "failed"
	Unknown = "unknown"
)

// words holds what a record that answers a request says it is, by the kind in its detail.
var words = map[string]string{"approval": "approve", "denial": "deny", "check": "check", "start": "start", "done": "done", "failure": "fail"}

type req struct {
	who, rule, status string
	approved          []string
	until             []string // the end of each approval, "" for one without
	checked           *bool
	// ended is true for a request that finished in an older file of the log: the carry record
	// holds its rule and how it ended, not who asked.
	ended bool
}

// ends is until, or nil when no approval has an end.
func (q *req) ends() []string {
	if slices.ContainsFunc(q.until, func(end string) bool { return end != "" }) {
		return append([]string{}, q.until...)
	}
	return nil
}

// lapse takes out the approvals whose end is before when (27 Dec 2026). An allowed request that then
// has too few waits again, and whoever approved it may approve it again. What has started stays.
func lapse(rules Rules, q *req, when string) {
	if q.status != Waiting && q.status != Allowed {
		return
	}
	good, ends := []string{}, []string{}
	for i, end := range q.until {
		if end == "" || end >= when {
			good, ends = append(good, q.approved[i]), append(ends, end)
		}
	}
	if len(good) < len(q.approved) {
		q.approved, q.until = good, ends
		if len(good) < rules[q.rule].count() {
			q.status = Waiting
		}
	}
}

// step applies one record to the state and returns why it is refused, or "" when accepted.
// after is the seal of the record before this one: the place a signed request is signed for.
func step(rules Rules, state map[string]*req, r record.Record, seal, after string) string {
	d, _ := r.Detail.(map[string]any)
	kind, _ := d["kind"].(string)
	if kind == "request" {
		rule, known := rules[r.Rule]
		if !known {
			return "unknown rule"
		}
		if !rule.wellFormed() {
			return "rule is not well formed"
		}
		status := Allowed
		if rule.Check {
			status = Waiting
		}
		if rule.Approval {
			status = Waiting
			usable := map[string]bool{}
			for _, a := range rule.Approvers {
				if a != r.Who {
					usable[a] = true
				}
			}
			if len(rule.Approvers) > 0 && rule.count() > len(usable) {
				return "rule asks for more approvers than it lists"
			}
		}
		if rule.Log != "" {
			for _, other := range rules {
				if name := other.logName(); name != "" && name != rule.Log {
					return "rules name more than one log"
				}
			}
		}
		stamp := d["stamp"]
		if stamp == nil && rule.Stamped {
			return "no rule stamp"
		}
		if stamp != nil && stamp != any(RuleStamp(rule)) {
			return "rule does not match its stamp"
		}
		if len(rule.Askers) > 0 {
			key, listed := rule.Askers[r.Who]
			if !listed {
				return "no key for asker"
			}
			sig, _ := d["sig"].(string)
			if !signature.Verify(RequestMessage(after, r.Who, r.What, r.Rule, r.When, d["data"], stamp), sig, key) {
				return "bad signature"
			}
		}
		state[seal] = &req{who: r.Who, rule: r.Rule, status: status}
		return ""
	}
	if kind != "approval" && kind != "denial" && kind != "check" && kind != "start" && kind != "done" && kind != "failure" {
		return "not a gate record"
	}
	ref, isText := d["ref"].(string)
	q, found := state[ref]
	if !isText || !found {
		return "no such request"
	}
	// (25 Dec 2026) The record's own words say what its detail says: a signed approval could be
	// sealed again as a record that reads "deny" under another rule, and the audit passed it.
	if r.What != words[kind] || r.Rule != q.rule {
		return "not a gate record"
	}
	lapse(rules, q, r.When)
	if kind == "start" || kind == "done" || kind == "failure" {
		ready := (kind == "start" && q.status == Allowed) || (kind == "done" && (q.status == Allowed || q.status == Started)) ||
			(kind == "failure" && q.status == Started)
		if !ready {
			if kind == "failure" {
				return "not started"
			}
			return "not allowed"
		}
		if r.Who != q.who {
			return "wrong actor"
		}
		q.status = map[string]string{"start": Started, "done": Done, "failure": Failed}[kind]
		return ""
	}
	rule := rules[q.rule]
	if kind == "check" {
		if !rule.Check {
			return "no check needed"
		}
		if q.status != Waiting {
			return "already decided"
		}
		if r.Who == q.who || rule.ownKey(r.Who, q.who) {
			return "self check"
		}
		if len(rule.Checkers) > 0 {
			listed := false
			for _, c := range rule.Checkers {
				listed = listed || c == r.Who
			}
			if !listed {
				return "not a checker"
			}
		}
		passed, isBool := d["passed"].(bool)
		if !isBool {
			return "not a gate record"
		}
		if len(rule.Keys) > 0 {
			key, has := rule.Keys[r.Who]
			if !has {
				return "no key for checker"
			}
			sig, _ := d["sig"].(string)
			if !signature.Verify(CheckMessage(ref, r.Who, r.When, passed, d["evidence"]), sig, key) {
				return "bad signature"
			}
		}
		q.checked = &passed
		if passed && !rule.Approval {
			q.status = Allowed
		}
		return ""
	}
	if !rule.Approval {
		return "no approval needed"
	}
	if q.status != Waiting && !(kind == "denial" && q.status == Allowed) { // a no counts until the action starts (27 Dec 2026)
		return "already decided"
	}
	if r.Who == q.who || rule.ownKey(r.Who, q.who) {
		return "self approval"
	}
	if len(rule.Approvers) > 0 {
		listed := false
		for _, a := range rule.Approvers {
			listed = listed || a == r.Who
		}
		if !listed {
			return "not an approver"
		}
	}
	until := ""
	if d["until"] != nil && kind == "approval" {
		if until, _ = d["until"].(string); !record.IsWhen(until) {
			return "not a gate record"
		}
	}
	if len(rule.Keys) > 0 {
		key, has := rule.Keys[r.Who]
		if !has {
			return "no key for approver"
		}
		sig, _ := d["sig"].(string)
		if !signature.Verify(ApprovalMessage(kind, ref, r.Who, r.When, until), sig, key) {
			return "bad signature"
		}
	}
	if kind == "denial" {
		q.status = Denied
		return ""
	}
	if rule.Check && (q.checked == nil || !*q.checked) {
		return "not checked"
	}
	for _, a := range q.approved {
		if a == r.Who {
			return "already approved by this person"
		}
	}
	if rule.keyUsed(r.Who, q.approved) {
		return "already approved with this key"
	}
	q.approved, q.until = append(q.approved, r.Who), append(q.until, until)
	if len(q.approved) >= rule.count() {
		q.status = Allowed
	}
	return ""
}

// ---- a log in several files (7 Dec 2026; specs/level-4/keeper/SPEC.md, "A log in several files") ----
// A keeper may go on in a new file once its log is long. The first record of the new file is then
// a carry record: what the gate had read from all the files before it. The gate takes its state
// from that record and replays the rest of the file as before. A carry record anywhere else in a
// log is refused like any record that is not the gate's.

const badCarry = "carry record is not well formed"

var rowKeys = []string{"approvals", "checked", "data", "id", "rule", "status", "what", "when", "who"}

func isID(x any) bool {
	s, isText := x.(string)
	if !isText || len(s) != 64 {
		return false
	}
	for i := 0; i < len(s); i++ {
		if c := s[i]; (c < '0' || c > '9') && (c < 'a' || c > 'f') {
			return false
		}
	}
	return true
}

func isOpen(status any) bool { return status == Waiting || status == Allowed || status == Started }

func isEnded(status string) bool { return status == Denied || status == Done || status == Failed }

func someText(x any) (string, bool) {
	s, isText := x.(string)
	return s, isText && s != ""
}

// Carried is the detail of the carry record a log starts with, or nil when it starts with none.
func Carried(log []chain.Link) map[string]any {
	if len(log) == 0 {
		return nil
	}
	entry, _ := log[0].Entry.(map[string]any)
	detail, _ := entry["detail"].(map[string]any)
	if detail["kind"] != "carry" {
		return nil
	}
	return detail
}

// NamesAll says whether this carry record is of the second form, which names every finished request
// of all the files before it. One of the third form (26 Dec 2026) names those that ended in the file
// before.
func NamesAll(carry map[string]any) bool {
	_, has := carry["finished"]
	return has
}

// EndedOK says whether `ended`, of a carry record of the third form, is well formed. A row says of a
// request that ended in the file before its id, who, rule and how, and where it has them the key, the
// machine and the slip it was asked with.
func EndedOK(ended any) bool {
	rows, isList := ended.([]any)
	if !isList {
		return false
	}
	for _, item := range rows {
		row, isRow := item.(map[string]any)
		if !isRow {
			return false
		}
		known := 0
		for _, name := range [...]string{"id", "who", "rule", "how", "key", "machine", "slip"} {
			item, has := row[name]
			text, isText := item.(string)
			switch {
			case !has && (name == "key" || name == "machine" || name == "slip"):
				continue
			case !isText, text == "" && (name == "who" || name == "rule"),
				(name == "id" || name == "slip") && !isID(item), name == "how" && !isEnded(text):
				return false
			}
			known++
		}
		if known != len(row) {
			return false
		}
	}
	return true
}

// seed takes the state from a carry record and returns why it is refused, or "". `open` holds
// every request that is waiting, allowed or started, in full, oldest first. `ended` holds those that
// ended in the file before, in the order Requests gives them; of a finished request the gate reads
// only its rule and that it is finished. The second form has `finished` in its place: by rule and by
// how it ended, the ids of all of them in text order. known: the caller has checked this record, so
// its finished requests are not looked at one by one.
func seed(state map[string]*req, r record.Record, rules Rules, known bool) string {
	d, _ := r.Detail.(map[string]any)
	rows, isList := d["open"].([]any)
	all := NamesAll(d)
	finished, isMap := d["finished"].(map[string]any)
	if _, both := d["ended"]; r.Who != "keeper" || r.What != "carry" || r.Rule != "carry" || !isList ||
		(all && (!isMap || both)) || (!all && !known && !EndedOK(d["ended"])) {
		return badCarry
	}
	for _, item := range rows {
		row, isRow := item.(map[string]any)
		stamp, stamped := row["stamp"]
		ends, ending := row["until"] // the end of each approval, or nil, in the order of approvals (27 Dec 2026)
		size := len(rowKeys)
		for _, has := range []bool{stamped, ending} {
			if has {
				size++
			}
		}
		if !isRow || len(row) != size {
			return badCarry
		}
		for _, key := range rowKeys {
			if _, has := row[key]; !has {
				return badCarry
			}
		}
		id, _ := row["id"].(string)
		if _, known := state[id]; known || !isID(row["id"]) {
			return badCarry
		}
		who, a := someText(row["who"])
		_, b := someText(row["what"])
		rule, c := someText(row["rule"])
		when, isText := row["when"].(string)
		if !a || !b || !c || !isText || !record.IsWhen(when) {
			return badCarry
		}
		names, isList := row["approvals"].([]any)
		status, _ := row["status"].(string)
		if !isOpen(row["status"]) || !isList {
			return badCarry
		}
		q := &req{who: who, rule: rule, status: status}
		for _, name := range names {
			text, ok := someText(name)
			if !ok {
				return badCarry
			}
			for _, earlier := range q.approved {
				if earlier == text {
					return badCarry
				}
			}
			q.approved = append(q.approved, text)
		}
		q.until = make([]string, len(q.approved))
		if ending {
			list, isList := ends.([]any)
			if !isList || len(list) != len(q.approved) || !slices.ContainsFunc(list, func(end any) bool { return end != nil }) {
				return badCarry
			}
			for i, end := range list {
				if end == nil {
					continue
				}
				if q.until[i], _ = end.(string); !record.IsWhen(q.until[i]) {
					return badCarry
				}
			}
		}
		switch passed := row["checked"].(type) {
		case nil:
		case bool:
			q.checked = &passed
		default:
			return badCarry
		}
		// An open request keeps the stamp of its rule across a roll-over (24 Dec 2026), and is
		// held to it as on the day it was asked: the carried request is judged by the same rule.
		judged, known := rules[rule]
		if stamped {
			if stamp == nil {
				return badCarry
			}
			// (27 Dec 2026) A stamp leaves out a log that is no name, so it can fit a rule that is not well formed.
			if text, isText := stamp.(string); !known || !judged.wellFormed() || !isText || text != RuleStamp(judged) {
				return "rule does not match its stamp"
			}
		} else if !known {
			// (27 Dec 2026) In a single file the request itself is refused under a rule that is no longer
			// there. Here what was approved under it could still start after it was taken away.
			return "unknown rule"
		} else if !judged.wellFormed() {
			return "rule is not well formed" // (27 Dec 2026) as in a single file, for the same reason
		} else if judged.Stamped {
			return "no rule stamp"
		}
		state[id] = q
	}
	if !all {
		ended, _ := d["ended"].([]any)
		for _, item := range ended {
			row, _ := item.(map[string]any)
			id, _ := row["id"].(string)
			if _, known := state[id]; known {
				return badCarry
			}
			rule, _ := row["rule"].(string)
			how, _ := row["how"].(string)
			state[id] = &req{rule: rule, status: how, ended: true}
		}
		return ""
	}
	for rule, item := range finished {
		by, isMap := item.(map[string]any)
		if rule == "" || !isMap || len(by) == 0 {
			return badCarry
		}
		for how, item := range by {
			ids, isList := item.([]any)
			if known {
				row := &req{rule: rule, status: how, ended: true} // one for all: nothing changes a finished request
				for _, x := range ids {
					id, _ := x.(string)
					state[id] = row
				}
				continue
			}
			if !isEnded(how) || !isList || len(ids) == 0 {
				return badCarry
			}
			last := ""
			for _, x := range ids {
				id, _ := x.(string)
				if _, known := state[id]; known || !isID(x) || id <= last {
					return badCarry
				}
				state[id], last = &req{rule: rule, status: how, ended: true}, id
			}
		}
	}
	return ""
}

// CarryState is what a carry record of the second form, written after this log, holds of the gate's
// state: {open, finished}, as plain data. No keeper writes that form since 26 Dec 2026; the logs that
// have it are checked. It is a function of the rules and the log alone, so whoever
// checks a log in several files computes it again from the file before and compares. The log may
// itself start with a carry record of this form: one of the third form does not name every finished
// request, and is refused here. have is what Requests gives for this very log, from a caller
// that has it: the log is then not checked again.
func CarryState(rules Rules, log []chain.Link, have ...[]RequestInfo) (map[string]any, error) {
	var rows []RequestInfo
	if len(have) > 0 {
		rows = have[0]
	} else {
		var err error
		if rows, err = Requests(rules, log); err != nil {
			return nil, err
		}
	}
	ended := map[string]map[string][]string{}
	add := func(rule, how, id string) {
		if ended[rule] == nil {
			ended[rule] = map[string][]string{}
		}
		ended[rule][how] = append(ended[rule][how], id)
	}
	if before := Carried(log); before != nil {
		if !NamesAll(before) {
			return nil, errors.New("gate: the carry record this log starts with does not name every finished request")
		}
		finished, _ := before["finished"].(map[string]any)
		for rule, item := range finished {
			by, _ := item.(map[string]any)
			for how, item := range by {
				ids, _ := item.([]any)
				for _, x := range ids {
					id, _ := x.(string)
					add(rule, how, id)
				}
			}
		}
	}
	open := []any{}
	for _, row := range rows {
		if isEnded(row.Status) {
			add(row.Rule, row.Status, row.ID)
		} else {
			open = append(open, row.Value())
		}
	}
	finished := map[string]any{}
	for rule, by := range ended {
		out := map[string]any{}
		for how, ids := range by {
			sort.Strings(ids)
			list := make([]any, len(ids))
			for i, id := range ids {
				list[i] = id
			}
			out[how] = list
		}
		finished[rule] = out
	}
	return map[string]any{"open": open, "finished": finished}, nil
}

// fields reads an entry record.Verify has accepted, without looking through its detail again.
func fields(entry any) record.Record {
	m, _ := entry.(map[string]any)
	text := func(name string) string { s, _ := m[name].(string); return s }
	return record.Record{Who: text("who"), What: text("what"), Rule: text("rule"), When: text("when"), Detail: m["detail"]}
}

// replay reads a log record.Verify has accepted.
func replay(rules Rules, log []chain.Link, known ...int) (map[string]*req, int, string) {
	state := map[string]*req{}
	starts := Carried(log) != nil
	for at, link := range log {
		r := fields(link.Entry)
		if at == 0 && starts {
			if reason := seed(state, r, rules, len(known) > 0 && known[0] > 0); reason != "" {
				return state, 0, reason
			}
			continue
		}
		if reason := step(rules, state, r, link.Seal, link.Prev); reason != "" {
			return state, at, reason
		}
	}
	return state, len(log), ""
}

// judge checks the log and replays it against the rules, once: the state, and the first entry that should not be there.
func judge(rules Rules, log []chain.Link, known ...int) (map[string]*req, record.Check) {
	if c := record.Verify(log, known...); !c.Ok {
		return nil, c
	}
	state, at, reason := replay(rules, log, known...)
	if reason != "" {
		return nil, record.Check{Ok: false, At: at, Reason: reason}
	}
	return state, record.Check{Ok: true, At: -1}
}

// Audit replays the whole log against the rules and reports the first entry that should not be there.
func Audit(rules Rules, log []chain.Link) record.Check {
	_, verdict := judge(rules, log)
	return verdict
}

func stateOf(rules Rules, log []chain.Link, known ...int) (map[string]*req, error) {
	state, verdict := judge(rules, log, known...)
	if !verdict.Ok {
		return nil, errors.New("gate: the log does not check out")
	}
	return state, nil
}

// find gives the state of the log and the request with this id.
func find(rules Rules, log []chain.Link, id string) (map[string]*req, *req, error) {
	state, err := stateOf(rules, log)
	if err != nil {
		return nil, nil, err
	}
	if q, found := state[id]; found {
		return state, q, nil
	}
	return nil, nil, errors.New("gate: no such request")
}

// put adds one record, if the rules let it. state is that of this same log.
func put(rules Rules, log []chain.Link, state map[string]*req, r record.Record, err error) ([]chain.Link, error) {
	if err != nil {
		return nil, err
	}
	if reason := step(rules, state, r, "", chain.Head(log)); reason != "" {
		return nil, errors.New("gate: " + reason)
	}
	return record.Add(log, r)
}

// Request asks to do something under a rule. The id of the request is the head of the log returned.
// When the rule lists askers, pass the asker's signature of
// RequestMessage(head of the log, who, what, rule, when, data) as sig. It is kept in the record;
// under a rule without askers it is kept and not read. Under a stamped rule the request carries
// the stamp of the rule, which Request puts there, and the signature is of the message with
// StampFor(rules, rule).
func Request(rules Rules, log []chain.Link, who, what, rule, when string, data any, sig ...string) ([]chain.Link, error) {
	detail := map[string]any{"kind": "request", "data": data}
	if stamp := StampFor(rules, rule); stamp != "" {
		detail["stamp"] = stamp
	}
	if len(sig) > 0 {
		detail["sig"] = sig[0]
	}
	r, err := record.Make(who, what, rule, when, detail)
	if err != nil {
		return nil, err
	}
	state, err := stateOf(rules, log)
	return put(rules, log, state, r, err)
}

func answer(rules Rules, log []chain.Link, who, id, when, what string, detail map[string]any, sig []string) ([]chain.Link, error) {
	state, q, err := find(rules, log, id)
	if err != nil {
		return nil, err
	}
	if len(sig) > 0 {
		detail["sig"] = sig[0]
	}
	r, err := record.Make(who, what, q.rule, when, detail)
	return put(rules, log, state, r, err)
}

// Checked records that who ran the request's check and whether it passed, with what they saw.
// When the rule lists keys, pass the checker's signature of CheckMessage(...) as sig.
func Checked(rules Rules, log []chain.Link, who, id, when string, passed bool, evidence any, sig ...string) ([]chain.Link, error) {
	return answer(rules, log, who, id, when, "check", map[string]any{"kind": "check", "ref": id, "passed": passed, "evidence": evidence}, sig)
}

// Approve records an approval of the request by who. When the rule lists keys, pass the
// approver's signature of ApprovalMessage("approval", id, who, when) as sig.
func Approve(rules Rules, log []chain.Link, who, id, when string, sig ...string) ([]chain.Link, error) {
	return answer(rules, log, who, id, when, "approve", map[string]any{"kind": "approval", "ref": id}, sig)
}

// ApproveUntil is Approve with an end: until is the last time at which the approval is good, after
// which the request waits again. sig is of ApprovalMessage("approval", id, who, when, until).
func ApproveUntil(rules Rules, log []chain.Link, who, id, when, until string, sig ...string) ([]chain.Link, error) {
	return answer(rules, log, who, id, when, "approve", map[string]any{"kind": "approval", "ref": id, "until": until}, sig)
}

// Deny records a denial of the request by who. A denial is final, and good until the action starts:
// it also takes back an approval (27 Dec 2026).
func Deny(rules Rules, log []chain.Link, who, id, when string, sig ...string) ([]chain.Link, error) {
	return answer(rules, log, who, id, when, "deny", map[string]any{"kind": "denial", "ref": id}, sig)
}

func own(rules Rules, log []chain.Link, id, when, what string, detail map[string]any) ([]chain.Link, error) {
	state, q, err := find(rules, log, id)
	if err != nil {
		return nil, err
	}
	if q.ended {
		// A request that finished in an older file: the carry record holds its rule and how it
		// ended, not who asked. It is refused as it would be with the whole history in one file.
		if detail["kind"] == "failure" {
			return nil, errors.New("gate: not started")
		}
		return nil, errors.New("gate: not allowed")
	}
	r, err := record.Make(q.who, what, q.rule, when, detail)
	return put(rules, log, state, r, err)
}

// Start records that the requester is about to act on the outside world. Refused unless the
// request is allowed, and refused a second time: an action starts at most once.
func Start(rules Rules, log []chain.Link, id, when string) ([]chain.Link, error) {
	return own(rules, log, id, when, "start", map[string]any{"kind": "start", "ref": id})
}

// Finish records that the requester carried the action out, with what came back if a result is
// given. Refused unless the request is allowed or started.
func Finish(rules Rules, log []chain.Link, id, when string, result ...any) ([]chain.Link, error) {
	detail := map[string]any{"kind": "done", "ref": id}
	if len(result) > 0 {
		detail["result"] = result[0]
	}
	return own(rules, log, id, when, "done", detail)
}

// Fail records that a started action did not complete, or that its outcome is unknown. Final.
func Fail(rules Rules, log []chain.Link, id, when, reason string) ([]chain.Link, error) {
	return own(rules, log, id, when, "fail", map[string]any{"kind": "failure", "ref": id, "reason": reason})
}

// Status is allowed, waiting, denied, done or unknown.
func Status(rules Rules, log []chain.Link, id string) (string, error) {
	state, err := stateOf(rules, log)
	if err != nil {
		return "", err
	}
	if q, found := state[id]; found {
		return q.status, nil
	}
	return Unknown, nil
}

// Approvals lists who has approved the request so far, in order.
func Approvals(rules Rules, log []chain.Link, id string) ([]string, error) {
	state, err := stateOf(rules, log)
	if err != nil {
		return nil, err
	}
	if q, found := state[id]; found {
		return append([]string{}, q.approved...), nil
	}
	return []string{}, nil
}

// RequestInfo is one request with where it stands and who has approved it.
type RequestInfo struct {
	ID, Who, What, Rule, When string
	Data                      any
	Status                    string
	Approvals                 []string
	// Checked is nil when no check was recorded, else whether the last one passed.
	Checked *bool
	// Stamp is the stamp of the rule the request was asked under, "" when it carries none.
	Stamp string
	// Until is the end of each approval, "" for one without, in the order of Approvals. It is nil when none has one.
	Until []string
}

// Value is the request as plain data.
func (q RequestInfo) Value() map[string]any {
	approvals := make([]any, len(q.Approvals))
	for i, a := range q.Approvals {
		approvals[i] = a
	}
	var checked any
	if q.Checked != nil {
		checked = *q.Checked
	}
	out := map[string]any{"id": q.ID, "who": q.Who, "what": q.What, "rule": q.Rule, "when": q.When, "data": q.Data,
		"status": q.Status, "approvals": approvals, "checked": checked}
	if q.Stamp != "" {
		out["stamp"] = q.Stamp
	}
	if q.Until != nil {
		ends := make([]any, len(q.Until))
		for i, end := range q.Until {
			if end != "" {
				ends[i] = end
			}
		}
		out["until"] = ends
	}
	return out
}

// Requests lists every request in the log, oldest first. A log that starts with a carry record
// gives the open requests it carries first; the requests that finished in older files are not in
// it (the keeper's Requests reads those files). known, when given, is 1 when the log starts with a carry
// record the caller has worked out itself, from the file before it: that record is then taken as it is.
// Every other record is checked, as always.
// Each request is given as it stood at the last record about it; RequestsAt gives where it stands at a time.
func Requests(rules Rules, log []chain.Link, known ...int) ([]RequestInfo, error) {
	return RequestsAt(rules, log, "", known...)
}

// RequestsAt is Requests with where each request stands at a time: an approval whose end is before it no longer counts.
func RequestsAt(rules Rules, log []chain.Link, at string, known ...int) ([]RequestInfo, error) {
	state, err := stateOf(rules, log, known...)
	if err != nil {
		return nil, err
	}
	if at != "" {
		for _, q := range state {
			lapse(rules, q, at)
		}
	}
	out := []RequestInfo{}
	if before := Carried(log); before != nil {
		rows, _ := before["open"].([]any)
		for _, item := range rows {
			row, _ := item.(map[string]any)
			id, _ := row["id"].(string)
			who, _ := row["who"].(string)
			what, _ := row["what"].(string)
			rule, _ := row["rule"].(string)
			when, _ := row["when"].(string)
			q := state[id]
			stamp, _ := row["stamp"].(string)
			out = append(out, RequestInfo{ID: id, Who: who, What: what, Rule: rule, When: when, Data: row["data"],
				Status: q.status, Approvals: append([]string{}, q.approved...), Checked: q.checked, Stamp: stamp, Until: q.ends()})
		}
	}
	for _, link := range log {
		r := fields(link.Entry)
		d, _ := r.Detail.(map[string]any)
		if kind, _ := d["kind"].(string); kind == "request" {
			q := state[link.Seal]
			stamp, _ := d["stamp"].(string)
			out = append(out, RequestInfo{ID: link.Seal, Who: r.Who, What: r.What, Rule: r.Rule, When: r.When, Data: d["data"],
				Status: q.status, Approvals: append([]string{}, q.approved...), Checked: q.checked, Stamp: stamp, Until: q.ends()})
		}
	}
	return out, nil
}
