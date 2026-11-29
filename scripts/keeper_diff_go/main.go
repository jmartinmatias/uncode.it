// The Go keeper on the cases of scripts/keeper_diff.py: reads them as JSON, writes the answers as JSON.
// A death is what it leaves in the log: the start written and nothing after it (a panic would be recorded as a failure).
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

type input struct {
	Work  string `json:"work"`
	Rules map[string]struct {
		Approval  bool     `json:"approval"`
		Approvers []string `json:"approvers"`
	} `json:"rules"`
	Cases []struct {
		Start  string   `json:"start"`
		Events []string `json:"events"`
	} `json:"cases"`
}

func main() {
	var in input
	if err := json.NewDecoder(os.Stdin).Decode(&in); err != nil {
		panic(err)
	}
	rules := gate.Rules{}
	for name, r := range in.Rules {
		rules[name] = gate.Rule{Approval: r.Approval, Approvers: r.Approvers}
	}
	answers := make([][]string, len(in.Cases))
	for n, c := range in.Cases {
		path := filepath.Join(in.Work, fmt.Sprintf("go-%d.json", n))
		if err := keeper.Init(path); err != nil {
			panic(err)
		}
		rule := "free"
		if c.Start == "waiting" {
			rule = "money"
		}
		id, err := keeper.Request(path, rules, "agent:a", "act", rule, nil)
		if err != nil {
			panic(err)
		}
		out := []string{}
		for _, e := range c.Events {
			made := 0
			switch {
			case e == "r+":
				keeper.Resolve(path, rules, id, "person:ops", "it is there", "")
			case e == "r-":
				keeper.Resolve(path, rules, id, "person:ops", nil, "it is not")
			case e[0] == 'x':
				if q, _ := keeper.Find(path, rules, id); q.Status == gate.Allowed {
					keeper.Update(path, func(log []chain.Link) ([]chain.Link, error) { return gate.Start(rules, log, id, keeper.Now(log)) })
				}
			default:
				parts := strings.SplitN(e[1:], ":", 2)
				limit, _ := strconv.Atoi(parts[0])
				outs := parts[1]
				keeper.ActWith(path, rules, id, func(gate.RequestInfo) (any, error) {
					made++
					if made > len(outs) || outs[made-1] != '+' {
						return nil, errors.New("attempt failed")
					}
					return made, nil
				}, keeper.Tries{Attempts: limit})
			}
			q, err := keeper.Find(path, rules, id)
			if err != nil {
				panic(err)
			}
			tried := strconv.Itoa(made)
			if e[0] == 'x' {
				tried = "?"
			}
			out = append(out, q.Status+"/"+tried)
		}
		answers[n] = out
	}
	json.NewEncoder(os.Stdout).Encode(answers)
}
