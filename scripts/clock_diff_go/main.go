// The Go keeper's clock on the cases of scripts/clock_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

func main() {
	var in struct {
		Work  string     `json:"work"`
		Cases [][]string `json:"cases"`
	}
	if err := json.NewDecoder(os.Stdin).Decode(&in); err != nil {
		panic(err)
	}
	rules := gate.Rules{"free": {}}
	out := [][]string{}
	for n, c := range in.Cases {
		path := filepath.Join(in.Work, fmt.Sprintf("go-%d.json", n))
		if err := keeper.Init(path); err != nil {
			panic(err)
		}
		for _, at := range c {
			if _, err := keeper.Request(path, rules, "agent:a", "note", "free", nil, at); err != nil {
				panic(err)
			}
		}
		qs, _ := keeper.Requests(path, rules)
		row := []string{}
		for _, q := range qs {
			row = append(row, q.When)
		}
		out = append(out, row)
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
