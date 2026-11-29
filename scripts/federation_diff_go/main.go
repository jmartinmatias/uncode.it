// The Go federation on the cases of scripts/federation_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strconv"
	"strings"
	"sync/atomic"

	federation "github.com/jmartinmatias/uncode.it/implementations/go/level-7/federation"
)

type testCase struct {
	Strategy int                 `json:"strategy"`
	Max      int                 `json:"max"`
	Ops      [][]json.RawMessage `json:"ops"`
}

// fake builds anything but the primitive "bad", and its Status panics when sick.
type fake struct{ sick atomic.Bool }

func (f *fake) Build(_ context.Context, lang string, level int, primitive string) (federation.BuildResult, error) {
	if primitive == "bad" {
		return federation.BuildResult{}, errors.New("build failed")
	}
	return federation.BuildResult{OK: true, Lang: lang, Level: level, Primitive: primitive}, nil
}

func (f *fake) Status() federation.FactoryStatus {
	if f.sick.Load() {
		panic("not answering")
	}
	return federation.FactoryStatus{State: "idle"}
}

func nameOf(n int) string {
	if n == 0 {
		return ""
	}
	return "f" + strconv.Itoa(n)
}

func asInt(r json.RawMessage) int    { var n int; _ = json.Unmarshal(r, &n); return n }
func asStr(r json.RawMessage) string { var s string; _ = json.Unmarshal(r, &s); return s }
func asInts(r json.RawMessage) []int { var n []int; _ = json.Unmarshal(r, &n); return n }

func domain(d int) string {
	if d == 0 {
		return ""
	}
	return "D" + strconv.Itoa(d)
}

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	strategies := []string{"capability", "load", "domain"}
	out := make([]string, 0, len(cases))
	ctx := context.Background()
	for _, c := range cases {
		fed := federation.New(federation.Config{RoutingStrategy: strategies[c.Strategy], MaxFactories: c.Max})
		fakes := map[string]*fake{}
		var said []string
		for _, op := range c.Ops {
			switch asStr(op[0]) {
			case "a":
				f := &fake{}
				var langs []string
				for _, l := range asInts(op[2]) {
					langs = append(langs, "L"+strconv.Itoa(l))
				}
				err := fed.AddFactory(nameOf(asInt(op[1])), f, federation.Capabilities{Languages: langs, Levels: asInts(op[3]), Domain: domain(asInt(op[4]))})
				if err != nil {
					said = append(said, "bad")
				} else {
					fakes[nameOf(asInt(op[1]))] = f
					said = append(said, "ok")
				}
			case "d":
				said = append(said, strconv.FormatBool(fed.RemoveFactory(nameOf(asInt(op[1])))))
			case "r":
				prim := "p"
				if asInt(op[4]) == 1 {
					prim = "bad"
				}
				res, _ := fed.Route(ctx, federation.RouteRequest{Lang: "L" + strconv.Itoa(asInt(op[1])), Level: asInt(op[2]), Primitive: prim, Domain: domain(asInt(op[3]))})
				if res.FactoryName == "none" {
					said = append(said, "-")
				} else {
					said = append(said, res.FactoryName[1:])
				}
			case "h", "u":
				hc := asStr(op[0]) == "h"
				sick := map[string]bool{}
				if hc {
					for _, k := range asInts(op[1]) {
						sick[nameOf(k)] = true
					}
				}
				for n, f := range fakes {
					f.sick.Store(sick[n])
				}
				typ := "config-change"
				if hc {
					typ = "health-check"
				}
				var parts []string
				for _, r := range fed.Broadcast(ctx, federation.BroadcastUpdate{Type: typ}) {
					a := 0
					if r.Applied {
						a = 1
					}
					parts = append(parts, fmt.Sprintf("%s:%d", r.Factory[1:], a))
				}
				if len(parts) == 0 {
					said = append(said, "-")
				} else {
					said = append(said, strings.Join(parts, ","))
				}
			case "s":
				s := fed.Status()
				said = append(said, fmt.Sprintf("%d %d %d %d %d", s.Factories, s.Healthy, s.Degraded, s.Offline, s.TotalBuilds))
			default:
				var ns []string
				for _, n := range fed.Factories() {
					ns = append(ns, n[1:])
				}
				if len(ns) == 0 {
					said = append(said, "-")
				} else {
					said = append(said, strings.Join(ns, ","))
				}
			}
		}
		out = append(out, strings.Join(said, " ; "))
	}
	_ = json.NewEncoder(os.Stdout).Encode(out)
}
