// The Go toolbox on the cases of scripts/toolbox_diff.py: reads them as JSON, writes the answers as JSON.
// A death: the call runs in its own goroutine, and the tool ends that goroutine with runtime.Goexit, so
// nothing after the start is written, as when a process dies.
//
// A case with a "limit" is run on a log that goes on in a new file after that many records, with
// another asker's finished call written before every event (the first of them under the same key).
// Its row ends with "|ok/<roll-overs>" when the log checks out and the carry record of the newest
// file names, under the asker and the key, exactly the calls of that key that ended in the files
// before it, each with a file that holds the record that ended it; "|BAD/..." otherwise.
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

func ended(status string) bool {
	return status == gate.Done || status == gate.Failed || status == gate.Denied
}

// keysHold: see the top of this file.
func keysHold(path string, rules gate.Rules, told []toolbox.Story) bool {
	parts, err := keeper.Parts(path)
	if err != nil {
		return false
	}
	newest := parts[len(parts)-1]
	here := map[string]bool{}
	rows, err := gate.Requests(rules, newest)
	if err != nil {
		return false
	}
	for _, q := range rows {
		if ended(q.Status) {
			here[q.ID] = true
		}
	}
	want := map[string]bool{}
	for _, s := range told {
		if ended(s.Status) && !here[s.ID] {
			want[s.ID] = true
		}
	}
	var named []any
	if carry := gate.Carried(newest); carry != nil {
		keys, _ := carry["keys"].(map[string]any)
		by, _ := keys["agent:a"].(map[string]any)
		named, _ = by["k"].([]any)
	}
	if len(named) != len(want) {
		return false
	}
	for _, item := range named {
		pair, _ := item.([]any)
		if len(pair) != 2 {
			return false
		}
		id, _ := pair[0].(string)
		number, _ := pair[1].(float64)
		if !want[id] || int(number) < 1 || int(number) > len(parts)-1 {
			return false
		}
		rows, err := gate.Requests(rules, parts[int(number)-1]) // the file named holds the record that ended the call
		if err != nil {
			return false
		}
		found := false
		for _, q := range rows {
			found = found || (q.ID == id && ended(q.Status))
		}
		if !found {
			return false
		}
	}
	return true
}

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
			Limit  int      `json:"limit"`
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
		rolled := c.Limit > 0
		path := filepath.Join(in.Work, fmt.Sprintf("go-%d.json", n))
		var err error
		if rolled {
			path = filepath.Join(in.Work, fmt.Sprintf("go-roll-%d.json", n))
			err = keeper.Init(path, c.Limit)
		} else {
			err = keeper.Init(path)
		}
		if err != nil {
			panic(err)
		}
		for at, e := range c.Events {
			made := 0
			if rolled { // another asker's finished call: three more records, the first under the same key
				other, err := toolbox.New(path, rules, "agent:b", map[string]toolbox.Tool{"t": {Fn: func(a any) (any, error) { return a, nil }, Rule: "free"}})
				if err != nil {
					panic(err)
				}
				key := "k"
				if at > 0 {
					key = fmt.Sprintf("f%d", at)
				}
				if _, err := other.Call("t", at, key); err != nil {
					panic(err)
				}
			}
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
		if rolled {
			good := "BAD"
			if keeper.Audit(path, rules).Ok && keysHold(path, rules, keyed(path)) {
				good = "ok"
			}
			files := 1
			if parts, err := keeper.Parts(path); err == nil {
				files = len(parts)
			}
			answers[n] = append(answers[n], fmt.Sprintf("|%s/%d", good, files-1))
		}
	}
	json.NewEncoder(os.Stdout).Encode(answers)
}
