// The Go observer on the cases of scripts/observer_diff.py.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"strings"

	observer "github.com/jmartinmatias/uncode.it/implementations/go/level-8/observer"
)

type prim struct {
	Name       int   `json:"name"`
	Deps       []int `json:"deps"`
	Tags       []int `json:"tags"`
	Score      *int  `json:"score"`
	Deprecated bool  `json:"deprecated"`
}

type testCase struct {
	Th   int                 `json:"th"`
	Dth  int                 `json:"dth"`
	Ecos map[string][]prim   `json:"ecos"`
	Ops  [][]json.RawMessage `json:"ops"`
}

type eco struct {
	name  string
	prims []observer.Primitive
}

func (e *eco) Primitives(context.Context) ([]observer.Primitive, error) { return e.prims, nil }
func (e *eco) Name() string                                             { return e.name }

func names(prefix string, xs []int) []string {
	out := []string{}
	for _, x := range xs {
		out = append(out, prefix+strconv.Itoa(x))
	}
	return out
}

func showPairs(ps []observer.Pattern) string {
	var parts []string
	for _, p := range ps {
		var es []string
		for _, e := range p.Ecosystems {
			es = append(es, e[1:])
		}
		parts = append(parts, fmt.Sprintf("%s-%s:%d:%s", p.Primitives[0][1:], p.Primitives[1][1:], p.Frequency, strings.Join(es, ".")))
	}
	if len(parts) == 0 {
		return "-"
	}
	return strings.Join(parts, ",")
}

func kind(ins []observer.Insight, k observer.InsightKind) string {
	var out []string
	for _, i := range ins {
		if i.Kind == k {
			out = append(out, i.Primitives[0][1:])
		}
	}
	if len(out) == 0 {
		return "-"
	}
	return strings.Join(out, ",")
}

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := make([]string, 0, len(cases))
	for _, c := range cases {
		o := observer.New(observer.WithMinPatternFreq(c.Th), observer.WithDeprecationThreshold(c.Dth))
		var said []string
		for _, op := range c.Ops {
			var k string
			_ = json.Unmarshal(op[0], &k)
			switch k {
			case "o":
				var id int
				_ = json.Unmarshal(op[1], &id)
				var ps []observer.Primitive
				for _, p := range c.Ecos[strconv.Itoa(id)] {
					q := observer.Primitive{Name: "p" + strconv.Itoa(p.Name), Level: 1, Lang: "go", ComposesFrom: names("p", p.Deps), Tags: names("t", p.Tags), Deprecated: p.Deprecated}
					if p.Score != nil {
						q.Score = float64(*p.Score)
					}
					ps = append(ps, q)
				}
				_ = o.AddEcosystem(&eco{name: "e" + strconv.Itoa(id), prims: ps})
				said = append(said, "ok")
			case "u":
				var id int
				_ = json.Unmarshal(op[1], &id)
				said = append(said, strconv.FormatBool(o.RemoveEcosystem("e"+strconv.Itoa(id))))
			default:
				snap, err := o.Observe(context.Background())
				if err != nil { // no ecosystem: nothing to find
					said = append(said, "-")
					continue
				}
				switch k {
				case "p":
					said = append(said, showPairs(snap.Patterns))
				case "m":
					var ms []observer.Pattern
					for _, p := range snap.Patterns {
						for _, i := range snap.Insights {
							if i.Kind == observer.InsightMerge && i.Primitives[0] == p.Primitives[0] && i.Primitives[1] == p.Primitives[1] {
								ms = append(ms, p)
							}
						}
					}
					said = append(said, showPairs(ms))
				case "d":
					said = append(said, kind(snap.Insights, observer.InsightDeprecation))
				default:
					said = append(said, kind(snap.Insights, observer.InsightOutlier))
				}
			}
		}
		out = append(out, strings.Join(said, " ; "))
	}
	_ = json.NewEncoder(os.Stdout).Encode(out)
}
