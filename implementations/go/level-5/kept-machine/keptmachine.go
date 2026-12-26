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
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/signature"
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
	// secret is the owner's signing key, or "" for none.
	secret string
}

// New gives the machine named name, owned by who, kept in the keeper log at path. rule names a
// rule that needs no approval; each accepted event is recorded under it. secret, when given, is
// the owner's signing key: each event's request is then signed, which a rule that lists askers
// demands (13 Dec 2026).
func New(path string, rules gate.Rules, who, name string, config Config, rule string, secret ...string) (*Machine, error) {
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
	key := ""
	if len(secret) > 0 {
		if _, err := signature.PublicKey(secret[0]); err != nil {
			return nil, errors.New("kept-machine: that is not a signing key")
		}
		key = secret[0]
	}
	if _, ok := config.States[config.Initial]; !ok {
		return nil, fmt.Errorf("kept-machine: the initial state %q is not defined in states", config.Initial)
	}
	if _, err := plain(config.Context); err != nil {
		return nil, errors.New("kept-machine: the payload and the context must be plain data")
	}
	return &Machine{path: path, rules: rules, who: who, name: name, rule: rule, config: config, secret: key}, nil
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

// machineAt gives the machine as the log says it is: at the last recorded event, or at the start.
func (m *Machine) machineAt(last *Event) (*statemachine.Machine[string, string, Context], error) {
	config := m.config
	if last == nil {
		context, err := plain(m.config.Context)
		if err != nil {
			return nil, err
		}
		config.Context = context
		return statemachine.New(config), nil
	}
	if _, ok := config.States[last.State]; !ok {
		return nil, fmt.Errorf("kept-machine: the log holds a state this table does not have: %q", last.State)
	}
	context, err := plain(last.Context)
	if err != nil {
		return nil, err
	}
	return statemachine.NewFromSnapshot(config, statemachine.Snapshot[string, Context]{State: last.State, Context: context}), nil
}

// now is the machine where the log says it is. Of a log in several files the newest is read, and
// the one older file a carry record names for this machine's last step.
func (m *Machine) now() (*statemachine.Machine[string, string, Context], error) {
	log, err := loadFile(m.path)
	if err != nil {
		return nil, err
	}
	steps, err := stepsOf(log)
	if err != nil {
		return nil, err
	}
	last, err := m.last(log, steps, keeper.NewPast(m.path))
	if err != nil {
		return nil, err
	}
	return m.machineAt(last)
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

// Events gives every accepted event, oldest first. On a log in several files every file is read:
// this is the whole history.
func (m *Machine) Events() ([]Event, error) {
	files, err := keeper.Parts(m.path)
	if err != nil {
		return nil, err
	}
	return m.records(files)
}

// Send sends an event. When it is accepted the new state comes back and the event is recorded in
// the log before Send returns. When the machine refuses it, accepted is false, refused says why,
// and nothing is written. With a key that is not empty, an event already recorded under that key
// is not sent again: accepted is true and the state is the one the machine is in. err is for what
// is wrong with the call or the log, not for a refusal.
func (m *Machine) Send(event string, payload any, key string, at ...string) (state string, accepted bool, refused error, err error) {
	if _, err := hash.Hash(payload); err != nil {
		return "", false, nil, errors.New("kept-machine: the payload and the context must be plain data")
	}
	payload, err = keeper.Plain(payload) // as the log will hold it
	if err != nil {
		return "", false, nil, err
	}
	fingerprint, err := hash.Hash(payload)
	if err != nil {
		return "", false, nil, errors.New("kept-machine: the payload and the context must be plain data")
	}
	var keyValue any
	if key != "" {
		keyValue = key
	}
	past := keeper.NewPast(m.path)
	_, err = keeper.UpdateWith(m.path, m.rules, func(log []chain.Link) ([]chain.Link, error) {
		steps, err := stepsOf(log)
		if err != nil {
			return nil, err
		}
		last, err := m.last(log, steps, past)
		if err != nil {
			return nil, err
		}
		machine, err := m.machineAt(last)
		if err != nil {
			return nil, err
		}
		if key != "" {
			was, err := m.under(log, steps, key, past)
			if err != nil {
				return nil, err
			}
			if was != nil {
				if seen, _ := hash.Hash(was.payload); was.event != event || seen != fingerprint {
					return nil, fmt.Errorf("kept-machine: the key %q was already used for a different event", key)
				}
				state, accepted = machine.State(), true
				return log, nil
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
		n, err := past.Steps(log, m.who, m.name) // the steps the files before hold, and those done in this one
		if err != nil {
			return nil, err
		}
		n += steps.count[name{m.who, m.name}]
		data := map[string]any{"machine": m.name, "n": n, "event": event, "payload": payload, "key": keyValue}
		sig, err := keeper.SignRequest(log, m.who, "event", m.rule, when, data, m.secret, m.rules)
		if err != nil {
			return nil, err
		}
		out, err := gate.Request(m.rules, log, m.who, "event", m.rule, when, data, sig...)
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
