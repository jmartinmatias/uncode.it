// The Go bug-detector on the cases of scripts/bug_detector_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"strconv"
	"strings"
	"time"

	bd "github.com/jmartinmatias/uncode.it/implementations/go/level-4/bug-detector"
)

type kase struct {
	Cooldown  int      `json:"cooldown"`
	Threshold int      `json:"threshold"`
	Reset     int      `json:"reset"`
	Recover   int      `json:"recover"`
	Rules     []string `json:"rules"`
	Probes    []string `json:"probes"`
}

var sev = map[byte]bd.Severity{'i': bd.SeverityInfo, 'w': bd.SeverityWarn, 'c': bd.SeverityCritical}

func join(xs []int) string {
	s := make([]string, len(xs))
	for i, x := range xs {
		s[i] = strconv.Itoa(x)
	}
	return strings.Join(s, ",")
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	ctx := context.Background()
	out := []string{}
	for _, c := range cases {
		clock := time.UnixMilli(0)
		cur := ""
		var alerts, recov []int
		probe := func(ctx context.Context) bd.ProbeResult {
			if cur == "e" {
				return bd.ProbeResult{Err: errors.New("down")}
			}
			return bd.ProbeResult{Value: cur}
		}
		rules := make([]bd.DetectionRule, len(c.Rules))
		for i, r := range c.Rules {
			i := i
			rule := bd.DetectionRule{Name: strconv.Itoa(i), Severity: sev[r[0]], Check: func(p bd.ProbeResult) bool {
				s, ok := p.Value.(string)
				return ok && s[i] == '1'
			}}
			switch m := r[1:]; m[0] {
			case 'c':
				rule.Consecutive, _ = strconv.Atoi(m[1:])
			case 'w':
				parts := strings.Split(m[1:], ".")
				size, _ := strconv.Atoi(parts[0])
				thr, _ := strconv.Atoi(parts[1])
				rule.Window = &bd.WindowConfig{Size: size, Threshold: thr}
			}
			rules[i] = rule
		}
		d := bd.New("diff", probe, rules, func(a bd.Alert) {
			n, _ := strconv.Atoi(a.Rule)
			alerts = append(alerts, n)
		},
			bd.WithCooldown(time.Duration(c.Cooldown)*time.Millisecond), bd.WithCircuitBreaker(c.Threshold, c.Reset),
			bd.WithRecoveryReadings(c.Recover), bd.WithClock(func() time.Time { return clock }),
			bd.WithOnRecovery(func(a bd.Alert) {
				n, _ := strconv.Atoi(a.Rule)
				recov = append(recov, n)
			}))
		said := []string{}
		for _, p := range c.Probes {
			parts := strings.SplitN(p, ":", 2)
			t, _ := strconv.Atoi(parts[0])
			clock, cur = time.UnixMilli(int64(t)), parts[1]
			alerts, recov = nil, nil
			r := d.Check(ctx)
			if errors.Is(r.Err, bd.ErrCircuitOpen) {
				said = append(said, "-")
			} else {
				said = append(said, join(alerts)+"/"+join(recov)+"/"+string(d.State()))
			}
		}
		out = append(out, strings.Join(said, " "))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
