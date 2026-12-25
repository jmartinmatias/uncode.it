// The Go scheduler on the cases of scripts/scheduler_diff.py, on the real clock (see scripts/diff_clock_go).
//
// Here the cancel comes first when both are due at one instant, the other way round than in the other
// comparisons. So a delay or an interval of d ticks is 2*d units, and a cancel at tick t is played one
// unit before its instant, at 2*t-1. Tick rounds up, so it gives t for both. A run belongs at an even
// unit: at an odd one it was a whole unit late, which the clock cannot see, and is played again.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"runtime"
	"strings"
	"sync"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/scheduler"
	clock "github.com/jmartinmatias/uncode.it/scripts/diff_clock_go"
)

type kase struct {
	Form    string `json:"form"`
	D       int    `json:"d"`
	Value   int    `json:"value"`
	Takes   int    `json:"takes"`
	Bad     []int  `json:"bad"`
	Self    int    `json:"self"`
	Held    int    `json:"held"`
	Cancels []int  `json:"cancels"`
	End     int    `json:"end"`
}

type boom struct{ value int }

func (b boom) Error() string { return fmt.Sprint(b.value) }

// keeps says that the caller keeps the processor busy for a tick after it has made its schedule.
var keeps bool

func one(p *clock.Play, c kase) string {
	var mu sync.Mutex
	var ran []string
	var cancel func()
	made := make(chan struct{}) // closed when there is something to cancel

	task := func() int {
		mu.Lock()
		tick, bad := p.Tick(), c.Bad[len(ran)%len(c.Bad)]
		if p.Units()%2 != 0 {
			p.Late()
		}
		ran = append(ran, fmt.Sprint(tick))
		n := len(ran)
		mu.Unlock()
		if c.Self == n {
			tick += c.Held
			if c.Held > 0 {
				p.At(2 * tick)
			}
			<-made
			cancel()
		}
		if c.Takes > 0 {
			p.At(2 * (tick + c.Takes))
		}
		switch bad {
		case 1:
			panic(boom{c.Value})
		case 2:
			panic(fmt.Sprintf("text %d", c.Value))
		}
		return c.Value
	}
	runs := func() string {
		mu.Lock()
		defer mu.Unlock()
		if len(ran) == 0 {
			return "ran -"
		}
		return "ran " + strings.Join(ran, " ")
	}
	afterTheCall := func() {
		if keeps {
			for since := time.Now(); time.Since(since) < 2*p.Unit; {
			}
		}
	}
	cancels := func() {
		close(made)
		for _, t := range c.Cancels {
			if t > 0 {
				p.At(2*t - 1)
			}
			cancel()
		}
		p.At(2 * c.End)
	}

	p.At(0)
	if c.Form != "once" {
		cancel = scheduler.ScheduleRepeating(func() { task() }, p.Ms(2*c.D)).Stop
		afterTheCall()
		cancels()
		return runs()
	}
	s := scheduler.Schedule(task, p.Ms(2*c.D))
	afterTheCall()
	cancel = s.Cancel
	answer := func() string {
		v, err := s.Await()
		var b boom
		switch {
		case err == nil:
			return fmt.Sprintf("value %d", v)
		case errors.Is(err, scheduler.ErrCancelled):
			return "cancelled"
		case errors.As(err, &b), strings.HasSuffix(err.Error(), fmt.Sprintf(": text %d", c.Value)):
			return fmt.Sprintf("failed %d", c.Value)
		}
		return "another error: " + err.Error()
	}
	told, at := "nothing", 0
	go func() {
		a := answer()
		mu.Lock()
		defer mu.Unlock()
		told, at = a, p.Tick()
	}()
	cancels()
	mu.Lock()
	if told != "nothing" {
		if again := answer(); again != told {
			told += ", then " + again
		}
	}
	if len(ran) > 0 {
		at -= c.Takes
	}
	head := fmt.Sprintf("%s told %d ", told, at)
	mu.Unlock()
	return head + runs()
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	// Two kinds are played on one processor, where the brick's goroutine cannot look before the caller lets go:
	// a delay of 0 cancelled at 0, as then it finds timer and cancel both ready; and, one by one, a dozen
	// whose caller keeps the processor for a tick after the call, as the waiting counts from the call.
	var atOnce, busy, others []int
	for i, c := range cases {
		first := 2
		if len(c.Cancels) > 0 {
			first = c.Cancels[0]
		}
		switch {
		case c.Form == "once" && c.D == 0 && first == 0:
			atOnce = append(atOnce, i)
		case c.D > 0 && first >= 2 && len(busy) < 12:
			busy = append(busy, i)
		default:
			others = append(others, i)
		}
	}
	answers := make([]string, len(cases))
	play := func(which ...int) {
		some := make([]kase, len(which))
		for k, i := range which {
			some[k] = cases[i]
		}
		for k, answer := range clock.All(some, one) {
			answers[which[k]] = answer
		}
	}
	processors := runtime.GOMAXPROCS(1)
	play(atOnce...)
	keeps = true
	for _, i := range busy {
		play(i)
	}
	keeps = false
	runtime.GOMAXPROCS(processors)
	play(others...)
	// Every schedule is over. A goroutine that is left now stays for ever.
	for ms := 0; runtime.NumGoroutine() > 1; ms++ {
		if ms == 5000 {
			panic(fmt.Sprintf("%d goroutines are left when all is over", runtime.NumGoroutine()-1))
		}
		time.Sleep(time.Millisecond)
	}
	if err := json.NewEncoder(os.Stdout).Encode(answers); err != nil {
		panic(err)
	}
}
