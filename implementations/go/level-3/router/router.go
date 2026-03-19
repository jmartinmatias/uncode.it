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
	segments  []pathSegment
	subRouter *Router[I, O]
	prefix    string
}

type pathSegment struct {
	literal string
	param   string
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
	nr := r.clone()
	nr.routes = append(nr.routes, route[I, O]{
		kind: routePath, pattern: pattern, handler: handler, segments: parsePath(pattern),
	})
	return nr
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

// Match returns the matched route info without executing the handler.
func (r *Router[I, O]) Match(input I) (MatchResult[I, O], bool) {
	path := r.extractor(input)
	return r.matchPath(input, path)
}

func (r *Router[I, O]) matchPath(input I, path string) (MatchResult[I, O], bool) {
	for _, rt := range r.routes {
		switch rt.kind {
		case routeExact:
			if path == rt.pattern {
				return MatchResult[I, O]{Handler: rt.handler, Params: Params{}, Pattern: rt.pattern}, true
			}

		case routePath:
			if params, ok := matchPathSegments(rt.segments, path); ok {
				return MatchResult[I, O]{Handler: rt.handler, Params: params, Pattern: rt.pattern}, true
			}

		case routeRegex:
			if params, ok := matchRegex(rt.regex, path); ok {
				return MatchResult[I, O]{Handler: rt.handler, Params: params, Pattern: rt.pattern}, true
			}

		case routePredicate:
			if rt.predicate(input) {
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
func (r *Router[I, O]) Handle(input I) (O, error) {
	m, ok := r.Match(input)
	if ok {
		return m.Handler(input, m.Params)
	}
	if r.fallback != nil {
		return r.fallback(input, Params{})
	}
	var zero O
	return zero, fmt.Errorf("%w: %q", ErrNoMatch, r.extractor(input))
}

// ---------------------------------------------------------------------------
// Path parsing and matching
// ---------------------------------------------------------------------------

func parsePath(pattern string) []pathSegment {
	parts := splitPath(pattern)
	segs := make([]pathSegment, len(parts))
	for i, p := range parts {
		if strings.HasPrefix(p, ":") {
			segs[i] = pathSegment{param: p[1:]}
		} else {
			segs[i] = pathSegment{literal: p}
		}
	}
	return segs
}

func splitPath(path string) []string {
	var parts []string
	for _, p := range strings.Split(path, "/") {
		if p != "" {
			parts = append(parts, p)
		}
	}
	return parts
}

func matchPathSegments(segs []pathSegment, path string) (Params, bool) {
	parts := splitPath(path)
	if len(parts) != len(segs) {
		return nil, false
	}
	params := make(Params, len(segs))
	for i, seg := range segs {
		if seg.param != "" {
			params[seg.param] = parts[i]
		} else if seg.literal != parts[i] {
			return nil, false
		}
	}
	return params, true
}

func matchRegex(re *regexp.Regexp, path string) (Params, bool) {
	match := re.FindStringSubmatch(path)
	if match == nil {
		return nil, false
	}
	params := make(Params)
	for i, name := range re.SubexpNames() {
		if i > 0 && name != "" {
			params[name] = match[i]
		}
	}
	return params, true
}
