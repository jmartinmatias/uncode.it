// The Go defer on the cases of scripts/defer_diff.py, on the real clock (see scripts/diff_clock_go).
//
// A tick of the case is four units, two for each half tick. A cancel comes at its half tick; the work
// is due one unit after its tick, so after a cancel a hair before that instant and before a cancel just
// after it. A delay of 0 is given as 0, as -50 or not at all, and a cancel at half tick 0 is the next
// statement. Go has other goroutines run between two statements, so a timer of 0 may come first: then the
// work began before the cancel was reached, which is not the case that was asked for, and the playing is
// thrown away.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"runtime"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	deferfn "github.com/jmartinmatias/uncode.it/implementations/go/level-1/defer"
	clock "github.com/jmartinmatias/uncode.it/scripts/diff_clock_go"
)

type work struct {
	Start   int    `json:"start"`
	Delay   int    `json:"delay"`
	Given   string `json:"given"`
	Takes   int    `json:"takes"`
	Fails   bool   `json:"fails"`
	Value   int    `json:"value"`
	Own     bool   `json:"own"`
	Heard   string `json:"heard"`   // now, at the end, or no: never
	Cancels []int  `json:"cancels"` // in half ticks after the start
}

type kase struct {
	Works []work `json:"works"`
}

// one defers one piece of work and cancels it when the case says so.
func one(p *clock.Play, w work) string {
	tick := func() int { return p.Tick()/2 - w.Start }
	delay, due := []int{0}, 4*w.Start
	switch {
	case w.Delay > 0:
		delay, due = []int{p.Ms(4*w.Delay + 1)}, 4*(w.Start+w.Delay)+1
	case w.Given == "none":
		delay = nil
	case w.Given == "below":
		delay = []int{-50}
	}
	// The work was due, no cancel came in time, and it has not begun, or it began late. Is the machine
	// late, or the brick? The clock does not see lateness of a whole unit, so the case is played again
	// in longer units. In the last two, 48 and 64 ms, the answer counts. A brick that is late fails the
	// run either way: with its case, because no answer came twice, or in `exact`.
	doubt := func(late bool) {
		if late && p.Unit < 48*time.Millisecond {
			p.Late()
		}
	}
	boom := errors.New("boom")
	var mu sync.Mutex
	var ran []string
	var reached, begun atomic.Bool // the statement after Defer; the work
	own := make(chan func(), 1)    // the work's own cancel, there as soon as Defer has returned
	fn := func() int {
		begun.Store(true)
		from := p.Units()
		doubt(from > due)
		if w.Delay == 0 && len(w.Cancels) > 0 && w.Cancels[0] == 0 && !reached.Load() {
			p.Late()
		}
		mu.Lock()
		ran = append(ran, fmt.Sprint(tick()))
		mu.Unlock()
		if w.Own {
			(<-own)()
		}
		if w.Takes > 0 {
			p.At(from + 4*w.Takes)
		}
		if w.Fails {
			panic(boom)
		}
		return w.Value
	}
	cancels := w.Cancels

	p.At(4 * w.Start)
	d := deferfn.Defer(fn, delay...)
	reached.Store(true)
	for ; len(cancels) > 0 && cancels[0] == 0; cancels = cancels[1:] {
		d.Cancel()
	}
	own <- d.Cancel

	ask := func() string {
		v, err := d.Await()
		switch {
		case err == nil:
			return fmt.Sprintf("v%d", v)
		case errors.Is(err, deferfn.ErrCancelled):
			return "x"
		case errors.Is(err, boom):
			return fmt.Sprintf("e%d", w.Value)
		}
		return "another error"
	}
	first, settled := "", 0
	heard := make(chan struct{})
	if w.Heard == "now" {
		go func() {
			first, settled = ask(), tick()
			close(heard)
		}()
	}
	for _, h := range cancels {
		p.At(4*w.Start + 2*h)
		doubt(w.Cancels[0] > 2*w.Delay && !begun.Load())
		d.Cancel()
	}
	time.Sleep(time.Duration(4*(w.Delay+w.Takes+1)) * p.Unit) // past the delay and the work
	answer, at := "?", "?"
	if w.Heard != "no" {
		answer = ask()
	}
	mu.Lock()
	defer mu.Unlock()
	if w.Heard == "now" {
		<-heard
		if len(ran) > 0 {
			settled -= w.Takes
		}
		at = fmt.Sprint(settled)
		if first != answer {
			answer = first + ", then " + answer
		}
	}
	if len(ran) == 0 {
		ran = []string{"-"}
	}
	return answer + "@" + at + " ran " + strings.Join(ran, ",")
}

// exact fails when the brick begins its work early or is always late. The clock of the cases forgives
// less than half a unit, whatever the reason. Here there is one processor and the caller is busy for
// half the delay after the call, so a brick that counts from the moment its goroutine starts is late too.
// A busy machine can only make it later: one start in time is enough.
func exact(ms ...int) {
	defer runtime.GOMAXPROCS(runtime.GOMAXPROCS(1))
	delay := time.Duration(0) // when none is given
	if len(ms) > 0 {
		delay = time.Duration(ms[0]) * time.Millisecond
	}
	for i := 0; i < 50; i++ {
		runtime.Gosched() // a new turn, or Go may stop the caller while it is busy
		start := time.Now()
		d := deferfn.Defer(func() time.Duration { return time.Since(start) }, ms...)
		for time.Since(start) < delay/2 {
		}
		begun, _ := d.Await()
		if begun < delay {
			fmt.Fprintf(os.Stderr, "a delay of %v was over after %v\n", delay, begun)
			os.Exit(1)
		}
		if begun < delay+2*time.Millisecond {
			return
		}
	}
	fmt.Fprintf(os.Stderr, "a delay of %v ended more than 2 ms late, 50 times of 50\n", delay)
	os.Exit(1)
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	exact()
	exact(10)
	exact(100)
	// Every piece of work of every case is played side by side, and played again on its own: a case
	// of four would need four in time at once.
	var works []work
	for _, c := range cases {
		works = append(works, c.Works...)
	}
	answers := clock.All(works, one)
	rows := make([]string, len(cases))
	for i, c := range cases {
		rows[i] = strings.Join(answers[:len(c.Works)], " ; ")
		answers = answers[len(c.Works):]
	}
	if err := json.NewEncoder(os.Stdout).Encode(rows); err != nil {
		panic(err)
	}
}
