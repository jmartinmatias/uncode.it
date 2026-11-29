// The Go notification-system on the cases of scripts/notification_diff.py.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"strings"
	"sync"
	"time"

	ns "github.com/jmartinmatias/uncode.it/implementations/go/level-4/notification-system"
)

type kase struct {
	Quiet [][]int `json:"quiet"`
	Pref  []*int  `json:"pref"`
	Ops   [][]any `json:"ops"`
}

var channels = []string{"email", "sms", "push", "webhook"}

func num(v any) int { return int(v.(float64)) }

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	ctx := context.Background()
	out := []string{}
	for _, c := range cases {
		var mu sync.Mutex
		clock := 0
		now := func() time.Time { mu.Lock(); defer mu.Unlock(); return time.Unix(int64(clock)*60, 0).UTC() }
		var sent, held []string
		s := ns.New(ns.WithClock(now), ns.WithRetries(0), ns.WithDefaultChannel("email"))
		s.RegisterTemplate("t", ns.TemplateConfig{Subject: "s", Body: "{{.id}}"})
		for i, name := range channels {
			i := i
			s.RegisterChannel(name, func(_ context.Context, _, _, body string) error {
				mu.Lock()
				sent = append(sent, fmt.Sprintf("%s/%d/%d", body, i, clock))
				mu.Unlock()
				return nil
			})
		}
		for u := 0; u < 3; u++ {
			q, p := c.Quiet[u], c.Pref[u]
			if q != nil || p != nil {
				pr := ns.UserPreferences{Enabled: true}
				if q != nil {
					pr.QuietStart, pr.QuietEnd = q[0], q[1]
				}
				if p != nil {
					pr.Channel = channels[*p]
				}
				s.SetPreferences(fmt.Sprintf("u%d", u), pr)
			}
		}
		keys := map[int]string{}
		for _, op := range c.Ops {
			mu.Lock()
			clock = num(op[1])
			mu.Unlock()
			switch op[0] {
			case "S", "D":
				m := ns.Notification{To: []string{fmt.Sprintf("u%d", num(op[3]))}, Template: "t",
					Data: map[string]any{"id": num(op[2])}, Priority: ns.PriorityNormal}
				if num(op[4]) == 1 {
					m.Priority = ns.PriorityUrgent
				}
				if op[5] != nil {
					m.Channel = channels[num(op[5])]
				}
				if op[0] == "S" {
					rs, _ := s.Send(ctx, m)
					for _, r := range rs {
						if !r.DeliverAt.IsZero() {
							held = append(held, fmt.Sprintf("h%d@%d", num(op[2]), r.DeliverAt.Unix()/60))
						}
					}
				} else {
					keys[num(op[7])] = s.Schedule(m, time.Unix(int64(num(op[6]))*60, 0).UTC())
				}
			case "C":
				s.Cancel(keys[num(op[2])])
			default:
				s.RunDue(ctx)
			}
		}
		mu.Lock()
		all := append(held, sent...)
		if len(all) == 0 {
			out = append(out, "none")
		} else {
			out = append(out, strings.Join(all, " "))
		}
		mu.Unlock()
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
