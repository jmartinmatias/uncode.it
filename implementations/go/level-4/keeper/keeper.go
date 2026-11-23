// Package keeper keeps a gate's log in a file, so that programs and people can share one gate
// across runs: load and save with the head checked, one writer at a time, the clock, and the
// pattern for acting on the outside world at most once (specs/level-4/keeper/SPEC.md).
// The file is the same in every language: {"log": [...], "head": "..."}.
package keeper

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"time"

	"github.com/jmartinmatias/uncode.it/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/go/level-1/signature"
	"github.com/jmartinmatias/uncode.it/go/level-3/gate"
)

type storedLink struct {
	Entry any    `json:"entry"`
	Prev  string `json:"prev"`
	Seal  string `json:"seal"`
}

type stored struct {
	Log  []storedLink `json:"log"`
	Head *string      `json:"head"`
}

func write(path string, log []chain.Link) error {
	out := stored{Log: make([]storedLink, len(log))}
	for i, l := range log {
		out.Log[i] = storedLink{l.Entry, l.Prev, l.Seal}
	}
	head := chain.Head(log)
	out.Head = &head
	data, err := json.MarshalIndent(out, "", " ")
	if err != nil {
		return err
	}
	tmp := path + ".tmp"
	f, err := os.OpenFile(tmp, os.O_WRONLY|os.O_CREATE|os.O_TRUNC, 0o644)
	if err != nil {
		return err
	}
	if _, err = f.Write(append(data, '\n')); err == nil {
		err = f.Sync()
	}
	if cerr := f.Close(); err == nil {
		err = cerr
	}
	if err != nil {
		return err
	}
	return os.Rename(tmp, path) // the file is the old log or the new one, never half of each
}

// Init creates an empty log. Refused when the file exists: a log is never started over.
func Init(path string) error {
	if _, err := os.Stat(path); err == nil {
		return fmt.Errorf("keeper: %s exists; a log is never started over", path)
	}
	return write(path, chain.Empty())
}

// Load reads the log and checks it against its recorded head.
func Load(path string) ([]chain.Link, error) {
	data, err := os.ReadFile(path)
	var s stored
	if err != nil || json.Unmarshal(data, &s) != nil || s.Head == nil || s.Log == nil {
		return nil, fmt.Errorf("keeper: cannot read a log from %s", path)
	}
	log := make([]chain.Link, len(s.Log))
	for i, l := range s.Log {
		log[i] = chain.Link{Entry: l.Entry, Prev: l.Prev, Seal: l.Seal}
	}
	if chain.Head(log) != *s.Head {
		return nil, fmt.Errorf("keeper: %s: the log was cut or its head changed", path)
	}
	return log, nil
}

// Save writes the log and its head.
func Save(path string, log []chain.Link) error { return write(path, log) }

// Wait is how long Update waits for another writer before giving up.
var Wait = 5 * time.Second

// Update loads, changes and saves, with one writer at a time. Nothing is saved when change fails.
func Update(path string, change func([]chain.Link) ([]chain.Link, error)) ([]chain.Link, error) {
	lock, deadline := path+".lock", time.Now().Add(Wait)
	for {
		f, err := os.OpenFile(lock, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o600)
		if err == nil {
			f.Close()
			break
		}
		if time.Now().After(deadline) {
			return nil, fmt.Errorf("keeper: %s is locked by another writer; if none is running, delete %s", path, lock)
		}
		time.Sleep(50 * time.Millisecond)
	}
	defer os.Remove(lock)
	log, err := Load(path)
	if err != nil {
		return nil, err
	}
	if log, err = change(log); err != nil {
		return nil, err
	}
	return log, write(path, log)
}

// Now is the time for the next record: the clock in UTC (or at, when given), never earlier than the last record.
func Now(log []chain.Link, at ...string) string {
	t := time.Now().UTC().Format("2006-01-02T15:04:05Z")
	if len(at) > 0 && at[0] != "" {
		t = at[0]
	}
	if len(log) > 0 {
		if e, ok := log[len(log)-1].Entry.(map[string]any); ok {
			if last, _ := e["when"].(string); last > t {
				return last
			}
		}
	}
	return t
}

// Requests lists every request in the stored log.
func Requests(path string, rules gate.Rules) ([]gate.RequestInfo, error) {
	log, err := Load(path)
	if err != nil {
		return nil, err
	}
	return gate.Requests(rules, log)
}

// Pending lists the requests that still need something: an approval, to be run, or a person to resolve them.
func Pending(path string, rules gate.Rules) ([]gate.RequestInfo, error) {
	all, err := Requests(path, rules)
	out := []gate.RequestInfo{}
	for _, q := range all {
		if q.Status == gate.Waiting || q.Status == gate.Allowed || q.Status == gate.Started {
			out = append(out, q)
		}
	}
	return out, err
}

func findIn(rules gate.Rules, log []chain.Link, prefix string) (gate.RequestInfo, error) {
	all, err := gate.Requests(rules, log)
	if err != nil {
		return gate.RequestInfo{}, err
	}
	hits := []gate.RequestInfo{}
	for _, q := range all {
		if len(prefix) >= 6 && strings.HasPrefix(q.ID, prefix) {
			hits = append(hits, q)
		}
	}
	if len(hits) != 1 {
		n := "no"
		if len(hits) > 1 {
			n = "more than one"
		}
		return gate.RequestInfo{}, fmt.Errorf("keeper: %s request starts with %q (give at least 6 characters)", n, prefix)
	}
	return hits[0], nil
}

// Find returns the one request whose id starts with prefix (at least 6 characters).
func Find(path string, rules gate.Rules, prefix string) (gate.RequestInfo, error) {
	log, err := Load(path)
	if err != nil {
		return gate.RequestInfo{}, err
	}
	return findIn(rules, log, prefix)
}

// Verdict is the result of an audit.
type Verdict struct {
	Ok     bool
	At     int
	Reason string
}

// Audit checks the head, every link, every rule and every signature again.
func Audit(path string, rules gate.Rules) Verdict {
	log, err := Load(path)
	if err != nil {
		return Verdict{false, 0, err.Error()}
	}
	c := gate.Audit(rules, log)
	return Verdict{c.Ok, c.At, c.Reason}
}

// Request records a request and returns its id.
func Request(path string, rules gate.Rules, who, what, rule string, data any, at ...string) (string, error) {
	log, err := Update(path, func(log []chain.Link) ([]chain.Link, error) {
		return gate.Request(rules, log, who, what, rule, Now(log, at...), data)
	})
	return chain.Head(log), err
}

// Answer approves or denies (kind "approve" or "deny"). With a secret key the answer is signed.
func Answer(path string, rules gate.Rules, kind, prefix, who, secret string, at ...string) (gate.RequestInfo, error) {
	if kind != "approve" && kind != "deny" {
		return gate.RequestInfo{}, errors.New(`keeper: an answer is "approve" or "deny"`)
	}
	log, err := Update(path, func(log []chain.Link) ([]chain.Link, error) {
		q, err := findIn(rules, log, prefix)
		if err != nil {
			return nil, err
		}
		when, word, sig := Now(log, at...), "approval", []string{}
		if kind == "deny" {
			word = "denial"
		}
		if secret != "" {
			s, err := signature.Sign(gate.ApprovalMessage(word, q.ID, who, when), secret)
			if err != nil {
				return nil, errors.New("keeper: that is not a signing key")
			}
			sig = []string{s}
		}
		if kind == "approve" {
			return gate.Approve(rules, log, who, q.ID, when, sig...)
		}
		return gate.Deny(rules, log, who, q.ID, when, sig...)
	})
	if err != nil {
		return gate.RequestInfo{}, err
	}
	return findIn(rules, log, prefix)
}

// Check runs a request's check and records what was seen: run gets the request and returns
// whether it passed and the evidence. With a secret key the record is signed. The check runs
// outside the lock.
func Check(path string, rules gate.Rules, prefix, who string, run func(gate.RequestInfo) (bool, any), secret string, at ...string) (gate.RequestInfo, error) {
	q, err := Find(path, rules, prefix)
	if err != nil {
		return gate.RequestInfo{}, err
	}
	passed, evidence := run(q)
	log, err := Update(path, func(log []chain.Link) ([]chain.Link, error) {
		when, sig := Now(log, at...), []string{}
		if secret != "" {
			s, err := signature.Sign(gate.CheckMessage(q.ID, who, when, passed, evidence), secret)
			if err != nil {
				return nil, errors.New("keeper: that is not a signing key")
			}
			sig = []string{s}
		}
		return gate.Checked(rules, log, who, q.ID, when, passed, evidence, sig...)
	})
	if err != nil {
		return gate.RequestInfo{}, err
	}
	return findIn(rules, log, prefix)
}

// Outcome is what Act reports: the result of the effect, or why it failed.
type Outcome struct {
	Ok     bool
	Result any
	Reason string
}

// Act carries out an allowed request, at most once. "start" is saved to the file before effect
// runs; effect gets the request and returns the result, or an error to report a failure. A
// request found started, with no outcome, is not run: a person has to find out what happened and
// call Resolve.
func Act(path string, rules gate.Rules, prefix string, effect func(gate.RequestInfo) (any, error), at ...string) (Outcome, error) {
	var q gate.RequestInfo
	_, err := Update(path, func(log []chain.Link) ([]chain.Link, error) {
		found, err := findIn(rules, log, prefix)
		if err != nil {
			return nil, err
		}
		if found.Status == gate.Started {
			return nil, errors.New("keeper: that request was started and its outcome was never recorded; it will not be run again: resolve it")
		}
		if found.Status != gate.Allowed {
			return nil, fmt.Errorf("keeper: that request is %s, not allowed", found.Status)
		}
		q = found
		return gate.Start(rules, log, found.ID, Now(log, at...))
	})
	if err != nil {
		return Outcome{}, err
	}
	result, failure := effect(q)
	if failure != nil {
		reason := failure.Error()
		if len(reason) > 300 {
			reason = reason[:300]
		}
		_, err = Update(path, func(log []chain.Link) ([]chain.Link, error) {
			return gate.Fail(rules, log, q.ID, Now(log, at...), reason)
		})
		return Outcome{Ok: false, Reason: reason}, err
	}
	_, err = Update(path, func(log []chain.Link) ([]chain.Link, error) {
		return gate.Finish(rules, log, q.ID, Now(log, at...), result)
	})
	return Outcome{Ok: true, Result: result}, err
}

// Resolve lets a person record how a started request ended, after checking the outside world.
// Pass found for "done", or a non-empty failed for "failed".
func Resolve(path string, rules gate.Rules, prefix, who string, found any, failed string, at ...string) (gate.RequestInfo, error) {
	log, err := Update(path, func(log []chain.Link) ([]chain.Link, error) {
		q, err := findIn(rules, log, prefix)
		if err != nil {
			return nil, err
		}
		if q.Status != gate.Started {
			return nil, fmt.Errorf("keeper: that request is %s; only a started one with no outcome is resolved", q.Status)
		}
		if failed != "" {
			return gate.Fail(rules, log, q.ID, Now(log, at...), "resolved by "+who+": "+failed)
		}
		return gate.Finish(rules, log, q.ID, Now(log, at...), map[string]any{"resolved_by": who, "found": found})
	})
	if err != nil {
		return gate.RequestInfo{}, err
	}
	return findIn(rules, log, prefix)
}

// ReadRules reads gate rules from a JSON file: {rule: {approval, approvers, needs, keys}}.
func ReadRules(path string) (gate.Rules, error) {
	var raw map[string]struct {
		Approval  bool              `json:"approval"`
		Approvers []string          `json:"approvers"`
		Needs     int               `json:"needs"`
		Keys      map[string]string `json:"keys"`
		Check     bool              `json:"check"`
		Checkers  []string          `json:"checkers"`
	}
	data, err := os.ReadFile(path)
	if err != nil || json.Unmarshal(data, &raw) != nil {
		return nil, fmt.Errorf("keeper: cannot read rules from %s", path)
	}
	rules := gate.Rules{}
	for name, r := range raw {
		rules[name] = gate.Rule{Approval: r.Approval, Approvers: r.Approvers, Needs: r.Needs, Keys: r.Keys, Check: r.Check, Checkers: r.Checkers}
	}
	return rules, nil
}
