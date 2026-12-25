// Package clock plays the cases of a comparison script on the real clock, in short ticks, because a Go
// brick's timers cannot be moved by hand before Go 1.25. All cases are played side by side, so the
// time taken is that of the longest one.
//
// A busy machine must look neither like a disagreement nor like an agreement. Lateness of half a unit
// is seen and the playing is thrown away; lateness of a whole unit or more can look like being in time.
// So an answer counts only when two playings, with units of different length, gave the same one: a fault
// in the brick answers alike each time, a stalled machine does not. Until then the case is played again,
// with longer and longer units, and after ten playings the program fails and says so. How many cases
// answered in two ways is written to standard error: with a quiet machine that is a race in the brick.
//
// A tick here is UNITS of the Lean model's ticks turned round: play the model's tick t at At(2*t) and
// give the brick waits of 2*d-1 units (d > 0), and a timer that runs out at the instant of an event
// comes just before it, as it does in the models. Tick gives the model's tick back.
package clock

import (
	"fmt"
	"os"
	"reflect"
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
	seen := make([][]A, len(cases)) // the answers of the playings that were not late
	todo := make([]int, len(cases))
	for i := range todo {
		todo[i] = i
	}
	units := []time.Duration{4, 5, 6, 8, 12, 16, 24, 32, 48, 64}
	for round := 0; len(todo) > 0; round++ {
		if round == len(units) {
			fmt.Fprintf(os.Stderr, "diff_clock_go: %d cases gave no answer twice in %d playings; the machine is too busy, or the brick answers by chance\n", len(todo), round)
			os.Exit(1)
		}
		var wg sync.WaitGroup
		for _, i := range todo {
			wg.Add(1)
			go func(i int) {
				defer wg.Done()
				p := &Play{Unit: units[round] * time.Millisecond, start: time.Now().Add(20 * time.Millisecond)}
				a := one(p, cases[i])
				p.mu.Lock()
				defer p.mu.Unlock()
				if !p.late {
					seen[i] = append(seen[i], a)
				}
			}(i)
		}
		wg.Wait()
		again := todo[:0:0]
		for _, i := range todo {
			if a, ok := twice(seen[i]); ok {
				answers[i] = a
			} else {
				again = append(again, i)
			}
		}
		todo = again
	}
	two := 0
	for _, s := range seen {
		if len(s) > 2 || len(s) == 2 && !reflect.DeepEqual(s[0], s[1]) {
			two++
		}
	}
	if two > 0 {
		fmt.Fprintf(os.Stderr, "diff_clock_go: %d of %d cases gave more than one answer before one came twice\n", two, len(cases))
	}
	return answers
}

// twice gives the answer that the last playing and one before it agree on.
func twice[A any](seen []A) (A, bool) {
	var none A
	if len(seen) == 0 {
		return none, false
	}
	last := seen[len(seen)-1]
	for _, a := range seen[:len(seen)-1] {
		if reflect.DeepEqual(a, last) {
			return last, true
		}
	}
	return none, false
}
