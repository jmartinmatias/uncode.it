// The Go pool on the cases of scripts/pool_diff.py. When the limit is the pool's own and no two who ask
// do so at one instant, a case is played on the real clock (see scripts/diff_clock_go). Else it is played
// by hand: a limit that runs out is a context cancelled by the test, and nothing goes on before every
// asker is at rest. The pool then has no limit of its own, or one of an hour.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"runtime"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/pool"
	clock "github.com/jmartinmatias/uncode.it/scripts/diff_clock_go"
)

type group struct {
	t                  int
	due, steps, atOnce []string
}

func (g *group) UnmarshalJSON(b []byte) error {
	return json.Unmarshal(b, &[]any{&g.t, &g.due, &g.steps, &g.atOnce})
}

type kase struct {
	Size   int     `json:"size"`
	Zero   bool    `json:"zero"` // ask for a size of 0, which means 1
	Slow   bool    `json:"slow"`
	Kind   int     `json:"kind"`
	Limit  *int    `json:"limit"`
	Groups []group `json:"groups"`
}

type resource struct{ id int }

// anyPool is a pool of any type of resource, seen as one of *resource.
type anyPool interface {
	AcquireContext(context.Context) (*resource, error)
	Release(*resource)
	Size() int
	Capacity() int
}

type wrapped[T any] struct {
	*pool.Pool[T]
	in  func(*resource) T
	out func(T) *resource
}

func (w wrapped[T]) AcquireContext(ctx context.Context) (*resource, error) {
	r, err := w.Pool.AcquireContext(ctx)
	if err != nil {
		return nil, err
	}
	return w.out(r), nil
}

func (w wrapped[T]) Release(r *resource) { w.Pool.Release(w.in(r)) }

func wrap[T any](create func() *resource, size, timeoutMs int, in func(*resource) T, out func(T) *resource) anyPool {
	return wrapped[T]{pool.NewPool(func() T { return in(create()) }, size, timeoutMs), in, out}
}

// The kinds of resource. The pool cannot tell those of the last two apart, so it takes back any while one is out.
const (
	pointers = iota
	notComparable
	allEqual
)

type box struct{ inside any }

type answer struct {
	n, tick int
	how     string
	r       *resource
}

// book is what the test sees of one pool. Go's pool has no closing, so nothing is ever destroyed.
type book struct {
	pool    anyPool
	kind    int
	made    []*resource
	mu      sync.Mutex
	answers []answer
	asked   map[int]int // who asked, and when
	held    []*resource
	taken   int // how many answers are already in held
}

func newBook(c kase, timeoutMs int) *book {
	b := &book{asked: map[int]int{}, kind: c.Kind}
	create := func() *resource {
		b.made = append(b.made, &resource{len(b.made)})
		return b.made[len(b.made)-1]
	}
	size := c.Size
	if c.Zero {
		size = 0
	}
	switch c.Kind {
	case notComparable:
		b.pool = wrap(create, size, timeoutMs, func(r *resource) box { return box{[]*resource{r}} },
			func(x box) *resource {
				if rs, ok := x.inside.([]*resource); ok {
					return rs[0]
				}
				return nil
			})
	case allEqual:
		b.pool = wrap(create, size, timeoutMs, func(*resource) int { return 7 }, func(int) *resource { return &resource{7} })
	default:
		b.pool = pool.NewPool(create, size, timeoutMs)
	}
	return b
}

// ask is what an asker does: it may wait. tick gives the instant of its answer.
func (b *book) ask(ctx context.Context, n int, tick func() int, gaveUp ...error) {
	r, err := b.pool.AcquireContext(ctx)
	a := answer{n: n, tick: tick(), r: r}
	if err != nil {
		a.how = "?" + err.Error()
	}
	for _, e := range gaveUp {
		if errors.Is(err, e) {
			a.how = "-"
		}
	}
	b.mu.Lock()
	defer b.mu.Unlock()
	b.answers = append(b.answers, a)
}

func asks(step string) bool { return step[0] == 'a' || step[0] == 'f' }

func number(step string) int {
	n, _ := strconv.Atoi(step[1:])
	return n
}

// collect puts what was handed out since the last time with the resources that are out, by instant and asker.
func (b *book) collect() {
	b.mu.Lock()
	defer b.mu.Unlock()
	fresh := append([]answer{}, b.answers[b.taken:]...)
	b.taken = len(b.answers)
	sort.Slice(fresh, func(i, j int) bool {
		return fresh[i].tick < fresh[j].tick || fresh[i].tick == fresh[j].tick && fresh[i].n < fresh[j].n
	})
	for _, a := range fresh {
		if a.r != nil {
			b.held = append(b.held, a.r)
		}
	}
}

func holds(rs []*resource, r *resource) bool {
	for _, x := range rs {
		if x == r {
			return true
		}
	}
	return false
}

// spare is a resource that is not out.
func (b *book) spare() *resource {
	for _, r := range b.made {
		if !holds(b.held, r) {
			return r
		}
	}
	return &resource{-1}
}

func (b *book) give(step string, spare *resource) {
	if step == "x" || len(b.held) == 0 {
		if b.kind == pointers || b.pool.Size() == b.pool.Capacity() {
			b.pool.Release(spare)
		}
		return
	}
	k := number(step) % len(b.held)
	r := b.held[k]
	b.held = append(b.held[:k:k], b.held[k+1:]...)
	b.pool.Release(r)
}

// token says what happened at tick t (since the answer numbered from, when all instants are one), and
// how things stand then. idle is the pool's own count.
func (b *book) token(in func(i int, a answer) bool, askedBy func(t int) bool, idle int) string {
	b.mu.Lock()
	defer b.mu.Unlock()
	var here []answer
	answered := map[int]bool{}
	for i, a := range b.answers {
		if in(i, a) {
			here = append(here, a)
		}
		answered[a.n] = true
	}
	sort.Slice(here, func(i, j int) bool { return here[i].n < here[j].n })
	var said, line []string
	for _, a := range here {
		said = append(said, fmt.Sprintf("%d%s", a.n, a.how))
	}
	for n := 1; n <= len(b.asked); n++ {
		if t, ok := b.asked[n]; ok && askedBy(t) && !answered[n] {
			line = append(line, strconv.Itoa(n))
		}
	}
	return fmt.Sprintf("%s/%s/%d,%d,%d,0", commas(said), commas(line), idle, b.pool.Capacity()-idle, len(b.made))
}

func commas(xs []string) string {
	if len(xs) == 0 {
		return "-"
	}
	return strings.Join(xs, ",")
}

var buf = make([]byte, 1<<20)

// quiet returns when every other goroutine waits in a select, which here is an asker in line.
func quiet() {
	for {
		all := strings.Split(strings.TrimSpace(string(buf[:runtime.Stack(buf, true)])), "\n\n")
		still := true
		for _, g := range all[1:] { // the first is this one
			if !strings.Contains(strings.SplitN(g, "\n", 2)[0], "[select") {
				still = false
			}
		}
		if still {
			return
		}
		time.Sleep(20 * time.Microsecond)
	}
}

func byHand(c kase) string {
	limit, gaveUp := 0, []error{context.Canceled}
	if c.Slow { // the pool then says of a cancelled asker too that the limit ran out
		limit, gaveUp = 3600*1000, append(gaveUp, pool.ErrAcquireTimeout)
	}
	b := newBook(c, limit)
	cancel := map[int]context.CancelFunc{}
	now := func() int { return 0 }
	ask := func(n int) {
		ctx, stop := context.WithCancel(context.Background())
		cancel[n], b.asked[n] = stop, 0
		b.ask(ctx, n, now, gaveUp...)
	}
	var row []string
	for _, g := range c.Groups {
		from := len(b.answers)
		for _, s := range g.due {
			cancel[number(s)]()
		}
		quiet()
		b.collect()
		spare := b.spare()
		first := len(g.steps) // the first who asks does so in the breath of the caller
		for i, s := range g.steps {
			if asks(s) {
				first = i
				break
			}
		}
		go func() {
			for i, s := range g.steps[:min(first+1, len(g.steps))] {
				if i == first {
					ask(number(s))
				} else {
					b.give(s, spare)
				}
			}
		}()
		quiet()
		for i := first + 1; i < len(g.steps); i++ {
			go ask(number(g.steps[i]))
			quiet()
		}
		for _, s := range g.atOnce {
			cancel[number(s)]()
		}
		quiet()
		b.collect()
		row = append(row, b.token(func(i int, _ answer) bool { return i >= from }, func(int) bool { return true }, b.pool.Size())+b.odd())
	}
	for _, stop := range cancel {
		stop()
	}
	quiet()
	return strings.Join(row, " ")
}

func (b *book) odd() string {
	if b.kind == allEqual {
		return ""
	}
	for i, r := range b.held {
		if holds(b.held[:i], r) || !holds(b.made, r) {
			return "?shared"
		}
	}
	return ""
}

// timed says whether the case can be played on the real clock: nothing in it hangs on which of two
// goroutines comes first.
func timed(c kase) bool {
	last := -1
	for _, g := range c.Groups {
		n := 0
		for _, s := range g.steps {
			if asks(s) {
				n++
			}
		}
		if n > 1 || g.t == last {
			return false
		}
		last = g.t
	}
	return c.Limit != nil && *c.Limit > 0
}

func onTheClock(p *clock.Play, c kase) string {
	b := newBook(c, p.Ms(2**c.Limit-1))
	idle := make([]int, len(c.Groups)) // the pool's count after each group
	odd := ""
	seen := 0
	look := func(upTo int) {
		b.collect()
		odd += b.odd()
		for ; seen < upTo; seen++ {
			idle[seen] = b.pool.Size()
		}
	}
	for i, g := range c.Groups {
		if len(g.steps) == 0 {
			continue // only limits that run out
		}
		p.At(2 * g.t)
		look(i)
		spare := b.spare()
		for _, s := range g.steps {
			if asks(s) {
				b.asked[number(s)] = g.t
				go b.ask(context.Background(), number(s), p.Tick, pool.ErrAcquireTimeout)
			} else {
				b.give(s, spare)
			}
		}
	}
	p.At(2*(c.Groups[len(c.Groups)-1].t+*c.Limit) + 1) // every limit has run out
	look(len(c.Groups))
	var row []string
	for i, g := range c.Groups {
		later := func(a answer) bool { return a.tick > g.t }
		row = append(row, b.at(g.t, later, idle[i]))
	}
	return strings.Join(row, " ") + odd
}

// at is the token of instant t, told afterwards.
func (b *book) at(t int, later func(answer) bool, idle int) string {
	b.mu.Lock()
	all := b.answers
	var until []answer
	for _, a := range all {
		if !later(a) {
			until = append(until, a)
		}
	}
	b.answers = until
	b.mu.Unlock()
	s := b.token(func(_ int, a answer) bool { return a.tick == t }, func(asked int) bool { return asked <= t }, idle)
	b.mu.Lock()
	b.answers = all
	b.mu.Unlock()
	return s
}

func main() {
	var cases, onClock []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	rows := make([]string, len(cases))
	var at []int
	for i, c := range cases {
		if timed(c) {
			onClock, at = append(onClock, c), append(at, i)
		} else {
			rows[i] = byHand(c)
		}
	}
	for i, row := range clock.All(onClock, onTheClock) {
		rows[at[i]] = row
	}
	if err := json.NewEncoder(os.Stdout).Encode(rows); err != nil {
		panic(err)
	}
}
