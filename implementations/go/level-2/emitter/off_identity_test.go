package emitter

import (
	"strings"
	"testing"
)

// Off takes out the function it is given and nobody else's (25 Dec 2026, BUGS.md row 774). It went by
// the code pointer, which closures of a loop share, and one method of all objects.

type person struct {
	name string
	log  *[]string
}

func (p *person) hear(any) { *p.log = append(*p.log, p.name) }

type card struct { // its method has a value receiver
	name string
	log  *[]string
}

func (c card) hear(any) { *c.log = append(*c.log, c.name) }

type hearer interface{ hear(any) }

type box[T any] struct {
	v   T
	log *[]string
}

func (b *box[T]) hear(any) { *b.log = append(*b.log, "box") }

func plain(any) {}

func told(e *Emitter, log *[]string) string {
	*log = nil
	e.Emit("x", 1)
	return strings.Join(*log, " ")
}

func TestOffTellsClosuresOfALoopApart(t *testing.T) {
	for _, once := range []bool{false, true} {
		e, log, fns := NewEmitter(), []string{}, []HandlerFunc{}
		for _, name := range []string{"a", "b", "c"} {
			fns = append(fns, func(any) { log = append(log, name) })
		}
		for _, fn := range fns {
			if once {
				e.Once("x", fn)
			} else {
				e.On("x", fn)
			}
		}
		e.Off("x", fns[1])
		if got := told(e, &log); got != "a c" {
			t.Fatalf("once %v: told %q, want a and c", once, got)
		}
	}
}

func TestOffTellsOneMethodOfTwoObjectsApart(t *testing.T) {
	e, log := NewEmitter(), []string{}
	ana, ben := &person{"ana", &log}, &person{"ben", &log}
	e.On("x", ana.hear)
	e.On("x", ben.hear)
	e.On("x", ana.hear)
	e.Once("x", ana.hear)
	e.Off("x", ana.hear) // written again: a new function value of the same method and object
	if got := told(e, &log); got != "ben" {
		t.Fatalf("told %q, want ben", got)
	}
	e.Off("x", ana.hear) // nobody's any more
	if got := told(e, &log); got != "ben" {
		t.Fatalf("told %q, want ben", got)
	}
	// Reached through what holds it, and of a generic type.
	type team struct{ *person }
	one, two := &box[int]{1, &log}, &box[int]{1, &log}
	e.On("x", one.hear)
	e.On("x", two.hear)
	e.Off("x", team{ben}.hear)
	e.Off("x", one.hear)
	if got := told(e, &log); got != "box" {
		t.Fatalf("told %q, want one box", got)
	}
	e.Off("x", two.hear)
	if n := len(e.Listeners("x")); n != 0 {
		t.Fatalf("%d left", n)
	}
}

func TestOffTakesOutEverySubscriptionOfTheFunction(t *testing.T) {
	e := NewEmitter()
	e.On("x", plain)
	e.Once("x", plain)
	e.On("x", plain)
	e.Off("x", plain)
	if n := len(e.Listeners("x")); n != 0 {
		t.Fatalf("%d left", n)
	}
	// What Listeners gives can be handed back too; for a Once it took out every other Once.
	log := []string{}
	e.Once("x", func(any) { log = append(log, "first") })
	e.Once("x", func(any) { log = append(log, "second") })
	e.Off("x", e.Listeners("x")[0])
	if got := told(e, &log); got != "second" {
		t.Fatalf("told %q, want second", got)
	}
}

// What Go gives no identity: Off takes out the function that was kept, and otherwise nobody.
func TestOffTouchesNobodyWhenItCannotTell(t *testing.T) {
	log := []string{}
	ana, ben := card{"ana", &log}, card{"ben", &log}
	var viaAna, viaBen hearer = &person{"ana", &log}, &person{"ben", &log}
	for name, two := range map[string][2]func() HandlerFunc{
		"method of a value":                  {func() HandlerFunc { return ana.hear }, func() HandlerFunc { return ben.hear }},
		"method of an interface":             {func() HandlerFunc { return viaAna.hear }, func() HandlerFunc { return viaBen.hear }},
		"method taken in a generic function": {func() HandlerFunc { return taken(1, "ana", &log) }, func() HandlerFunc { return taken(1, "ben", &log) }},
		"closure of a function called anew":  {func() HandlerFunc { return closure("ana", &log) }, func() HandlerFunc { return closure("ben", &log) }},
	} {
		e := NewEmitter()
		kept := two[0]()
		e.On("x", kept)
		e.On("x", two[1]())
		e.Off("x", two[0]())
		if got := told(e, &log); got != "ana ben" {
			t.Fatalf("%s: told %q after an Off that cannot tell", name, got)
		}
		for range 2 { // twice: the second finds nothing, and ben is still not touched
			e.Off("x", kept)
			if got := told(e, &log); got != "ben" {
				t.Fatalf("%s: told %q, want ben", name, got)
			}
		}
	}
}

type named[T any] struct {
	v    T
	name string
	log  *[]string
}

func (n *named[T]) hear(any) { *n.log = append(*n.log, n.name) }

//go:noinline
func taken[T any](v T, name string, log *[]string) HandlerFunc {
	n := &named[T]{v, name, log}
	return n.hear
}

//go:noinline
func closure(name string, log *[]string) HandlerFunc {
	return func(any) { *log = append(*log, name) }
}

// A method that does not use its object, so small that the compiler puts it inside its caller, is still
// known as a method of that object.
type idle struct{ _ int }

var idles int

func (*idle) hear(any) { idles++ }

func TestOffKnowsAMethodThatIsInlined(t *testing.T) {
	e, one, two := NewEmitter(), &idle{}, &idle{}
	e.On("x", one.hear)
	e.On("x", two.hear)
	e.Off("x", one.hear)
	if n := len(e.Listeners("x")); n != 1 {
		t.Fatalf("%d left, want 1", n)
	}
	e.Off("x", two.hear)
	if n := len(e.Listeners("x")); n != 0 {
		t.Fatalf("%d left, want none", n)
	}
}
