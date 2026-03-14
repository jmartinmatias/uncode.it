// Package router provides a generic pattern-matching router that dispatches
// inputs to handlers based on path patterns, regex, exact strings, or
// predicate functions. First match wins; supports fallback, nested routers,
// and parameter extraction.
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

// HandlerFunc is a function that handles a matched input with extracted params.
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
	routeExact     routeKind = iota
	routePath      routeKind = iota
	routeRegex     routeKind = iota
	routePredicate routeKind = iota
	routeSubRouter routeKind = iota
)

// route holds one registered route.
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

// pathSegment represents one segment in a path pattern.
type pathSegment struct {
	literal string // non-empty for literal segments
	param   string // non-empty for :param segments
}

// Router dispatches inputs to handlers based on registered routes.
// It is immutable: registration methods return a new Router.
type Router[I, O any] struct {
	routes    []route[I, O]
	fallback  HandlerFunc[I, O]
	extractor func(I) string // extracts the matchable string from input
}

// New creates a new Router. The extractor function converts the input
// to a string for pattern matching (e.g., extracting a path from a request).
func New[I, O any](extractor func(I) string) *Router[I, O] {
	return &Router[I, O]{extractor: extractor}
}

// NewStringRouter creates a Router for string inputs (extractor is identity).
func NewStringRouter[O any]() *Router[string, O] {
	return New[string, O](func(s string) string { return s })
}

// clone returns a shallow copy with a new routes slice.
func (r *Router[I, O]) clone() *Router[I, O] {
	newRoutes := make([]route[I, O], len(r.routes))
	copy(newRoutes, r.routes)
	return &Router[I, O]{
		routes:    newRoutes,
		fallback:  r.fallback,
		extractor: r.extractor,
	}
}

// Exact registers a route that matches an exact string.
func (r *Router[I, O]) Exact(pattern string, handler HandlerFunc[I, O]) *Router[I, O] {
	nr := r.clone()
	nr.routes = append(nr.routes, route[I, O]{
		kind:    routeExact,
		pattern: pattern,
		handler: handler,
	})
	return nr
}

// Path registers a route with a path pattern that supports :param extraction.
// For example, "/users/:id" matches "/users/123" and extracts {id: "123"}.
func (r *Router[I, O]) Path(pattern string, handler HandlerFunc[I, O]) *Router[I, O] {
	nr := r.clone()
	nr.routes = append(nr.routes, route[I, O]{
		kind:     routePath,
		pattern:  pattern,
		handler:  handler,
		segments: parsePath(pattern),
	})
	return nr
}

// Regex registers a route with a regex pattern. Named capture groups become params.
func (r *Router[I, O]) Regex(pattern string, handler HandlerFunc[I, O]) *Router[I, O] {
	re := regexp.MustCompile(pattern)
	nr := r.clone()
	nr.routes = append(nr.routes, route[I, O]{
		kind:    routeRegex,
		pattern: pattern,
		handler: handler,
		regex:   re,
	})
	return nr
}

// Predicate registers a route that matches when the predicate returns true.
func (r *Router[I, O]) Predicate(name string, pred func(I) bool, handler HandlerFunc[I, O]) *Router[I, O] {
	nr := r.clone()
	nr.routes = append(nr.routes, route[I, O]{
		kind:      routePredicate,
		pattern:   name,
		handler:   handler,
		predicate: pred,
	})
	return nr
}

// Mount mounts a sub-router at the given prefix. When a request's path starts
// with the prefix, the remainder is matched against the sub-router.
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

// Fallback sets the fallback handler for unmatched inputs (like a 404).
// Returns a new Router (immutable).
func (r *Router[I, O]) Fallback(handler HandlerFunc[I, O]) *Router[I, O] {
	nr := r.clone()
	nr.fallback = handler
	return nr
}

// Match returns the matched route info without executing the handler.
// Returns the MatchResult and true if a match is found, or zero value and false.
func (r *Router[I, O]) Match(input I) (MatchResult[I, O], bool) {
	path := r.extractor(input)

	for _, rt := range r.routes {
		switch rt.kind {
		case routeExact:
			if path == rt.pattern {
				return MatchResult[I, O]{
					Handler: rt.handler,
					Params:  Params{},
					Pattern: rt.pattern,
				}, true
			}

		case routePath:
			if params, ok := matchPath(rt.segments, path); ok {
				return MatchResult[I, O]{
					Handler: rt.handler,
					Params:  params,
					Pattern: rt.pattern,
				}, true
			}

		case routeRegex:
			if params, ok := matchRegex(rt.regex, path); ok {
				return MatchResult[I, O]{
					Handler: rt.handler,
					Params:  params,
					Pattern: rt.pattern,
				}, true
			}

		case routePredicate:
			if rt.predicate(input) {
				return MatchResult[I, O]{
					Handler: rt.handler,
					Params:  Params{},
					Pattern: rt.pattern,
				}, true
			}

		case routeSubRouter:
			prefix := rt.prefix
			if strings.HasPrefix(path, prefix+"/") || path == prefix {
				// Strip the prefix for sub-router matching.
				remainder := strings.TrimPrefix(path, prefix)
				if remainder == "" {
					remainder = "/"
				}
				// We need a sub-router match using the remainder.
				// Create a temporary input-like thing — use the sub-router's
				// extractor override.
				subMatch, ok := r.matchSubRouter(rt.subRouter, input, remainder)
				if ok {
					// Merge pattern: prefix + sub-pattern
					subMatch.Pattern = prefix + subMatch.Pattern
					return subMatch, true
				}
			}
		}
	}

	return MatchResult[I, O]{}, false
}

// matchSubRouter matches the remainder path against a sub-router.
func (r *Router[I, O]) matchSubRouter(sub *Router[I, O], input I, remainder string) (MatchResult[I, O], bool) {
	for _, rt := range sub.routes {
		switch rt.kind {
		case routeExact:
			if remainder == rt.pattern {
				return MatchResult[I, O]{
					Handler: rt.handler,
					Params:  Params{},
					Pattern: rt.pattern,
				}, true
			}

		case routePath:
			if params, ok := matchPath(rt.segments, remainder); ok {
				return MatchResult[I, O]{
					Handler: rt.handler,
					Params:  params,
					Pattern: rt.pattern,
				}, true
			}

		case routeRegex:
			if params, ok := matchRegex(rt.regex, remainder); ok {
				return MatchResult[I, O]{
					Handler: rt.handler,
					Params:  params,
					Pattern: rt.pattern,
				}, true
			}

		case routePredicate:
			if rt.predicate(input) {
				return MatchResult[I, O]{
					Handler: rt.handler,
					Params:  Params{},
					Pattern: rt.pattern,
				}, true
			}

		case routeSubRouter:
			prefix := rt.prefix
			if strings.HasPrefix(remainder, prefix+"/") || remainder == prefix {
				subRemainder := strings.TrimPrefix(remainder, prefix)
				if subRemainder == "" {
					subRemainder = "/"
				}
				subMatch, ok := r.matchSubRouter(rt.subRouter, input, subRemainder)
				if ok {
					subMatch.Pattern = prefix + subMatch.Pattern
					return subMatch, true
				}
			}
		}
	}

	// Try sub-router fallback
	if sub.fallback != nil {
		return MatchResult[I, O]{
			Handler: sub.fallback,
			Params:  Params{},
			Pattern: "(fallback)",
		}, true
	}

	return MatchResult[I, O]{}, false
}

// Handle matches the input and executes the handler.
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

// parsePath splits a path pattern into segments for matching.
func parsePath(pattern string) []pathSegment {
	parts := splitPath(pattern)
	segments := make([]pathSegment, len(parts))
	for i, p := range parts {
		if strings.HasPrefix(p, ":") {
			segments[i] = pathSegment{param: p[1:]}
		} else {
			segments[i] = pathSegment{literal: p}
		}
	}
	return segments
}

// splitPath splits a path by "/" and removes empty segments.
func splitPath(path string) []string {
	raw := strings.Split(path, "/")
	var parts []string
	for _, p := range raw {
		if p != "" {
			parts = append(parts, p)
		}
	}
	return parts
}

// matchPath attempts to match a concrete path against parsed path segments.
func matchPath(segments []pathSegment, path string) (Params, bool) {
	parts := splitPath(path)
	if len(parts) != len(segments) {
		return nil, false
	}

	params := Params{}
	for i, seg := range segments {
		if seg.param != "" {
			params[seg.param] = parts[i]
		} else if seg.literal != parts[i] {
			return nil, false
		}
	}
	return params, true
}

// matchRegex attempts to match a path against a compiled regex.
func matchRegex(re *regexp.Regexp, path string) (Params, bool) {
	match := re.FindStringSubmatch(path)
	if match == nil {
		return nil, false
	}

	params := Params{}
	for i, name := range re.SubexpNames() {
		if i > 0 && name != "" {
			params[name] = match[i]
		}
	}
	return params, true
}
