// The Go gate on the cases of scripts/gate_diff.py: reads them as JSON, writes the answers as JSON.
// Each event is added to the log as a raw record and kept only if the gate's own audit accepts the log,
// so every event, even one the public calls cannot make (a start by someone else), goes through the gate's step.
package main

import (
	"encoding/json"
	"fmt"
	"os"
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
}

type kase struct {
	Rules  map[string]rule `json:"rules"`
	Events []string        `json:"events"`
}

func when(i int) string { return fmt.Sprintf("2026-11-28T10:%02d:%02dZ", i/60, i%60) }

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	kinds := map[byte]string{'a': "approval", 'd': "denial", 'c': "check", 's': "start", 'o': "done", 'f': "failure"}
	answers := make([][]string, len(cases))
	for n, c := range cases {
		rules := gate.Rules{}
		for name, r := range c.Rules {
			rules[name] = gate.Rule{Approval: r.Approval, Needs: r.Needs, Approvers: r.Approvers, Check: r.Check, Checkers: r.Checkers}
		}
		log, err := gate.Request(rules, nil, "p0", "act", "r", when(0), nil)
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
			actor := strings.TrimRight(e[1:], "+-")
			r, err := record.Make("p"+actor, e[:1], "r", when(i+1), detail)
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
		answers[n] = out
	}
	json.NewEncoder(os.Stdout).Encode(answers)
}
