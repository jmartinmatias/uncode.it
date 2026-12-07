package main

import (
	"math"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/and"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/apply"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/clone"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/compare"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/compose"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/constant"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/converge"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/curry"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/equals"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/flip"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/identity"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/istype"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/noop"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/not"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/nothing"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/or"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/pair"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/partial"
)

// readValue: the value at the head of the words, and what is left. forType: built for is-type
// (the brick's own nothing and pair, whole numbers as int); otherwise as data (nil, float64).
func readValue(w []string, forType bool) (any, []string) {
	head, rest := w[0], w[1:]
	switch head {
	case "N":
		if forType {
			return istype.NothingValue, rest
		}
		return nil, rest
	case "nan":
		return math.NaN(), rest
	case "fn":
		return func(x any) any { return x }, rest
	case "T":
		return true, rest
	case "F":
		return false, rest
	case "P":
		a, r1 := readValue(rest, forType)
		b, r2 := readValue(r1, forType)
		return istype.Pair{First: a, Second: b}, r2
	}
	switch head[0] {
	case 'i':
		if forType {
			return num(head[1:]), rest
		}
		return float64(num(head[1:])), rest
	case 's':
		return head[1:], rest
	}
	n := num(head[1:])
	items := make([]any, 0, n)
	fields := map[string]any{}
	for i := 0; i < n; i++ {
		key := ""
		if head[0] == 'O' {
			key, rest = rest[0], rest[1:]
		}
		var v any
		v, rest = readValue(rest, forType)
		if head[0] == 'O' {
			fields[key] = v
		} else {
			items = append(items, v)
		}
	}
	if head[0] == 'O' {
		return fields, rest
	}
	return items, rest
}

func float(s string) float64 {
	if s == "nan" {
		return math.NaN()
	}
	return float64(num(s))
}

func opt(s string) any {
	if s == "none" {
		return nothing.Nothing
	}
	return num(s)
}

func level0(key string, w []string) any {
	switch key {
	case "identity identity":
		return identity.Identity(num(w[0]))
	case "compose compose":
		return compose.Compose(unary(w[0]), unary(w[1]))(num(w[2]))
	case "compose right":
		return compose.ComposeRight(unary(w[0]), unary(w[1]))(num(w[2]))
	case "compose all":
		fs, r := takeList(w)
		return compose.ComposeAll(mapped(fs, anyUnary)...)(num(r[0]))
	case "constant constant":
		return constant.Constant(num(w[0]))(num(w[1]))
	case "converge converge":
		return converge.Converge(binary(w[0]), unary(w[1]), unary(w[2]))(num(w[3]))
	case "apply apply":
		return apply.Apply(unary(w[0]), num(w[1]))
	case "apply to":
		return apply.ApplyTo[int, int](num(w[0]))(unary(w[1]))
	case "apply later":
		return apply.ApplyLater(unary(w[0]), num(w[1]))()
	case "flip flip":
		return flip.Flip(binary(w[0]))(num(w[1]), num(w[2]))
	case "curry curry":
		return curry.Curry2(binary(w[0]))(num(w[1]))(num(w[2]))
	case "partial partial":
		return partial.Partial2(binary(w[0]), num(w[1]))(num(w[2]))
	case "not not":
		return not.Not(w[0] == "true")
	case "not fn":
		return not.NotFn(anyTest(w[0]))(num(w[1]))
	case "and and":
		return and.And(w[0] == "true", w[1] == "true")
	case "and fn":
		return and.AndFn(anyTest(w[0]), anyTest(w[1]))(num(w[2]))
	case "and all":
		ps, r := takeList(w)
		return and.AndAll(mapped(ps, anyTest)...)(num(r[0]))
	case "or or":
		return or.Or(w[0] == "true", w[1] == "true")
	case "or fn":
		return or.OrFn(anyTest(w[0]), anyTest(w[1]))(num(w[2]))
	case "or all":
		ps, r := takeList(w)
		return or.OrAll(mapped(ps, anyTest)...)(num(r[0]))
	case "pair pair":
		p := pair.NewPair(num(w[0]), num(w[1]))
		return []int{pair.First(p), pair.Second(p)}
	case "pair map":
		p := pair.MapPair(unary(w[0]), unary(w[1]), pair.NewPair(num(w[2]), num(w[3])))
		return []int{pair.First(p), pair.Second(p)}
	case "nothing is":
		return nothing.IsNothing(opt(w[0]))
	case "nothing default":
		return nothing.WithDefault(opt(w[0]), num(w[1]))
	case "noop noop":
		noop.Noop(num(w[0]))
		return "unit"
	case "clone clone":
		xs := nums(mustList(w))
		c := clone.Clone(xs)
		if len(xs) > 0 {
			xs[0] += 99
		}
		return c
	case "is-type type":
		v, _ := readValue(w, true)
		return istype.IsType(v)
	case "is-type number":
		v, _ := readValue(w, true)
		return istype.IsNumber(v)
	case "is-type nothing":
		v, _ := readValue(w, true)
		return istype.IsNothingType(v)
	case "equals equals":
		return equals.Equals(float(w[0]), float(w[1]))
	case "equals deep":
		a, r := readValue(w, false)
		b, _ := readValue(r, false)
		return equals.DeepEquals(a, b)
	case "compare compare":
		return compare.Compare(float(w[0]), float(w[1]))
	case "compare by":
		return compare.CompareBy(anyUnary(w[0]))(num(w[1]), num(w[2]))
	case "compare reverse":
		return compare.ReverseCompare(compare.Compare)(float(w[0]), float(w[1]))
	}
	return missing
}

func mustList(w []string) []string {
	xs, _ := takeList(w)
	return xs
}
