// The Go circuit breaker on the cases of scripts/circuit_breaker_diff.py. The package keeps its clock and
// its counts to itself; this driver reaches both through their addresses, so that time stands
// exactly where the case says.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"reflect"
	"time"
	"unsafe"

	circuitbreaker "github.com/jmartinmatias/uncode.it/implementations/go/level-2/circuit-breaker"
)

const tick = 125 * time.Millisecond

type kase struct {
	Fail     int      `json:"fail"`
	Succ     int      `json:"succ"`
	Wait     int      `json:"wait"`
	Listener int      `json:"listener"`
	Defaults bool     `json:"defaults"`
	Events   [][3]any `json:"events"`
}

// boom is the work's own error; it carries the number of its call.
type boom int

func (b boom) Error() string { return fmt.Sprint("boom ", int(b)) }

// job is the work of one call: over at once when end is nil, or out until something comes over end.
type job struct {
	n    int
	ok   bool
	out  chan struct{} // closed once the work runs and stays out
	end  chan bool
	back chan string // what the caller gets back
}

// private gives the address of a field the package keeps to itself.
func private[T any](cb *circuitbreaker.CircuitBreaker, name string) *T {
	return (*T)(unsafe.Pointer(reflect.ValueOf(cb).Elem().FieldByName(name).UnsafeAddr()))
}

func one(i int, c kase) []string {
	log := []string{}
	say := func(format string, args ...any) { log = append(log, fmt.Sprintf(format, args...)) }
	now := 0
	var cb *circuitbreaker.CircuitBreaker
	look := func() string {
		state := cb.State()
		count, good, mark := *private[int](cb, "failures"), *private[int](cb, "successes"), ""
		switch state {
		case circuitbreaker.HalfOpen:
			return fmt.Sprintf("%v+%d", state, good)
		case circuitbreaker.Open:
			return state.String()
		}
		if good != 0 {
			mark = fmt.Sprintf("+%d", good)
		}
		if count >= c.Fail {
			mark += "!"
		}
		return fmt.Sprintf("%v:%d%s", state, count, mark)
	}
	var told func(from, to circuitbreaker.State)
	if c.Listener > 0 {
		told = func(from, to circuitbreaker.State) {
			say("%v>%v@%d", from, to, now)
			if c.Listener == 2 {
				say("(%s)", look())
			}
		}
	}
	work := func(input any) (any, error) {
		j := input.(*job)
		say("run%d", j.n)
		if j.end != nil {
			close(j.out)
			j.ok = <-j.end
		}
		switch {
		case j.ok:
			return j.n, nil
		case j.n%3 == 0:
			panic(boom(j.n))
		default:
			return nil, boom(j.n)
		}
	}
	fail, succ, wait := c.Fail, c.Succ, time.Duration(c.Wait)*tick
	if c.Defaults {
		fail, succ, wait = 0, 0, 0 // an option left out is 0
	}
	if i%2 == 0 { // the two ways to make one
		cb = circuitbreaker.New(work, circuitbreaker.Options{FailureThreshold: fail, SuccessThreshold: succ, TimeoutMs: int(wait.Milliseconds()), OnStateChange: told})
	} else {
		cb = circuitbreaker.NewWithOptions(work, circuitbreaker.WithFailureThreshold(fail), circuitbreaker.WithSuccessThreshold(succ),
			circuitbreaker.WithTimeout(wait), circuitbreaker.WithOnStateChange(told))
	}
	*private[func() time.Time](cb, "now") = func() time.Time { return time.Unix(0, 0).Add(time.Duration(now) * tick) }

	call := func(j *job) (back string) {
		defer func() {
			if p := recover(); p != nil {
				back = fmt.Sprintf("err%d", int(p.(boom)))
			}
		}()
		got, err := cb.Call(j)
		var b boom
		switch {
		case errors.Is(err, circuitbreaker.ErrOpenCircuit):
			return fmt.Sprintf("no%d", j.n)
		case errors.As(err, &b):
			return fmt.Sprintf("err%d", int(b))
		}
		return fmt.Sprintf("ok%v", got)
	}
	// One goroutine goes on at a time: this one waits until the call is out, or over.
	out := map[int]*job{}
	for _, e := range c.Events {
		n := int(e[2].(float64))
		now = int(e[1].(float64))
		switch e[0] {
		case "o", "x":
			say("%s", call(&job{n: n, ok: e[0] == "o"}))
		case "b":
			j := &job{n: n, out: make(chan struct{}), end: make(chan bool), back: make(chan string, 1)}
			go func() { j.back <- call(j) }()
			select {
			case <-j.out:
				out[n] = j
			case back := <-j.back:
				say("%s", back)
			}
		case "g", "f":
			if j := out[n]; j != nil {
				j.end <- e[0] == "g"
				say("%s", <-j.back)
			}
		case "r":
			cb.Reset()
		default:
			say("[%s]", look())
		}
	}
	return log
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	rows := make([][]string, len(cases))
	for i, c := range cases {
		rows[i] = one(i, c)
	}
	if err := json.NewEncoder(os.Stdout).Encode(rows); err != nil {
		panic(err)
	}
}
