// The Go empathy on the cases of scripts/empathy_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"strings"

	empathy "github.com/jmartinmatias/uncode.it/implementations/go/level-10/empathy"
)

type testCase struct {
	Depth int             `json:"depth"`
	Th    int             `json:"th"`
	Cap   int             `json:"cap"`
	Obs   [][]interface{} `json:"obs"`
}

var (
	cx         = []string{"simple", "moderate", "complex"}
	sent       = []string{"positive", "neutral", "negative"}
	levels     = []string{"novice", "intermediate", "advanced", "expert"}
	needKinds  = []string{"guidance", "recovery", "advanced", "simplification"}
	priorities = []string{"low", "medium", "high", "critical"}
	severities = []string{"low", "medium", "high"}
)

func index(xs []string, x string) int {
	for i, y := range xs {
		if y == x {
			return i
		}
	}
	return -1
}

func orDash(xs []string, sep string) string {
	if len(xs) == 0 {
		return "-"
	}
	return strings.Join(xs, sep)
}

func millionths(x float64) int { return int(x*1e6 + 0.5) }

// bad is an interaction that must be refused. The sixth of the other
// languages, no interaction at all, cannot be written in Go.
func bad(user string, ts float64, v int) (empathy.Interaction, bool) {
	switch v {
	case 0:
		return empathy.Interaction{Kind: "query", UserID: " \t", Timestamp: ts, Complexity: "simple"}, true
	case 1:
		return empathy.Interaction{Kind: "search", UserID: user, Timestamp: ts, Complexity: "simple"}, true
	case 2:
		return empathy.Interaction{Kind: "query", UserID: user, Timestamp: ts, Complexity: "hard"}, true
	case 3:
		return empathy.Interaction{Kind: "feedback", UserID: user, Timestamp: ts, Sentiment: "angry"}, true
	case 4:
		return empathy.Interaction{Kind: "error", UserID: user, Timestamp: math.NaN(), ErrorType: "t1"}, true
	}
	return empathy.Interaction{}, false
}

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := make([]string, 0, len(cases))
	for _, c := range cases {
		e := empathy.New(empathy.WithProfileThreshold(c.Th), empathy.WithMaxRecommendations(c.Cap), empathy.WithProfileDepth(c.Depth))
		users, seen, ok := []string{}, map[string]bool{}, true
		for _, o := range c.Obs {
			user := fmt.Sprintf("u%d", int(o[0].(float64)))
			ts, k, v := o[1].(float64), o[2].(string), int(o[3].(float64))
			var err error
			switch k {
			case "x":
				if i, can := bad(user, ts, v); can && e.Observe(i) == nil {
					ok = false
				}
				continue
			case "q":
				err = e.Observe(empathy.Interaction{Kind: "query", UserID: user, Timestamp: ts, Content: "q", Complexity: cx[v]})
			case "n":
				err = e.Observe(empathy.Interaction{Kind: "navigation", UserID: user, Timestamp: ts, From: "home", To: fmt.Sprintf("d%d", v), Duration: 5})
			case "e":
				err = e.Observe(empathy.Interaction{Kind: "error", UserID: user, Timestamp: ts, ErrorType: fmt.Sprintf("t%d", v), Context: "ctx", Recovered: v%2 == 0})
			default:
				err = e.Observe(empathy.Interaction{Kind: "feedback", UserID: user, Timestamp: ts, Sentiment: sent[v], Content: "said"})
			}
			if err != nil {
				panic(err)
			}
			if !seen[user] {
				seen[user] = true
				users = append(users, user)
			}
		}
		parts := []string{}
		for _, user := range users {
			head := fmt.Sprintf("%s k%d", user[1:], len(e.Interactions(user)))
			p, has := e.Profile(user)
			if !has {
				parts = append(parts, head)
				continue
			}
			src := map[string]string{}
			for _, f := range p.Frustrations {
				if f.ID == "frustration:feedback" {
					src[f.Description] = "fb"
				} else {
					src[f.Description] = "e" + f.ID[len("frustration:error:t"):]
				}
			}
			needs, err := e.AnticipateNeeds(user)
			if err != nil {
				panic(err)
			}
			recs, err := e.GenerateRecommendations(user)
			if err != nil {
				panic(err)
			}
			prefs, cxPref, goals, frs, ns, rs := []string{}, "-", []string{}, []string{}, []string{}, []string{}
			for _, x := range p.Preferences {
				if x.Category == "navigation" {
					prefs = append(prefs, fmt.Sprintf("%s:%d:%d", x.Value[1:], x.ObservedCount, millionths(x.Confidence)))
				} else {
					cxPref = fmt.Sprintf("%d:%d:%d", index(cx, x.Value), x.ObservedCount, millionths(x.Confidence))
				}
			}
			for _, g := range p.Goals {
				kind := "l"
				if g.ID == "goal:explore" {
					kind = "e"
				}
				goals = append(goals, fmt.Sprintf("%s:%d:%d", kind, int(math.Round(g.Progress*5)), g.RelatedInteractions))
			}
			for _, f := range p.Frustrations {
				frs = append(frs, fmt.Sprintf("%s:%d:%d:%d", src[f.Description], f.Occurrences, index(severities, f.Severity)+1, int(f.LastSeen)))
			}
			for _, n := range needs {
				s := fmt.Sprintf("%d:%d", index(needKinds, n.Kind), int(math.Round(n.Confidence*10)))
				if n.Kind == "recovery" {
					s += ":" + src[n.Area]
				}
				ns = append(ns, s)
			}
			for _, r := range recs {
				rs = append(rs, fmt.Sprint(index(priorities, r.Priority)))
			}
			parts = append(parts, strings.Join([]string{
				head,
				fmt.Sprintf("x%d", index(levels, p.Expertise)),
				fmt.Sprintf("t%d-%d", int(p.FirstSeen), int(p.LastSeen)),
				"p" + orDash(prefs, ","),
				"c" + cxPref,
				"g" + orDash(goals, ","),
				"f" + orDash(frs, ","),
				"n" + orDash(ns, ","),
				"r" + orDash(rs, "."),
			}, " "))
		}
		order := []string{}
		for _, p := range e.Profiles() {
			order = append(order, p.UserID[1:])
		}
		row := orDash(parts, " | ") + " ; O " + orDash(order, ".")
		if !ok {
			row = "NOT REFUSED " + row
		}
		out = append(out, row)
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
