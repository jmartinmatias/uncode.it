// Package matcher provides a fluent pattern-matching builder for Go.
// Values are tested against each case predicate in order; the first match wins.
// Exec returns (result, true) on a match and (nil, false) when no case applies.
package matcher

import "errors"

// ErrNoMatch is returned (wrapped) when Build() produces a function and the
// function is called with a value that matches no case and there is no default.
var ErrNoMatch = errors.New("match: no case matched")

// MatchBuilder holds the value being matched together with the accumulated
// case list.  The zero value is not usable; always construct via Match.
type MatchBuilder struct {
	value any
	cases []matchCase
	def   func(any) any
}

type matchCase struct {
	pattern func(any) bool
	handler func(any) any
}

// Match starts a pattern-match expression for value.
func Match(value any) *MatchBuilder {
	return &MatchBuilder{value: value}
}

// Case adds a predicate/handler pair.  The first predicate that returns true
// wins.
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
// Returns (result, true) if a case (or the default) matches.
// Returns (nil, false) if no case matches and no default is set.
func (m *MatchBuilder) Exec() (any, bool) {
	for _, c := range m.cases {
		if c.pattern(m.value) {
			return c.handler(m.value), true
		}
	}
	if m.def != nil {
		return m.def(m.value), true
	}
	return nil, false
}

// ---------------------------------------------------------------------------
// Convenience builders for common pattern types
// ---------------------------------------------------------------------------

// Eq returns a predicate that matches when the input equals target via ==.
func Eq(target any) func(any) bool {
	return func(v any) bool { return v == target }
}

// IsString returns a predicate that matches when the input is a string.
func IsString() func(any) bool {
	return func(v any) bool { _, ok := v.(string); return ok }
}

// IsInt returns a predicate that matches when the input is an int.
func IsInt() func(any) bool {
	return func(v any) bool { _, ok := v.(int); return ok }
}

// IsFloat64 returns a predicate that matches when the input is a float64.
func IsFloat64() func(any) bool {
	return func(v any) bool { _, ok := v.(float64); return ok }
}

// IsBool returns a predicate that matches when the input is a bool.
func IsBool() func(any) bool {
	return func(v any) bool { _, ok := v.(bool); return ok }
}

// IsSlice returns a predicate that matches when the input is a []any.
func IsSlice() func(any) bool {
	return func(v any) bool { _, ok := v.([]any); return ok }
}

// ---------------------------------------------------------------------------
// Compiled matcher — Build() produces a reusable function
// ---------------------------------------------------------------------------

// MatcherBuilder collects cases independently of a specific value so that a
// single compiled matcher can be applied repeatedly.
type MatcherBuilder struct {
	cases []matchCase
	def   func(any) any
}

// Matcher creates a new MatcherBuilder (the reusable, value-independent form).
func Matcher() *MatcherBuilder {
	return &MatcherBuilder{}
}

// When adds a case; pattern may be a func(any)bool predicate OR any other
// value (treated as equality).
func (mb *MatcherBuilder) When(pattern any, handler func(any) any) *MatcherBuilder {
	var pred func(any) bool
	if fn, ok := pattern.(func(any) bool); ok {
		pred = fn
	} else {
		target := pattern
		pred = func(v any) bool { return v == target }
	}
	mb.cases = append(mb.cases, matchCase{pred, handler})
	return mb
}

// Otherwise sets the default handler.
func (mb *MatcherBuilder) Otherwise(handler func(any) any) *MatcherBuilder {
	mb.def = handler
	return mb
}

// Build returns a compiled function that, when called with a value, runs the
// match and returns (result, error).  error is ErrNoMatch when no case fires
// and there is no default.
func (mb *MatcherBuilder) Build() func(any) (any, error) {
	// snapshot the cases so further When calls don't affect the compiled fn
	cases := make([]matchCase, len(mb.cases))
	copy(cases, mb.cases)
	def := mb.def

	return func(v any) (any, error) {
		for _, c := range cases {
			if c.pattern(v) {
				return c.handler(v), nil
			}
		}
		if def != nil {
			return def(v), nil
		}
		return nil, ErrNoMatch
	}
}
