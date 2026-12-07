package keptmachine

// A log in several files (7 Dec 2026; specs/level-5/kept-machine/SPEC.md, "A log in several
// files"; the rules are proved in Lean on a model, `kept_roll_*` in proofs/lean/Uncode/Level5.lean,
// and this code is tested against them). A keeper's log may go on in a new file. The newest file
// starts with a carry record, and a step of a machine is a finished request, of which the carry
// record holds no result. It holds instead, for each asker and machine, the id of its last step,
// the number of the file that step was done in and how many steps there are; and under each asker
// and key the finished requests asked with it, each with the file it ended in. So a machine is
// read from the newest file, and from at most the one older file the carry record names: for
// where it is, that of its last step; for an event under a key, that of the step recorded under
// the key.

import (
	"fmt"
	"os"
	"path/filepath"
	"sync"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

// loadFile reads one file of a log. Every read this package makes of a file goes through it (the
// keeper's own reads, inside its Update, do not), so a test can count them.
var loadFile = keeper.LoadRolled

// name is a machine: who owns it and what it is called.
type name struct{ who, machine string }

// step is one step of a machine as a file holds it.
type step struct {
	of name
	ev Event
}

// The id of a finished request -> the step it is, or nil when it is no step of a machine. A
// finished request does not change, so it is read once for each process.
var (
	seenSteps = map[string]*step{}
	seenMu    sync.Mutex
)

type keyOf struct {
	of  name
	key string
}

type sent struct {
	event   string
	payload any
}

// fileSteps is what the records of one file say of kept machines. A step counts in the file it
// was done in.
type fileSteps struct {
	last  map[name]Event  // the last step of each machine done here
	count map[name]int    // how many steps of each machine were done here
	keys  map[keyOf]sent  // the first step done here under each key
	done  map[string]step // every step done here, by request id
}

func realPath(path string) string {
	if fi, err := os.Lstat(path); err == nil && fi.Mode()&os.ModeSymlink != 0 {
		if r, err := filepath.EvalSymlinks(path); err == nil {
			return r
		}
	}
	return path
}

func exists(file string) bool {
	_, err := os.Lstat(file)
	return err == nil
}

func number(x any) int {
	switch n := x.(type) {
	case float64:
		return int(n)
	case int:
		return n
	}
	return 0
}

func short(id string) string {
	if len(id) > 12 {
		return id[:12]
	}
	return id
}

// eventOf is one step as the log holds it: what was asked, and the state and context it led to.
func eventOf(id string, data map[string]any, when string, result any) (Event, error) {
	e := Event{ID: id, Payload: data["payload"], When: when, N: number(data["n"])}
	e.Event, _ = data["event"].(string)
	e.Key, _ = data["key"].(string)
	snap, _ := result.(map[string]any)
	e.State, _ = snap["state"].(string)
	context, _ := snap["context"].(map[string]any)
	var err error
	e.Context, err = plain(context)
	return e, err
}

// stepsOf reads the steps of one file. They are taken in the order the gate gives the requests of
// a file: those carried into it first, then those asked in it.
func stepsOf(links []chain.Link) (fileSteps, error) {
	type asked struct {
		id   string
		of   name
		data map[string]any
		when string
	}
	var order []asked
	known := map[string]bool{}
	note := func(id string, who, data any, when any) {
		d, isMap := data.(map[string]any)
		machine, isText := d["machine"].(string)
		if !isMap || !isText {
			return
		}
		w, _ := who.(string)
		at, _ := when.(string)
		order, known[id] = append(order, asked{id, name{w, machine}, d, at}), true
	}
	if before := gate.Carried(links); before != nil {
		rows, _ := before["open"].([]any)
		for _, item := range rows {
			row, _ := item.(map[string]any)
			id, _ := row["id"].(string)
			note(id, row["who"], row["data"], row["when"])
		}
	}
	done := map[string]any{}
	finished := map[string]bool{}
	for _, link := range links {
		entry, _ := link.Entry.(map[string]any)
		detail, _ := entry["detail"].(map[string]any)
		switch detail["kind"] {
		case "request":
			note(link.Seal, entry["who"], detail["data"], entry["when"])
		case "done":
			if ref, _ := detail["ref"].(string); known[ref] {
				done[ref], finished[ref] = detail["result"], true
			}
		}
	}
	out := fileSteps{last: map[name]Event{}, count: map[name]int{}, keys: map[keyOf]sent{}, done: map[string]step{}}
	for _, a := range order {
		if !finished[a.id] {
			continue
		}
		e, err := eventOf(a.id, a.data, a.when, done[a.id])
		if err != nil {
			return out, err
		}
		out.count[a.of]++
		if key, isText := a.data["key"].(string); isText {
			if _, has := out.keys[keyOf{a.of, key}]; !has {
				out.keys[keyOf{a.of, key}] = sent{e.Event, e.Payload}
			}
		}
		out.last[a.of] = e
		out.done[a.id] = step{a.of, e}
	}
	return out, nil
}

// olderFile is the older file with this number. When the stamp it must end at is known (the file
// after it names it), it is checked. While a roll-over is under way (inside the keeper's update,
// or after a kill half way through one) the file before the new one still stands at the name of
// the log, and `<log>.<number>` is not there yet or holds an earlier length: then the file at the
// name of the log is the one.
func olderFile(real string, n int, stamp any) ([]chain.Link, error) {
	file := fmt.Sprintf("%s.%d", real, n)
	candidates := []string{file}
	if stamp != nil {
		candidates = append(candidates, real)
	}
	for _, f := range candidates {
		if !exists(f) {
			continue
		}
		part, err := loadFile(f)
		if err != nil {
			if f == file && stamp != nil {
				continue
			}
			return nil, err
		}
		if stamp == nil || chain.Head(part) == stamp {
			earlier := 0
			if before := gate.Carried(part); before != nil {
				earlier = number(before["file"])
			}
			if earlier != n-1 {
				return nil, fmt.Errorf("keeper: %s is not file %d of the log", f, n)
			}
			return part, nil
		}
	}
	if !exists(file) {
		return nil, fmt.Errorf("keeper: %s is missing: the log goes on from it", file)
	}
	return nil, fmt.Errorf("keeper: %s does not end at the stamp the file after it names: it was changed, cut or replaced", file)
}

// seen is the step a finished request is, or nil when it is no step of a machine: read from the
// older file the carry record of log says it ended in. What it gives is the caller's own copy.
func seen(path string, log []chain.Link, id string, n int) (*step, error) {
	seenMu.Lock()
	found, known := seenSteps[id]
	seenMu.Unlock()
	if !known {
		before := gate.Carried(log)
		var stamp any
		if before != nil && number(before["file"]) == n {
			stamp = before["from"]
		}
		part, err := olderFile(realPath(path), n, stamp)
		if err != nil {
			return nil, err
		}
		steps, err := stepsOf(part)
		if err != nil {
			return nil, err
		}
		if s, has := steps.done[id]; has {
			found = &s
		}
		seenMu.Lock()
		seenSteps[id] = found
		seenMu.Unlock()
	}
	if found == nil {
		return nil, nil
	}
	own := *found
	context, err := plain(own.ev.Context)
	if err != nil {
		return nil, err
	}
	own.ev.Context = context
	return &own, nil
}

// carried is what the carry record of the newest file holds of this machine: the id of its last
// step, the file that step is in and how many steps there are. false when it names none.
func (m *Machine) carried(log []chain.Link) (last string, file, steps int, has bool) {
	before := gate.Carried(log)
	if before == nil {
		return "", 0, 0, false
	}
	machines, _ := before["machines"].(map[string]any)
	by, _ := machines[m.who].(map[string]any)
	held, isMap := by[m.name].(map[string]any)
	if !isMap {
		return "", 0, 0, false
	}
	last, _ = held["last"].(string)
	return last, number(held["file"]), number(held["steps"]), true
}

// last is the last recorded event of this machine, or nil: the last step done in the newest file
// log, or else the one the carry record names, read from the one older file it is in.
func (m *Machine) last(log []chain.Link, steps fileSteps) (*Event, error) {
	if _, err := gate.Requests(m.rules, log); err != nil { // the file must check out before anything is read from it
		return nil, err
	}
	me := name{m.who, m.name}
	if e, has := steps.last[me]; has {
		return &e, nil
	}
	id, file, _, has := m.carried(log)
	if !has {
		return nil, nil
	}
	s, err := seen(m.path, log, id, file)
	if err != nil {
		return nil, err
	}
	if s == nil || s.of != me {
		return nil, fmt.Errorf("keeper: %s.%d does not hold the step %s the carry record names as the last of a machine", realPath(m.path), file, short(id))
	}
	return &s.ev, nil
}

// under is the first event of this machine recorded under the key, or nil: from the older files
// the carry record names under the key, one for each request it names, and then from the newest
// file. A request of that key that is a tool call, or a step of another machine of the same
// asker, is read and passed over.
func (m *Machine) under(log []chain.Link, steps fileSteps, key string) (*sent, error) {
	me := name{m.who, m.name}
	if before := gate.Carried(log); before != nil {
		keys, _ := before["keys"].(map[string]any)
		by, _ := keys[m.who].(map[string]any)
		pairs, _ := by[key].([]any)
		for _, item := range pairs {
			pair, _ := item.([]any)
			if len(pair) != 2 {
				continue
			}
			id, _ := pair[0].(string)
			s, err := seen(m.path, log, id, number(pair[1]))
			if err != nil {
				return nil, err
			}
			if s != nil && s.of == me {
				return &sent{s.ev.Event, s.ev.Payload}, nil
			}
		}
	}
	if was, has := steps.keys[keyOf{me, key}]; has {
		return &was, nil
	}
	return nil, nil
}

// records gives this machine's recorded events, oldest first, from the requests of every file of
// the log. A request carried on is told again by each file, as it stood at that file's end.
func (m *Machine) records(files [][]chain.Link) ([]Event, error) {
	var order []string
	rows := map[string]gate.RequestInfo{}
	results := map[string]any{}
	for _, log := range files {
		requests, err := gate.Requests(m.rules, log)
		if err != nil {
			return nil, err
		}
		for _, q := range requests {
			if _, told := rows[q.ID]; !told {
				order = append(order, q.ID)
			}
			rows[q.ID] = q
		}
		for _, link := range log {
			entry, _ := link.Entry.(map[string]any)
			detail, _ := entry["detail"].(map[string]any)
			if detail["kind"] == "done" {
				ref, _ := detail["ref"].(string)
				results[ref] = detail["result"]
			}
		}
	}
	var out []Event
	for _, id := range order {
		q := rows[id]
		d, isMap := q.Data.(map[string]any)
		if !isMap || q.Who != m.who || d["machine"] != m.name || q.Status != gate.Done {
			continue
		}
		e, err := eventOf(q.ID, d, q.When, results[q.ID])
		if err != nil {
			return nil, err
		}
		out = append(out, e)
	}
	return out, nil
}
