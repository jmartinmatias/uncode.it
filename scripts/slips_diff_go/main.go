// The Go keeper's slips on the cases of scripts/slips_diff.py: reads them as JSON, writes the logs as JSON.
// `slips-go op <log> <inbox> <step>` does one step, for the mixed run.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strconv"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

const at = "2026-11-29T10:00:00Z"

var rules = gate.Rules{"free": {}}

func submit(inbox string, k int) string {
	id, err := keeper.Submit(inbox, fmt.Sprintf("agent:%d", k), fmt.Sprintf("job %d", k), "free", map[string]any{"k": k}, at)
	if err != nil {
		panic(err)
	}
	return id
}

func step(path, inbox, op string) {
	if op == "i" {
		if _, err := keeper.Ingest(path, rules, inbox, nil); err != nil {
			panic(err)
		}
		return
	}
	k, _ := strconv.Atoi(op[1:])
	submit(inbox, k)
}

func slipsIn(path string) []string {
	qs, err := keeper.Requests(path, rules)
	if err != nil {
		panic(err)
	}
	out := []string{}
	for _, q := range qs {
		out = append(out, q.Data.(map[string]any)["slip"].(string))
	}
	return out
}

func main() {
	if len(os.Args) == 5 && os.Args[1] == "op" {
		step(os.Args[2], os.Args[3], os.Args[4])
		return
	}
	var in struct {
		Work  string     `json:"work"`
		Cases [][]string `json:"cases"`
	}
	if err := json.NewDecoder(os.Stdin).Decode(&in); err != nil {
		panic(err)
	}
	out := struct {
		IDs  []string     `json:"ids"`
		Logs [][][]string `json:"logs"`
	}{}
	for k := 0; k < 6; k++ {
		out.IDs = append(out.IDs, submit(filepath.Join(in.Work, "go-names"), k))
	}
	for n, c := range in.Cases {
		path, inbox := filepath.Join(in.Work, fmt.Sprintf("go-%d.json", n)), filepath.Join(in.Work, fmt.Sprintf("go-%d-inbox", n))
		if err := keeper.Init(path); err != nil {
			panic(err)
		}
		logs := [][]string{}
		for _, op := range c {
			step(path, inbox, op)
			if op == "i" {
				logs = append(logs, slipsIn(path))
			}
		}
		out.Logs = append(out.Logs, logs)
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
