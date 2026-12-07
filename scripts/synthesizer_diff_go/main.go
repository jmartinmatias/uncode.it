// The Go synthesizer on the cases of scripts/synthesizer_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"strings"

	synthesizer "github.com/jmartinmatias/uncode.it/implementations/go/level-9/synthesizer"
)

type prim struct {
	Name  int   `json:"name"`
	Props []int `json:"props"`
}

type dom struct {
	ID    int     `json:"id"`
	Prims []prim  `json:"prims"`
	Rels  [][]int `json:"rels"`
}

type testCase struct {
	Th    int             `json:"th"`
	Nv    int             `json:"nv"`
	Cap   int             `json:"cap"`
	Snaps int             `json:"snaps"`
	Doms  []dom           `json:"doms"`
	Ops   [][]interface{} `json:"ops"`
}

func th(x float64) int { return int(math.Round(x * 1000)) }

func orDash(xs []string, sep string) string {
	if len(xs) == 0 {
		return "-"
	}
	return strings.Join(xs, sep)
}

func showIsos(isos []synthesizer.Isomorphism) string {
	xs := []string{}
	for _, i := range isos {
		ms := []string{}
		for _, m := range i.Mappings {
			ms = append(ms, fmt.Sprintf("%s=%s:%d", m.PrimitiveA[1:], m.PrimitiveB[1:], th(m.StructuralSimilarity)))
		}
		e := 0
		if i.Exact {
			e = 1
		}
		xs = append(xs, fmt.Sprintf("%s>%s[%s]c%dp%de%d", i.DomainA[1:], i.DomainB[1:], strings.Join(ms, ","), th(i.Confidence), i.Preserved, e))
	}
	return orDash(xs, "+")
}

func showGaps(gaps []synthesizer.Gap) string {
	xs := []string{}
	for _, g := range gaps {
		xs = append(xs, fmt.Sprintf("%s>%s:%s", g.SourceDomain[1:], g.TargetDomain[1:], g.AnalogousConcept[1:]))
	}
	return orDash(xs, ",")
}

func showAbs(abs []synthesizer.Abstraction) string {
	xs := []string{}
	for _, a := range abs {
		cs := []string{}
		for _, c := range a.SourceConcepts {
			cs = append(cs, c[1:])
		}
		xs = append(xs, fmt.Sprintf("%s:%s>%s:%s:%d:%d:%d", a.Kind[:1], a.SourceDomains[0][1:], a.SourceDomains[1][1:],
			strings.Join(cs, "="), th(a.Novelty), th(a.Utility), th(a.Feasibility)))
	}
	return orDash(xs, ",")
}

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := make([]string, 0, len(cases))
	for _, c := range cases {
		s := synthesizer.New(
			synthesizer.WithSimilarityThreshold(float64(c.Th)/1000),
			synthesizer.WithNoveltyThreshold(float64(c.Nv)/1000),
			synthesizer.WithMaxAbstractions(c.Cap),
			synthesizer.WithMaxSnapshots(c.Snaps),
		)
		said := []string{}
		for _, op := range c.Ops {
			switch op[0].(string) {
			case "a":
				d := c.Doms[int(op[1].(float64))]
				in := synthesizer.Domain{ID: fmt.Sprintf("d%d", d.ID), Name: "D"}
				for _, p := range d.Prims {
					props := []string{}
					for _, x := range p.Props {
						props = append(props, fmt.Sprintf("q%d", x))
					}
					in.Primitives = append(in.Primitives, synthesizer.Primitive{Name: fmt.Sprintf("p%d", p.Name), Properties: props})
				}
				for _, r := range d.Rels {
					in.Relationships = append(in.Relationships, synthesizer.Relationship{
						From: fmt.Sprintf("p%d", r[0]), To: fmt.Sprintf("p%d", r[1]), Type: fmt.Sprintf("k%d", r[2])})
				}
				if err := s.AddDomain(in); err != nil {
					said = append(said, "refused")
				} else {
					said = append(said, "ok")
				}
			case "r":
				said = append(said, fmt.Sprint(s.RemoveDomain(fmt.Sprintf("d%d", int(op[1].(float64))))))
			case "i":
				said = append(said, showIsos(s.FindIsomorphisms()))
			case "g":
				said = append(said, showGaps(s.IdentifyGaps()))
			case "x":
				said = append(said, showAbs(s.GenerateAbstractions()))
			default:
				snap := s.Synthesize()
				said = append(said, fmt.Sprintf("%s | %s | %s | %d", showIsos(snap.Isomorphisms), showGaps(snap.Gaps), showAbs(snap.Abstractions), len(s.Snapshots())))
			}
		}
		out = append(out, strings.Join(said, " ; "))
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
