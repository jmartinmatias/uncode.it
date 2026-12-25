// The Go throttle on the cases of scripts/throttle_diff.py. That script builds this program with the
// throttle's import of "time" pointed at the package hand here, a clock moved by hand; not a word else
// of the throttle is changed. Without that the throttle runs on the real clock and the answers are wrong.
package main

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"strconv"
	"strings"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/throttle"
	"github.com/jmartinmatias/uncode.it/scripts/throttle_diff_go/hand"
)

type kase struct {
	D        int      `json:"d"`
	Leading  bool     `json:"leading"`
	Trailing bool     `json:"trailing"`
	First    bool     `json:"first"`
	Takes    float64  `json:"takes"`
	Late     [][2]int `json:"late"`
	Events   [][4]any `json:"events"`
}

const instant = 126 * time.Millisecond // even: the function of a case may take half of one

type thrown struct{ by int } // what the function of a case panics with

func one(c kase) string {
	hand.Reset()
	if !c.Trailing {
		hand.Most = 0
	}
	hand.Late = func() (sum time.Duration) {
		for _, l := range c.Late {
			if time.Duration(l[0])*instant <= hand.Since() {
				sum += time.Duration(l[1]) * instant
			}
		}
		return sum
	}
	marks, back, lost, fired, calls := map[int]string{}, map[int]bool{}, map[int]bool{}, []string{}, 0
	var f *throttle.Throttled
	call := func(a int) {
		calls++
		args := []any{a, 2 * a}
		defer func() { back[a] = true }()
		f.Call(args...)
		args[0], args[1] = -1, -1 // the slice is the caller's again
	}
	cancel := func() {
		f.Cancel()
		hand.Spare += hand.ToCome()
	}
	f = throttle.Throttle(func(args ...any) {
		a, tag := args[0].(int), ""
		if len(args) != 2 || args[1] != 2*a {
			tag = "?"
		}
		if !back[a] {
			tag += "+"
		}
		fired = append(fired, fmt.Sprintf("%d%s@%s", a, tag, strconv.FormatFloat(float64(hand.Since())/float64(instant), 'f', -1, 64)))
		if marks[a] == "x" || marks[a] == "b" {
			cancel()
		}
		if marks[a] == "c" || marks[a] == "b" {
			call(a + 100)
		}
		if c.Takes > 0 {
			hand.RunTo(hand.Since() + time.Duration(c.Takes*float64(instant)))
		}
		if marks[a] == "!" {
			lost[a] = true
			panic(thrown{a})
		}
	}, int((float64(c.D)-c.Takes)*float64(instant/time.Millisecond)), throttle.Options{Leading: &c.Leading, Trailing: c.Trailing})
	// threw does step, and says whether a panic of the function came out of it.
	threw := func(step func()) (did bool) {
		defer func() {
			if p := recover(); p != nil {
				delete(lost, p.(thrown).by)
				did = true
			}
		}()
		step()
		return false
	}
	play := func(kind string, a int) {
		threw(func() {
			if kind == "c" {
				call(a)
			} else {
				cancel()
			}
		})
	}
	for _, e := range c.Events {
		kind, at, a := e[0].(string), time.Duration(e[1].(float64))*instant, int(e[2].(float64))
		marks[a] = e[3].(string)
		if c.First { // timers set before any other, so of two that are due at once they come first
			hand.Event(at, func() { play(kind, a) })
			continue
		}
		for threw(func() { hand.RunTo(at) }) {
		}
		play(kind, a)
	}
	for threw(func() { hand.RunTo(math.MaxInt64) }) { // run out
	}
	if len(fired) == 0 {
		fired = []string{"-"}
	}
	row := fmt.Sprintf("%s of %d", strings.Join(fired, " "), calls)
	if len(lost) > 0 {
		row += fmt.Sprintf(", %d errors never came out", len(lost))
	}
	if hand.Spare > 0 {
		row += fmt.Sprintf(", %d timers too many", hand.Spare)
	}
	return row
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	rows := []string{}
	for _, c := range cases {
		rows = append(rows, one(c))
	}
	if err := json.NewEncoder(os.Stdout).Encode(rows); err != nil {
		panic(err)
	}
}
