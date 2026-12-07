// The Go governor on the cases of scripts/governor_diff.py: the cascade check, then the life of a
// rule, conflicts and the rule audit (the words are those of proofs/lean/diff/GovernorDiff.lean).
package main

import (
	"context"
	"encoding/json"
	"errors"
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
	Roots []int    `json:"roots"`
	Ops   []string `json:"ops"`
}

type eco struct{ prims []governor.Primitive }

func (e *eco) Primitives(context.Context) ([]governor.Primitive, error) { return e.prims, nil }
func (e *eco) Name() string                                             { return "e" }

func dash(parts []string) string {
	if len(parts) == 0 {
		return "-"
	}
	return strings.Join(parts, ",")
}

// check is the check a word names; `x` is no function at all.
func check(word string) governor.RuleCheck {
	fails := func(governor.Primitive) *governor.RuleViolation {
		return &governor.RuleViolation{Description: "no", Severity: governor.SeverityWarning}
	}
	switch {
	case strings.HasPrefix(word, "lt."):
		t, _ := strconv.ParseFloat(word[3:], 64)
		return func(p governor.Primitive) *governor.RuleViolation {
			if p.Score < t {
				return fails(p)
			}
			return nil
		}
	case word == "all":
		return fails
	case word == "none":
		return func(governor.Primitive) *governor.RuleViolation { return nil }
	case word == "throw":
		return func(governor.Primitive) *governor.RuleViolation { panic("the check is broken") }
	case word == "junk":
		return func(governor.Primitive) *governor.RuleViolation {
			return &governor.RuleViolation{Description: "no", Severity: "loud"}
		}
	}
	return nil
}

func indexOf(ids []string, id string) int {
	for i, x := range ids {
		if x == id {
			return i + 1
		}
	}
	return 0
}

func number(ids []string, i int, kind string) string {
	if i <= len(ids) {
		return ids[i-1]
	}
	return fmt.Sprintf("%s-never-%d", kind, i)
}

func life(ops []string) string {
	known := map[string]bool{"rule:added": true, "rule:evolved": true, "rule:deprecated": true, "conflict:registered": true,
		"conflict:resolved": true, "audit:completed": true, "audit:finding": true}
	g := governor.New()
	var heard, rules, conflicts, out []string
	g.On(func(e governor.Event) {
		if known[e.Type] {
			heard = append(heard, e.Type)
		}
	})
	for _, op := range ops {
		w := strings.Split(op, " ")
		heard = nil
		var said string
		var err error
		switch w[0] {
		case "a":
			name := "rule"
			if w[1] != "n" {
				name = "  "
			}
			var r governor.Rule
			if r, err = g.AddRule(name, "d", check(w[2])); err == nil {
				rules = append(rules, r.ID)
				said = fmt.Sprintf("+%d", len(rules))
			}
		case "e":
			i, _ := strconv.Atoi(w[1])
			var r governor.Rule
			if r, err = g.EvolveRule(number(rules, i, "rule"), check(w[2]), ""); err == nil {
				rules = append(rules, r.ID)
				said = fmt.Sprintf("+%dv%d", len(rules), r.Version)
			}
		case "d":
			i, _ := strconv.Atoi(w[1])
			_, err = g.DeprecateRule(number(rules, i, "rule"))
			said = "ok"
		case "r":
			var names []string
			for _, n := range strings.Split(w[1], ".") {
				names = append(names, "p"+n)
			}
			description, severity := "d", governor.ConflictSeverity("")
			if w[2] == "b" {
				description = " "
			}
			if w[2] == "v" {
				severity = "bogus"
			}
			var c governor.Conflict
			if c, err = g.RegisterConflict(names, description, severity); err == nil {
				conflicts = append(conflicts, c.ID)
				said = fmt.Sprintf("+%d", len(conflicts))
			}
		case "s":
			i, _ := strconv.Atoi(w[1])
			resolution := "merged"
			if w[2] != "g" {
				resolution = " "
			}
			_, err = g.ResolveConflict(number(conflicts, i, "conflict"), resolution)
			said = "ok"
		default:
			var prims []governor.Primitive
			if w[1] != "-" {
				for _, x := range strings.Split(w[1], ",") {
					nv := strings.Split(x, ":")
					score, _ := strconv.ParseFloat(nv[1], 64)
					prims = append(prims, governor.Primitive{Name: "p" + nv[0], Score: score})
				}
			}
			r := g.AuditRules(prims)
			var found []string
			for _, f := range r.Findings {
				found = append(found, fmt.Sprintf("%d@%s", indexOf(rules, f.RuleID), f.Primitive[1:]))
			}
			said = fmt.Sprintf("%s p%d f%d", dash(found), r.Passed, r.Failed)
		}
		if errors.Is(err, governor.ErrNotFound) {
			said = "missing"
		} else if err != nil {
			said = "refused"
		}
		out = append(out, said+" "+dash(heard))
	}
	state := map[governor.RuleStatus]string{governor.RuleActive: "a", governor.RuleDeprecated: "d", governor.RuleSuperseded: "s"}
	var rs, cs []string
	for _, r := range g.Rules(false) {
		rs = append(rs, fmt.Sprintf("%d:%d:%s", indexOf(rules, r.ID), r.Version, state[r.Status]))
	}
	for _, c := range g.Conflicts(false) {
		mark := "u"
		if c.Resolved {
			mark = "r"
		}
		cs = append(cs, fmt.Sprintf("%d:%s", indexOf(conflicts, c.ID), mark))
	}
	st := g.Status()
	out = append(out, fmt.Sprintf("S %s %s %d,%d,%d,%d,%d", dash(rs), dash(cs), st.RulesActive, st.RulesTotal, st.ConflictsTotal, st.ConflictsResolved, st.AuditsRun))
	return strings.Join(out, " ; ")
}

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
			said = append(said, dash(parts))
		}
		out = append(out, fmt.Sprintf("%s # %d | %s", strings.Join(said, " ; "), g.Status().CascadesDetected, life(c.Ops)))
	}
	_ = json.NewEncoder(os.Stdout).Encode(out)
}
