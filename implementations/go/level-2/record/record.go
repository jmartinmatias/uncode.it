// Package record is a decision record, kept in a level 1 chain: who did what, under which rule,
// and when. Only well-formed records get in, and time never goes backwards
// (specs/level-2/record/SPEC.md; proofs in proofs/lean/Uncode/Level2.lean).
package record

import (
	"errors"
	"fmt"
	"regexp"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
)

// Record is who did what, under which rule, and when. Detail is any value hash accepts.
type Record struct {
	Who    string
	What   string
	Rule   string
	When   string
	Detail any
}

// Check is the first problem found in a log, or Ok.
type Check struct {
	Ok     bool
	At     int
	Reason string
}

// Receipt is what to hand to a third party. From and To are empty for an empty log. Count is every
// entry; Records is how many of them are records (6 Dec 2026: the receipt gave no sign that a log
// held entries that are not records).
type Receipt struct {
	Count   int
	Head    string
	From    string
	To      string
	Records int
}

// MaxDetailDepth is how many lists and objects may lie one inside the other in the detail of a
// record. A record is sealed as [the seal before it, the record], and the record holds its detail:
// two levels around it, and level 0 hash takes validtext.MaxDepth in all. (7 Dec 2026: there was no
// such rule. Text that is not valid got through when it lay more than 1000 levels down; Python
// stopped with a bare RecursionError on detail about 490 levels deep; and detail that holds itself
// passed Make and then ended the process in Add with a stack overflow.)
const MaxDetailDepth = validtext.MaxDepth - 2

var (
	// ErrTooDeep is returned by Make for detail nested deeper than MaxDetailDepth.
	ErrTooDeep = fmt.Errorf("record: detail nested deeper than %d lists and objects cannot be recorded", MaxDetailDepth)
	// ErrNotARecord is returned for anything that is not a well-formed record.
	ErrNotARecord = errors.New("record: not a record")
	// ErrBackwards is returned for a record dated before the last one in the log.
	ErrBackwards = errors.New("record: time goes backwards")
	// ErrNotUnicode is returned by Make for text that is not valid UTF-8.
	ErrNotUnicode = errors.New("record: text that is not valid Unicode (not valid UTF-8) cannot be recorded")
	errMake       = errors.New("record: who, what and rule must be text, when must look like 2026-11-22T10:00:00Z")
	whenShape     = regexp.MustCompile(`\A[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\z`)
)

// IsWhen reports whether s is UTC time in the one fixed shape, so that text order is time order.
func IsWhen(s string) bool { return whenShape.MatchString(s) }

// validUnicode is false when v is, or holds anywhere inside it (a list item, an object's key or
// value), text that is not valid UTF-8. (6 Dec 2026: such text was let in. Level 0 hash reads every
// byte that is not UTF-8 as U+FFFD, so two different texts sealed alike and one could be swapped
// for the other unseen, and Go's JSON writer rewrites it, so one log got two verdicts. hash keeps
// that rule to go on checking old logs; a new record may not hold such text. 7 Dec 2026: the check
// is the level 0 brick valid-text. It is false as well for detail nested deeper than MaxDetailDepth.)
func validUnicode(v any) bool {
	return validtext.ValidValueWithin(v, MaxDetailDepth)
}

// hasShape reports whether the four texts are there and the time has its one shape.
func (r Record) hasShape() bool {
	return r.Who != "" && r.What != "" && r.Rule != "" && IsWhen(r.When)
}

// Valid reports whether the record is well formed: the four texts are there, the time has its one
// shape, Detail is nested no deeper than MaxDetailDepth, and no text in it, Detail included, is
// anything but valid UTF-8.
func (r Record) Valid() bool {
	return r.hasShape() && validtext.Valid(r.Who) && validtext.Valid(r.What) && validtext.Valid(r.Rule) &&
		validUnicode(r.Detail)
}

// Value is the record as plain data: the form that is hashed and stored in the chain.
func (r Record) Value() map[string]any {
	return map[string]any{"who": r.Who, "what": r.What, "rule": r.Rule, "when": r.When, "detail": r.Detail}
}

// Make builds a record or says why not.
func Make(who, what, rule, when string, detail any) (Record, error) {
	r := Record{who, what, rule, when, detail}
	if !r.hasShape() {
		return Record{}, errMake
	}
	if validtext.TooDeep(detail, MaxDetailDepth) {
		return Record{}, ErrTooDeep
	}
	if !r.Valid() {
		return Record{}, ErrNotUnicode
	}
	return r, nil
}

// FromValue reads a chain entry back as a record; ok is false when it is not one.
func FromValue(v any) (Record, bool) {
	m, isMap := v.(map[string]any)
	if !isMap || len(m) != 5 {
		return Record{}, false
	}
	who, a := m["who"].(string)
	what, b := m["what"].(string)
	rule, c := m["rule"].(string)
	when, d := m["when"].(string)
	detail, e := m["detail"]
	r := Record{who, what, rule, when, detail}
	return r, a && b && c && d && e && r.Valid()
}

// records is the entries of the log that are records. A log made only with Add holds nothing else;
// one put together through the chain directly may (29 Nov 2026: Go took the time of the first or
// last entry only when that entry was a record, so a non-record at either end hid every time;
// Python crashed and TypeScript read a time out of whatever was there; now all take the records).
func records(log []chain.Link) []Record {
	out := []Record{}
	for _, link := range log {
		if r, ok := FromValue(link.Entry); ok {
			out = append(out, r)
		}
	}
	return out
}

// lastWhen is the time of the last record in the log, "" when it has none. It walks back from the
// end and stops at the first record, so Add does not read the whole log (6 Dec 2026: Python and
// TypeScript did read it all on every add, and building a log there took quadratic time).
func lastWhen(log []chain.Link) string {
	for i := len(log) - 1; i >= 0; i-- {
		if r, ok := FromValue(log[i].Entry); ok {
			return r.When
		}
	}
	return ""
}

// Add returns a new log with the record on the end. Refused: not a record, or dated before the last one.
func Add(log []chain.Link, r Record) ([]chain.Link, error) {
	if !r.Valid() {
		return nil, ErrNotARecord
	}
	if r.When < lastWhen(log) {
		return nil, ErrBackwards
	}
	return chain.Append(log, r.Value())
}

// Verify reports the first problem in the log: a broken link, an entry that is not a record,
// or time going backwards. known, when given, is how many links at the start the caller has checked
// already; they are not checked again.
func Verify(log []chain.Link, known ...int) Check {
	broken := chain.FirstBroken(log, known...)
	at, last, reason := 0, "", ""
	if len(known) > 0 && known[0] > 0 {
		at = known[0]
		entry, _ := log[at-1].Entry.(map[string]any)
		last, _ = entry["when"].(string)
	}
	for _, link := range log[at:] {
		r, ok := FromValue(link.Entry)
		if !ok {
			reason = "not a record"
		} else if r.When < last {
			reason = "time goes backwards"
		}
		if reason != "" {
			break
		}
		at, last = at+1, r.When
	}
	if broken >= 0 && (reason == "" || broken <= at) {
		return Check{false, broken, "broken link"}
	}
	if reason != "" {
		return Check{false, at, reason}
	}
	return Check{true, -1, ""}
}

// By lists the records whose field has this content (compared as level 0 hash does).
func By(log []chain.Link, field string, value any) []Record {
	want, err := hash.Hash(value)
	out := []Record{}
	if err != nil {
		return out
	}
	for _, link := range log {
		r, ok := FromValue(link.Entry)
		if !ok {
			continue
		}
		if got, found := r.Value()[field]; found {
			if h, err := hash.Hash(got); err == nil && h == want {
				out = append(out, r)
			}
		}
	}
	return out
}

// ReceiptOf sums the log up: how many entries, how many of them records, from when to when, and the head.
func ReceiptOf(log []chain.Link) Receipt {
	rc := Receipt{Count: len(log), Head: chain.Head(log)}
	rs := records(log)
	rc.Records = len(rs)
	if len(rs) > 0 {
		rc.From, rc.To = rs[0].When, rs[len(rs)-1].When
	}
	return rc
}

// Value is the receipt as plain data; From and To are nil for an empty log. "records" is there only
// when the log holds entries that are not records, so the receipt of a log of records only is the
// same data, with the same hash, as before 6 Dec 2026.
func (rc Receipt) Value() map[string]any {
	m := map[string]any{"count": rc.Count, "head": rc.Head, "from": nil, "to": nil}
	if rc.From != "" { // a record's time is never "": From is "" only when the log has no record
		m["from"], m["to"] = rc.From, rc.To
	}
	if rc.Records != rc.Count {
		m["records"] = rc.Records
	}
	return m
}
