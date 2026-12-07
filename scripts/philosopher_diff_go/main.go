// The Go philosopher on the cases of scripts/philosopher_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"reflect"
	"strings"

	philosopher "github.com/jmartinmatias/uncode.it/implementations/go/level-9/philosopher"
)

type prim struct {
	Name  int   `json:"name"`
	Level int   `json:"level"`
	Deps  []int `json:"deps"`
	Ess   int   `json:"ess"`
}

type rule struct {
	Name    int   `json:"name"`
	Applies []int `json:"applies"`
}

type testCase struct {
	Depth  int             `json:"depth"`
	Budget int             `json:"budget"`
	Prims  []prim          `json:"prims"`
	Rules  []rule          `json:"rules"`
	Ops    [][]interface{} `json:"ops"`
}

var kinds = map[philosopher.QuestionKind]string{
	philosopher.Foundation: "f", philosopher.Necessity: "n", philosopher.Redundancy: "d",
	philosopher.Missing: "m", philosopher.Coherence: "c",
}

var impacts = map[philosopher.Impact]int{
	philosopher.None: 0, philosopher.Low: 1, philosopher.Medium: 2, philosopher.High: 3, philosopher.Critical: 4,
}

func names(xs []int) []string {
	out := []string{}
	for _, x := range xs {
		out = append(out, fmt.Sprintf("p%d", x))
	}
	return out
}

func num(s string) string {
	if s == "" {
		return "0"
	}
	return s[1:]
}

func dots(xs []string) string {
	if len(xs) == 0 {
		return "-"
	}
	out := []string{}
	for _, x := range xs {
		out = append(out, num(x))
	}
	return strings.Join(out, ".")
}

func show(s philosopher.Simulation) string {
	imp := impacts[s.Impact]
	switch s.Kind {
	case philosopher.Removal:
		return fmt.Sprintf("%s|%d|%d|%d", dots(s.Affected), s.CascadeDepth, s.BrokenDependencies, imp)
	case philosopher.Merge:
		return fmt.Sprintf("%s|%s|%d|%d", dots(s.Affected), dots(s.DependsOn), s.EliminatedDependencies, imp)
	}
	return fmt.Sprintf("%s|%s|%d", dots(s.Affected), dots(s.Rules), imp)
}

func n(v interface{}) int { return int(v.(float64)) }

func change(ch []interface{}) philosopher.Change {
	switch ch[0].(string) {
	case "r":
		return philosopher.Change{Kind: philosopher.Removal, Target: fmt.Sprintf("p%d", n(ch[1]))}
	case "m":
		return philosopher.Change{Kind: philosopher.Merge, Target: fmt.Sprintf("p%d", n(ch[1])), Other: fmt.Sprintf("p%d", n(ch[2]))}
	}
	return philosopher.Change{Kind: philosopher.Restructure, Target: fmt.Sprintf("p%d", n(ch[1])), ToLevel: n(ch[2])}
}

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := make([]string, 0, len(cases))
	for _, c := range cases {
		ph := philosopher.New(philosopher.WithMaxSimulationDepth(c.Depth), philosopher.WithMaxQuestions(c.Budget))
		sys := philosopher.System{Name: "s"}
		for _, p := range c.Prims {
			sys.Primitives = append(sys.Primitives, philosopher.Primitive{
				Name: fmt.Sprintf("p%d", p.Name), Level: p.Level, DependsOn: names(p.Deps), Essential: p.Ess == 1})
		}
		for _, r := range c.Rules {
			sys.Rules = append(sys.Rules, philosopher.Rule{Name: fmt.Sprintf("r%d", r.Name), AppliesTo: names(r.Applies)})
		}
		if err := ph.LoadSystem(sys); err != nil {
			panic(err)
		}
		said := []string{}
		for _, op := range c.Ops {
			switch op[0].(string) {
			case "q":
				qs, err := ph.GenerateQuestions()
				if err != nil {
					panic(err)
				}
				if !reflect.DeepEqual(qs, ph.Questions()) {
					panic("Questions() differs")
				}
				xs := []string{}
				for _, q := range qs {
					xs = append(xs, fmt.Sprintf("%s:%s:%s:%d", kinds[q.Kind], num(q.Target), num(q.Other), q.Weight))
				}
				if len(xs) == 0 {
					xs = []string{"-"}
				}
				said = append(said, strings.Join(xs, ","))
			case "n":
				said = append(said, fmt.Sprintf("%d/%d", len(ph.Simulations()), len(ph.Proposals())))
			case "p":
				changes := []philosopher.Change{}
				for _, ch := range op[1].([]interface{}) {
					changes = append(changes, change(ch.([]interface{})))
				}
				p, err := ph.Propose("t", changes)
				if err != nil {
					said = append(said, "refused")
				} else {
					said = append(said, fmt.Sprintf("%d:%s", impacts[p.Impact], p.Recommendation))
				}
			default:
				ch := change(op)
				var s philosopher.Simulation
				var err error
				switch ch.Kind {
				case philosopher.Removal:
					s, err = ph.SimulateRemoval(ch.Target)
				case philosopher.Merge:
					s, err = ph.SimulateMerge(ch.Target, ch.Other)
				default:
					s, err = ph.SimulateRestructure(ch.Target, ch.ToLevel)
				}
				if err != nil {
					said = append(said, "refused")
				} else {
					said = append(said, show(s))
				}
			}
		}
		out = append(out, strings.Join(said, " ; "))
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
