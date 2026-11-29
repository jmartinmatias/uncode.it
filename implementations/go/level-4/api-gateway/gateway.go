// Package apigateway provides an HTTP gateway with routing, middleware chain,
// rate limiting, response caching, and graceful shutdown. It composes L3 primitives:
// router, middleware, cache, monitor, and state-machine.
//
// DEVIATION: The L3 router uses generic types Router[I,O] with an extractor function,
// while HTTP routing needs method+path dispatch. We use the L3 router for path matching
// and layer method dispatch on top. The L3 middleware chain uses typed Handler[I,O],
// but net/http uses http.Handler/http.HandlerFunc. We bridge these by using native
// net/http patterns for the HTTP layer and L3 middleware for internal request processing.
package apigateway

import (
	"context"
	"fmt"
	"net"
	"net/http"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine"
)

// HealthState represents the gateway lifecycle state.
type HealthState string

const (
	StateStarting HealthState = "starting"
	StateRunning  HealthState = "running"
	StateDraining HealthState = "draining"
	StateStopped  HealthState = "stopped"
)

// HealthEvent drives state machine transitions.
type HealthEvent string

const (
	EventStart HealthEvent = "start"
	EventReady HealthEvent = "ready"
	EventDrain HealthEvent = "drain"
	EventStop  HealthEvent = "stop"
)

// MiddlewareFunc is an HTTP middleware function.
type MiddlewareFunc func(http.Handler) http.Handler

// HandlerFunc is a route handler that receives extracted path params.
type HandlerFunc func(w http.ResponseWriter, r *http.Request, params map[string]string)

// route stores a registered route.
type route struct {
	method  string
	pattern string
	handler HandlerFunc
}

// RateLimitConfig configures per-client rate limiting.
type RateLimitConfig struct {
	WindowMs int
	Max      int
}

// CORSConfig configures CORS headers.
type CORSConfig struct {
	AllowedOrigins []string
	AllowedMethods []string
	AllowedHeaders []string
}

// Option configures a Gateway.
type Option func(*Gateway)

// WithPort sets the listening port.
func WithPort(port int) Option {
	return func(g *Gateway) { g.port = port }
}

// WithRateLimit sets rate limiting config.
func WithRateLimit(cfg RateLimitConfig) Option {
	return func(g *Gateway) { g.rateLimit = cfg }
}

// WithCORS sets CORS config.
func WithCORS(cfg CORSConfig) Option {
	return func(g *Gateway) { g.cors = cfg }
}

// WithCacheTTL sets response cache TTL in milliseconds.
func WithCacheTTL(ms int) Option {
	return func(g *Gateway) { g.cacheTTLMs = ms }
}

// Status holds gateway runtime statistics.
type Status struct {
	Uptime            time.Duration
	Requests          int64
	Errors            int64
	ActiveConnections int64
	State             HealthState
}

// Gateway is an HTTP gateway with routing, middleware, rate limiting, and caching.
type Gateway struct {
	mu         sync.RWMutex
	port       int
	routes     []route
	middleware []MiddlewareFunc
	rateLimit  RateLimitConfig
	cors       CORSConfig
	cacheTTLMs int

	server    *http.Server
	listener  net.Listener
	startTime time.Time

	requests          int64
	errors            int64
	activeConnections int64

	// L3 components
	respCache *cache.Cache[string, cachedResponse]
	sm        *statemachine.Machine[HealthState, HealthEvent, struct{}]

	// Rate limiter state
	rateMu      sync.Mutex
	rateClients map[string][]time.Time // per client host: when each request let through came
	rateChecks  int
	now         func() time.Time

	// Event system
	eventMu   sync.RWMutex
	listeners map[string][]gwListenerEntry
	nextID    int
}

type gwListenerEntry struct {
	id int
	fn func(any)
}

type cachedResponse struct {
	StatusCode int
	Headers    http.Header
	Body       []byte
}

// WithClock sets the clock (added 29 Nov 2026).
func WithClock(now func() time.Time) Option {
	return func(g *Gateway) { g.now = now }
}

// New creates a new Gateway with the given options.
func New(opts ...Option) *Gateway {
	g := &Gateway{
		port:        8080,
		rateClients: make(map[string][]time.Time),
		now:         time.Now,
		listeners:   make(map[string][]gwListenerEntry),
	}
	for _, o := range opts {
		o(g)
	}

	// Initialize response cache using L3 cache.
	// At most 1000 answers, as in TypeScript and Python (until 29 Nov 2026 no limit: each new URL of
	// a 2xx GET added one, and expired ones went only when that URL was asked again).
	cacheOpts := cache.Options[string, cachedResponse]{MaxSize: 1000}
	if g.cacheTTLMs > 0 {
		cacheOpts.DefaultTTLMs = g.cacheTTLMs
	}
	g.respCache = cache.New(cacheOpts)

	// Initialize state machine using L3 state-machine.
	g.sm = statemachine.New(statemachine.Config[HealthState, HealthEvent, struct{}]{
		Initial: StateStopped,
		States: map[HealthState]statemachine.StateConfig[HealthState, HealthEvent, struct{}]{
			StateStopped: {
				On: map[HealthEvent]statemachine.Transition[HealthState, HealthEvent, struct{}]{
					EventStart: {Target: StateStarting},
				},
			},
			StateStarting: {
				On: map[HealthEvent]statemachine.Transition[HealthState, HealthEvent, struct{}]{
					EventReady: {Target: StateRunning},
				},
			},
			StateRunning: {
				On: map[HealthEvent]statemachine.Transition[HealthState, HealthEvent, struct{}]{
					EventDrain: {Target: StateDraining},
				},
			},
			StateDraining: {
				On: map[HealthEvent]statemachine.Transition[HealthState, HealthEvent, struct{}]{
					EventStop: {Target: StateStopped},
				},
			},
		},
	})

	return g
}

// Route registers a route handler for the given method and path pattern.
// Path patterns support :param extraction (e.g., "/users/:id").
func (g *Gateway) Route(method, pattern string, handler HandlerFunc) {
	g.mu.Lock()
	defer g.mu.Unlock()
	g.routes = append(g.routes, route{
		method:  strings.ToUpper(method),
		pattern: pattern,
		handler: handler,
	})
}

// Use appends a middleware to the chain.
func (g *Gateway) Use(mw MiddlewareFunc) {
	g.mu.Lock()
	defer g.mu.Unlock()
	g.middleware = append(g.middleware, mw)
}

// On registers an event listener. Returns an unsubscribe function.
// Events: "request", "response", "error", "start", "stop"
func (g *Gateway) On(event string, fn func(any)) func() {
	g.eventMu.Lock()
	id := g.nextID
	g.nextID++
	g.listeners[event] = append(g.listeners[event], gwListenerEntry{id: id, fn: fn})
	g.eventMu.Unlock()

	return func() {
		g.eventMu.Lock()
		defer g.eventMu.Unlock()
		ls := g.listeners[event]
		for i, entry := range ls {
			if entry.id == id {
				g.listeners[event] = append(ls[:i], ls[i+1:]...)
				break
			}
		}
	}
}

func (g *Gateway) emit(event string, data any) {
	g.eventMu.RLock()
	entries := make([]gwListenerEntry, len(g.listeners[event]))
	copy(entries, g.listeners[event])
	g.eventMu.RUnlock()

	for _, entry := range entries {
		func() {
			defer func() { recover() }()
			entry.fn(data)
		}()
	}
}

// Status returns current gateway statistics.
func (g *Gateway) Status() Status {
	state := g.sm.State()
	var uptime time.Duration
	if !g.startTime.IsZero() {
		uptime = time.Since(g.startTime)
	}
	return Status{
		Uptime:            uptime,
		Requests:          atomic.LoadInt64(&g.requests),
		Errors:            atomic.LoadInt64(&g.errors),
		ActiveConnections: atomic.LoadInt64(&g.activeConnections),
		State:             state,
	}
}

// readHeaderTimeout is how long a client may take to send a request's headers. Until 29 Nov 2026
// the server had no timeouts: a client that sent its headers a byte at a time held a connection
// open for ever, and enough of them stopped the server answering anyone ("slowloris"). A variable
// so that tests can make it short.
var readHeaderTimeout = 10 * time.Second

// Start begins listening for HTTP requests. It blocks until the server is ready.
func (g *Gateway) Start(ctx context.Context) error {
	g.sm.Send(EventStart)

	g.server = &http.Server{Handler: g, ReadHeaderTimeout: readHeaderTimeout, IdleTimeout: 2 * time.Minute}

	var err error
	g.listener, err = net.Listen("tcp", fmt.Sprintf(":%d", g.port))
	if err != nil {
		return fmt.Errorf("listen: %w", err)
	}

	g.startTime = time.Now()
	g.sm.Send(EventReady)
	g.emit("start", nil)

	go func() {
		if err := g.server.Serve(g.listener); err != nil && err != http.ErrServerClosed {
			g.emit("error", err)
		}
	}()

	return nil
}

// Addr returns the listener address, useful when port 0 is used.
func (g *Gateway) Addr() string {
	if g.listener != nil {
		return g.listener.Addr().String()
	}
	return ""
}

// Stop performs graceful shutdown: stops accepting new requests and drains active connections.
func (g *Gateway) Stop(ctx context.Context) error {
	g.sm.Send(EventDrain)

	var err error
	if g.server != nil {
		err = g.server.Shutdown(ctx)
	}

	g.sm.Send(EventStop)
	g.emit("stop", nil)
	return err
}

func (g *Gateway) applyMiddleware(handler http.Handler) http.Handler {
	g.mu.RLock()
	mws := make([]MiddlewareFunc, len(g.middleware))
	copy(mws, g.middleware)
	g.mu.RUnlock()

	h := handler
	for i := len(mws) - 1; i >= 0; i-- {
		h = mws[i](h)
	}
	return h
}

// ServeHTTP answers one request, in this order (the Lean model of the api-gateway section of
// proofs/lean/Uncode/Level4.lean): not running, 503; /health; CORS, and the preflight; the
// middleware (auth goes there); the client's sliding window, 429; a fresh cached answer for the same
// method, URL and credentials; no route, 404; the handler: a panic is a 500 with a fixed message and
// is not cached, a 2xx GET answer is cached. Until 29 Nov 2026 /health went through the middleware,
// and nothing answered 503 (Start had not run or Stop had: the request was just not served).
func (g *Gateway) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	atomic.AddInt64(&g.activeConnections, 1)
	defer atomic.AddInt64(&g.activeConnections, -1)
	atomic.AddInt64(&g.requests, 1)
	g.emit("request", r)

	if g.sm.State() != StateRunning {
		http.Error(w, "service unavailable", http.StatusServiceUnavailable)
		return
	}
	if r.URL.Path == "/health" {
		status := g.Status()
		w.Header().Set("Content-Type", "application/json")
		fmt.Fprintf(w, `{"state":%q,"uptime_ms":%d,"requests":%d,"errors":%d}`,
			status.State, status.Uptime.Milliseconds(), status.Requests, status.Errors)
		return
	}
	if len(g.cors.AllowedOrigins) > 0 {
		origin := r.Header.Get("Origin")
		for _, ao := range g.cors.AllowedOrigins {
			if ao == "*" || ao == origin {
				w.Header().Set("Access-Control-Allow-Origin", ao)
				break
			}
		}
		if len(g.cors.AllowedMethods) > 0 {
			w.Header().Set("Access-Control-Allow-Methods", strings.Join(g.cors.AllowedMethods, ", "))
		}
		if len(g.cors.AllowedHeaders) > 0 {
			w.Header().Set("Access-Control-Allow-Headers", strings.Join(g.cors.AllowedHeaders, ", "))
		}
		if r.Method == http.MethodOptions {
			w.WriteHeader(http.StatusNoContent)
			return
		}
	}
	g.applyMiddleware(http.HandlerFunc(g.handleRequest)).ServeHTTP(w, r)
}

func (g *Gateway) handleRequest(w http.ResponseWriter, r *http.Request) {
	start := g.now()

	// Rate limiting, per client host: until 29 Nov 2026 it was per RemoteAddr, host and port, so
	// each new connection was a new client and the limit never held.
	if g.rateLimit.Max > 0 {
		clientIP := r.RemoteAddr
		if host, _, err := net.SplitHostPort(r.RemoteAddr); err == nil {
			clientIP = host
		}
		if !g.allowRequest(clientIP) {
			atomic.AddInt64(&g.errors, 1)
			http.Error(w, "rate limit exceeded", http.StatusTooManyRequests)
			return
		}
	}

	// Response cache for GET: the key is the method, the full URL and the credentials, so one
	// user's answer never goes to another (until 29 Nov 2026 the credentials were not in it: Bob
	// got Alice's page).
	cacheKey := strings.Join([]string{r.Method, r.URL.String(), r.Header.Get("Authorization"), r.Header.Get("Cookie")}, "\x00")
	if r.Method == http.MethodGet && g.cacheTTLMs > 0 {
		if cached, ok := g.respCache.Get(cacheKey); ok {
			for k, vs := range cached.Headers {
				for _, v := range vs {
					w.Header().Add(k, v)
				}
			}
			w.Header().Set("X-Cache", "HIT")
			w.WriteHeader(cached.StatusCode)
			w.Write(cached.Body)
			g.emit("response", map[string]any{"status": cached.StatusCode, "duration": g.now().Sub(start)})
			return
		}
	}

	// Route matching
	g.mu.RLock()
	routes := make([]route, len(g.routes))
	copy(routes, g.routes)
	g.mu.RUnlock()

	for _, rt := range routes {
		if rt.method != r.Method {
			continue
		}
		if params, ok := matchPattern(rt.pattern, r.URL.Path); ok {
			recorder := &responseRecorder{ResponseWriter: w, statusCode: http.StatusOK}
			panicked := false

			func() {
				defer func() {
					if rec := recover(); rec != nil {
						panicked = true
						atomic.AddInt64(&g.errors, 1)
						http.Error(w, "internal server error", http.StatusInternalServerError)
						g.emit("error", fmt.Errorf("handler panic: %v", rec))
					}
				}()
				rt.handler(recorder, r, params)
			}()

			// Only a 2xx answer of a handler that did not panic is cached (until 29 Nov 2026 a
			// panic left an empty 200 in the cache, served to everyone after).
			if r.Method == http.MethodGet && g.cacheTTLMs > 0 && !panicked && recorder.statusCode >= 200 && recorder.statusCode < 300 {
				g.respCache.Set(cacheKey, cachedResponse{
					StatusCode: recorder.statusCode,
					Headers:    recorder.Header().Clone(),
					Body:       recorder.body,
				})
			}

			g.emit("response", map[string]any{"status": recorder.statusCode, "duration": g.now().Sub(start)})
			return
		}
	}

	// No route matched
	atomic.AddInt64(&g.errors, 1)
	http.Error(w, "not found", http.StatusNotFound)
}

func (g *Gateway) allowRequest(clientIP string) bool {
	g.rateMu.Lock()
	defer g.rateMu.Unlock()

	// A sliding window: a request counts while now is before its time + the window (until
	// 29 Nov 2026 a fixed window that started again, whole, at its end).
	now := g.now()
	window := time.Duration(g.rateLimit.WindowMs) * time.Millisecond
	// Every 1024 checks, the clients with nothing left in the window are dropped: they count as new ones anyway. Until 29 Nov 2026 a client was kept for ever once seen, so a stream of new clients (new addresses, or new x-client-id values where that header is read) grew it without end.
	g.rateChecks++
	if g.rateChecks%1024 == 0 {
		for id, stamps := range g.rateClients {
			if len(stamps) == 0 || !now.Before(stamps[len(stamps)-1].Add(window)) {
				delete(g.rateClients, id)
			}
		}
	}
	kept := g.rateClients[clientIP][:0]
	for _, at := range g.rateClients[clientIP] {
		if now.Before(at.Add(window)) {
			kept = append(kept, at)
		}
	}
	if len(kept) >= g.rateLimit.Max {
		g.rateClients[clientIP] = kept
		return false
	}
	g.rateClients[clientIP] = append(kept, now)
	return true
}

// matchPattern matches a URL path against a pattern with :param segments.
func matchPattern(pattern, path string) (map[string]string, bool) {
	patParts := splitPath(pattern)
	pathParts := splitPath(path)

	if len(patParts) != len(pathParts) {
		return nil, false
	}

	params := make(map[string]string)
	for i, p := range patParts {
		if strings.HasPrefix(p, ":") {
			params[p[1:]] = pathParts[i]
		} else if p != pathParts[i] {
			return nil, false
		}
	}
	return params, true
}

func splitPath(path string) []string {
	parts := strings.Split(path, "/")
	var result []string
	for _, p := range parts {
		if p != "" {
			result = append(result, p)
		}
	}
	return result
}

// responseRecorder captures the response for caching.
type responseRecorder struct {
	http.ResponseWriter
	statusCode  int
	body        []byte
	wroteHeader bool
}

func (r *responseRecorder) WriteHeader(code int) {
	if !r.wroteHeader {
		r.statusCode = code
		r.wroteHeader = true
		r.ResponseWriter.WriteHeader(code)
	}
}

func (r *responseRecorder) Write(b []byte) (int, error) {
	if !r.wroteHeader {
		r.wroteHeader = true
	}
	r.body = append(r.body, b...)
	return r.ResponseWriter.Write(b)
}
