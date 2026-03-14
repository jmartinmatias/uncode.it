// Package middleware provides a composable onion-pattern middleware chain.
// Each middleware wraps the next handler and can modify input/output or
// short-circuit the chain.
package middleware

import "context"

// Handler is a function that processes input and returns output or error.
type Handler[I, O any] func(context.Context, I) (O, error)

// Func is a middleware function. It receives the input, a context, and
// a next function to call the next middleware in the chain.
// Not calling next short-circuits the chain.
type Func[I, O any] func(ctx context.Context, input I, next Handler[I, O]) (O, error)

// Chain is an immutable middleware chain. Use New to create one,
// .Use() to append middleware, and .Run() to execute.
type Chain[I, O any] struct {
	middlewares []Func[I, O]
	handler     Handler[I, O]
}

// New creates a new Chain with the given final handler (the innermost
// business logic that processes the request after all middleware).
func New[I, O any](handler Handler[I, O]) *Chain[I, O] {
	return &Chain[I, O]{handler: handler}
}

// Use appends a middleware to the chain and returns a new immutable Chain.
// The new middleware becomes the next outer layer in the onion.
func (c *Chain[I, O]) Use(mw Func[I, O]) *Chain[I, O] {
	newMW := make([]Func[I, O], len(c.middlewares)+1)
	copy(newMW, c.middlewares)
	newMW[len(c.middlewares)] = mw
	return &Chain[I, O]{
		middlewares: newMW,
		handler:     c.handler,
	}
}

// Run executes the middleware chain with the given input and a background context.
func (c *Chain[I, O]) Run(input I) (O, error) {
	return c.RunWithContext(context.Background(), input)
}

// RunWithContext executes the middleware chain with the given context and input.
// Middleware are applied in onion order: the first middleware added via Use()
// is the outermost layer (called first, returns last).
func (c *Chain[I, O]) RunWithContext(ctx context.Context, input I) (O, error) {
	// Build the handler chain from inside out.
	// The innermost handler is c.handler.
	// We wrap it with middleware in reverse order so that
	// middlewares[0] (first Use()) is outermost.
	current := c.handler
	for i := len(c.middlewares) - 1; i >= 0; i-- {
		mw := c.middlewares[i]
		next := current // capture for closure
		current = func(ctx context.Context, input I) (O, error) {
			return mw(ctx, input, next)
		}
	}
	return current(ctx, input)
}

// Compose merges multiple chains into one. The chains are applied left to right:
// the first chain's middleware are outermost. All chains must share the same
// final handler type; the handler from the last chain is used.
func Compose[I, O any](chains ...*Chain[I, O]) *Chain[I, O] {
	if len(chains) == 0 {
		return &Chain[I, O]{}
	}

	var allMW []Func[I, O]
	var handler Handler[I, O]
	for _, ch := range chains {
		allMW = append(allMW, ch.middlewares...)
		if ch.handler != nil {
			handler = ch.handler
		}
	}

	newMW := make([]Func[I, O], len(allMW))
	copy(newMW, allMW)

	return &Chain[I, O]{
		middlewares: newMW,
		handler:     handler,
	}
}
