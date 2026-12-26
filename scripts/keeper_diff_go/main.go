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
	Roll []struct {
		Limit int      `json:"limit"`
		Recs  []string `json:"recs"`
	} `json:"roll"`
}

// roll runs the cases of a log in several files (7 Dec 2026): after every record what the keeper
// answered, in its own words ("ok" when written), a tab, the number of the file before the newest
// and how many records the newest holds; then "|" and where every request stands at the end, read
// from all the files.
func roll(in input) [][]string {
	rules := gate.Rules{"free": {}, "one": {Approval: true}, "two": {Approval: true, Needs: 2}}
	rule := []string{"free", "one", "two"}
	answers := make([][]string, len(in.Roll))
	for n, c := range in.Roll {
		path := filepath.Join(in.Work, fmt.Sprintf("go-roll-%d.json", n))
		if err := keeper.Init(path, c.Limit); err != nil {
			panic(err)
		}
		ids, out, past := []string{}, []string{}, keeper.NewPast(path)
		for step, rec := range c.Recs {
			fields := []int{}
			for _, f := range strings.Split(rec[1:], ":") {
				v, _ := strconv.Atoi(f)
				fields = append(fields, v)
			}
			at := fmt.Sprintf("2026-12-07T%02d:%02d:%02dZ", 10+step/3600, step/60%60, step%60)
			id := strings.Repeat("f", 64)
			if rec[0] != 'a' && fields[0] < len(ids) {
				id = ids[fields[0]]
			}
			var err error
			switch rec[0] {
			case 'a':
				var made string
				data := map[string]any{"key": fmt.Sprintf("k%d", fields[0]%3), "machine": "m"}
				if made, err = keeper.Request(path, rules, fmt.Sprintf("x%d", fields[1]), fmt.Sprintf("request %d", fields[0]), rule[fields[2]], data, at); err == nil {
					ids = append(ids, made)
				}
			case 'p':
				_, err = keeper.Answer(path, rules, "approve", id, fmt.Sprintf("x%d", fields[1]), "", at)
			case 'n':
				_, err = keeper.Answer(path, rules, "deny", id, fmt.Sprintf("x%d", fields[1]), "", at)
			default:
				_, err = keeper.UpdateWith(path, rules, func(log []chain.Link) ([]chain.Link, error) {
					// a request that ended in an older file is judged by the carry record that names it, as in the keeper's own Act and Resolve
					if older, err := past.StartsWith(log, id); err != nil {
						return nil, err
					} else if len(older) > 0 {
						log = []chain.Link{older[0].By}
					}
					switch rec[0] {
					case 's':
						return gate.Start(rules, log, id, at)
					case 'd':
						return gate.Finish(rules, log, id, at)
					}
					return gate.Fail(rules, log, id, at, "it failed")
				})
			}
			said := "ok"
			if err != nil {
				said = err.Error()
			}
			newest, err := keeper.LoadRolled(path)
			if err != nil {
				panic(err)
			}
			file := 0
			if carry := gate.Carried(newest); carry != nil {
				file = int(carry["file"].(float64))
			}
			out = append(out, fmt.Sprintf("%s\t%d/%d", said, file, len(newest)))
		}
		ends := map[string]string{}
		reqs, err := keeper.Requests(path, rules)
		for _, q := range reqs {
			ends[q.ID] = q.Status
		}
		if err != nil || !keeper.Audit(path, rules).Ok || len(ends) != len(ids) {
			out = append(out, "the files do not check out")
		}
		out = append(out, "|")
		for _, id := range ids {
			if status, held := ends[id]; held {
				out = append(out, status)
			} else {
				out = append(out, "none")
			}
		}
		// what the walk back finds: each request asked with a key and the file it ended in, each machine
		newest, err := keeper.LoadRolled(path)
		if err != nil {
			panic(err)
		}
		at := map[string]int{}
		for i, id := range ids {
			at[id] = i
		}
		whos := []string{"x1", "x2", "x3"}
		named, asker := map[string]int{}, map[string]string{}
		for _, who := range whos {
			for _, key := range []string{"k0", "k1", "k2"} {
				found, err := past.Keyed(newest, who, key)
				if err != nil {
					panic(err)
				}
				for _, e := range found {
					i, asked := at[e.ID]
					where, err := past.Where(newest, e.ID)
					if _, twice := named[e.ID]; twice || !asked || key != fmt.Sprintf("k%d", i%3) || err != nil || where != e.File {
						out = append(out, "a wrong key")
					}
					named[e.ID], asker[e.ID] = e.File, who
				}
			}
		}
		out = append(out, "|")
		for i, id := range ids {
			if file, held := named[id]; held {
				out = append(out, fmt.Sprintf("%d:%d", i, file))
			}
		}
		out = append(out, "|")
		for _, who := range whos {
			last, err := past.LastStep(newest, who, "m")
			if err != nil {
				panic(err)
			}
			if last.File == 0 {
				continue
			}
			steps, err := past.Steps(newest, who, "m")
			if err != nil || asker[last.ID] != who || named[last.ID] != last.File || ends[last.ID] != "done" {
				out = append(out, "a wrong last step")
			}
			out = append(out, fmt.Sprintf("%s:%d:%d", who[1:], last.File, steps))
		}
		// and what the newest carry record itself names
		out = append(out, "|")
		ended := map[string]bool{}
		rows, _ := gate.Carried(newest)["ended"].([]any)
		for _, item := range rows {
			id, _ := item.(map[string]any)["id"].(string)
			if _, asked := at[id]; !asked || ended[id] {
				out = append(out, "a wrong ended")
			}
			ended[id] = true
		}
		for i, id := range ids {
			if ended[id] {
				out = append(out, strconv.Itoa(i))
			}
		}
		answers[n] = out
	}
	return answers
}

func main() {
	var in input
	if err := json.NewDecoder(os.Stdin).Decode(&in); err != nil {
		panic(err)
	}
	if len(os.Args) > 1 && os.Args[1] == "roll" {
		json.NewEncoder(os.Stdout).Encode(roll(in))
		return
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
