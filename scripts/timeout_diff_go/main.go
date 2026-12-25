// The Go timeout on the cases of scripts/timeout_diff.py, on the real clock (see scripts/diff_clock_go).
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
	"runtime"
	"slices"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/timeout"
	clock "github.com/jmartinmatias/uncode.it/scripts/diff_clock_go"
)

type call struct {
	Limit   int    `json:"limit"`
	Work    [3]any `json:"work"` // "v", "e" or "n" (never ends), the instant it ends, its value or error
	Cleanup int    `json:"cleanup"`
}

type kase struct {
	Together bool   `json:"together"`
	Calls    []call `json:"calls"`
}

const (
	long   = 17179870 // a limit from here on is given in real milliseconds, not in the clock's units
	tickMs = 125
)

// wait is ms as a time.Duration, which holds no more than 292 years.
func wait(ms int) time.Duration {
	if ms > math.MaxInt64/1000000 {
		return math.MaxInt64
	}
	return time.Duration(ms) * time.Millisecond
}

var forms = []string{"Timeout", "TimeoutWithContext", "TimeoutWithContext (the work watches its context)"}

// play makes the calls of a case in one form; every instant it uses is the model's tick, two units each.
// It gives a row for each call, and whether the context of each work was done before the work was.
func play(p *clock.Play, c kase, form int) ([]string, []bool) {
	var works sync.WaitGroup
	over := make(chan struct{})
	started, cleaned := make([]atomic.Int32, len(c.Calls)), make([]atomic.Int32, len(c.Calls))
	answers := make([]string, len(c.Calls))
	last := make([]int, len(c.Calls))     // the tick by which the call and its work are over
	wrong := make([]string, len(c.Calls)) // what is wrong with the context the work was given
	told := make([]bool, len(c.Calls))
	one := func(n, began int) {
		x := c.Calls[n]
		kind, end, val := x.Work[0].(string), int(x.Work[1].(float64)), int(x.Work[2].(float64))
		own := []error{errors.New("own"), context.DeadlineExceeded, &timeout.TimeoutError{Message: "the work's"}}[val%3]
		ms := x.Limit
		if x.Limit >= long {
			ms = x.Limit * tickMs
		} else if x.Limit > 0 {
			ms = p.Ms(2*x.Limit - 1)
		}
		work := func(ctx context.Context) (int, error) {
			works.Add(1)
			defer works.Done()
			defer func() { told[n] = ctx.Err() != nil }()
			started[n].Add(1)
			if until, ok := ctx.Deadline(); form > 0 && (!ok || (wait(ms)-time.Until(until)).Abs() > time.Second) {
				wrong[n] = ", but its context has another deadline"
			}
			p.At(2 * began) // says so when the work began late
			switch {
			case kind == "n" && form == 2:
				<-ctx.Done()
				return -1, ctx.Err()
			case kind == "n":
				<-over
				return -1, nil
			case end > 0:
				p.At(2 * (began + end))
			}
			if kind == "e" {
				return -1, own
			}
			return val, nil
		}
		var cleanup []func()
		failing := errors.New("the clean-up failed")
		if x.Cleanup > 0 {
			cleanup = append(cleanup, func() {
				cleaned[n].Add(1)
				if x.Cleanup == 2 {
					panic(failing)
				}
			})
		}
		p.At(2 * began)
		var v int
		var err error
		failed := func() (r any) {
			defer func() { r = recover() }()
			if form == 0 {
				v, err = timeout.Timeout(func() (int, error) { return work(context.Background()) }, ms, cleanup...)
			} else {
				v, err = timeout.TimeoutWithContext(context.Background(), work, ms, cleanup...)
			}
			return nil
		}()
		at := p.Tick()
		var passed *timeout.TimeoutError
		isLimit := errors.As(err, &passed)
		got := fmt.Sprintf("%v, %v, panic %v", v, err, failed)
		switch {
		case timeout.IsTimeout(err) != isLimit:
			got = "IsTimeout is wrong about the error"
		case kind == "e" && err == own && v == -1:
			got = fmt.Sprintf("e%d", val)
		case x.Cleanup == 2 && failed == failing:
			got = "T"
		case isLimit && x.Cleanup == 2: // here and below not the message: it holds the clock's units
			got = "the limit, without the clean-up's panic"
		case isLimit && v == 0 && *passed == timeout.TimeoutError{Duration: wait(ms), Message: fmt.Sprintf("operation timed out after %dms", ms)}:
			got = "T"
		case isLimit && err != own:
			got = "the limit, with another value, duration or message"
		case kind == "v" && failed == nil && err == nil && v == val:
			got = fmt.Sprintf("v%d", val)
		}
		answers[n] = fmt.Sprintf("%s@%d", got, at-began)
		last[n] = max(at, began+end)
	}
	if c.Together {
		var calls sync.WaitGroup
		for n := range c.Calls {
			calls.Add(1)
			go func() { defer calls.Done(); one(n, 0) }()
		}
		calls.Wait()
	} else {
		for n, began := 0, 0; n < len(c.Calls); n++ {
			one(n, began)
			began = p.Tick()
		}
	}
	end := 0
	for _, t := range last {
		end = max(end, t)
	}
	p.At(2*end + 1)
	close(over)
	works.Wait()
	rows := make([]string, len(c.Calls))
	for n := range rows {
		rows[n] = fmt.Sprintf("%s %d %d%s", answers[n], started[n].Load(), cleaned[n].Load(), wrong[n])
	}
	return rows, told
}

// one plays every form side by side: the row they agree on, or the first that says something else.
// Timeout gives the work nothing to look at, so whether it was told is what the other two forms say.
func one(p *clock.Play, c kase) string {
	rows, told := make([]string, len(forms)), make([][]bool, len(forms))
	var wg sync.WaitGroup
	for form := range forms {
		wg.Add(1)
		go func() {
			defer wg.Done()
			of, stop := play(p, c, form)
			rows[form], told[form] = strings.Join(of, " ; "), stop
		}()
	}
	wg.Wait()
	for form, row := range rows {
		if row != rows[0] {
			return fmt.Sprintf("%s: %s (but %s: %s)", forms[form], row, forms[0], rows[0])
		}
	}
	if !slices.Equal(told[1], told[2]) {
		return fmt.Sprintf("told to stop: %v in the one form and %v in the other", told[1], told[2])
	}
	each := strings.Split(rows[0], " ; ")
	for n := range each {
		each[n] += map[bool]string{true: " 1", false: " 0"}[told[1][n]]
	}
	return strings.Join(each, " ; ")
}

// left says what the calls leave behind: goroutines, when every abandoned work has ended, or timers of
// limits that did not pass (25 days here), each of which holds memory until then.
func left() string {
	for tries := 0; runtime.NumGoroutine() > 1; tries++ {
		if tries == 100 {
			return fmt.Sprintf(", and %d goroutines are left", runtime.NumGoroutine()-1)
		}
		time.Sleep(20 * time.Millisecond)
	}
	const calls = 2000
	objects := func() int {
		var m runtime.MemStats
		runtime.GC()
		runtime.ReadMemStats(&m)
		return int(m.HeapObjects)
	}
	before := objects()
	for n := 0; n < calls; n++ {
		timeout.Timeout(func() (int, error) { return n, nil }, long*tickMs)
		timeout.TimeoutWithContext(context.Background(), func(context.Context) (int, error) { return n, nil }, long*tickMs)
	}
	if objects()-before > calls/2 {
		return ", and timers of the brick are left"
	}
	return ""
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	rows := clock.All(cases, one)
	if len(rows) > 0 {
		rows[0] += left()
	}
	if err := json.NewEncoder(os.Stdout).Encode(rows); err != nil {
		panic(err)
	}
}
