// The Go gate on the cases of scripts/gate_diff.py: reads them as JSON, writes the answers as JSON.
// Each event is added to the log as a raw record and kept only if the gate's own audit accepts the log,
// so every event, even one the public calls cannot make (a start by someone else), goes through the gate's step.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

type rule struct {
	Approval  bool     `json:"approval"`
	Needs     int      `json:"needs"`
	Approvers []string `json:"approvers"`
	Check     bool     `json:"check"`
	Checkers  []string `json:"checkers"`
	// with keys (13 Dec 2026)
	Keys   map[string]string `json:"keys"`
	Askers map[string]string `json:"askers"`
}

type kase struct {
	Rules  map[string]rule `json:"rules"`
	Events []string        `json:"events"`
	Sig    *string         `json:"sig"`  // the request's signature, in a case with keys
	Sigs   []*string       `json:"sigs"` // one per event, null for none
}

func when(i int) string { return fmt.Sprintf("2026-11-28T10:%02d:%02dZ", i/60, i%60) }

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	words := map[byte]string{'a': "approve", 'd': "deny", 'c': "check", 's': "start", 'o': "done", 'f': "fail"}
	kinds := map[byte]string{'a': "approval", 'd': "denial", 'c': "check", 's': "start", 'o': "done", 'f': "failure"}
	answers := make([][]string, len(cases))
	for n, c := range cases {
		rules := gate.Rules{}
		for name, r := range c.Rules {
			rules[name] = gate.Rule{Approval: r.Approval, Needs: r.Needs, Approvers: r.Approvers, Check: r.Check, Checkers: r.Checkers, Keys: r.Keys, Askers: r.Askers}
		}
		sig := []string{}
		if c.Sig != nil {
			sig = append(sig, *c.Sig)
		}
		log, err := gate.Request(rules, nil, "p0", "act", "r", when(0), nil, sig...)
		if err != nil {
			panic(err)
		}
		id := chain.Head(log)
		out := []string{}
		for i, e := range c.Events {
			detail := map[string]any{"kind": kinds[e[0]], "ref": id}
			if e[0] == 'c' {
				detail["passed"], detail["evidence"] = strings.HasSuffix(e, "+"), nil
			}
			if i < len(c.Sigs) && c.Sigs[i] != nil {
				detail["sig"] = *c.Sigs[i]
			}
			actor, end, ends := strings.Cut(strings.TrimRight(e[1:], "+-"), "@")
			if ends {
				at, _ := strconv.Atoi(end)
				detail["until"] = when(at)
			}
			r, err := record.Make("p"+actor, words[e[0]], "r", when(i+1), detail)
			var next []chain.Link
			if err == nil {
				next, err = record.Add(log, r)
			}
			if err != nil || !gate.Audit(rules, next).Ok {
				out = append(out, "n")
				continue
			}
			log = next
			status, _ := gate.Status(rules, log, id)
			out = append(out, "y:"+status)
		}
		// how it stands a second after the last event
		rows, err := gate.RequestsAt(rules, log, when(len(c.Events)+1))
		if err != nil {
			panic(err)
		}
		given := []string{}
		for i, who := range rows[0].Approvals {
			who = strings.TrimPrefix(who, "p")
			if rows[0].Until != nil && rows[0].Until[i] != "" {
				var minute, second int
				fmt.Sscanf(rows[0].Until[i], "2026-11-28T10:%d:%dZ", &minute, &second)
				who += fmt.Sprintf("@%d", minute*60+second)
			}
			given = append(given, who)
		}
		answers[n] = append(out, "="+string(rows[0].Status)+":"+strings.Join(given, ","))
	}
	json.NewEncoder(os.Stdout).Encode(answers)
}
