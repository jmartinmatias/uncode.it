// Package gate lets an action run only when its rule allows it. A rule may demand an approval
// from someone other than the requester. Every request, approval, denial and completion is a
// level 2 record (specs/level-3/gate/SPEC.md; proofs in proofs/lean/Uncode/Level3.lean).
package gate

import (
	"errors"

	"github.com/jmartinmatias/uncode.it/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/go/level-2/record"
)

// Rule says whether an action needs an approval and who may give it.
// An empty Approvers list means anyone other than the requester.
type Rule struct {
	Approval  bool
	Approvers []string
}

// Rules maps a rule id to its rule.
type Rules map[string]Rule

// The statuses a request can have.
const (
	Allowed = "allowed"
	Waiting = "waiting"
	Denied  = "denied"
	Done    = "done"
	Unknown = "unknown"
)

type req struct{ who, rule, status string }

// step applies one record to the state and returns why it is refused, or "" when accepted.
func step(rules Rules, state map[string]*req, r record.Record, seal string) string {
	d, _ := r.Detail.(map[string]any)
	kind, _ := d["kind"].(string)
	if kind == "request" {
		rule, known := rules[r.Rule]
		if !known {
			return "unknown rule"
		}
		status := Allowed
		if rule.Approval {
			status = Waiting
		}
		state[seal] = &req{r.Who, r.Rule, status}
		return ""
	}
	if kind != "approval" && kind != "denial" && kind != "done" {
		return "not a gate record"
	}
	ref, isText := d["ref"].(string)
	q, found := state[ref]
	if !isText || !found {
		return "no such request"
	}
	if kind == "done" {
		if q.status != Allowed {
			return "not allowed"
		}
		if r.Who != q.who {
			return "wrong actor"
		}
		q.status = Done
		return ""
	}
	rule := rules[q.rule]
	if !rule.Approval {
		return "no approval needed"
	}
	if q.status != Waiting {
		return "already decided"
	}
	if r.Who == q.who {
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
	if kind == "approval" {
		q.status = Allowed
	} else {
		q.status = Denied
	}
	return ""
}

func replay(rules Rules, log []chain.Link) (map[string]*req, int, string) {
	state := map[string]*req{}
	for at, link := range log {
		r, _ := record.FromValue(link.Entry)
		if reason := step(rules, state, r, link.Seal); reason != "" {
			return state, at, reason
		}
	}
	return state, len(log), ""
}

// Audit replays the whole log against the rules and reports the first entry that should not be there.
func Audit(rules Rules, log []chain.Link) record.Check {
	if c := record.Verify(log); !c.Ok {
		return c
	}
	if _, at, reason := replay(rules, log); reason != "" {
		return record.Check{Ok: false, At: at, Reason: reason}
	}
	return record.Check{Ok: true, At: -1}
}

var errBadLog = errors.New("gate: the log does not check out")

func stateOf(rules Rules, log []chain.Link) (map[string]*req, error) {
	if !Audit(rules, log).Ok {
		return nil, errBadLog
	}
	state, _, _ := replay(rules, log)
	return state, nil
}

func put(rules Rules, log []chain.Link, r record.Record, err error) ([]chain.Link, error) {
	if err != nil {
		return nil, err
	}
	state, err := stateOf(rules, log)
	if err != nil {
		return nil, err
	}
	if reason := step(rules, state, r, ""); reason != "" {
		return nil, errors.New("gate: " + reason)
	}
	return record.Add(log, r)
}

// Request asks to do something under a rule. The id of the request is the head of the log returned.
func Request(rules Rules, log []chain.Link, who, what, rule, when string, data any) ([]chain.Link, error) {
	r, err := record.Make(who, what, rule, when, map[string]any{"kind": "request", "data": data})
	return put(rules, log, r, err)
}

func answer(rules Rules, log []chain.Link, who, id, when, kind, what string) ([]chain.Link, error) {
	state, err := stateOf(rules, log)
	if err != nil {
		return nil, err
	}
	q, found := state[id]
	if !found {
		return nil, errors.New("gate: no such request")
	}
	r, err := record.Make(who, what, q.rule, when, map[string]any{"kind": kind, "ref": id})
	return put(rules, log, r, err)
}

// Approve records an approval of the request by who.
func Approve(rules Rules, log []chain.Link, who, id, when string) ([]chain.Link, error) {
	return answer(rules, log, who, id, when, "approval", "approve")
}

// Deny records a denial of the request by who. A denial is final.
func Deny(rules Rules, log []chain.Link, who, id, when string) ([]chain.Link, error) {
	return answer(rules, log, who, id, when, "denial", "deny")
}

// Finish records that the requester carried the action out. Refused unless the request is allowed.
func Finish(rules Rules, log []chain.Link, id, when string) ([]chain.Link, error) {
	state, err := stateOf(rules, log)
	if err != nil {
		return nil, err
	}
	q, found := state[id]
	if !found {
		return nil, errors.New("gate: no such request")
	}
	r, err := record.Make(q.who, "done", q.rule, when, map[string]any{"kind": "done", "ref": id})
	return put(rules, log, r, err)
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
