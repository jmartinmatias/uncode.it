// The Go monitor on the cases of scripts/monitor_diff.py.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strconv"
	"strings"
	"time"

	mon "github.com/jmartinmatias/uncode.it/implementations/go/level-3/monitor"
)

type kase struct {
	Cooldown   int      `json:"cooldown"`
	Window     int      `json:"window"`
	Thresholds []string `json:"thresholds"`
	Readings   []string `json:"readings"`
}

func ms(t time.Time) int64 { return t.UnixMilli() }

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		clock := time.UnixMilli(0)
		var v *int
		ths := []mon.ThresholdConfig[int]{}
		for i, th := range c.Thresholds {
			k, _ := strconv.Atoi(strings.Trim(th, "<>!"))
			check := func(x int) bool { return x < k }
			if th[0] == '>' {
				check = func(x int) bool { return x > k }
			}
			sev := mon.Warn
			if strings.HasSuffix(th, "!") {
				sev = mon.Critical
			}
			ths = append(ths, mon.ThresholdConfig[int]{Name: fmt.Sprintf("t%d", i), Check: check, Severity: sev})
		}
		m := mon.New(func() (int, error) {
			if v == nil {
				return 0, errors.New("down")
			}
			return *v, nil
		}, mon.Options[int]{Thresholds: ths, Cooldown: time.Duration(c.Cooldown) * time.Millisecond, WindowSize: c.Window,
			Now: func() time.Time { return clock }})
		evs := []string{}
		m.OnReading(func(int) { evs = append(evs, fmt.Sprintf("r%d", ms(clock))) })
		m.OnAlert(func(th mon.ThresholdConfig[int], _ int) {
			evs = append(evs, fmt.Sprintf("a%s@%d", th.Name[1:], ms(clock)))
		})
		m.OnRecovery(func(th mon.ThresholdConfig[int], _ int) { evs = append(evs, "v"+th.Name[1:]) })
		m.OnError(func(error) { evs = append(evs, fmt.Sprintf("e%d", ms(clock))) })
		for _, o := range c.Readings {
			parts := strings.Split(o, ":")
			t, _ := strconv.Atoi(parts[0])
			clock = time.UnixMilli(int64(t))
			if parts[1] == "x" {
				v = nil
			} else {
				x, _ := strconv.Atoi(parts[1])
				v = &x
			}
			m.Check()
		}
		hist := []string{}
		for _, r := range m.History(0) {
			if r.Err != nil {
				hist = append(hist, fmt.Sprintf("%d:x", ms(r.Timestamp)))
			} else {
				hist = append(hist, fmt.Sprintf("%d:%d", ms(r.Timestamp), r.Value))
			}
		}
		status := map[mon.Status]string{mon.Healthy: "h", mon.Degraded: "d", mon.CriticalStatus: "c"}[m.Status()]
		out = append(out, strings.Join(evs, ",")+"/"+status+"/"+strings.Join(hist, ","))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
