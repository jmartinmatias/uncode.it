// The Go narrative on the cases of scripts/narrative_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"strings"

	narrative "github.com/jmartinmatias/uncode.it/implementations/go/level-10/narrative"
)

type testCase struct {
	Min       int        `json:"min"`
	Threshold float64    `json:"threshold"`
	Lo        float64    `json:"lo"`
	Hi        float64    `json:"hi"`
	Ops       [][]string `json:"ops"`
}

// num is the number in a name: "arc-12" is 12, "e3" is 3, "w7" is 7.
func num(s string) string {
	out := []byte{}
	for i := 0; i < len(s); i++ {
		if s[i] >= '0' && s[i] <= '9' {
			out = append(out, s[i])
		}
	}
	return string(out)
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

func ids(events []narrative.ChronicleEvent) []string {
	out := []string{}
	for _, e := range events {
		out = append(out, e.ID)
	}
	return out
}

func millionths(x float64) int {
	return int(x*1e6 + 0.5)
}

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	letters := map[string]string{"active": "a", "completed": "c", "abandoned": "b"}
	values := map[string]int{"unknown": 0, "low": 1, "moderate": 2, "high": 3}
	severities := map[string]int{"low": 0, "medium": 1, "high": 2}
	out := make([]string, 0, len(cases))
	for _, c := range cases {
		n := narrative.New(narrative.WithChapterMinEvents(c.Min), narrative.WithDriftThreshold(c.Threshold))
		for _, op := range c.Ops {
			switch op[0] {
			case "c":
				t, err := strconv.ParseFloat(op[2], 64)
				if err != nil {
					panic(err)
				}
				_ = n.Chronicle(narrative.ChronicleEvent{Kind: op[3], ID: op[1], Timestamp: t, Title: "t"})
			case "t":
				_, _ = n.TrackArc("arc", op[1], op[2])
			case "a":
				_, _ = n.AdvanceArc(op[1], op[2], op[3])
			case "x":
				_, _ = n.CompleteArc(op[1])
			default:
				_, _ = n.AbandonArc(op[1])
			}
		}
		r, err := n.GenerateReport("r", c.Lo, c.Hi)
		if err != nil {
			panic(err)
		}
		chapters, arcs, drifts := []string{}, []string{}, []string{}
		for _, ch := range n.Chapters() {
			chapters = append(chapters, dots(ids(ch.Events)))
		}
		for _, a := range n.Arcs() {
			arcs = append(arcs, fmt.Sprintf("%s:%s:%s:%d", num(a.ID), letters[a.Status], dots(a.Events), millionths(a.Coherence)))
		}
		for _, d := range n.DetectDrift() {
			drifts = append(drifts, fmt.Sprintf("%s:%d:%d:%s:%s", num(d.ArcID), millionths(d.Deviation), severities[d.Severity], dots(d.Direction), dots(d.Causes)))
		}
		out = append(out, strings.Join([]string{
			"E " + dots(ids(n.Events())),
			"C " + orDash(chapters, "|"),
			"A " + orDash(arcs, ","),
			"D " + orDash(drifts, ","),
			fmt.Sprintf("R %d:%d:%d:%s:%d:%d:%d", r.EventsReviewed, millionths(r.CoherenceScore), values[r.Value], dots(r.Unaligned), r.ChaptersReviewed, r.ArcsTracked, r.DriftsDetected),
		}, " ; "))
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
