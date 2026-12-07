// The Go mirror on the cases of scripts/mirror_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"strings"
	"time"

	mirror "github.com/jmartinmatias/uncode.it/implementations/go/level-10/mirror"
)

type testCase struct {
	Th  int             `json:"th"`
	Cap int             `json:"cap"`
	Ops [][]interface{} `json:"ops"`
}

func outcomeName(n int) string { return fmt.Sprintf("Pick K%d now v%d", n/10, n%10) }

func num(id string) string { return strings.SplitN(id, "-", 2)[1] }

func ints(v interface{}) []int {
	out := []int{}
	for _, x := range v.([]interface{}) {
		out = append(out, int(x.(float64)))
	}
	return out
}

func orDash(xs []string) string {
	if len(xs) == 0 {
		return "-"
	}
	return strings.Join(xs, ",")
}

func atoi(s string) int {
	n, err := strconv.Atoi(s)
	if err != nil {
		panic(err)
	}
	return n
}

func main() {
	var cases []testCase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := make([]string, 0, len(cases))
	for _, c := range cases {
		clock := int64(0)
		toldB, toldS := 0, 0
		m := mirror.New(mirror.WithBiasThreshold(c.Th), mirror.WithMaxJournalEntries(c.Cap),
			mirror.WithClock(func() time.Time { return time.Unix(clock, 0) }))
		start := func() {
			if err := m.Attach(mirror.System{ID: "sys", Name: "system"}); err != nil {
				panic(err)
			}
			m.On("bias:detected", func(mirror.Event) { toldB++ })
			m.On("blindspot:found", func(mirror.Event) { toldS++ })
		}
		start()
		said := []string{}
		for _, op := range c.Ops {
			switch op[0].(string) {
			case "t":
				clock = int64(len(m.Decisions()) + 1)
				chain := []mirror.ReasoningStep{}
				for _, raw := range op[3].([]interface{}) {
					s := raw.([]interface{})
					evidence := []string{}
					for _, e := range ints(s[2]) {
						evidence = append(evidence, fmt.Sprintf("e%d", e))
					}
					chain = append(chain, mirror.ReasoningStep{Description: fmt.Sprintf("s%d", int(s[0].(float64))), Evidence: evidence, Confidence: s[1].(float64) / 100})
				}
				alts := []string{}
				for _, a := range ints(op[2]) {
					alts = append(alts, outcomeName(a))
				}
				d, err := m.TraceDecision("d", outcomeName(int(op[1].(float64))), chain, alts...)
				if err != nil {
					panic(err)
				}
				said = append(said, num(d.ID))
			case "b":
				toldB = 0
				bs, err := m.DetectBiases()
				if err != nil {
					panic(err)
				}
				rows := []string{}
				for _, b := range bs {
					ids := []string{}
					for _, id := range b.AffectedDecisions {
						ids = append(ids, num(id))
					}
					switch b.Kind {
					case mirror.Confirmation:
						rows = append(rows, fmt.Sprintf("c:%s:%s", strings.Split(b.Pattern, " ")[1][1:], strings.Join(ids, ".")))
					case mirror.Anchoring:
						rows = append(rows, fmt.Sprintf("a:%s:%s", b.Pattern[1:], strings.Join(ids, ".")))
					default:
						es := []string{}
						for _, e := range strings.Split(b.Pattern, ", ") {
							es = append(es, e[1:])
						}
						rows = append(rows, fmt.Sprintf("r:%s:%s", strings.Join(es, "."), strings.Join(ids, ".")))
					}
				}
				said = append(said, fmt.Sprintf("%s +%d", orDash(rows), toldB))
			case "s":
				toldS = 0
				ss, err := m.FindBlindSpots()
				if err != nil {
					panic(err)
				}
				rows := []string{}
				for _, s := range ss {
					switch s.Kind {
					case mirror.Assumed:
						rows = append(rows, "A:"+s.Subject[1:])
					case mirror.Unexplored:
						w := strings.Split(s.Subject, " ")
						rows = append(rows, fmt.Sprintf("U:%d", 10*atoi(w[1][1:])+atoi(w[3][1:])))
					default:
						rows = append(rows, fmt.Sprintf("N:%s@%d", s.Subject[1:], s.LastConsidered.Unix()))
					}
				}
				said = append(said, fmt.Sprintf("%s +%d", orDash(rows), toldS))
			case "j":
				if _, err := m.WriteJournal("entry"); err != nil {
					panic(err)
				}
				rows := []string{}
				for _, e := range m.Journal() {
					rows = append(rows, fmt.Sprintf("%s=%d/%d", num(e.ID), len(e.BiasesFound), len(e.BlindSpotsFound)))
				}
				said = append(said, strings.Join(rows, ","))
			default:
				m.Destroy()
				start()
				said = append(said, "ok")
			}
		}
		out = append(out, strings.Join(said, " ; "))
	}
	if err := json.NewEncoder(os.Stdout).Encode(out); err != nil {
		panic(err)
	}
}
