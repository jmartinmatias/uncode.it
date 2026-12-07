// The Go discoverer on the cases of scripts/discoverer_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strings"

	discoverer "github.com/jmartinmatias/uncode.it/implementations/go/level-8/discoverer"
)

type prim struct {
	Name  int   `json:"name"`
	Level int   `json:"level"`
	Deps  []int `json:"deps"`
}

type testCase struct {
	Th   int               `json:"th"`
	Regs map[string][]prim `json:"regs"`
	Ops  [][]interface{}   `json:"ops"`
}

type reg struct {
	id    string
	prims []discoverer.Primitive
}

func (r reg) ID() string                   { return r.id }
func (r reg) List() []discoverer.Primitive { return r.prims }

func name(k int) string {
	if k < 100 {
		return fmt.Sprintf("p%d", k)
	}
	return fmt.Sprintf("p%d-p%d", k/100, k%100)
}

func orDash(xs []string) string {
	if len(xs) == 0 {
		return "-"
	}
	return strings.Join(xs, ",")
}

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := make([]string, 0, len(cases))
	for _, c := range cases {
		d := discoverer.New(discoverer.WithGapThreshold(c.Th))
		said := []string{}
		for _, op := range c.Ops {
			switch op[0].(string) {
			case "o":
				k := int(op[1].(float64))
				ps := []discoverer.Primitive{}
				for _, p := range c.Regs[fmt.Sprint(k)] {
					deps := []string{}
					for _, x := range p.Deps {
						deps = append(deps, name(x))
					}
					ps = append(ps, discoverer.Primitive{Name: name(p.Name), Level: p.Level, ComposesFrom: deps})
				}
				_ = d.AddRegistry(reg{fmt.Sprintf("e%d", k), ps})
				said = append(said, "ok")
			case "u":
				said = append(said, fmt.Sprint(d.RemoveRegistry(fmt.Sprintf("e%d", int(op[1].(float64))))))
			case "g":
				d.Scan()
				xs := []string{}
				for _, g := range d.Gaps() {
					xs = append(xs, fmt.Sprintf("%s-%s:%d:%d", g.Pair[0][1:], g.Pair[1][1:], g.Frequency, g.SuggestedLevel))
				}
				said = append(said, orDash(xs))
			case "p":
				d.Propose()
				xs := []string{}
				for _, p := range d.Proposals() {
					xs = append(xs, fmt.Sprintf("%s-%s:%s", p.Gap.Pair[0][1:], p.Gap.Pair[1][1:], p.Status))
				}
				said = append(said, orDash(xs))
			default:
				ok := op[2].(float64) == 1
				p, err := d.Submit(fmt.Sprintf("proposal-%d", int(op[1].(float64))), discoverer.CouncilFunc(func(discoverer.Proposal) (discoverer.Verdict, error) {
					return discoverer.Verdict{Accepted: ok, Score: 1}, nil
				}))
				if err != nil {
					said = append(said, "refused")
				} else {
					said = append(said, string(p.Status))
				}
			}
		}
		out = append(out, strings.Join(said, " ; "))
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
