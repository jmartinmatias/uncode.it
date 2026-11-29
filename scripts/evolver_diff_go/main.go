// The Go evolver on the cases of scripts/evolver_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"strconv"
	"strings"

	ev "github.com/jmartinmatias/uncode.it/implementations/go/level-6/evolver"
)

type res struct {
	Brick int  `json:"brick"`
	OK    bool `json:"ok"`
	Score *int `json:"score"`
}

type exp struct {
	Name    int   `json:"name"`
	Control []res `json:"control"`
	Variant []res `json:"variant"`
}

type kase struct {
	Threshold   int   `json:"threshold"`
	Experiments []exp `json:"experiments"`
}

func builds(rs []res) []ev.ABBuild {
	out := make([]ev.ABBuild, len(rs))
	for i, r := range rs {
		out[i] = ev.ABBuild{Primitive: strconv.Itoa(r.Brick), OK: r.OK}
		if r.Score != nil {
			s := float64(*r.Score) / 100
			out[i].Score = &s
		}
	}
	return out
}

func or1(n int) int {
	if n == 0 {
		return 1
	}
	return n
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		e := ev.New()
		e.SetRegressionThreshold(float64(c.Threshold) / 100)
		var parts []string
		var names []int
		for _, x := range c.Experiments {
			seen := false
			for _, n := range names {
				seen = seen || n == x.Name
			}
			if !seen {
				names = append(names, x.Name)
			}
			r := e.Record(strconv.Itoa(x.Name), x.Name, builds(x.Control), builds(x.Variant))
			scale := or1(len(x.Control)) * or1(len(x.Variant))
			parts = append(parts, fmt.Sprintf("%s %d %d [%s]", r.Winner, int(math.Round(r.Improvement*float64(scale)*100)), scale, strings.Join(r.Regressions, ",")))
		}
		var order []string
		for _, s := range e.Analyze() {
			order = append(order, s.Name)
		}
		var applied []string
		for _, n := range names {
			if s, ok := e.Apply(strconv.Itoa(n)); ok {
				// Apply must give the hypothesis's own strategy: anything else is marked.
				if s == n {
					applied = append(applied, strconv.Itoa(n))
				} else {
					applied = append(applied, "!"+strconv.Itoa(n))
				}
			}
		}
		out = append(out, strings.Join(parts, " ")+" | "+strings.Join(order, " ")+" | "+strings.Join(applied, " "))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
