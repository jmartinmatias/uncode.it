// The Go retry, Retry and RetryWithContext, on the cases of scripts/retry_diff.py, on the real clock (see
// scripts/diff_clock_go). A tick is 4 units, 16 ms and more, so that a busy machine is seldom a whole tick
// late. Each wait is measured on its own, from the end of the attempt before it: the lateness of one wait
// is not added to the next.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"slices"
	"strings"
	"sync"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/retry"
	clock "github.com/jmartinmatias/uncode.it/scripts/diff_clock_go"
)

type outcome struct {
	ID   int  `json:"id"`
	OK   bool `json:"ok"`
	Took int  `json:"took"`
}

type use struct {
	Start int       `json:"start"`
	Outs  []outcome `json:"outs"`
}

type kase struct {
	Limit   *int   `json:"limit"`
	Base    *int   `json:"base"`
	Backoff string `json:"backoff"`
	Should  *struct {
		Refused []int `json:"refused"`
		From    int   `json:"from"`
		Shown   bool  `json:"shown"`
	} `json:"should"`
	Notes bool  `json:"notes"`
	Uses  []use `json:"uses"`
}

type failure struct{ id int }

func (f *failure) Error() string { return fmt.Sprintf("e%d", f.id) }

const units = 4 // in a tick

type callers struct{} // the key of a value in the caller's context

// bareTick: a call with no options waits the default 1000 ms, 8 ticks of 125 ms as in the other languages.
const bareTick = 125 * time.Millisecond

// play runs every use of the case at once, with the same options, and gives what was seen.
func play(p *clock.Play, c kase, withContext bool) string {
	bare := c.Limit == nil && c.Base == nil && c.Backoff == "" && c.Should == nil && !c.Notes
	tick := units * p.Unit
	if bare {
		tick = bareTick
	}
	since := func(t time.Time) int {
		d := time.Since(t)
		if d%tick >= tick/2 {
			p.Late()
		}
		return int(d / tick)
	}
	// Both are written by the goroutine of their own use only.
	traces := make([][]string, len(c.Uses))
	ended := make([]time.Time, len(c.Uses)) // when the last attempt ended, or when the use began
	// say writes the time that has gone by since the last attempt ended, if any has or if it is a wait
	// between two attempts, and then what is said.
	say := func(i int, between bool, said string) {
		if gone := since(ended[i]); gone != 0 || between {
			traces[i] = append(traces[i], fmt.Sprintf("+%d", gone))
			ended[i] = time.Now()
		}
		traces[i] = append(traces[i], said)
	}
	useOf := map[int]int{}
	for i, u := range c.Uses {
		for _, o := range u.Outs {
			useOf[o.ID] = i
		}
	}
	mark := func(sign string, err error, k int) {
		var f *failure
		if !errors.As(err, &f) {
			panic(fmt.Sprintf("a callback was given %v", err))
		}
		say(useOf[f.id], false, fmt.Sprintf("%s%d:%d", sign, k, f.id))
	}
	var opts []retry.Options
	if !bare {
		o := retry.Options{Backoff: c.Backoff}
		if c.Limit != nil {
			o.MaxAttempts = *c.Limit
		}
		if c.Base != nil {
			o.DelayMs = p.Ms(units * *c.Base)
		}
		if s := c.Should; s != nil {
			o.ShouldRetry = func(err error, k int) bool {
				var f *failure
				if s.Shown {
					mark("?", err, k)
				}
				return errors.As(err, &f) && !slices.Contains(s.Refused, f.id) && (s.From == 0 || k < s.From)
			}
		}
		if c.Notes {
			o.OnRetry = func(err error, k int) { mark("!", err, k) }
		}
		opts = []retry.Options{o}
	}
	ctx := context.WithValue(context.Background(), callers{}, true) // never cancelled
	var wg sync.WaitGroup
	for i, u := range c.Uses {
		wg.Add(1)
		go func(i int, u use) {
			defer wg.Done()
			time.Sleep(time.Duration(u.Start) * tick)
			n := 0
			ended[i] = time.Now()
			var last error
			operation := func() (int, error) {
				o := u.Outs[n]
				n++
				say(i, n > 1, fmt.Sprint(n))
				time.Sleep(time.Duration(o.Took) * tick)
				ended[i] = time.Now()
				if o.OK {
					return o.ID, nil
				}
				last = &failure{o.ID}
				return -1, last
			}
			var v int
			var err error
			if withContext {
				v, err = retry.RetryWithContext(ctx, func(got context.Context) (int, error) {
					if got.Value(callers{}) == nil {
						panic("the work was not given the caller's context")
					}
					return operation()
				}, opts...)
			} else {
				v, err = retry.Retry(operation, opts...)
			}
			var f *failure
			switch {
			case err == nil:
				say(i, false, fmt.Sprintf("= v%d", v))
			case errors.Is(err, last) && errors.As(err, &f): // the very error of the last attempt
				say(i, false, fmt.Sprintf("= e%d", f.id))
			default:
				say(i, false, fmt.Sprintf("= another error: %v", err))
			}
		}(i, u)
	}
	wg.Wait()
	rows := make([]string, len(traces))
	for i, t := range traces {
		rows[i] = strings.Join(t, " ")
	}
	return strings.Join(rows, " ; ")
}

func one(p *clock.Play, c kase) [2]string {
	tooLong := 10*time.Second + 200*units*p.Unit // far more than any case takes when its waits are right
	watch := time.AfterFunc(tooLong, func() {
		text, _ := json.Marshal(c)
		fmt.Fprintf(os.Stderr, "%s\nthis case was not over after %v: a wait is far too long\n", text, tooLong)
		os.Exit(1)
	})
	defer watch.Stop()
	var both [2]string
	var wg sync.WaitGroup
	for i := range both {
		wg.Add(1)
		go func() {
			defer wg.Done()
			both[i] = play(p, c, i == 1)
		}()
	}
	wg.Wait()
	return both
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	if err := json.NewEncoder(os.Stdout).Encode(clock.All(cases, one)); err != nil {
		panic(err)
	}
}
