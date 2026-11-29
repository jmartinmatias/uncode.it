// The Go genesis on the cases of scripts/genesis_diff.py.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"strings"

	genesis "github.com/jmartinmatias/uncode.it/implementations/go/level-7/genesis"
)

var words = []string{"the", "with", "build", "and", "ledger", "invoice", "payment", "audit", "report", "account",
	"queue", "cache", "retry", "stream", "signal", "budget"}

type testCase struct {
	Max   int                 `json:"max"`
	Names []string            `json:"names"`
	Texts []string            `json:"texts"`
	Ops   [][]json.RawMessage `json:"ops"`
}

func num(w string) string {
	if w == "domain-core" {
		return "dc"
	}
	for i, x := range words {
		if x == strings.ToLower(w) {
			return strconv.Itoa(i)
		}
	}
	return "?" + w
}

func join(ws []string) string {
	if len(ws) == 0 {
		return "-"
	}
	parts := make([]string, len(ws))
	for i, w := range ws {
		parts[i] = num(w)
	}
	return strings.Join(parts, ".")
}

func show(a genesis.DomainAnalysis) string {
	var subs []string
	covered := 0
	for _, s := range a.Subsystems {
		subs = append(subs, join(s.MappedPrimitives))
		if len(s.MappedPrimitives) > 0 {
			covered++
		}
	}
	return fmt.Sprintf("%s %d/%d %d %s", strings.Join(subs, ","), covered, len(a.Subsystems), len(a.Gaps), join(genesis.InitialPrimitives(a)))
}

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := make([]string, 0, len(cases))
	for _, c := range cases {
		g := genesis.New(genesis.Config{KnownPrimitives: c.Names, MaxSpawned: c.Max})
		var said []string
		for k, op := range c.Ops {
			var kind string
			_ = json.Unmarshal(op[0], &kind)
			switch kind {
			case "s":
				s := g.Status()
				said = append(said, fmt.Sprintf("%d %d %d", s.Spawned, s.TotalSubsystems, s.TotalGaps))
			case "a":
				a := g.Analyze(c.Texts[k])
				if len(a.Subsystems) == 0 {
					said = append(said, "bad")
				} else {
					said = append(said, show(a))
				}
			default:
				sf, err := g.Spawn(context.Background(), c.Texts[k])
				if err != nil {
					said = append(said, "bad")
				} else {
					said = append(said, show(sf.Analysis))
				}
			}
		}
		out = append(out, strings.Join(said, " ; "))
	}
	_ = json.NewEncoder(os.Stdout).Encode(out)
}
