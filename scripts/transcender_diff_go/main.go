// The Go transcender on the cases of scripts/transcender_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strings"

	transcender "github.com/jmartinmatias/uncode.it/implementations/go/level-9/transcender"
)

type prim struct {
	Name  string   `json:"name"`
	Level int      `json:"level"`
	Tags  []string `json:"tags"`
}

type testCase struct {
	Strict   float64         `json:"strict"`
	Concepts []string        `json:"concepts"`
	Rels     [][]string      `json:"rels"`
	Prims    map[string]prim `json:"prims"`
	Ops      [][]interface{} `json:"ops"`
}

// num is the number in a name: "c12-t3" is 12, "p4" is 4.
func num(s string) string {
	end := 1
	for end < len(s) && s[end] >= '0' && s[end] <= '9' {
		end++
	}
	return s[1:end]
}

func dots(xs []string) string {
	ns := []string{}
	for _, x := range xs {
		ns = append(ns, num(x))
	}
	return orDash(ns, ".")
}

func orDash(xs []string, sep string) string {
	if len(xs) == 0 {
		return "-"
	}
	return strings.Join(xs, sep)
}

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := make([]string, 0, len(cases))
	for _, c := range cases {
		t := transcender.New(transcender.WithMappingStrictness(c.Strict))
		for _, op := range c.Ops {
			p := c.Prims[fmt.Sprint(int(op[1].(float64)))]
			if op[0].(string) == "a" {
				_ = t.AddPrimitive(transcender.Primitive{Name: p.Name, Level: p.Level, Tags: p.Tags})
			} else {
				t.RemovePrimitive(p.Name)
			}
		}
		spec := transcender.DomainSpec{Name: "d"}
		for _, id := range c.Concepts {
			spec.Concepts = append(spec.Concepts, transcender.Concept{ID: id})
		}
		for _, r := range c.Rels {
			spec.Relationships = append(spec.Relationships, transcender.Relationship{From: r[0], To: r[1], Type: r[2]})
		}
		o, err := t.GenerateSpec(spec)
		if err != nil {
			panic(err)
		}
		layers, builds, maps, items := []string{}, []string{}, []string{}, []string{}
		for _, l := range o.Decomposition.Layers {
			layers = append(layers, dots(l.Concepts))
		}
		for _, x := range o.Analysis.Concepts {
			builds = append(builds, fmt.Sprintf("%s=%s", num(x.ID), dots(x.BuildsOn)))
		}
		for _, m := range o.Mappings {
			maps = append(maps, fmt.Sprintf("%s>%s:%d", num(m.Concept), num(m.Primitive), int(m.Similarity*1e6+0.5)))
		}
		for _, i := range o.Items {
			to := "-"
			if i.MapsTo != "" {
				to = num(i.MapsTo)
			}
			items = append(items, fmt.Sprintf("%s@%d<%s>%s", num(i.Concept), i.Layer, dots(i.ComposedFrom), to))
		}
		out = append(out, strings.Join([]string{
			"L " + orDash(layers, "|"),
			"U " + dots(o.Decomposition.Unlayered),
			fmt.Sprintf("D %d", len(o.Analysis.Dropped)),
			"B " + orDash(builds, ","),
			"M " + orDash(maps, ","),
			"N " + dots(o.Unmapped),
			"I " + orDash(items, ","),
		}, " ; "))
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
