// The Go web-service on the cases of scripts/web_service_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strconv"
	"strings"

	ws "github.com/jmartinmatias/uncode.it/implementations/go/level-5/web-service"
)

type kase struct {
	Start []string `json:"start"`
	Stop  []string `json:"stop"`
	Ops   []string `json:"ops"`
}

type part struct {
	i           int
	start, stop string
	n           map[byte]int
	calls       *[]string
	unwell      map[int]bool
}

func (p *part) Name() string { return fmt.Sprintf("part%d", p.i) }
func (p *part) go_(kind byte, word string) error {
	k := p.n[kind]
	p.n[kind]++
	*p.calls = append(*p.calls, fmt.Sprintf("%c%d", kind, p.i))
	if k < len(word) && word[k] == '1' {
		return fmt.Errorf("%c%d fails", kind, p.i)
	}
	return nil
}
func (p *part) Start(ctx context.Context) error { return p.go_('s', p.start) }
func (p *part) Stop(ctx context.Context) error  { return p.go_('x', p.stop) }
func (p *part) Healthy() bool                   { return !p.unwell[p.i] }

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	ctx := context.Background()
	out := []string{}
	for _, c := range cases {
		var calls []string
		unwell := map[int]bool{}
		var organs []ws.Organ
		for i := range c.Start {
			organs = append(organs, &part{i: i, start: c.Start[i], stop: c.Stop[i], n: map[byte]int{}, calls: &calls, unwell: unwell})
		}
		svc := ws.New(ws.Config{Name: "diff", Port: 0, Organs: organs})
		var said []string
		for _, op := range c.Ops {
			switch {
			case op == "start" || op == "stop":
				var err error
				if op == "start" {
					err = svc.Start(ctx)
				} else {
					err = svc.Stop(ctx)
				}
				var se *ws.StartError
				var xe *ws.StopError
				switch {
				case err == nil:
					said = append(said, "ok")
				case errors.As(err, &se) || errors.As(err, &xe):
					said = append(said, "fail")
				default:
					said = append(said, "?"+err.Error())
				}
			case op == "health":
				said = append(said, svc.Health().Status)
			default:
				i, _ := strconv.Atoi(op[4:])
				unwell[i] = strings.HasPrefix(op, "sick")
				said = append(said, "-")
			}
		}
		out = append(out, strings.Join(said, " ")+" | "+strings.Join(calls, " "))
		_ = svc.Stop(ctx) // free the port; after the calls were taken
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
