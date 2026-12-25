// The Go emitter on the cases of scripts/emitter_diff.py.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"slices"
	"strconv"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/emitter"
)

type kase struct {
	Budgets []int      `json:"budgets"`
	Scripts [][]string `json:"scripts"`
	Ops     []string   `json:"ops"`
}

var names = []string{"a", "", "__proto__", "*", "nobody"}

const star = 3

type null struct{} // data that is there and says nothing, as null is in the other languages

type play struct {
	kase
	e        *emitter.Emitter
	fns      []emitter.HandlerFunc
	people   []*person
	out      []string
	offs     []func() // the unsubscribe function of each subscription; nil for Once, which gives none
	now      []int    // the events being emitted, the innermost last
	emits    int
	atTheEnd bool
	called   []string
	cannot   bool // the case asks for the unsubscribe function of a Once
}

// person is someone whose method listens: Go makes a new function each time it is asked for.
type person struct {
	p *play
	f int
}

func (who *person) listen(d any) { who.p.heard(who.f, d) }

// listeners makes the listener functions of a case, all by one piece of code: closures of a loop, and
// one method of several people.
func (p *play) listeners() {
	for f := range 6 {
		p.fns = append(p.fns, func(d any) { p.heard(f, d) })
		p.people = append(p.people, &person{p, f})
	}
}

func (p *play) handler(digit byte) emitter.HandlerFunc {
	if f := digit - '0'; f%2 == 0 {
		return p.fns[f]
	} else {
		return p.people[f].listen
	}
}

func show(d any) string {
	switch d.(type) {
	case nil:
		return "=n"
	case null:
		return "=z"
	}
	return fmt.Sprintf("=%v", d)
}

func (p *play) heard(f int, d any) {
	if p.atTheEnd {
		p.called = append(p.called, strconv.Itoa(f))
		return
	}
	event := p.now[len(p.now)-1]
	pair, every := d.([]any)
	if every { // a listener of every event is given the event and its data
		event, d = slices.Index(names, pair[0].(string)), pair[1]
	} else if event == star { // an event called "*" is told to them as a plain one
		every = true
	}
	if every {
		if d == (null{}) {
			d = nil
		}
		p.out = append(p.out, fmt.Sprintf("%d*%d%s", f, event, show(d)))
	} else {
		p.out = append(p.out, fmt.Sprintf("%d%s", f, show(d)))
	}
	if p.Budgets[f] == 0 {
		return
	}
	p.Budgets[f]--
	for _, s := range p.Scripts[f] {
		if s == "!" {
			p.out = append(p.out, fmt.Sprintf("!%d", f)) // Emit tells nobody of a panic
			if f%2 == 0 {
				panic(f)
			}
			panic(fmt.Errorf("%d", f))
		}
		p.step(s)
	}
}

func (p *play) step(s string) {
	last := s[len(s)-1:]
	event := star // "*", in a subscription
	if last != "*" {
		event, _ = strconv.Atoi(last)
	}
	switch s[0] {
	case '+':
		p.offs = append(p.offs, p.e.On(names[event], p.handler(s[1])))
	case '1':
		p.e.Once(names[event], p.handler(s[1]))
		p.offs = append(p.offs, nil)
	case '-':
		if i, _ := strconv.Atoi(s[1:]); i >= len(p.offs) {
			return
		} else if p.offs[i] == nil {
			p.cannot = true
		} else {
			p.offs[i]()
		}
	case 'x':
		p.e.Off(names[event], p.handler(s[1]))
	case 'X':
		if p.emits%2 == 0 {
			p.e.Off(names[event])
		} else {
			p.e.Off(names[event], nil)
		}
	case 'C':
		p.e.Clear()
	case '?':
		p.out = append(p.out, fmt.Sprintf("?%s=%d", last, len(p.e.Listeners(names[event]))))
	default:
		data := map[byte]any{'>': p.emits, '~': nil, '0': null{}}[s[0]]
		p.emits++
		p.now = append(p.now, event)
		p.e.Emit(names[event], data)
		p.now = p.now[:len(p.now)-1]
	}
}

// callTheRoll tells everyone who is left, event by event: by emitting it, or by calling what Listeners gives.
func (p *play) callTheRoll(emit bool) {
	for i, name := range names {
		if emit {
			p.e.Emit(name, 0)
			continue
		}
		left := p.e.Listeners(name)
		if i != star {
			left = append(left, p.e.Listeners("*")...)
		}
		for _, fn := range left {
			fn(0)
		}
	}
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	plays := []*play{}
	for i, c := range cases {
		p := &play{kase: c, e: emitter.NewEmitter()}
		p.listeners()
		for _, s := range c.Ops {
			p.step(s)
		}
		p.atTheEnd = true
		p.callTheRoll(i%2 == 0)
		p.callTheRoll(true)
		plays = append(plays, p)
	}
	rows := make([]*string, len(plays)) // nil: not a case for Go
	// Now that all are over: a listener told by the emitter of a later case shows.
	for i, p := range plays {
		if !p.cannot {
			row := strings.Join(p.out, " ") + " / " + strings.Join(p.called, " ")
			rows[i] = &row
		}
	}
	if err := json.NewEncoder(os.Stdout).Encode(rows); err != nil {
		panic(err)
	}
}
