// The Go governor's cascade check on the cases of scripts/governor_diff.py.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"strings"

	governor "github.com/jmartinmatias/uncode.it/implementations/go/level-8/governor"
)

type testCase struct {
	Depth int `json:"depth"`
	Prims []struct {
		Name int   `json:"name"`
		Deps []int `json:"deps"`
	} `json:"prims"`
	Roots []int `json:"roots"`
}

type eco struct{ prims []governor.Primitive }

func (e *eco) Primitives(context.Context) ([]governor.Primitive, error) { return e.prims, nil }
func (e *eco) Name() string                                             { return "e" }

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := make([]string, 0, len(cases))
	for _, c := range cases {
		g := governor.New(governor.WithCascadeDepth(c.Depth))
		e := &eco{}
		for _, p := range c.Prims {
			var deps []string
			for _, d := range p.Deps {
				deps = append(deps, "p"+strconv.Itoa(d))
			}
			e.prims = append(e.prims, governor.Primitive{Name: "p" + strconv.Itoa(p.Name), Level: 1, Lang: "go", ComposesFrom: deps})
		}
		_ = g.AddEcosystem(e)
		var said []string
		for _, r := range c.Roots {
			as, err := g.Cascade(context.Background(), "p"+strconv.Itoa(r))
			if err != nil {
				said = append(said, "bad")
				continue
			}
			var parts []string
			for _, a := range as {
				parts = append(parts, fmt.Sprintf("%s:%d", a.Name[1:], a.Distance))
			}
			if len(parts) == 0 {
				said = append(said, "-")
			} else {
				said = append(said, strings.Join(parts, ","))
			}
		}
		out = append(out, strings.Join(said, " ; "))
	}
	_ = json.NewEncoder(os.Stdout).Encode(out)
}
