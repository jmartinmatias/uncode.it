// The Go race on the cases of scripts/race_diff.py, on the real clock (see scripts/diff_clock_go). The
// cases are played BATCH at a time, and a case begins LEAD ticks after its clock does: thousands of
// goroutines that start and wake at one instant would be late by their number alone.
//
// When a case is over, the work that never finishes is let go. For Race and RaceSettled a channel does it.
// For RaceWithContext only the end of the parent context does, so the functions must be given a child of it.
// Then no goroutine may be left: one that is would be stuck in the race for good. The last row says so.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"runtime"
	"slices"
	"strings"
	"sync"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/race"
	clock "github.com/jmartinmatias/uncode.it/scripts/diff_clock_go"
)

const (
	BATCH = 30
	LEAD  = 2
	HANGS = 10 * time.Second
)

type use struct {
	Start  int      `json:"start"`
	Work   []string `json:"work"`
	Either []string `json:"either"` // the answers a tie may have, the definition's own first
}

type kase struct {
	Settled bool  `json:"settled"`
	Uses    []use `json:"uses"`
}

type failure int

func (f failure) Error() string { return fmt.Sprint(int(f)) }

// ticks is how long a function works, or -1 when it never finishes.
func ticks(work string) (t int) {
	if work == "-" {
		return -1
	}
	_, _ = fmt.Sscan(work[2:], &t)
	return t
}

// seen is what one race shows, use by use: its answers, the calls, who finished, who was cancelled and when.
type seen struct {
	mu                       sync.Mutex
	out                      []string
	called, ended, cancelled [][]string
}

// function is the function at place i. It gives i, with a nil error or its own.
func (s *seen) function(p *clock.Play, c kase, i int, stop chan struct{}) func(context.Context, any) (int, error) {
	return func(ctx context.Context, input any) (int, error) {
		u := input.(int)
		start, work := c.Uses[u].Start, c.Uses[u].Work[i]
		note := func(in [][]string, what string) {
			at := p.Tick() - start
			s.mu.Lock()
			defer s.mu.Unlock()
			in[u][i] += fmt.Sprintf("%s%d@%d", what, i, at)
		}
		note(s.called, "")
		if t := ticks(work); t != 0 {
			due := make(chan struct{})
			if t > 0 && ctx.Done() == nil {
				p.At(2 * (start + t)) // nobody can cancel it
				close(due)
			} else if t > 0 {
				go func() { p.At(2 * (start + t)); close(due) }()
			}
			select {
			case <-due:
			case <-ctx.Done():
				note(s.cancelled, "")
				return i, ctx.Err()
			case <-stop:
				return i, errors.New("the case is over")
			}
		}
		note(s.ended, work[:2])
		if work[:2] == "er" {
			return i, failure(i)
		}
		return i, nil
	}
}

func play(p *clock.Play, c kase, build func(*seen) func(int) (int, error)) *seen {
	s := &seen{out: make([]string, len(c.Uses))}
	for _, u := range c.Uses {
		s.called = append(s.called, make([]string, len(u.Work)))
		s.ended = append(s.ended, make([]string, len(u.Work)))
		s.cancelled = append(s.cancelled, make([]string, len(u.Work)))
	}
	raced := build(s)
	for u := range c.Uses {
		go func() {
			p.At(2 * c.Uses[u].Start)
			v, err := raced(u)
			var f failure
			said := fmt.Sprintf("ok%d", v)
			if errors.As(err, &f) && err == error(f) {
				said = fmt.Sprintf("er%d", int(f))
			} else if err != nil {
				said = err.Error()
			}
			at := p.Tick() - c.Uses[u].Start
			s.mu.Lock()
			defer s.mu.Unlock()
			s.out[u] = fmt.Sprintf("%s@%d", said, at)
		}()
	}
	return s
}

func one(p *clock.Play, c kase) string {
	stop := make(chan struct{})
	defer close(stop)
	n := len(c.Uses[0].Work)
	plain := play(p, c, func(s *seen) func(int) (int, error) {
		var fns []func(any) (int, error)
		for i := range n {
			f := s.function(p, c, i, stop)
			fns = append(fns, func(input any) (int, error) { return f(context.Background(), input) })
		}
		raced := race.Race(fns...)
		if c.Settled {
			raced = race.RaceSettled(fns...)
		}
		return func(u int) (int, error) { return raced(u) }
	})
	cancelling := plain
	if !c.Settled {
		parent, giveUp := context.WithCancel(context.Background())
		defer giveUp()
		cancelling = play(p, c, func(s *seen) func(int) (int, error) {
			var fns []func(context.Context, any) (int, error)
			for i := range n {
				fns = append(fns, s.function(p, c, i, nil))
			}
			raced := race.RaceWithContext(fns...)
			return func(u int) (int, error) { return raced(parent, u) }
		})
	}
	last := 0
	for _, u := range c.Uses {
		last = max(last, u.Start)
		for _, w := range u.Work {
			last = max(last, u.Start+ticks(w))
		}
	}
	p.At(2*last + 2) // all that finishes has finished
	plain.mu.Lock()
	defer plain.mu.Unlock()
	if cancelling != plain {
		cancelling.mu.Lock()
		defer cancelling.mu.Unlock()
	}
	if n == 0 {
		if strings.HasPrefix(plain.out[0], "TypeError: ") && strings.HasPrefix(cancelling.out[0], "TypeError: ") {
			return "refused"
		}
		return plain.out[0] + cancelling.out[0]
	}
	var rows []string
	for u, x := range c.Uses {
		answer := func(s *seen) string {
			if s.out[u] == "" {
				return "-"
			}
			if slices.Contains(x.Either, s.out[u]) {
				return x.Either[0]
			}
			return s.out[u]
		}
		fault := ""
		for i, w := range x.Work {
			if want := fmt.Sprintf("%d@0", i); plain.called[u][i] != want || cancelling.called[u][i] != want {
				fault += fmt.Sprintf(" called %q %q", plain.called[u][i], cancelling.called[u][i])
			}
			if _, end, ok := strings.Cut(cancelling.out[u], "@"); !c.Settled && ok {
				var t int
				_, _ = fmt.Sscan(end, &t)
				if own := ticks(w); (own < 0 || own > t) && cancelling.cancelled[u][i] != fmt.Sprintf("%d@%d", i, t) {
					fault += fmt.Sprintf(" loser %d cancelled %q", i, cancelling.cancelled[u][i])
				}
			}
		}
		if a := answer(cancelling); a != answer(plain) {
			fault += " with a context " + a
		}
		ended := slices.DeleteFunc(slices.Clone(plain.ended[u]), func(w string) bool { return w == "" })
		rows = append(rows, answer(plain)+" | "+strings.Join(ended, " ")+fault)
	}
	return strings.Join(rows, " ; ")
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	for _, c := range cases {
		for u := range c.Uses {
			c.Uses[u].Start += LEAD
		}
	}
	rows := []string{}
	for i := 0; i < len(cases); i += BATCH {
		rows = append(rows, clock.All(cases[i:min(i+BATCH, len(cases))], one)...)
	}
	for end := time.Now().Add(HANGS); runtime.NumGoroutine() > 1; time.Sleep(time.Millisecond) {
		if time.Now().After(end) {
			rows[len(rows)-1] += fmt.Sprintf(" and, over all the cases, %d goroutines never ended", runtime.NumGoroutine()-1)
			break
		}
	}
	if err := json.NewEncoder(os.Stdout).Encode(rows); err != nil {
		panic(err)
	}
}
