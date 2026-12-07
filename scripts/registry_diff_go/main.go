// The Go registry on the cases of scripts/registry_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"strings"

	registry "github.com/jmartinmatias/uncode.it/implementations/go/level-7/registry"
)

type testCase struct {
	Max int                 `json:"max"`
	Ops [][]json.RawMessage `json:"ops"`
}

func nameOf(n int) string {
	if n == 0 {
		return ""
	}
	if n >= 90 && n < 100 {
		return fmt.Sprintf("c:%d", n)
	}
	return strconv.Itoa(n)
}

func num(s string) string { return s }

func show(e *registry.Entry) string { return num(e.Primitive.Name) + "/" + e.Primitive.Lang[1:] }

func showAll(es []*registry.Entry) string {
	if len(es) == 0 {
		return "-"
	}
	parts := make([]string, len(es))
	for i, e := range es {
		parts[i] = show(e)
	}
	return strings.Join(parts, ",")
}

func showNums(xs []string) string {
	if len(xs) == 0 {
		return "-"
	}
	parts := make([]string, len(xs))
	for i, x := range xs {
		parts[i] = num(x)
	}
	return strings.Join(parts, ",")
}

func asInt(r json.RawMessage) int    { var n int; json.Unmarshal(r, &n); return n }
func asStr(r json.RawMessage) string { var s string; json.Unmarshal(r, &s); return s }
func asInts(r json.RawMessage) []int { var n []int; json.Unmarshal(r, &n); return n }

func names(ns []int) []string {
	out := make([]string, len(ns))
	for i, n := range ns {
		out[i] = nameOf(n)
	}
	return out
}

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := make([]string, 0, len(cases))
	for _, c := range cases {
		reg := registry.New(registry.Config{MaxResults: c.Max})
		var said []string
		for _, op := range c.Ops {
			switch asStr(op[0]) {
			case "p":
				tags := []string{}
				for _, t := range asInts(op[5]) {
					tags = append(tags, strconv.Itoa(t))
				}
				_, err := reg.Publish(registry.PrimitiveMetadata{Name: nameOf(asInt(op[1])), Lang: "L" + strconv.Itoa(asInt(op[2])),
					Level: asInt(op[3]), Version: 1, ComposesFrom: names(asInts(op[4])), Tags: tags})
				if err != nil {
					said = append(said, "bad")
				} else {
					said = append(said, "ok")
				}
			case "f":
				words := make([]string, 0, len(op)-1)
				for _, w := range op[1:] {
					words = append(words, strconv.Itoa(asInt(w)))
				}
				said = append(said, showAll(reg.Find(strings.Join(words, " "))))
			case "r":
				lang := ""
				if l := string(op[2]); l != `"-"` {
					lang = "L" + strconv.Itoa(asInt(op[2]))
				}
				if e := reg.Resolve(nameOf(asInt(op[1])), lang); e != nil {
					said = append(said, show(e))
				} else {
					said = append(said, "-")
				}
			case "x":
				said = append(said, strconv.FormatBool(reg.Deprecate(nameOf(asInt(op[1])))))
			case "k":
				var deps []string
				for _, b := range reg.CheckBreaking(nameOf(asInt(op[1])), names(asInts(op[2]))) {
					deps = append(deps, b.Dependent)
				}
				said = append(said, showNums(deps))
			case "e":
				said = append(said, showNums(reg.Dependents(nameOf(asInt(op[1])))))
			case "l":
				said = append(said, showAll(reg.List()))
			default:
				s := reg.Status()
				said = append(said, fmt.Sprintf("%d %d %d", s.TotalPrimitives, s.Deprecated, s.TotalDependencies))
			}
		}
		out = append(out, strings.Join(said, " ; "))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
