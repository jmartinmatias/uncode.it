// Package router provides a generic pattern-matching router that dispatches
// inputs to handlers based on path patterns, regex, exact strings, or
// predicate functions. First match wins. Supports fallback, nested routers
// (Mount), and parameter extraction from path segments and regex groups.
//
// The router is immutable: all registration methods return a new Router.
package router

import (
	"errors"
	"fmt"
	"regexp"
	"strings"
)

// ErrNoMatch is returned when no route matches and no fallback is configured.
var ErrNoMatch = errors.New("router: no matching route")

// ErrPanicked is the error of a handler that panicked.
var ErrPanicked = errors.New("router: a handler panicked")

// Params holds extracted parameters from a matched route.
type Params map[string]string

// HandlerFunc handles a matched input with extracted params.
type HandlerFunc[I, O any] func(input I, params Params) (O, error)

// MatchResult holds information about a matched route without executing it.
type MatchResult[I, O any] struct {
	Handler HandlerFunc[I, O]
	Params  Params
	Pattern string
}

// routeKind identifies the type of route pattern.
type routeKind int

const (
	routeExact routeKind = iota
	routePath
	routeRegex
	routePredicate
	routeSubRouter
)

type route[I, O any] struct {
	kind      routeKind
	pattern   string
	handler   HandlerFunc[I, O]
	predicate func(I) bool
	regex     *regexp.Regexp
	subRouter *Router[I, O]
	prefix    string
	checks    map[string]func(string) bool
}

// Router dispatches inputs to handlers. It is immutable: registration methods
// return a new Router.
type Router[I, O any] struct {
	routes    []route[I, O]
	fallback  HandlerFunc[I, O]
	extractor func(I) string
}

// New creates a Router. The extractor converts an input to a string for
// pattern matching (e.g., extracting a URL path from a request).
func New[I, O any](extractor func(I) string) *Router[I, O] {
	return &Router[I, O]{extractor: extractor}
}

// NewStringRouter creates a Router for string inputs (identity extractor).
func NewStringRouter[O any]() *Router[string, O] {
	return New[string, O](func(s string) string { return s })
}

func (r *Router[I, O]) clone() *Router[I, O] {
	routes := make([]route[I, O], len(r.routes))
	copy(routes, r.routes)
	return &Router[I, O]{
		routes:    routes,
		fallback:  r.fallback,
		extractor: r.extractor,
	}
}

// Exact registers a route that matches an exact string.
func (r *Router[I, O]) Exact(pattern string, handler HandlerFunc[I, O]) *Router[I, O] {
	nr := r.clone()
	nr.routes = append(nr.routes, route[I, O]{kind: routeExact, pattern: pattern, handler: handler})
	return nr
}

// Path registers a route with :param extraction.
// "/users/:id" matches "/users/123" and extracts {id: "123"}.
func (r *Router[I, O]) Path(pattern string, handler HandlerFunc[I, O]) *Router[I, O] {
	return r.PathWith(pattern, handler, nil)
}

// PathWith adds a path route whose parameters must pass checks, by name, e.g.
// {"id": isDigits}. When one fails, or panics, the route does not fit and the next is tried.
// Returns a new Router.
func (r *Router[I, O]) PathWith(pattern string, handler HandlerFunc[I, O], checks map[string]func(string) bool) *Router[I, O] {
	nr := r.clone()
	nr.routes = append(nr.routes, route[I, O]{
		kind: routePath, pattern: pattern, handler: handler, regex: pathRegex(pattern), checks: checks,
	})
	return nr
}

// RegexWith adds a regex route whose groups must pass checks, as PathWith. Returns a new Router.
func (r *Router[I, O]) RegexWith(pattern string, handler HandlerFunc[I, O], checks map[string]func(string) bool) *Router[I, O] {
	nr := r.Regex(pattern, handler)
	nr.routes[len(nr.routes)-1].checks = checks
	return nr
}

func passes(params Params, checks map[string]func(string) bool) (ok bool) {
	defer func() {
		if recover() != nil {
			ok = false
		}
	}()
	for name, check := range checks {
		v, has := params[name]
		if !has || !check(v) {
			return false
		}
	}
	return true
}

func holds[I any](pred func(I) bool, input I) (ok bool) {
	defer func() {
		if recover() != nil {
			ok = false
		}
	}()
	return pred(input)
}

// Regex registers a route with a regex pattern. Named capture groups become params.
func (r *Router[I, O]) Regex(pattern string, handler HandlerFunc[I, O]) *Router[I, O] {
	nr := r.clone()
	nr.routes = append(nr.routes, route[I, O]{
		kind: routeRegex, pattern: pattern, handler: handler, regex: regexp.MustCompile(pattern),
	})
	return nr
}

// Predicate registers a route that matches when pred returns true.
func (r *Router[I, O]) Predicate(name string, pred func(I) bool, handler HandlerFunc[I, O]) *Router[I, O] {
	nr := r.clone()
	nr.routes = append(nr.routes, route[I, O]{
		kind: routePredicate, pattern: name, handler: handler, predicate: pred,
	})
	return nr
}

// Mount mounts a sub-router at prefix. Requests starting with prefix are
// forwarded to the sub-router with the prefix stripped.
func (r *Router[I, O]) Mount(prefix string, sub *Router[I, O]) *Router[I, O] {
	nr := r.clone()
	nr.routes = append(nr.routes, route[I, O]{
		kind:      routeSubRouter,
		pattern:   prefix + "/*",
		prefix:    strings.TrimSuffix(prefix, "/"),
		subRouter: sub,
	})
	return nr
}

// Fallback sets the handler for unmatched inputs (like a 404). Returns a new Router.
func (r *Router[I, O]) Fallback(handler HandlerFunc[I, O]) *Router[I, O] {
	nr := r.clone()
	nr.fallback = handler
	return nr
}

// Match returns the matched route info without executing the handler: the first route that fits,
// else the fallback (until 29 Nov 2026 Go left the fallback out here, while Python and TypeScript
// gave it, as the spec's match does), else false.
func (r *Router[I, O]) Match(input I) (MatchResult[I, O], bool) {
	path := r.extractor(input)
	if m, ok := r.matchPath(input, path); ok {
		return m, true
	}
	if r.fallback != nil {
		return MatchResult[I, O]{Handler: r.fallback, Params: Params{}, Pattern: "(fallback)"}, true
	}
	return MatchResult[I, O]{}, false
}

func (r *Router[I, O]) matchPath(input I, path string) (MatchResult[I, O], bool) {
	for _, rt := range r.routes {
		switch rt.kind {
		case routeExact:
			if path == rt.pattern {
				return MatchResult[I, O]{Handler: rt.handler, Params: Params{}, Pattern: rt.pattern}, true
			}

		case routePath, routeRegex:
			if params, ok := matchRegex(rt.regex, path); ok && passes(params, rt.checks) {
				return MatchResult[I, O]{Handler: rt.handler, Params: params, Pattern: rt.pattern}, true
			}

		case routePredicate:
			// A predicate that panics does not fit, as in Python and TypeScript.
			if holds(rt.predicate, input) {
				return MatchResult[I, O]{Handler: rt.handler, Params: Params{}, Pattern: rt.pattern}, true
			}

		case routeSubRouter:
			prefix := rt.prefix
			if strings.HasPrefix(path, prefix+"/") || path == prefix {
				remainder := strings.TrimPrefix(path, prefix)
				if remainder == "" {
					remainder = "/"
				}
				if m, ok := rt.subRouter.matchPath(input, remainder); ok {
					m.Pattern = prefix + m.Pattern
					return m, true
				}
				// Try sub-router fallback.
				if rt.subRouter.fallback != nil {
					return MatchResult[I, O]{
						Handler: rt.subRouter.fallback,
						Params:  Params{},
						Pattern: prefix + "(fallback)",
					}, true
				}
			}
		}
	}
	return MatchResult[I, O]{}, false
}

// Handle matches the input and executes the handler. Uses fallback if no
// route matches. Returns ErrNoMatch wrapped with the path if no handler fires.
//
// A handler that panics gives ErrPanicked (until 29 Nov 2026 the panic went up to the caller).
func (r *Router[I, O]) Handle(input I) (out O, err error) {
	m, ok := r.Match(input)
	if ok {
		defer func() {
			if p := recover(); p != nil {
				var zero O
				out, err = zero, fmt.Errorf("%w: %v", ErrPanicked, p)
			}
		}()
		return m.Handler(input, m.Params)
	}
	var zero O
	return zero, fmt.Errorf("%w: %q", ErrNoMatch, r.extractor(input))
}

// ---------------------------------------------------------------------------
// Path parsing and matching
// ---------------------------------------------------------------------------

// pathRegex turns "/users/:id" into a regex as Python and TypeScript do: the text is matched
// exactly and each parameter takes one segment that is not empty. Until 29 Nov 2026 Go split the
// path on "/" and dropped empty parts, so "/users/42/" and "users//42" also fitted "/users/:id",
// and a name took the rest of its segment (":id.json" was the parameter "id.json").
var paramName = regexp.MustCompile(`:([a-zA-Z_][a-zA-Z0-9_]*)`)

func pathRegex(pattern string) *regexp.Regexp {
	var b strings.Builder
	last := 0
	for _, m := range paramName.FindAllStringSubmatchIndex(pattern, -1) {
		b.WriteString(regexp.QuoteMeta(pattern[last:m[0]]))
		b.WriteString("(?P<" + pattern[m[2]:m[3]] + ">[^/]+)")
		last = m[1]
	}
	b.WriteString(regexp.QuoteMeta(pattern[last:]))
	return regexp.MustCompile("^" + b.String() + "$")
}

// matchRegex gives named groups by name and the others as _<position from 0>, leaving out groups
// that took no part, as Python and TypeScript do (until 29 Nov 2026 Go gave only named groups, and
// an unused one as "").
func matchRegex(re *regexp.Regexp, path string) (Params, bool) {
	idx := re.FindStringSubmatchIndex(path)
	if idx == nil {
		return nil, false
	}
	params := make(Params)
	for i, name := range re.SubexpNames() {
		if i == 0 || idx[2*i] < 0 {
			continue
		}
		v := path[idx[2*i]:idx[2*i+1]]
		if name != "" {
			params[name] = v
		} else {
			params[fmt.Sprintf("_%d", i-1)] = v
		}
	}
	return params, true
}
