// The Go stream on the cases of scripts/stream_diff.py. An element is an int, or the [2]any that Zip makes.
package main

import (
	"encoding/json"
	"fmt"
	"maps"
	"os"
	"strconv"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/stream"
)

type kase struct {
	Streams [][]string `json:"streams"`
	Reads   [][]string `json:"reads"`
}

func num(s string) int {
	n, err := strconv.Atoi(s)
	if err != nil {
		panic(err)
	}
	return n
}

// numbers reads the numbers after the letter of a function or test.
func numbers(w string) []int {
	var out []int
	for _, x := range strings.FieldsFunc(w[1:], func(r rune) bool { return r == ',' }) {
		out = append(out, num(x))
	}
	return out
}

func total(v any) int {
	if p, ok := v.([2]any); ok {
		return total(p[0]) + total(p[1])
	}
	return v.(int)
}

func each(f func(int) int, v any) any {
	if p, ok := v.([2]any); ok {
		return [2]any{each(f, p[0]), each(f, p[1])}
	}
	return f(v.(int))
}

func mod(x, m int) int { return ((x % m) + m) % m }

func fn(w string) func(any) any {
	k := numbers(w)
	switch w[0] {
	case 's':
		return func(v any) any { return total(v) }
	case 'a':
		return func(v any) any { return each(func(x int) int { return x + k[0] }, v) }
	case 'x':
		return func(v any) any { return each(func(x int) int { return x * k[0] }, v) }
	case 'k':
		return func(v any) any { return each(func(x int) int { return mod(x*k[0]+k[1], k[2]) }, v) }
	}
	return func(v any) any { return v }
}

func test(w string) func(any) bool {
	k := numbers(w)
	switch w[0] {
	case 'm':
		return func(v any) bool { return mod(total(v), k[0]) == k[1] }
	case 'g':
		return func(v any) bool { return total(v) > k[0] }
	}
	return func(any) bool { return w == "y" }
}

func show(v any) string {
	if p, ok := v.([2]any); ok {
		return "(" + show(p[0]) + ":" + show(p[1]) + ")"
	}
	return strconv.Itoa(v.(int))
}

func showAll(vs []any) string {
	if len(vs) == 0 {
		return "-"
	}
	s := make([]string, len(vs))
	for i, v := range vs {
		s[i] = show(v)
	}
	return strings.Join(s, ",")
}

// stopped is what a function of the case panics with when it is called once too often.
type stopped struct{}

// readAll reads s to its end; ok is false when a function of the case stopped the read.
func readAll(s *stream.Stream[any]) (xs []any, ok bool) {
	defer func() {
		if r := recover(); r != nil {
			if _, is := r.(stopped); !is {
				panic(r)
			}
		}
	}()
	return s.ToArray(), true
}

const theTest, theStepAfter = -1, -2 // the numbers under which their calls are counted

func one(c kase) string {
	calls := map[int]int{}
	stop := map[int]int{} // at which call a function panics
	count := func(j int) {
		calls[j]++
		if calls[j] > 5000 {
			fmt.Fprintln(os.Stderr, "a read does not end:", c)
			os.Exit(1)
		}
		if at, ok := stop[j]; ok && calls[j] >= at {
			panic(stopped{})
		}
	}
	counted := func(j int, f func(any) any) func(any) any {
		return func(v any) any { count(j); return f(v) }
	}
	countedTest := func(j int, f func(any) bool) func(any) bool {
		return func(v any) bool { count(j); return f(v) }
	}
	showCalls := func() string {
		var s []string
		for j, w := range c.Streams {
			if w[0] == "i" || w[0] == "m" {
				s = append(s, strconv.Itoa(calls[j]))
			}
		}
		if len(s) == 0 {
			return "-"
		}
		return strings.Join(s, ".")
	}
	zip := func(a, b *stream.Stream[any]) *stream.Stream[any] {
		return stream.MapTo(stream.Zip(a, b), func(p [2]any) any { return p })
	}
	var made []*stream.Stream[any]
	// A stream with an odd number is made with the function's other name, where Go has two.
	for j, w := range c.Streams {
		var s *stream.Stream[any]
		switch w[0] {
		case "r":
			s = stream.Repeat[any](num(w[1]))
		case "i", "g":
			if j%2 == 1 {
				s = stream.Generate[any](num(w[1]), counted(j, fn(w[2])))
			} else {
				s = stream.Infinite[any](num(w[1]), counted(j, fn(w[2])))
			}
		case "m":
			if j%2 == 1 {
				s = stream.MapTo(made[num(w[1])], counted(j, fn(w[2])))
			} else {
				s = made[num(w[1])].Map(counted(j, fn(w[2])))
			}
		case "s":
			s = made[num(w[1])].Skip(num(w[2]))
		default:
			s = zip(made[num(w[1])], made[num(w[2])])
		}
		made = append(made, s)
	}

	// reader makes a read: stops says at which call a function panics, after is the step after a filter.
	reader := func(kind string, s *stream.Stream[any], n int, stops map[int]int, after string) func() string {
		var got []any
		if kind != "t" {
			s = s.Map(func(v any) any { got = append(got, v); return v }) // writes down what came out, also when the read is stopped
		}
		s = s.Take(n) // a stream too, in Go: `again` reads the same one
		return func() string {
			got = nil
			maps.Copy(stop, stops)
			xs, whole := readAll(s)
			text := showAll(xs)
			if !whole {
				text = showAll(got) + "!"
			}
			if whole || kind != "b" {
				text += ";" + showCalls()
			}
			if kind == "f" {
				text += ";" + strconv.Itoa(calls[theTest])
				if after[0] == 'm' || after[0] == 'q' {
					text += ";" + strconv.Itoa(calls[theStepAfter])
				}
			}
			return text
		}
	}
	filtered := func(s *stream.Stream[any], p, after string) *stream.Stream[any] {
		s = s.Filter(countedTest(theTest, test(p)))
		switch arg := after[1:]; after[0] {
		case 's':
			return s.Skip(num(arg))
		case 'm':
			return s.Map(counted(theStepAfter, fn(arg)))
		case 'q':
			return s.Filter(countedTest(theStepAfter, test(arg)))
		case 'z':
			return zip(s, made[num(arg)])
		}
		return s
	}

	out := []string{showCalls()}
	var read func() string
	for _, w := range c.Reads {
		clear(calls)
		clear(stop)
		switch w[0] {
		case "t":
			read = reader("t", made[num(w[1])], num(w[2]), nil, "")
		case "b":
			read = reader("b", made[num(w[1])], num(w[2]), map[int]int{num(w[3]): num(w[4])}, "")
		case "f":
			read = reader("f", filtered(made[num(w[1])], w[2], w[5]), num(w[4]), map[int]int{theTest: num(w[3]) + 1}, w[5])
		}
		out = append(out, read())
	}
	return strings.Join(out, " | ")
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	rows := make([]string, len(cases))
	for i, c := range cases {
		rows[i] = one(c)
	}
	if err := json.NewEncoder(os.Stdout).Encode(rows); err != nil {
		panic(err)
	}
}
