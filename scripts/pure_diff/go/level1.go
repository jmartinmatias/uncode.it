package main

import (
	"fmt"
	"sort"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/fallback"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/filter"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/guard"
	ifthen "github.com/jmartinmatias/uncode.it/implementations/go/level-1/if-then"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/join"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/loop"
	mapfn "github.com/jmartinmatias/uncode.it/implementations/go/level-1/map"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/memo"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/merge"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/pipe"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/reduce"
	selectpkg "github.com/jmartinmatias/uncode.it/implementations/go/level-1/select"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/split"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/tap"
	trycatch "github.com/jmartinmatias/uncode.it/implementations/go/level-1/try-catch"
)

// outcome: `ok:<answer>` or `err:<text>`.
func outcome(v any, err error) string {
	if err != nil {
		return "err:" + err.Error()
	}
	return "ok:" + show(v)
}

// showData: a record as `[key:value ...]`, keys rising; a list as `[a b]`; a number as it is.
func showData(v any) string {
	switch x := v.(type) {
	case map[string]any:
		keys := make([]string, 0, len(x))
		for k := range x {
			keys = append(keys, k)
		}
		sort.Strings(keys)
		return "[" + strings.Join(mapped(keys, func(k string) string { return k + ":" + showData(x[k]) }), " ") + "]"
	case []any:
		return "[" + strings.Join(mapped(x, showData), " ") + "]"
	}
	return show(v)
}

// takePairs: a count, then that many pairs of words; and what is left.
func takePairs(w []string) ([][2]string, []string) {
	n := num(w[0])
	pairs := make([][2]string, n)
	for i := range pairs {
		pairs[i] = [2]string{w[1+2*i], w[2+2*i]}
	}
	return pairs, w[1+2*n:]
}

func handler(s string) func(error, int) (int, error) {
	name, k, _ := strings.Cut(s, ":")
	switch name {
	case "recover":
		return func(error, int) (int, error) { return num(k), nil }
	case "len":
		return func(err error, _ int) (int, error) { return len(err.Error()), nil }
	}
	return func(err error, _ int) (int, error) { return 0, failed{"w" + err.Error()} }
}

func joiner(s string) func([]int) int {
	switch s {
	case "sum":
		return func(xs []int) int {
			total := 0
			for _, x := range xs {
				total += x
			}
			return total
		}
	case "count":
		return func(xs []int) int { return len(xs) }
	}
	return func(xs []int) int {
		if len(xs) == 0 {
			return 0
		}
		return xs[len(xs)-1]
	}
}

// firstTime: a test that keeps notes, true the first time it sees a value.
func firstTime() func(int) bool {
	seen := map[int]bool{}
	return func(x int) bool {
		fresh := !seen[x]
		seen[x] = true
		return fresh
	}
}

func level1(key string, w []string) any {
	switch key {
	case "map map":
		return mapfn.MapSimple(unary(w[0]))(nums(mustList(w[1:])))
	case "filter filter":
		return filter.FilterSimple(test(w[0]))(nums(mustList(w[1:])))
	case "filter noting":
		return filter.FilterSimple(firstTime())(nums(mustList(w)))
	case "reduce reduce":
		f := binary(w[0])
		return reduce.Reduce(func(acc, x, _ int) int { return f(acc, x) }, num(w[1]))(nums(mustList(w[2:])))
	case "reduce nostart":
		f := binary(w[0])
		v, err := reduce.ReduceNoInit(func(acc, x, _ int) int { return f(acc, x) })(nums(mustList(w[1:])))
		if err != nil {
			return nil
		}
		return v
	case "pipe pipe":
		fs, r := takeList(w)
		return pipe.PipeTyped(mapped(fs, unary)...)(num(r[0]))
	case "pipe failing":
		fs, r := takeList(w)
		return outcome(pipe.TryPipe(mapped(fs, failing)...)(num(r[0])))
	case "if-then ifThen":
		v, _ := ifthen.IfThen(test(w[0]), unary(w[1]), unary(w[2]))(num(w[3]))
		return v
	case "if-then only":
		v, ok := ifthen.IfThen(test(w[0]), unary(w[1]))(num(w[2]))
		if !ok {
			return nil
		}
		return v
	case "guard guard":
		conds, r := takePairs(w)
		res := guard.GuardTyped(mapped(conds, func(c [2]string) guard.TypedCondition[int] {
			return guard.TypedCondition[int]{Check: test(c[0]), Message: c[1]}
		}))(num(r[0]))
		if res.Ok {
			return "ok:" + show(res.Value)
		}
		return "err:" + show(res.Errors)
	case "select select":
		cs, r := takePairs(w)
		cases := mapped(cs, func(c [2]string) selectpkg.Case {
			return selectpkg.Case{When: anyTest(c[0]), Then: anyUnary(c[1])}
		})
		if r[0] == "none" {
			return selectpkg.Select(cases)(num(r[1]))
		}
		return selectpkg.Select(cases, anyUnary(r[0]))(num(r[1]))
	case "split split":
		fs, r := takeList(w)
		return split.SplitAll(mapped(fs, anyUnary)...)(num(r[0]))
	case "split failing":
		fs, r := takeList(w)
		v, err := split.SplitErr(mapped(fs, failing)...)(num(r[0]))
		if err != nil {
			return "err:" + err.Error()
		}
		return "ok:" + show(append([]int{}, v...))
	case "merge flat", "merge deep":
		a, r := readValue(w, false)
		b, _ := readValue(r, false)
		return showData(merge.Merge(a.(map[string]any), b.(map[string]any)))
	case "merge lists":
		a, r := readValue(w, false)
		b, _ := readValue(r, false)
		return showData(merge.MergeArrays(a.([]any), b.([]any)))
	case "join join":
		return join.JoinTyped(joiner(w[0]))(nums(mustList(w[1:])))
	case "loop iterate":
		r := loop.IterateUntilReport(unary(w[0]), test(w[1]), num(w[2]))(num(w[3]))
		return fmt.Sprintf("%d %t %d", r.State, r.Done, r.Steps)
	case "fallback fallback":
		fs, r := takeList(w)
		return outcome(fallback.Fallback(mapped(fs, func(s string) func(any) (int, error) {
			f := failing(s)
			return func(x any) (int, error) { return f(x.(int)) }
		})...)(num(r[0])))
	case "try-catch tryCatch":
		return outcome(trycatch.TryCatchErr(failing(w[0]), handler(w[1]))(num(w[2])))
	case "tap tap":
		log := []string{}
		r := tap.Tap(func(v int) { log = append(log, fmt.Sprintf("s%d", v)) })(num(w[0]))
		return show(r) + " " + show(log)
	case "memo memo":
		calls := 0
		f := unary(w[0])
		m := memo.Memo(func(x int) int { calls++; return f(x) })
		return show(mapped(nums(mustList(w[1:])), m.Call)) + " " + show(calls)
	}
	return missing
}
