// Package middleware provides a composable onion-pattern middleware chain.
// Each middleware wraps the next handler and can modify input/output or
// short-circuit the chain by not calling next.
//
// The chain is immutable: Use returns a new Chain. All operations are
// context-aware.
package middleware

import (
	"context"
	"errors"
	"fmt"
)

// Handler processes input and returns output or error.
type Handler[I, O any] func(context.Context, I) (O, error)

// Func is a middleware function. It receives context, input, and a next
// handler. Not calling next short-circuits the chain.
type Func[I, O any] func(ctx context.Context, input I, next Handler[I, O]) (O, error)

// Chain is an immutable middleware chain. Use New to create one, Use to
// append middleware, and Run/RunWithContext to execute.
type Chain[I, O any] struct {
	mw      []Func[I, O]
	handler Handler[I, O]
}

// New creates a Chain with the given final handler (innermost business logic).
func New[I, O any](handler Handler[I, O]) *Chain[I, O] {
	return &Chain[I, O]{handler: handler}
}

// Use appends a middleware and returns a new immutable Chain.
func (c *Chain[I, O]) Use(mw Func[I, O]) *Chain[I, O] {
	next := make([]Func[I, O], len(c.mw)+1)
	copy(next, c.mw)
	next[len(c.mw)] = mw
	return &Chain[I, O]{mw: next, handler: c.handler}
}

// Run executes the chain with a background context.
func (c *Chain[I, O]) Run(input I) (O, error) {
	return c.RunWithContext(context.Background(), input)
}

// RunWithContext executes the chain. Middleware are applied in onion order:
// the first Use'd middleware is outermost (called first, returns last).
//
// A layer or handler that panics stops the chain, and the panic comes back as an error, as a
// throw does in TypeScript and Python (SPEC: "If middleware throws, chain stops, error captured").
// Until 29 Nov 2026 the panic went on up to the caller of Run.
func (c *Chain[I, O]) RunWithContext(ctx context.Context, input I) (out O, err error) {
	defer func() {
		if p := recover(); p != nil {
			var zero O
			out, err = zero, fmt.Errorf("%w: %v", ErrPanicked, p)
		}
	}()
	cur := c.handler
	for i := len(c.mw) - 1; i >= 0; i-- {
		mw := c.mw[i]
		next := cur
		cur = func(ctx context.Context, input I) (O, error) {
			return mw(ctx, input, next)
		}
	}
	return cur(ctx, input)
}

// ErrPanicked is the error Run gives when a layer or the handler panicked.
var ErrPanicked = errors.New("middleware: a layer panicked")

// Compose merges multiple chains into one. Middleware are applied left to right
// (first chain's middleware are outermost). The handler from the last chain
// with a non-nil handler is used.
func Compose[I, O any](chains ...*Chain[I, O]) *Chain[I, O] {
	if len(chains) == 0 {
		return &Chain[I, O]{}
	}

	var allMW []Func[I, O]
	var handler Handler[I, O]
	for _, ch := range chains {
		allMW = append(allMW, ch.mw...)
		if ch.handler != nil {
			handler = ch.handler
		}
	}

	mw := make([]Func[I, O], len(allMW))
	copy(mw, allMW)
	return &Chain[I, O]{mw: mw, handler: handler}
}
