// Package clock plays the cases of a comparison script on the real clock, in short ticks, because a Go
// brick's timers cannot be moved by hand before Go 1.25. All cases are played side by side, so the
// time taken is that of the longest one. A case in which anything came half a tick late or more is not
// judged: it is played again with a tick twice as long. When a case is late eight times the program
// fails and says so, so a busy machine never looks like a disagreement, nor like an agreement.
//
// A tick here is UNITS of the Lean model's ticks turned round: play the model's tick t at At(2*t) and
// give the brick waits of 2*d-1 units (d > 0), and a timer that runs out at the instant of an event
// comes just before it, as it does in the models. Tick gives the model's tick back.
package clock

import (
	"fmt"
	"os"
	"sync"
	"time"
)

// Play is one case being played.
type Play struct {
	Unit  time.Duration
	start time.Time
	mu    sync.Mutex
	late  bool
}

// At waits until n units after the start.
func (p *Play) At(n int) {
	due := p.start.Add(time.Duration(n) * p.Unit)
	time.Sleep(time.Until(due))
	if time.Since(due) >= p.Unit/2 {
		p.Late()
	}
}

// Units is the time since the start in whole units. A timer never runs out early, so what is over the
// whole unit is lateness.
func (p *Play) Units() int {
	since := time.Since(p.start)
	if since%p.Unit >= p.Unit/2 {
		p.Late()
	}
	return int(since / p.Unit)
}

// Tick is the time in ticks of the model, two units each, rounded up.
func (p *Play) Tick() int { return (p.Units() + 1) / 2 }

// Late says that this playing of the case cannot be judged.
func (p *Play) Late() {
	p.mu.Lock()
	p.late = true
	p.mu.Unlock()
}

// Ms is n units in whole milliseconds, for a brick that takes its waits so.
func (p *Play) Ms(n int) int { return int(time.Duration(n) * p.Unit / time.Millisecond) }

// All plays every case and gives the answers in the order of the cases.
func All[C, A any](cases []C, one func(*Play, C) A) []A {
	answers := make([]A, len(cases))
	todo := make([]int, len(cases))
	for i := range todo {
		todo[i] = i
	}
	unit := 4 * time.Millisecond
	for round := 0; len(todo) > 0; round++ {
		if round == 8 {
			fmt.Fprintf(os.Stderr, "diff_clock_go: %d cases ran late 8 times; the machine is too busy to judge them\n", len(todo))
			os.Exit(1)
		}
		late := make([]bool, len(cases))
		var wg sync.WaitGroup
		for _, i := range todo {
			wg.Add(1)
			go func(i int) {
				defer wg.Done()
				p := &Play{Unit: unit, start: time.Now().Add(20 * time.Millisecond)}
				answers[i] = one(p, cases[i])
				p.mu.Lock()
				late[i] = p.late
				p.mu.Unlock()
			}(i)
		}
		wg.Wait()
		again := todo[:0:0]
		for _, i := range todo {
			if late[i] {
				again = append(again, i)
			}
		}
		todo = again
		if round > 0 { // the first round over again is short: a stall is usually over by then
			unit *= 2
		}
	}
	return answers
}
