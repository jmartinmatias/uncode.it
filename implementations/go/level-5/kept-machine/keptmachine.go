// Package keptmachine is a state machine that is where it was after a restart
// (specs/level-5/kept-machine/SPEC.md).
//
// A state machine (level 3) whose every accepted event is recorded in a keeper log (level 4),
// with the state and the context it led to. Nothing else holds the machine's state: a new
// process that opens the same log finds the machine where the last one left it. A refused event
// writes nothing. The log is the same file the Python and TypeScript kept-machines write.
//
// States and events are text and the context is a map of plain data. The context is copied
// through JSON whenever the machine is read, so inside a guard or an action a number is always
// a float64, whether it came from the configuration or from the log.
package keptmachine

import (
	"encoding/json"
	"errors"
	"fmt"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	statemachine "github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

// Context is what a kept machine remembers: plain data, written to the log after every accepted event.
type Context = map[string]any

// Config is the machine's table, as the state-machine brick's, over text states and events.
type Config = statemachine.Config[string, string, Context]

// Event is one accepted event as the log holds it.
type Event struct {
	ID      string
	N       int
	Event   string
	Payload any
	Key     string
	When    string
	State   string
	Context Context
}

// Machine is a state machine kept in a keeper log.
type Machine struct {
	path            string
	rules           gate.Rules
	who, name, rule string
	config          Config
}

// New gives the machine named name, owned by who, kept in the keeper log at path. rule names a
// rule that needs no approval; each accepted event is recorded under it.
func New(path string, rules gate.Rules, who, name string, config Config, rule string) (*Machine, error) {
	if who == "" || name == "" {
		return nil, errors.New("kept-machine: who is the owner's name and name is the machine's")
	}
	r, ok := rules[rule]
	if !ok {
		return nil, fmt.Errorf("kept-machine: the rules do not have the rule %q", rule)
	}
	if r.Approval || r.Check {
		return nil, fmt.Errorf("kept-machine: the rule %q waits for a person; a machine's own steps cannot", rule)
	}
	if _, ok := config.States[config.Initial]; !ok {
		return nil, fmt.Errorf("kept-machine: the initial state %q is not defined in states", config.Initial)
	}
	if _, err := plain(config.Context); err != nil {
		return nil, errors.New("kept-machine: the payload and the context must be plain data")
	}
	return &Machine{path: path, rules: rules, who: who, name: name, rule: rule, config: config}, nil
}

// plain copies a context through JSON: a fresh map nobody else holds, with every number a float64.
func plain(c Context) (Context, error) {
	if c == nil {
		return Context{}, nil
	}
	if _, err := hash.Hash(map[string]any(c)); err != nil {
		return nil, err
	}
	data, err := json.Marshal(c)
	if err != nil {
		return nil, err
	}
	out := Context{}
	return out, json.Unmarshal(data, &out)
}

// records gives this machine's recorded events, oldest first.
func (m *Machine) records(log []chain.Link) ([]Event, error) {
	requests, err := gate.Requests(m.rules, log)
	if err != nil {
		return nil, err
	}
	results := map[string]map[string]any{}
	for _, link := range log {
		entry, _ := link.Entry.(map[string]any)
		detail, _ := entry["detail"].(map[string]any)
		if detail["kind"] == "done" {
			ref, _ := detail["ref"].(string)
			results[ref], _ = detail["result"].(map[string]any)
		}
	}
	var out []Event
	for _, q := range requests {
		d, isMap := q.Data.(map[string]any)
		if !isMap || q.Who != m.who || d["machine"] != m.name || q.Status != gate.Done {
			continue
		}
		e := Event{ID: q.ID, Payload: d["payload"], When: q.When}
		e.Event, _ = d["event"].(string)
		e.Key, _ = d["key"].(string)
		if n, isNumber := d["n"].(float64); isNumber {
			e.N = int(n)
		}
		snap := results[q.ID]
		e.State, _ = snap["state"].(string)
		context, _ := snap["context"].(map[string]any)
		if e.Context, err = plain(context); err != nil {
			return nil, err
		}
		out = append(out, e)
	}
	return out, nil
}

// machineAt gives the machine as the log says it is: at the last recorded event, or at the start.
func (m *Machine) machineAt(records []Event) (*statemachine.Machine[string, string, Context], error) {
	config := m.config
	if len(records) == 0 {
		context, err := plain(m.config.Context)
		if err != nil {
			return nil, err
		}
		config.Context = context
		return statemachine.New(config), nil
	}
	last := records[len(records)-1]
	if _, ok := config.States[last.State]; !ok {
		return nil, fmt.Errorf("kept-machine: the log holds a state this table does not have: %q", last.State)
	}
	context, err := plain(last.Context)
	if err != nil {
		return nil, err
	}
	return statemachine.NewFromSnapshot(config, statemachine.Snapshot[string, Context]{State: last.State, Context: context}), nil
}

func (m *Machine) now() (*statemachine.Machine[string, string, Context], error) {
	log, err := keeper.Load(m.path)
	if err != nil {
		return nil, err
	}
	records, err := m.records(log)
	if err != nil {
		return nil, err
	}
	return m.machineAt(records)
}

// State gives the state, read from the log.
// SendOutcome sends the event that matches how a tool call stands: events maps a status of the
// call (done, failed, denied, ...) to an event of this machine. A status with no event sends
// nothing: sent is false. The event is keyed by the call and its status, so the same outcome is
// sent once however often this is called, also after a restart. The payload goes with the
// event as in Send. Otherwise as Send.
func (m *Machine) SendOutcome(id, status string, events map[string]string, payload any, at ...string) (state string, sent bool, refused error, err error) {
	if id == "" || status == "" {
		return "", false, nil, errors.New("kept-machine: an outcome is a call's story: it has an id and a status")
	}
	event, mapped := events[status]
	if !mapped {
		return "", false, nil, nil
	}
	return m.Send(event, payload, "outcome:"+id+":"+status, at...)
}

// OnlyIn gives a check for a toolbox tool's OnlyIf: "" (yes) while the machine is in one of these
// states, otherwise the reason. Read from the log each time it is asked.
func (m *Machine) OnlyIn(states ...string) func() string {
	return func() string {
		now, err := m.State()
		if err != nil {
			return err.Error()
		}
		quoted := make([]string, len(states))
		for i, s := range states {
			if s == now {
				return ""
			}
			quoted[i] = "'" + s + "'"
		}
		return fmt.Sprintf("'%s' is in '%s', not in %s", m.name, now, strings.Join(quoted, " or "))
	}
}

func (m *Machine) State() (string, error) {
	machine, err := m.now()
	if err != nil {
		return "", err
	}
	return machine.State(), nil
}

// Context gives the context, read from the log.
func (m *Machine) Context() (Context, error) {
	machine, err := m.now()
	if err != nil {
		return nil, err
	}
	return machine.Context(), nil
}

// Can says whether the event would be accepted now.
func (m *Machine) Can(event string) (bool, error) {
	machine, err := m.now()
	if err != nil {
		return false, err
	}
	return machine.Can(event), nil
}

// Events gives every accepted event, oldest first.
func (m *Machine) Events() ([]Event, error) {
	log, err := keeper.Load(m.path)
	if err != nil {
		return nil, err
	}
	return m.records(log)
}

// Send sends an event. When it is accepted the new state comes back and the event is recorded in
// the log before Send returns. When the machine refuses it, accepted is false, refused says why,
// and nothing is written. With a key that is not empty, an event already recorded under that key
// is not sent again: accepted is true and the state is the one the machine is in. err is for what
// is wrong with the call or the log, not for a refusal.
func (m *Machine) Send(event string, payload any, key string, at ...string) (state string, accepted bool, refused error, err error) {
	fingerprint, err := hash.Hash(payload)
	if err != nil {
		return "", false, nil, errors.New("kept-machine: the payload and the context must be plain data")
	}
	var keyValue any
	if key != "" {
		keyValue = key
	}
	_, err = keeper.Update(m.path, func(log []chain.Link) ([]chain.Link, error) {
		records, err := m.records(log)
		if err != nil {
			return nil, err
		}
		machine, err := m.machineAt(records)
		if err != nil {
			return nil, err
		}
		if key != "" {
			for _, r := range records {
				if r.Key == key {
					if seen, _ := hash.Hash(r.Payload); r.Event != event || seen != fingerprint {
						return nil, fmt.Errorf("kept-machine: the key %q was already used for a different event", key)
					}
					state, accepted = machine.State(), true
					return log, nil
				}
			}
		}
		next, sendErr := machine.Send(event)
		if sendErr != nil {
			state, refused = machine.State(), sendErr
			return log, nil
		}
		context, err := plain(machine.Context())
		if err != nil {
			return nil, errors.New("kept-machine: the payload and the context must be plain data")
		}
		when := keeper.Now(log, at...)
		data := map[string]any{"machine": m.name, "n": len(records), "event": event, "payload": payload, "key": keyValue}
		out, err := gate.Request(m.rules, log, m.who, "event", m.rule, when, data)
		if err != nil {
			return nil, err
		}
		id := chain.Head(out)
		if out, err = gate.Start(m.rules, out, id, when); err != nil {
			return nil, err
		}
		if out, err = gate.Finish(m.rules, out, id, when, map[string]any{"state": next, "context": map[string]any(context)}); err != nil {
			return nil, err
		}
		state, accepted = next, true
		return out, nil
	})
	return state, accepted, refused, err
}
