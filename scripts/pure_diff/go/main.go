// The Go bricks on the cases of scripts/pure_diff.py: one case per line in, one answer per line out.
// The forms and the vocabulary of functions are described in proofs/lean/diff/PureDiff.lean.
package main

import (
	"bufio"
	"fmt"
	"math"
	"os"
	"strconv"
	"strings"
)

// failed is what a function of the vocabulary gives when it fails; its text is the error.
type failed struct{ text string }

func (f failed) Error() string { return f.text }

func num(s string) int {
	n, err := strconv.Atoi(s)
	if err != nil {
		panic("not a number: " + s)
	}
	return n
}

func nameAndK(s string) (string, int) {
	name, k, _ := strings.Cut(s, ":")
	if k == "" {
		return name, 0
	}
	return name, num(k)
}

func unary(s string) func(int) int {
	name, k := nameAndK(s)
	switch name {
	case "id":
		return func(x int) int { return x }
	case "neg":
		return func(x int) int { return -x }
	case "add":
		return func(x int) int { return x + k }
	case "mul":
		return func(x int) int { return x * k }
	case "const":
		return func(int) int { return k }
	}
	panic("no such function " + s)
}

func test(s string) func(int) bool {
	name, k := nameAndK(s)
	switch name {
	case "even":
		return func(x int) bool { return x%2 == 0 }
	case "lt":
		return func(x int) bool { return x < k }
	case "gt":
		return func(x int) bool { return x > k }
	case "eq":
		return func(x int) bool { return x == k }
	case "always":
		return func(int) bool { return true }
	case "never":
		return func(int) bool { return false }
	}
	panic("no such test " + s)
}

func binary(s string) func(int, int) int {
	switch s {
	case "add2":
		return func(a, b int) int { return a + b }
	case "sub2":
		return func(a, b int) int { return a - b }
	case "mul2":
		return func(a, b int) int { return a * b }
	case "fst2":
		return func(a, _ int) int { return a }
	case "snd2":
		return func(_, b int) int { return b }
	}
	panic("no such function " + s)
}

// failing: `ok:<f>` never fails, `failon:<k>` fails on k, `fail:<k>` always fails.
func failing(s string) func(int) (int, error) {
	name, rest, _ := strings.Cut(s, ":")
	switch name {
	case "ok":
		f := unary(rest)
		return func(x int) (int, error) { return f(x), nil }
	case "failon":
		k := num(rest)
		return func(x int) (int, error) {
			if x == k {
				return 0, failed{"e" + rest}
			}
			return x, nil
		}
	case "fail":
		return func(int) (int, error) { return 0, failed{"e" + rest} }
	}
	panic("no such function " + s)
}

// anyTest and anyUnary: the same functions for bricks that take `any`.
func anyTest(s string) func(any) bool {
	p := test(s)
	return func(x any) bool { return p(x.(int)) }
}

func anyUnary(s string) func(any) any {
	f := unary(s)
	return func(x any) any { return f(x.(int)) }
}

func mapped[A, B any](xs []A, f func(A) B) []B {
	out := make([]B, len(xs))
	for i, x := range xs {
		out[i] = f(x)
	}
	return out
}

// takeList: a list at the head of the words (its length, then its elements) and what is left.
func takeList(w []string) ([]string, []string) {
	n := num(w[0])
	return w[1 : 1+n], w[1+n:]
}

func nums(w []string) []int { return mapped(w, num) }

func show(v any) string {
	switch x := v.(type) {
	case nil:
		return "none"
	case bool:
		if x {
			return "true"
		}
		return "false"
	case int:
		return strconv.Itoa(x)
	case float64:
		if math.IsNaN(x) {
			return "nan"
		}
		return strconv.Itoa(int(x))
	case string:
		return x
	case []int:
		return "[" + strings.Join(mapped(x, func(i int) string { return strconv.Itoa(i) }), " ") + "]"
	case []any:
		return "[" + strings.Join(mapped(x, show), " ") + "]"
	case []string:
		return "[" + strings.Join(x, " ") + "]"
	case error:
		return "err:" + x.Error()
	}
	return fmt.Sprintf("%v", v)
}

// missing is the answer for a form this runner has no call for.
const missing = "-"

func answer(w []string) (out string) {
	defer func() {
		if r := recover(); r != nil {
			out = fmt.Sprintf("raised %v", r)
		}
	}()
	for _, level := range []func(string, []string) any{level0, level1, level2} {
		if v := level(w[0]+" "+w[1], w[2:]); v != missing {
			return show(v)
		}
	}
	return missing
}

func main() {
	in := bufio.NewScanner(os.Stdin)
	in.Buffer(make([]byte, 1<<20), 1<<20)
	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()
	for in.Scan() {
		if in.Text() == "" {
			continue
		}
		fmt.Fprintln(out, answer(strings.Split(in.Text(), " ")))
	}
}
