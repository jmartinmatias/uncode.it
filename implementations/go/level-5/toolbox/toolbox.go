// Package toolbox is an agent's tools, reachable only through the gate
// (specs/level-5/toolbox/SPEC.md).
//
// A toolbox holds a set of tools for one asker on one keeper log. Every use of a tool is a
// request in that log; the tool runs only inside the keeper's Act, so only when the gate allows
// it and, unless the tool asks for more tries or is declared repeatable, once. The log is the same file the Python and TypeScript toolboxes write.
//
//	_, _ = keeper.OpenLog("log.json") // makes the log on the first run, goes on with it on every later one
//	box, _ := toolbox.New("log.json", rules, "agent:a", map[string]toolbox.Tool{
//		"write_file": {Fn: writeFile, Rule: "free"},
//		"read_rate":  {Fn: readRate, Rule: "free", Attempts: 3, Wait: 100 * time.Millisecond}, // reading again harms nothing
//		"send_money": {Fn: sendMoney, Rule: "money"},                                          // one try: a payment that failed may still have gone out
//	})
//	story, _ := box.Call("write_file", map[string]any{"path": "a.txt"}, "step-1")
//
// A tool is a function of one argument, the args given to Ask, which must be plain data.
package toolbox

import (
	"errors"
	"fmt"
	"strings"
	"sync"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

// Tool is a function with the rule its use falls under and the tries it may have. Ask for more
// than one attempt only when a failed attempt leaves the outside world as it was.
type Tool struct {
	Fn       func(args any) (any, error)
	Rule     string
	Attempts int
	Wait     time.Duration
	// Repeatable says the tool may safely run more than once for one call, even at the same
	// moment. A call of it left started by a dead process is asked again by the next Call with its key.
	Repeatable bool
	// OnlyIf, when given, is asked before the tool is run (not before it is asked for): "" is yes,
	// any other text is the reason for no. A kept machine's OnlyIn(...) is one.
	OnlyIf func() string
}

// LeftStarted is the reason recorded when a call of a repeatable tool is closed and asked again.
const LeftStarted = "left started with no outcome; the tool is repeatable, so the call was asked again"

// Requests this process is running right now: alive, not left behind, so never asked again from here.
var (
	running   = map[string]bool{}
	runningMu sync.Mutex
)

func isRunning(mark string) bool {
	runningMu.Lock()
	defer runningMu.Unlock()
	return running[mark]
}

func setRunning(mark string, on bool) {
	runningMu.Lock()
	defer runningMu.Unlock()
	if on {
		running[mark] = true
	} else {
		delete(running, mark)
	}
}

// Story is everything the log says about one call. A Key of "" means the call was asked without one.
type Story struct {
	ID, Who, Key, Tool string
	// Rule is the rule the call falls under: it says whether an approval is needed.
	Rule               string
	Args               any
	Status, AskedAt    string
	ApprovedBy         []string
	DeniedBy           string
	StartedAt, EndedAt string
	Result             any
	Reason, ResolvedBy string
}

// Toolbox is a set of tools for one asker on one keeper log.
type Toolbox struct {
	path  string
	rules gate.Rules
	who   string
	tools map[string]Tool
	// secret is the asker's own signing key, or "" for none.
	secret string
}

// New makes a toolbox for who on the keeper log at path (made with the keeper's Init).
// secret, when given, is the asker's own signing key: every request the toolbox files is then
// signed with it, which a rule that lists askers demands (13 Dec 2026).
func New(path string, rules gate.Rules, who string, tools map[string]Tool, secret ...string) (*Toolbox, error) {
	if who == "" {
		return nil, errors.New("toolbox: who is the asker's name")
	}
	key := ""
	if len(secret) > 0 {
		if _, err := signature.PublicKey(secret[0]); err != nil {
			return nil, errors.New("toolbox: that is not a signing key")
		}
		key = secret[0]
	}
	kept := map[string]Tool{}
	for name, tool := range tools {
		if tool.Fn == nil {
			return nil, fmt.Errorf("toolbox: tool %q needs a function", name)
		}
		if _, ok := rules[tool.Rule]; !ok {
			return nil, fmt.Errorf("toolbox: tool %q names the rule %q, which the rules do not have", name, tool.Rule)
		}
		if tool.Attempts < 1 {
			tool.Attempts = 1
		}
		kept[name] = tool
	}
	return &Toolbox{path: path, rules: rules, who: who, tools: kept, secret: key}, nil
}

// request adds one request of this toolbox to the log, signed by its asker when the toolbox
// holds a key: for this place, the head of the log as it is now, inside the lock.
func (b *Toolbox) request(log []chain.Link, tool, when string, data any) ([]chain.Link, error) {
	rule := b.tools[tool].Rule
	sig, err := keeper.SignRequest(log, b.who, tool, rule, when, data, b.secret, b.rules)
	if err != nil {
		return nil, err
	}
	return gate.Request(b.rules, log, b.who, tool, rule, when, data, sig...)
}

// callData reads a request's data as a tool call: the tool, the args and the key.
func callData(q gate.RequestInfo) (tool string, args any, key string, ok bool) {
	d, isMap := q.Data.(map[string]any)
	if !isMap {
		return "", nil, "", false
	}
	tool, ok = d["tool"].(string)
	key, _ = d["key"].(string)
	return tool, d["args"], key, ok
}

func (b *Toolbox) mine(q gate.RequestInfo) bool {
	name, _, _, isCall := callData(q)
	_, has := b.tools[name]
	return q.Who == b.who && isCall && has
}

// Ask records a request to use a tool and returns its id. With a key, asking again with the
// same key gives the request that is already there and writes nothing. A key used for a
// different tool or different args is refused, and so is a key the asker used for anything that
// is not a tool call (a step of a kept machine, say). An empty key means no key: a new request
// each time. (7 Dec 2026: a key a kept machine of the same asker had recorded a step under was
// taken for a new key here, where the Python toolbox refuses it.)
func (b *Toolbox) Ask(tool string, args any, key string, at ...string) (string, error) {
	if _, ok := b.tools[tool]; !ok {
		return "", fmt.Errorf("toolbox: no tool %q", tool)
	}
	if _, err := hash.Hash(args); err != nil {
		return "", errors.New("toolbox: the args of a call must be plain data")
	}
	args, err := keeper.Plain(args) // as the log will hold them
	if err != nil {
		return "", err
	}
	fingerprint, err := hash.Hash(args)
	if err != nil {
		return "", errors.New("toolbox: the args of a call must be plain data")
	}
	var keyValue any
	if key != "" {
		keyValue = key
	}
	id, past := "", keeper.NewPast(b.path)
	_, err = keeper.UpdateWith(b.path, b.rules, func(log []chain.Link) ([]chain.Link, error) {
		if key != "" { // asked again inside the lock: another process may have asked meanwhile
			if _, err := gate.Requests(b.rules, log); err != nil { // the file must check out before anything is read from it
				return nil, err
			}
			calls, err := withKey(b.path, log, b.who, key, past)
			if err != nil {
				return nil, err
			}
			for _, c := range calls {
				was, isTool := c.data["tool"].(string)
				if seen, _ := hash.Hash(c.data["args"]); !isTool || was != tool || seen != fingerprint {
					return nil, fmt.Errorf("toolbox: the key %q was already used for a different call", key)
				}
				id = c.id // the newest request with this key: a repeatable call may have been asked again
			}
			if id != "" {
				return log, nil
			}
		}
		next, err := b.request(log, tool, keeper.Now(log, at...), map[string]any{"tool": tool, "args": args, "key": keyValue})
		if err != nil {
			return nil, err
		}
		id = chain.Head(next)
		return next, nil
	})
	return id, err
}

// Run runs one allowed request of this toolbox, through the keeper's Act. It is refused when the
// request is not this toolbox's or is not allowed.
func (b *Toolbox) Run(id string, at ...string) (keeper.Outcome, error) {
	q, err := keeper.Find(b.path, b.rules, id, at...)
	if err != nil {
		return keeper.Outcome{}, err
	}
	if !b.mine(q) {
		return keeper.Outcome{}, errors.New("toolbox: that request is not one of this toolbox's")
	}
	name, _, _, _ := callData(q)
	tool := b.tools[name]
	if q.Status == gate.Allowed { // before it starts: the request stays allowed, an approval is not used up
		if err := b.refuseUnlessNow(name); err != nil {
			return keeper.Outcome{}, err
		}
	}
	mark := b.path + "\n" + q.ID
	setRunning(mark, true)
	defer setRunning(mark, false)
	return keeper.ActWith(b.path, b.rules, q.ID, func(r gate.RequestInfo) (any, error) {
		_, args, _, _ := callData(r)
		return tool.Fn(args)
	}, keeper.Tries{Attempts: tool.Attempts, Wait: tool.Wait}, at...)
}

// runIfStillAllowed runs it, unless another process took it between the look and the run: then
// the keeper refuses, which is right, and the story says what happened. Any other refusal is passed on.
func (b *Toolbox) runIfStillAllowed(id string, at ...string) error {
	_, err := b.Run(id, at...)
	if err != nil && (strings.Contains(err.Error(), "not allowed") || strings.Contains(err.Error(), "will not be run again")) {
		return nil
	}
	return err
}

// refuseUnlessNow asks the tool's OnlyIf, before the tool is run. Asking is the gate's business.
func (b *Toolbox) refuseUnlessNow(tool string) error {
	if check := b.tools[tool].OnlyIf; check != nil {
		if reason := check(); reason != "" {
			return fmt.Errorf("toolbox: tool %q is refused now: %s", tool, reason)
		}
	}
	return nil
}

// askAgain closes a call of a repeatable tool that was left started, as failed, and asks once
// more under the same key, in one write. If someone else got there first, nothing is written.
func (b *Toolbox) askAgain(id, tool string, args any, key string, at ...string) (string, error) {
	_, err := keeper.UpdateWith(b.path, b.rules, func(log []chain.Link) ([]chain.Link, error) {
		requests, err := gate.Requests(b.rules, log)
		if err != nil {
			return nil, err
		}
		for _, q := range requests {
			if q.ID != id {
				continue
			}
			live := keeper.Running(b.path, id)
			if q.Status != gate.Started || isRunning(b.path+"\n"+id) || (live != nil && *live) {
				return log, nil
			}
			if err := b.refuseUnlessNow(tool); err != nil {
				return nil, err
			}
			when := keeper.Now(log, at...)
			closed, err := gate.Fail(b.rules, log, id, when, LeftStarted)
			if err != nil {
				return nil, err
			}
			return b.request(closed, tool, when, q.Data)
		}
		return log, nil // it is not in the newest file: it has ended, and an older file holds it
	})
	if err != nil {
		return "", err
	}
	return b.Ask(tool, args, key, at...)
}

// story is the story of one request of this toolbox, read from the files that hold it (filesOf).
// The file a finished call ended in is known from the carry records.
func (b *Toolbox) story(id, key string, at ...string) (Story, error) {
	files, err := filesOf(b.path, b.rules, b.who, id, key)
	if err != nil {
		return Story{}, err
	}
	all, err := stories(b.rules, files, b.who, at...)
	if err != nil {
		return Story{}, err
	}
	for _, s := range all {
		if s.ID == id {
			return s, nil
		}
	}
	return Story{}, fmt.Errorf("toolbox: no request %s of this toolbox in %s", short(id), b.path)
}

// status says where a request stands, from the newest file of the log and the carry records before it.
func (b *Toolbox) status(id string, at ...string) (string, error) {
	log, err := loadFile(b.path)
	if err != nil {
		return "", err
	}
	status, err := standing(b.rules, log, id, keeper.NewPast(b.path), at...)
	if err == nil && status == "" {
		err = fmt.Errorf("toolbox: no request %s in %s", short(id), b.path)
	}
	return status, err
}

// open gives this toolbox's requests that are waiting, allowed or started, oldest first: every
// one of them is in the newest file.
func (b *Toolbox) open(at ...string) ([]gate.RequestInfo, error) {
	pending, err := keeper.Pending(b.path, b.rules, at...)
	if err != nil {
		return nil, err
	}
	out := []gate.RequestInfo{}
	for _, q := range pending {
		if b.mine(q) {
			out = append(out, q)
		}
	}
	return out, nil
}

// keyedCalls gives this toolbox's calls with the key in the whole log, oldest first.
func (b *Toolbox) keyedCalls(key string) ([]keyedCall, error) {
	if key == "" {
		return nil, nil
	}
	log, err := loadFile(b.path)
	if err != nil {
		return nil, err
	}
	if _, err := gate.Requests(b.rules, log); err != nil {
		return nil, err
	}
	all, err := withKey(b.path, log, b.who, key, keeper.NewPast(b.path))
	if err != nil {
		return nil, err
	}
	out := []keyedCall{}
	for _, c := range all {
		if tool, isTool := c.data["tool"].(string); isTool {
			if _, has := b.tools[tool]; has {
				out = append(out, c)
			}
		}
	}
	return out, nil
}

// Call asks, then runs the tool if the gate allows it now, and gives the call's story. It is
// safe to repeat with the same key: a call that is done, failed, denied or left started is not run again.
func (b *Toolbox) Call(tool string, args any, key string, at ...string) (Story, error) {
	id, err := b.Ask(tool, args, key, at...)
	if err != nil {
		return Story{}, err
	}
	status, err := b.status(id, at...)
	if err != nil {
		return Story{}, err
	}
	if key != "" && b.tools[tool].Repeatable && status == gate.Started {
		if id, err = b.askAgain(id, tool, args, key, at...); err != nil {
			return Story{}, err
		}
		if status, err = b.status(id, at...); err != nil {
			return Story{}, err
		}
	}
	if status == gate.Allowed {
		if err := b.runIfStillAllowed(id, at...); err != nil {
			return Story{}, err
		}
	}
	return b.story(id, key, at...)
}

// RunAllowed runs every allowed request of this toolbox, in the order they were asked, at most
// limit at a time (a limit below one is one), and gives their stories.
func (b *Toolbox) RunAllowed(limit int, at ...string) ([]Story, error) {
	before, err := b.open(at...)
	if err != nil {
		return nil, err
	}
	var ids []string
	for _, q := range before {
		if q.Status == gate.Allowed {
			ids = append(ids, q.ID)
		}
	}
	if limit < 1 {
		limit = 1
	}
	var wg sync.WaitGroup
	var mu sync.Mutex
	var first error
	slots := make(chan struct{}, limit)
	for _, id := range ids {
		wg.Add(1)
		slots <- struct{}{}
		go func(id string) {
			defer wg.Done()
			defer func() { <-slots }()
			// a tool whose OnlyIf says no is left allowed, for later
			if err := b.runIfStillAllowed(id, at...); err != nil && !strings.Contains(err.Error(), "is refused now") {
				mu.Lock()
				if first == nil {
					first = err
				}
				mu.Unlock()
			}
		}(id)
	}
	wg.Wait()
	if first != nil {
		return nil, first
	}
	out := make([]Story, 0, len(ids))
	for _, id := range ids {
		s, err := b.story(id, "", at...)
		if err != nil {
			return nil, err
		}
		out = append(out, s)
	}
	return out, nil
}

// History gives every call of this toolbox, oldest first. On a log in several files every file
// is read: this is the whole history.
func (b *Toolbox) History() ([]Story, error) {
	all, err := History(b.path, b.rules, b.who)
	out := make([]Story, 0, len(all))
	for _, s := range all {
		if _, mine := b.tools[s.Tool]; mine {
			out = append(out, s)
		}
	}
	return out, err
}

// Retry asks once more after a real failure: when the newest call with key failed and its tool is
// repeatable, it files one new request under the same key, with the same tool and args, and gives
// its story; the next Call with the key runs it. Refused when there is no such call, the tool is not
// repeatable (a failure is final), or the newest call did not fail. Added 29 Nov 2026.
func (b *Toolbox) Retry(key string, at ...string) (Story, error) {
	mine, err := b.keyedCalls(key)
	if err != nil {
		return Story{}, err
	}
	if len(mine) == 0 {
		return Story{}, fmt.Errorf("toolbox: no call of this toolbox has the key %q", key)
	}
	tool, _ := mine[len(mine)-1].data["tool"].(string)
	if !b.tools[tool].Repeatable {
		return Story{}, fmt.Errorf("toolbox: tool %q is not repeatable: its failure is final", tool)
	}
	id, past := "", keeper.NewPast(b.path)
	_, err = keeper.UpdateWith(b.path, b.rules, func(log []chain.Link) ([]chain.Link, error) {
		calls, err := withKey(b.path, log, b.who, key, past)
		if err != nil {
			return nil, err
		}
		if len(calls) == 0 {
			return nil, fmt.Errorf("toolbox: no call of this toolbox has the key %q", key)
		}
		newest := calls[len(calls)-1]
		status, err := standing(b.rules, log, newest.id, past, at...)
		if err != nil {
			return nil, err
		}
		if status != gate.Failed {
			return nil, fmt.Errorf("toolbox: the newest call with the key %q is %s, not failed", key, status)
		}
		next, err := b.request(log, tool, keeper.Now(log, at...), newest.data)
		if err != nil {
			return nil, err
		}
		id = chain.Head(next)
		return next, nil
	})
	if err != nil {
		return Story{}, err
	}
	return b.story(id, "", at...)
}

// StoryOf gives one call's story, without asking or running anything: by its key (the newest
// request with that key), else by its request id or the start of one. Refused when there is none.
func (b *Toolbox) StoryOf(keyOrID string) (Story, error) {
	keyed, err := b.keyedCalls(keyOrID)
	if err != nil {
		return Story{}, err
	}
	if len(keyed) > 0 {
		return b.story(keyed[len(keyed)-1].id, keyOrID)
	}
	all, err := b.History()
	if err != nil {
		return Story{}, err
	}
	var found []Story
	for _, s := range all {
		if keyOrID != "" && strings.HasPrefix(s.ID, keyOrID) {
			found = append(found, s)
		}
	}
	if len(found) != 1 {
		how := "no"
		if len(found) > 1 {
			how = "more than one"
		}
		return Story{}, fmt.Errorf("toolbox: %s call of this toolbox has the key or id %q", how, keyOrID)
	}
	return found[0], nil
}

// Stuck gives the calls left started with no outcome: the process died while the tool ran. They
// are not run again; a person finds out what happened and calls the keeper's Resolve.
func (b *Toolbox) Stuck() ([]Story, error) {
	open, err := b.open()
	if err != nil {
		return nil, err
	}
	var out []Story
	for _, q := range open {
		// A call a live process on this machine is running right now is busy, not stuck (keeper.Running).
		if live := keeper.Running(b.path, q.ID); q.Status == gate.Started && (live == nil || !*live) {
			s, err := b.story(q.ID, "")
			if err != nil {
				return nil, err
			}
			out = append(out, s)
		}
	}
	return out, nil
}

// History gives the story of every tool call in the log, oldest first, or of one asker's calls
// when who is not empty. For whoever reads the log without holding the tools. On a log in
// several files every file is read.
func History(path string, rules gate.Rules, who string) ([]Story, error) {
	files, err := keeper.Parts(path)
	if err != nil {
		return nil, err
	}
	return stories(rules, files, who)
}

// tell adds to the stories what the records of one file say of them.
func tell(out []Story, index map[string]int, log []chain.Link) {
	for _, link := range log {
		entry, _ := link.Entry.(map[string]any)
		detail, _ := entry["detail"].(map[string]any)
		ref, _ := detail["ref"].(string)
		i, known := index[ref]
		if !known {
			continue
		}
		s := &out[i]
		when, _ := entry["when"].(string)
		switch detail["kind"] {
		case "denial":
			s.DeniedBy, _ = entry["who"].(string)
		case "start":
			s.StartedAt = when
		case "done":
			s.EndedAt, s.Result = when, detail["result"]
			if r, isMap := s.Result.(map[string]any); isMap && len(r) == 2 {
				if by, has := r["resolved_by"].(string); has {
					if _, found := r["found"]; found {
						s.ResolvedBy = by
					}
				}
			}
		case "failure":
			s.EndedAt = when
			s.Reason, _ = detail["reason"].(string)
			if rest, isResolved := strings.CutPrefix(s.Reason, "resolved by "); isResolved {
				if by, _, has := strings.Cut(rest, ": "); has {
					s.ResolvedBy = by
				}
			}
		}
	}
}

// Timeline gives everything that happened, in the order it was written: tool calls and the moves of
// kept machines on one list, the same items as the Python and TypeScript toolboxes give for the same
// log (fixture-timeline.json). Each item has when, who, kind and id, and by kind: asked (tool, key,
// rule), approved, denied, checked (passed), started, done (result), failed (reason), resolved (done
// or failed), moved (machine, event, state), request (what, rule). Added 29 Nov 2026.
func Timeline(path string, rules gate.Rules) ([]map[string]any, error) {
	files, err := keeper.Parts(path) // every file; a carry record tells nothing
	if err != nil {
		return nil, err
	}
	var log []chain.Link
	for _, part := range files {
		log = append(log, part...)
	}
	type call struct{ tool, key any }
	type move struct{ machine, event any }
	calls, moves := map[string]call{}, map[string]move{}
	out := []map[string]any{}
	for _, link := range log {
		e, _ := link.Entry.(map[string]any)
		d, _ := e["detail"].(map[string]any)
		if d == nil {
			continue
		}
		kind, _ := d["kind"].(string)
		if kind == "request" {
			data, _ := d["data"].(map[string]any)
			if tool, ok := data["tool"].(string); ok {
				calls[link.Seal] = call{tool, data["key"]}
				out = append(out, map[string]any{"when": e["when"], "who": e["who"], "kind": "asked", "id": link.Seal, "tool": tool, "key": data["key"], "rule": e["rule"]})
			} else if machine, ok := data["machine"].(string); ok {
				moves[link.Seal] = move{machine, data["event"]}
			} else {
				out = append(out, map[string]any{"when": e["when"], "who": e["who"], "kind": "request", "id": link.Seal, "what": e["what"], "rule": e["rule"]})
			}
			continue
		}
		ref, _ := d["ref"].(string)
		if mv, ok := moves[ref]; ok {
			if kind == "done" {
				result, _ := d["result"].(map[string]any)
				out = append(out, map[string]any{"when": e["when"], "who": e["who"], "kind": "moved", "id": ref, "machine": mv.machine, "event": mv.event, "state": result["state"]})
			}
			continue
		}
		item := map[string]any{"when": e["when"], "who": e["who"], "id": ref}
		if c, ok := calls[ref]; ok {
			item["tool"], item["key"] = c.tool, c.key
		}
		switch kind {
		case "approval":
			item["kind"] = "approved"
		case "denial":
			item["kind"] = "denied"
		case "check":
			item["kind"], item["passed"] = "checked", d["passed"]
		case "start":
			item["kind"] = "started"
		case "done":
			result, _ := d["result"].(map[string]any)
			if _, by := result["resolved_by"]; by && len(result) == 2 {
				if found, ok := result["found"]; ok {
					item["kind"], item["done"] = "resolved", found
					break
				}
			}
			item["kind"], item["result"] = "done", d["result"]
		case "failure":
			reason, _ := d["reason"].(string)
			if i := strings.Index(reason, ": "); strings.HasPrefix(reason, "resolved by ") && i >= 0 {
				item["kind"], item["failed"] = "resolved", reason[i+2:]
			} else {
				item["kind"], item["reason"] = "failed", reason
			}
		default:
			continue
		}
		out = append(out, item)
	}
	return out, nil
}
