// The Go toolbox on the cases of scripts/toolbox_diff.py: reads them as JSON, writes the answers as JSON.
// A death: the call runs in its own goroutine, and the tool ends that goroutine with runtime.Goexit, so
// nothing after the start is written, as when a process dies.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-5/toolbox"
)

func main() {
	var in struct {
		Work  string `json:"work"`
		Rules map[string]struct {
			Approval  bool     `json:"approval"`
			Approvers []string `json:"approvers"`
		} `json:"rules"`
		Cases []struct {
			Rep    bool     `json:"rep"`
			Gated  bool     `json:"gated"`
			Events []string `json:"events"`
		} `json:"cases"`
	}
	if err := json.NewDecoder(os.Stdin).Decode(&in); err != nil {
		panic(err)
	}
	rules := gate.Rules{}
	for name, r := range in.Rules {
		rules[name] = gate.Rule{Approval: r.Approval, Approvers: r.Approvers}
	}
	keyed := func(path string) []toolbox.Story {
		all, err := toolbox.History(path, rules, "agent:a")
		if err != nil {
			panic(err)
		}
		var out []toolbox.Story
		for _, s := range all {
			if s.Key == "k" {
				out = append(out, s)
			}
		}
		return out
	}
	answers := make([][]string, len(in.Cases))
	for n, c := range in.Cases {
		path := filepath.Join(in.Work, fmt.Sprintf("go-%d.json", n))
		if err := keeper.Init(path); err != nil {
			panic(err)
		}
		for _, e := range c.Events {
			made := 0
			stories := keyed(path)
			newest := ""
			if len(stories) > 0 {
				newest = stories[len(stories)-1].ID
			}
			switch {
			case e[0] == 'c' || e[0] == 'k':
				now, dies := e[1] == 'Y', e[0] == 'k'
				parts := strings.SplitN(e[2:], ":", 2)
				limit, _ := strconv.Atoi(parts[0])
				outs := parts[1]
				rule := "free"
				if c.Gated {
					rule = "money"
				}
				box, err := toolbox.New(path, rules, "agent:a", map[string]toolbox.Tool{"t": {
					Fn: func(any) (any, error) {
						made++
						if dies {
							runtime.Goexit() // the process dies while the tool runs
						}
						if made > len(outs) || outs[made-1] != '+' {
							return nil, errors.New("attempt failed")
						}
						return made, nil
					},
					Rule: rule, Attempts: limit, Repeatable: c.Rep,
					OnlyIf: func() string {
						if now {
							return ""
						}
						return "not now"
					}}})
				if err != nil {
					panic(err)
				}
				finished := make(chan struct{})
				go func() { defer close(finished); box.Call("t", nil, "k") }()
				<-finished
			case e == "R":
				rule := "free"
				if c.Gated {
					rule = "money"
				}
				box, err := toolbox.New(path, rules, "agent:a", map[string]toolbox.Tool{"t": {Fn: func(any) (any, error) { return nil, nil }, Rule: rule, Repeatable: c.Rep}})
				if err != nil {
					panic(err)
				}
				box.Retry("k")
			case newest != "" && (e == "a" || e == "d"):
				kind := "approve"
				if e == "d" {
					kind = "deny"
				}
				keeper.Answer(path, rules, kind, newest, "person:ana", "")
			case newest != "" && e == "r+":
				keeper.Resolve(path, rules, newest, "person:ops", "it is there", "")
			case newest != "" && e == "r-":
				keeper.Resolve(path, rules, newest, "person:ops", nil, "it is not")
			}
			var statuses []string
			for _, s := range keyed(path) {
				statuses = append(statuses, s.Status)
			}
			row := strings.Join(statuses, ",")
			if row == "" {
				row = "-"
			}
			tried := strconv.Itoa(made)
			if e[0] == 'k' {
				tried = "?"
			}
			answers[n] = append(answers[n], row+"/"+tried)
		}
	}
	json.NewEncoder(os.Stdout).Encode(answers)
}
