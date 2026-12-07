package main

import (
	"fmt"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/batch"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/iterator"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/lens"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/list"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/matcher"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/option"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/result"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/transformer"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/validator"
)

type res = result.Result[int, string]

// toRes: a result as it is written on a case line, `ok:<number>` or `err:<text>`.
func toRes(s string) res {
	kind, v, _ := strings.Cut(s, ":")
	if kind == "ok" {
		return result.Ok[int, string](num(v))
	}
	return result.Err[int, string](v)
}

func showRes[T any](r result.Result[T, string]) string {
	if result.IsOk(r) {
		return "ok:" + show(result.Unwrap(r))
	}
	return "err:" + result.UnwrapErr(r)
}

// resOf: what a function of the vocabulary gave, as a result.
func resOf(v int, err error) res {
	if err != nil {
		return result.Err[int, string](err.Error())
	}
	return result.Ok[int, string](v)
}

func toOption(s string) option.Option[int] {
	if s == "none" {
		return option.None[int]()
	}
	return option.Some(num(s))
}

func showOption(o option.Option[int]) string {
	if option.IsSome(o) {
		return show(option.Unwrap(o))
	}
	return "none"
}

func pairLens(which string) lens.Lens[[2]int, int] {
	i := 1
	if which == "fst" {
		i = 0
	}
	return lens.NewLens(func(s [2]int) int { return s[i] }, func(s [2]int, a int) [2]int {
		s[i] = a
		return s
	})
}

// nested is a pair that holds a pair first: ((a, b), c).
type nested struct {
	in [2]int
	c  int
}

func outerLens() lens.Lens[nested, [2]int] {
	return lens.NewLens(func(s nested) [2]int { return s.in }, func(s nested, a [2]int) nested { return nested{a, s.c} })
}

func anys(xs []int) []any { return mapped(xs, func(x int) any { return x }) }

func showLists(xs [][]int) string {
	return "[" + strings.Join(mapped(xs, func(x []int) string { return show(x) }), " ") + "]"
}

func showChecked(r validator.ValidationResult[int]) string {
	if r.IsOk() {
		return "ok:" + show(r.GetValue())
	}
	return "err:" + show(r.GetErrors())
}

func rule(p, m string) *validator.Validator[int] {
	return validator.New(validator.NewRule(test(p), m))
}

func level2(key string, w []string) any {
	switch key {
	case "result isOk":
		return result.IsOk(toRes(w[0]))
	case "result map":
		return showRes(result.Map(toRes(w[0]), unary(w[1])))
	case "result mapErr":
		return showRes(result.MapErr(toRes(w[0]), func(e string) string { return "x" + e }))
	case "result flatMap":
		return showRes(result.FlatMap(toRes(w[0]), func(a int) res { return resOf(failing(w[1])(a)) }))
	case "result flatMapErr":
		return showRes(result.FlatMapErr(toRes(w[0]), func(e string) res { return resOf(handler(w[1])(failed{e}, 0)) }))
	case "result fold":
		return result.Fold(toRes(w[0]), func(e string) int { return len(e) }, unary(w[1]))
	case "result unwrapOr":
		return result.UnwrapOr(toRes(w[0]), num(w[1]))
	case "result all":
		rs, _ := takeList(w)
		return showRes(result.All(mapped(rs, toRes)))
	case "option map":
		return showOption(option.Map(toOption(w[0]), unary(w[1])))
	case "option flatMap":
		p, f := test(w[1]), unary(w[2])
		return showOption(option.FlatMap(toOption(w[0]), func(x int) option.Option[int] {
			if p(x) {
				return option.Some(f(x))
			}
			return option.None[int]()
		}))
	case "option filter":
		return showOption(option.Filter(toOption(w[0]), test(w[1])))
	case "option unwrapOr":
		return option.UnwrapOr(toOption(w[0]), num(w[1]))
	case "option fold":
		return option.Fold(toOption(w[0]), func() int { return num(w[1]) }, unary(w[2]))
	case "option equals":
		return option.Equals(toOption(w[0]), toOption(w[1]))
	case "option nullable":
		var p *int
		if w[0] != "none" {
			n := num(w[0])
			p = &n
		}
		o := option.FromNullable(p)
		back := "none"
		if q := option.ToNullable(o); q != nil {
			back = show(*q)
		}
		return fmt.Sprintf("%t %s", option.IsSome(o), back)
	case "list append":
		a, r := takeList(w)
		b, _ := takeList(r)
		return list.ToSlice(list.Append(list.FromSlice(nums(a)), list.FromSlice(nums(b))))
	case "list reverse":
		xs, _ := takeList(w)
		return list.ToSlice(list.Reverse(list.FromSlice(nums(xs))))
	case "list map":
		xs, _ := takeList(w[1:])
		return list.ToSlice(list.Map(list.FromSlice(nums(xs)), unary(w[0])))
	case "list filter":
		xs, _ := takeList(w[1:])
		return list.ToSlice(list.Filter(list.FromSlice(nums(xs)), test(w[0])))
	case "list fold":
		xs, _ := takeList(w[2:])
		return list.Fold(list.FromSlice(nums(xs)), num(w[1]), binary(w[0]))
	case "list length":
		xs, _ := takeList(w)
		return list.Length(list.FromSlice(nums(xs)))
	case "list equals":
		a, r := takeList(w)
		b, _ := takeList(r)
		return list.EqualsCmp(list.FromSlice(nums(a)), list.FromSlice(nums(b)))
	case "iterator walk":
		xs, asks := takeList(w)
		it := iterator.From(nums(xs))
		out := make([]string, 0, len(asks))
		for _, a := range asks {
			switch a {
			case "h":
				out = append(out, show(it.HasNext()))
			case "n":
				if r := it.Next(); r.Done {
					out = append(out, "none")
				} else {
					out = append(out, show(r.Value))
				}
			case "r":
				it.Reset()
				out = append(out, "r")
			default:
				out = append(out, show(it.ToArray()))
			}
		}
		return strings.Join(out, " ")
	case "lens get":
		return lens.Get(pairLens(w[0]), [2]int{num(w[1]), num(w[2])})
	case "lens set":
		r := lens.Set(pairLens(w[0]), [2]int{num(w[2]), num(w[3])}, num(w[1]))
		return r[:]
	case "lens modify":
		r := lens.Modify(pairLens(w[0]), [2]int{num(w[2]), num(w[3])}, unary(w[1]))
		return r[:]
	case "lens compGet":
		return lens.Get(lens.Compose(outerLens(), pairLens(w[0])), nested{[2]int{num(w[1]), num(w[2])}, num(w[3])})
	case "lens compSet":
		r := lens.Set(lens.Compose(outerLens(), pairLens(w[0])), nested{[2]int{num(w[2]), num(w[3])}, num(w[4])}, num(w[1]))
		return []int{r.in[0], r.in[1], r.c}
	case "lens atGet":
		xs, _ := takeList(w[1:])
		return lens.Index(num(w[0])).Get(anys(nums(xs)))
	case "lens atSet":
		xs, _ := takeList(w[2:])
		return lens.Index(num(w[0])).Set(num(w[1]), anys(nums(xs)))
	case "matcher match":
		cases, r := takePairs(w)
		m := matcher.Matcher()
		for _, c := range cases {
			if v, isValue := strings.CutPrefix(c[0], "v:"); isValue {
				m = m.When(num(v), anyUnary(c[1]))
			} else {
				m = m.When(anyTest(c[0]), anyUnary(c[1]))
			}
		}
		if r[0] != "none" {
			m = m.Otherwise(anyUnary(r[0]))
		}
		got, err := m.Build()(num(r[1]))
		if err != nil {
			return nil
		}
		return got
	case "transformer run", "transformer tapped":
		steps, r := takeList(w)
		xs, _ := takeList(r)
		var seen [][]int
		t := transformer.New[int]()
		for _, s := range steps {
			switch s[0] {
			case 'm':
				t = t.Map(unary(s[2:]))
			case 'f':
				t = t.Filter(test(s[2:]))
			default:
				t = t.Tap(func(now []int) { seen = append(seen, append([]int{}, now...)) })
			}
		}
		out := t.Build()(nums(xs))
		if key == "transformer run" {
			return out
		}
		return fmt.Sprintf("%s %s", show(out), showLists(seen))
	case "validator validate":
		ps, r := takePairs(w)
		return showChecked(validator.Validate(num(r[0]), mapped(ps, func(c [2]string) *validator.Validator[int] { return rule(c[0], c[1]) })...))
	case "validator all":
		ps, r := takePairs(w)
		rules := mapped(ps, func(c [2]string) validator.Rule[int] { return validator.NewRule(test(c[0]), c[1]) })
		return showChecked(validator.New(rules...).Validate(num(r[0])))
	case "validator or":
		return showChecked(rule(w[0], w[1]).Or(rule(w[2], w[3])).Validate(num(w[4])))
	case "validator map":
		return showChecked(rule(w[0], w[1]).Map(unary(w[2])).Validate(num(w[3])))
	case "batch chunk":
		xs, _ := takeList(w[1:])
		return showLists(batch.Batch(nums(xs), num(w[0])))
	case "batch run":
		xs, _ := takeList(w[2:])
		bad, calls := num(w[1]), 0
		sums, err := batch.BatchBy(nums(xs), num(w[0]), func(c []int) ([]int, error) {
			calls++
			total := 0
			for _, x := range c {
				if x == bad {
					return nil, failed{"boom"}
				}
				total += x
			}
			return []int{total}, nil
		})
		return fmt.Sprintf("%d %s", calls, outcome(sums, err))
	}
	return missing
}
