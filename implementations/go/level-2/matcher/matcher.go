// Package matcher provides fluent pattern matching for Go.
//
// Values are tested against each case predicate in order; the first match wins.
// Exec returns (result, true) on a match and (zero, false) when no case matches
// and no default is set.
package matcher

import (
	"errors"
	"reflect"
)

// ErrNoMatch is returned by a compiled matcher when no case matches and there
// is no default handler.
var ErrNoMatch = errors.New("match: no case matched")

// matchCase pairs a predicate with a handler.
type matchCase struct {
	pred    func(any) bool
	handler func(any) any
}

// ---------------------------------------------------------------------------
// MatchBuilder -- value-bound pattern match
// ---------------------------------------------------------------------------

// MatchBuilder holds the value being matched together with accumulated cases.
// Always construct via Match.
type MatchBuilder struct {
	value any
	cases []matchCase
	def   func(any) any
}

// Match starts a pattern-match expression for value.
func Match(value any) *MatchBuilder {
	return &MatchBuilder{value: value}
}

// Case adds a predicate/handler pair. The first predicate that returns true wins.
func (m *MatchBuilder) Case(pattern func(any) bool, handler func(any) any) *MatchBuilder {
	m.cases = append(m.cases, matchCase{pattern, handler})
	return m
}

// Default registers the fallback handler used when no case matches.
func (m *MatchBuilder) Default(handler func(any) any) *MatchBuilder {
	m.def = handler
	return m
}

// Exec evaluates the match against the stored value.
// Returns (result, true) if a case or default matches, (nil, false) otherwise.
func (m *MatchBuilder) Exec() (any, bool) {
	for _, c := range m.cases {
		if c.pred(m.value) {
			return c.handler(m.value), true
		}
	}
	if m.def != nil {
		return m.def(m.value), true
	}
	return nil, false
}

// ---------------------------------------------------------------------------
// MatcherBuilder -- reusable, compiled matcher
// ---------------------------------------------------------------------------

// MatcherBuilder collects cases independently of a value so the compiled
// matcher can be applied repeatedly.
type MatcherBuilder struct {
	cases []matchCase
	def   func(any) any
}

// Matcher creates a new MatcherBuilder.
func Matcher() *MatcherBuilder { return &MatcherBuilder{} }

// When adds a case. pattern may be a func(any) bool predicate or any other
// value (treated as equality via ==).
func (mb *MatcherBuilder) When(pattern any, handler func(any) any) *MatcherBuilder {
	var pred func(any) bool
	switch p := pattern.(type) {
	case func(any) bool:
		pred = p
	default:
		target := pattern
		pred = func(v any) bool { return same(v, target) }
	}
	// A new builder each time: the one this was called on is left as it was, so a
	// half-built matcher can be shared and extended in two directions.
	cases := make([]matchCase, len(mb.cases), len(mb.cases)+1)
	copy(cases, mb.cases)
	return &MatcherBuilder{cases: append(cases, matchCase{pred, handler}), def: mb.def}
}

// same is "is it this value?" for a value pattern. Plain values are compared
// with ==. NaN fits NaN, so that a value always fits itself. Values Go cannot
// compare with == (slices, maps, functions) are compared by their contents
// instead of ending the program.
func same(a, b any) bool {
	if a == nil || b == nil {
		return a == b
	}
	ta, tb := reflect.TypeOf(a), reflect.TypeOf(b)
	if ta != tb {
		return false
	}
	if !ta.Comparable() {
		return reflect.DeepEqual(a, b)
	}
	if fa, ok := a.(float64); ok {
		fb := b.(float64)
		return fa == fb || (fa != fa && fb != fb)
	}
	if fa, ok := a.(float32); ok {
		fb := b.(float32)
		return fa == fb || (fa != fa && fb != fb)
	}
	defer func() { _ = recover() }() // a comparable type holding something that is not
	return a == b
}

// Otherwise sets the default handler.
func (mb *MatcherBuilder) Otherwise(handler func(any) any) *MatcherBuilder {
	cases := make([]matchCase, len(mb.cases))
	copy(cases, mb.cases)
	return &MatcherBuilder{cases: cases, def: handler}
}

// Build returns a compiled function that runs the match on any value.
// Returns (result, nil) on match, (nil, ErrNoMatch) when nothing fires.
func (mb *MatcherBuilder) Build() func(any) (any, error) {
	// Snapshot cases so later When calls don't affect this function.
	cases := make([]matchCase, len(mb.cases))
	copy(cases, mb.cases)
	def := mb.def

	return func(v any) (any, error) {
		for _, c := range cases {
			if c.pred(v) {
				return c.handler(v), nil
			}
		}
		if def != nil {
			return def(v), nil
		}
		return nil, ErrNoMatch
	}
}

// ---------------------------------------------------------------------------
// Predicate helpers
// ---------------------------------------------------------------------------

// Eq returns a predicate matching via ==.
func Eq(target any) func(any) bool {
	return func(v any) bool { return same(v, target) }
}

// IsString matches string values.
func IsString() func(any) bool {
	return func(v any) bool { _, ok := v.(string); return ok }
}

// IsInt matches int values.
func IsInt() func(any) bool {
	return func(v any) bool { _, ok := v.(int); return ok }
}

// IsFloat64 matches float64 values.
func IsFloat64() func(any) bool {
	return func(v any) bool { _, ok := v.(float64); return ok }
}

// IsBool matches bool values.
func IsBool() func(any) bool {
	return func(v any) bool { _, ok := v.(bool); return ok }
}

// IsSlice matches []any values.
func IsSlice() func(any) bool {
	return func(v any) bool { _, ok := v.([]any); return ok }
}

// Pred wraps any predicate as a pattern.
func Pred(fn func(any) bool) func(any) bool { return fn }

// GT returns a predicate that matches numeric values greater than n.
func GT(n float64) func(any) bool {
	return func(v any) bool {
		switch x := v.(type) {
		case int:
			return float64(x) > n
		case float64:
			return x > n
		default:
			return false
		}
	}
}

// LT returns a predicate that matches numeric values less than n.
func LT(n float64) func(any) bool {
	return func(v any) bool {
		switch x := v.(type) {
		case int:
			return float64(x) < n
		case float64:
			return x < n
		default:
			return false
		}
	}
}

// Shape is a pattern that takes a value apart: it fits when every named part fits.
//
// A map[string]any part fits a map[string]any whose named keys fit; keys it does
// not name are not looked at, and a missing key does not fit. A []any part fits a
// []any of the same length whose items fit one by one. Any other part is a test
// (func(any) bool) or a plain value, compared as a value pattern is. Shapes nest.
// The handler gets the whole value; a shape checks the parts, it does not hand
// them out one by one.
//
//	Matcher().When(Shape(map[string]any{"kind": "circle", "r": IsFloat64()}), onCircle)
func Shape(parts any) func(any) bool {
	return func(v any) bool { return fitsPart(parts, v) }
}

func fitsPart(part, v any) bool {
	switch p := part.(type) {
	case func(any) bool:
		return p(v)
	case map[string]any:
		m, ok := v.(map[string]any)
		if !ok {
			return false
		}
		for key, sub := range p {
			item, has := m[key]
			if !has || !fitsPart(sub, item) {
				return false
			}
		}
		return true
	case []any:
		list, ok := v.([]any)
		if !ok || len(list) != len(p) {
			return false
		}
		for i, sub := range p {
			if !fitsPart(sub, list[i]) {
				return false
			}
		}
		return true
	default:
		return same(v, part)
	}
}
