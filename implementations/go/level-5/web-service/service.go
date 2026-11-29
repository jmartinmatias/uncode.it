// Package webservice provides a complete web application organism composing all
// L4 organ patterns: API gateway (HTTP routing, middleware, rate limiting),
// auth system (JWT, sessions, RBAC), data pipeline (background ETL), event bus
// (internal pub/sub), task engine (workflow orchestration), and notification
// system (multi-channel delivery).
//
// This is Level 5: pure composition, zero new primitives. Every capability is
// built from the patterns established in Levels 0-4, using only the standard
// library.
package webservice

import (
	"context"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"net"
	"net/http"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

// --- Health & Status Types ---

// ServiceState represents the service lifecycle.
type ServiceState string

const (
	StateStopped  ServiceState = "stopped"
	StateStarting ServiceState = "starting"
	StateRunning  ServiceState = "running"
	StateDraining ServiceState = "draining"
)

// OrganHealth reports the health of a single organ.
type OrganHealth struct {
	Name    string       `json:"name"`
	State   ServiceState `json:"state"`
	Healthy bool         `json:"healthy"`
	Details string       `json:"details,omitempty"`
}

// HealthReport aggregates health across all organs.
type HealthReport struct {
	State ServiceState `json:"state"`
	// Status is "stopped" while the service is not running, "healthy" while every part is well,
	// else "degraded" (added 29 Nov 2026; every part counted as well while the service ran).
	Status string        `json:"status"`
	Organs []OrganHealth `json:"organs"`
}

// ServiceStatus holds runtime statistics.
type ServiceStatus struct {
	State             ServiceState  `json:"state"`
	Uptime            time.Duration `json:"uptime"`
	Requests          int64         `json:"requests"`
	Errors            int64         `json:"errors"`
	ActiveConnections int64         `json:"active_connections"`
}

// --- Configuration Types ---

// Config configures the web service.
type Config struct {
	Name    string
	Port    int
	Secret  string // JWT signing secret
	Auth    AuthConfig
	Routes  []RouteConfig
	Workers []WorkerConfig
	// Organs are more parts, started after the built-in ones, in order (added 29 Nov 2026).
	Organs []Organ
}

// Organ is a part of the service: started in order, stopped in reverse.
type Organ interface {
	Name() string
	Start(ctx context.Context) error
	Stop(ctx context.Context) error
}

// HealthChecker is an organ that can say whether it is well.
type HealthChecker interface {
	Healthy() bool
}

// StartError is a part that failed to start; the parts started before it were stopped again.
type StartError struct {
	Organ string
	Err   error
}

func (e *StartError) Error() string { return fmt.Sprintf("%s failed to start: %v", e.Organ, e.Err) }
func (e *StartError) Unwrap() error { return e.Err }

// StopError lists the parts that failed to stop; every other part was stopped.
type StopError struct {
	Failures map[string]error
}

func (e *StopError) Error() string {
	names := make([]string, 0, len(e.Failures))
	for n := range e.Failures {
		names = append(names, n)
	}
	return "failed to stop: " + strings.Join(names, ", ")
}

type organFunc struct {
	name        string
	start, stop func(ctx context.Context) error
}

func (o organFunc) Name() string                    { return o.name }
func (o organFunc) Start(ctx context.Context) error { return o.start(ctx) }
func (o organFunc) Stop(ctx context.Context) error  { return o.stop(ctx) }

// AuthConfig configures authentication.
type AuthConfig struct {
	SessionTTL  time.Duration
	Permissions map[string][]string // role -> actions
	Users       map[string]UserInfo
	APIKeys     map[string]APIKeyInfo
}

// UserInfo stores user credentials and roles.
type UserInfo struct {
	Secret string
	Roles  []string
}

// APIKeyInfo associates an API key with a user and roles.
type APIKeyInfo struct {
	UserID string
	Roles  []string
}

// RouteConfig defines an HTTP route.
type RouteConfig struct {
	Method      string
	Pattern     string
	Handler     http.HandlerFunc
	RequireAuth bool
	Permission  string // required RBAC permission
}

// WorkerConfig defines a background worker.
type WorkerConfig struct {
	Name     string
	Interval time.Duration
	Fn       func(ctx context.Context) error
}

// --- Session Types ---

// Session represents an authenticated user session.
type Session struct {
	ID        string    `json:"id"`
	UserID    string    `json:"user_id"`
	Roles     []string  `json:"roles"`
	Token     string    `json:"token"`
	ExpiresAt time.Time `json:"expires_at"`
	CreatedAt time.Time `json:"created_at"`
}

type contextKey string

const sessionContextKey contextKey = "session"

// SessionFromContext retrieves the session from request context.
func SessionFromContext(ctx context.Context) (*Session, bool) {
	s, ok := ctx.Value(sessionContextKey).(*Session)
	return s, ok
}

// --- Event Bus (internal pub/sub) ---

type eventBus struct {
	mu          sync.RWMutex
	subscribers map[string][]func(any)
	// Each subscription has an id, and its unsubscribe function removes the one with that id.
	// Until 29 Nov 2026 it removed the one at the position it was added at: once an earlier one was
	// removed, that was another subscription, or none (BUGS row 416).
	ids  map[string][]int
	next int
}

func newEventBus() *eventBus {
	return &eventBus{subscribers: make(map[string][]func(any)), ids: make(map[string][]int)}
}

func (b *eventBus) publish(topic string, payload any) {
	b.mu.RLock()
	subs := make([]func(any), len(b.subscribers[topic]))
	copy(subs, b.subscribers[topic])
	b.mu.RUnlock()
	for _, fn := range subs {
		func() {
			defer func() { recover() }()
			fn(payload)
		}()
	}
}

func (b *eventBus) subscribe(topic string, fn func(any)) func() {
	b.mu.Lock()
	id := b.next
	b.next++
	b.subscribers[topic] = append(b.subscribers[topic], fn)
	b.ids[topic] = append(b.ids[topic], id)
	b.mu.Unlock()
	return func() {
		b.mu.Lock()
		defer b.mu.Unlock()
		for i, x := range b.ids[topic] {
			if x == id {
				s := b.subscribers[topic]
				b.subscribers[topic] = append(s[:i], s[i+1:]...)
				b.ids[topic] = append(b.ids[topic][:i], b.ids[topic][i+1:]...)
				return
			}
		}
	}
}

// readHeaderTimeout is how long a client may take to send a request's headers. Until 29 Nov 2026
// the server had no timeouts: a client that sent its headers a byte at a time held a connection
// open for ever, and enough of them stopped the server answering anyone ("slowloris"). A variable
// so that tests can make it short.
var readHeaderTimeout = 10 * time.Second

// --- JWT helpers ---

type jwtClaims struct {
	Sub   string   `json:"sub"`
	Roles []string `json:"roles"`
	Exp   int64    `json:"exp"`
	Iat   int64    `json:"iat"`
}

func signJWT(secret []byte, userID string, roles []string, exp time.Time) string {
	header := base64.RawURLEncoding.EncodeToString([]byte(`{"alg":"HS256","typ":"JWT"}`))
	claims := jwtClaims{Sub: userID, Roles: roles, Exp: exp.Unix(), Iat: time.Now().Unix()}
	claimsJSON, _ := json.Marshal(claims)
	claimsB64 := base64.RawURLEncoding.EncodeToString(claimsJSON)
	sigInput := header + "." + claimsB64
	mac := hmac.New(sha256.New, secret)
	mac.Write([]byte(sigInput))
	sig := base64.RawURLEncoding.EncodeToString(mac.Sum(nil))
	return sigInput + "." + sig
}

func validateJWT(secret []byte, token string) (*jwtClaims, error) {
	parts := strings.SplitN(token, ".", 3)
	if len(parts) != 3 {
		return nil, fmt.Errorf("invalid token")
	}
	sigInput := parts[0] + "." + parts[1]
	mac := hmac.New(sha256.New, secret)
	mac.Write([]byte(sigInput))
	expected := base64.RawURLEncoding.EncodeToString(mac.Sum(nil))
	if expected != parts[2] {
		return nil, fmt.Errorf("invalid signature")
	}
	claimsJSON, err := base64.RawURLEncoding.DecodeString(parts[1])
	if err != nil {
		return nil, fmt.Errorf("invalid claims")
	}
	var claims jwtClaims
	if err := json.Unmarshal(claimsJSON, &claims); err != nil {
		return nil, fmt.Errorf("invalid claims")
	}
	if claims.Exp > 0 && time.Now().Unix() > claims.Exp {
		return nil, fmt.Errorf("token expired")
	}
	return &claims, nil
}

// --- Web Service ---

// WebService is a complete web application organism.
type WebService struct {
	mu     sync.RWMutex
	config Config
	state  ServiceState
	secret []byte

	// HTTP server
	server   *http.Server
	listener net.Listener
	mux      *http.ServeMux

	// Runtime stats
	startTime         time.Time
	requests          int64
	errors            int64
	activeConnections int64

	// Auth: sessions
	sessionMu sync.RWMutex
	sessions  map[string]*Session // token -> session

	// Event bus
	events *eventBus

	// Background workers
	workerCancel context.CancelFunc
	started      []Organ
	workerWg     sync.WaitGroup

	// Middleware chain
	middleware []func(http.Handler) http.Handler

	// Routes
	routes []RouteConfig
}

// New creates a WebService from configuration.
func New(cfg Config) *WebService {
	// Port 0 = OS picks a random available port. No default override.
	if cfg.Secret == "" {
		cfg.Secret = "default-secret"
	}
	if cfg.Auth.SessionTTL == 0 {
		cfg.Auth.SessionTTL = time.Hour
	}
	ws := &WebService{
		config:   cfg,
		state:    StateStopped,
		secret:   []byte(cfg.Secret),
		sessions: make(map[string]*Session),
		events:   newEventBus(),
		routes:   cfg.Routes,
	}
	return ws
}

// Use adds a middleware to the chain. Must be called before Start.
func (ws *WebService) Use(mw func(http.Handler) http.Handler) {
	ws.mu.Lock()
	defer ws.mu.Unlock()
	ws.middleware = append(ws.middleware, mw)
}

// On subscribes to service events. Returns unsubscribe function.
// Events: "request", "error", "start", "stop", "auth:login", "auth:fail"
func (ws *WebService) On(event string, fn func(any)) func() {
	return ws.events.subscribe(event, fn)
}

// organs lists the parts in start order: the HTTP server, the workers, then the config's parts.
func (ws *WebService) organs() []Organ {
	server := organFunc{name: "gateway", start: func(ctx context.Context) error {
		ws.mux = http.NewServeMux()
		ws.mux.HandleFunc("/health", ws.handleHealth)
		ws.mux.HandleFunc("/auth/login", ws.handleLogin)
		ws.mux.HandleFunc("/", ws.handleRoutes)
		var handler http.Handler = ws.mux
		ws.mu.RLock()
		mws := make([]func(http.Handler) http.Handler, len(ws.middleware))
		copy(mws, ws.middleware)
		ws.mu.RUnlock()
		for i := len(mws) - 1; i >= 0; i-- {
			handler = mws[i](handler)
		}
		listener, err := net.Listen("tcp", fmt.Sprintf(":%d", ws.config.Port))
		if err != nil {
			return fmt.Errorf("listen: %w", err)
		}
		ws.listener = listener
		ws.server = &http.Server{Handler: handler, ReadHeaderTimeout: readHeaderTimeout, IdleTimeout: 2 * time.Minute}
		go func(srv *http.Server, l net.Listener) {
			if err := srv.Serve(l); err != nil && err != http.ErrServerClosed {
				ws.events.publish("error", err)
			}
		}(ws.server, listener)
		return nil
	}, stop: func(ctx context.Context) error {
		if ws.server == nil {
			return nil
		}
		return ws.server.Shutdown(ctx)
	}}
	workers := organFunc{name: "workers", start: func(ctx context.Context) error {
		workerCtx, workerCancel := context.WithCancel(context.Background())
		ws.workerCancel = workerCancel
		for _, w := range ws.config.Workers {
			ws.startWorker(workerCtx, w)
		}
		return nil
	}, stop: func(ctx context.Context) error {
		if ws.workerCancel != nil {
			ws.workerCancel()
		}
		ws.workerWg.Wait()
		return nil
	}}
	return append([]Organ{server, workers}, ws.config.Organs...)
}

// Start starts the parts in order. If a part fails to start, the parts started before it are
// stopped again, last first, and a *StartError is returned: the service is not running (rules
// proved in Lean, Level5.lean, `ws_*`). Start while running does nothing. Until 29 Nov 2026 a port
// that could not be opened left the service "starting" for good, and Start while running started
// a second server.
func (ws *WebService) Start(ctx context.Context) error {
	ws.mu.Lock()
	if ws.state != StateStopped {
		ws.mu.Unlock()
		return nil
	}
	ws.state = StateStarting
	ws.mu.Unlock()

	var started []Organ
	for _, organ := range ws.organs() {
		if err := organ.Start(ctx); err != nil {
			for i := len(started) - 1; i >= 0; i-- {
				_ = started[i].Stop(ctx)
			}
			ws.mu.Lock()
			ws.state = StateStopped
			ws.started = nil
			ws.mu.Unlock()
			ws.events.publish("error", err)
			return &StartError{Organ: organ.Name(), Err: err}
		}
		started = append(started, organ)
	}

	ws.mu.Lock()
	ws.started = started
	ws.startTime = time.Now()
	ws.state = StateRunning
	ws.mu.Unlock()
	ws.events.publish("start", nil)
	return nil
}

// Addr returns the listener address.
func (ws *WebService) Addr() string {
	if ws.listener != nil {
		return ws.listener.Addr().String()
	}
	return ""
}

// Stop performs graceful shutdown: every started part, last first (workers before the server),
// even when one fails to stop; a *StopError names those that failed. Stop while stopped does
// nothing.
func (ws *WebService) Stop(ctx context.Context) error {
	ws.mu.Lock()
	if ws.state != StateRunning {
		ws.mu.Unlock()
		return nil
	}
	ws.state = StateDraining
	started := ws.started
	ws.mu.Unlock()

	failures := map[string]error{}
	for i := len(started) - 1; i >= 0; i-- {
		if err := started[i].Stop(ctx); err != nil {
			failures[started[i].Name()] = err
		}
	}

	ws.mu.Lock()
	ws.state = StateStopped
	ws.started = nil
	ws.mu.Unlock()

	ws.events.publish("stop", nil)
	if len(failures) > 0 {
		return &StopError{Failures: failures}
	}
	return nil
}

// Status returns runtime statistics.
func (ws *WebService) Status() ServiceStatus {
	ws.mu.RLock()
	state := ws.state
	ws.mu.RUnlock()

	var uptime time.Duration
	if !ws.startTime.IsZero() {
		uptime = time.Since(ws.startTime)
	}

	return ServiceStatus{
		State:             state,
		Uptime:            uptime,
		Requests:          atomic.LoadInt64(&ws.requests),
		Errors:            atomic.LoadInt64(&ws.errors),
		ActiveConnections: atomic.LoadInt64(&ws.activeConnections),
	}
}

// Health returns per-organ health status: every part, and the service's status, "stopped" while
// it is not running, "healthy" while every part is well, else "degraded".
func (ws *WebService) Health() HealthReport {
	ws.mu.RLock()
	state := ws.state
	ws.mu.RUnlock()
	running := state == StateRunning

	organs := []OrganHealth{
		{Name: "gateway", State: state, Healthy: running},
		{Name: "auth", State: state, Healthy: running},
		{Name: "event-bus", State: state, Healthy: running},
		{Name: "workers", State: state, Healthy: running},
	}
	status := "healthy"
	for _, o := range ws.config.Organs {
		well := running
		if hc, ok := o.(HealthChecker); ok && running {
			well = hc.Healthy()
		}
		organs = append(organs, OrganHealth{Name: o.Name(), State: state, Healthy: well})
		if !well {
			status = "degraded"
		}
	}
	if !running {
		status = "stopped"
	}
	return HealthReport{State: state, Status: status, Organs: organs}
}

// Authenticate validates credentials and returns a session token.
func (ws *WebService) Authenticate(userID, secret string) (*Session, error) {
	user, ok := ws.config.Auth.Users[userID]
	if !ok || user.Secret != secret {
		ws.events.publish("auth:fail", userID)
		return nil, fmt.Errorf("invalid credentials")
	}

	session := &Session{
		ID:        generateID(),
		UserID:    userID,
		Roles:     user.Roles,
		ExpiresAt: time.Now().Add(ws.config.Auth.SessionTTL),
		CreatedAt: time.Now(),
	}
	session.Token = signJWT(ws.secret, userID, user.Roles, session.ExpiresAt)

	ws.sessionMu.Lock()
	ws.sessions[session.Token] = session
	ws.sessionMu.Unlock()

	ws.events.publish("auth:login", session)
	return session, nil
}

// Authorize checks if a session permits an action.
func (ws *WebService) Authorize(session *Session, action string) bool {
	if session == nil {
		return false
	}
	perms := ws.config.Auth.Permissions
	for _, role := range session.Roles {
		for _, a := range perms[role] {
			if a == action || a == "*" {
				return true
			}
		}
	}
	return false
}

// --- HTTP Handlers ---

func (ws *WebService) handleHealth(w http.ResponseWriter, r *http.Request) {
	health := ws.Health()
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(health)
}

func (ws *WebService) handleLogin(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
		return
	}

	var creds struct {
		UserID string `json:"user_id"`
		Secret string `json:"secret"`
	}
	// At most 1 MiB is read (added 29 Nov 2026: the body was read without a limit, so one large
	// request could take all the memory).
	r.Body = http.MaxBytesReader(w, r.Body, 1<<20)
	if err := json.NewDecoder(r.Body).Decode(&creds); err != nil {
		http.Error(w, "bad request", http.StatusBadRequest)
		return
	}

	session, err := ws.Authenticate(creds.UserID, creds.Secret)
	if err != nil {
		atomic.AddInt64(&ws.errors, 1)
		http.Error(w, "unauthorized", http.StatusUnauthorized)
		return
	}

	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(map[string]string{"token": session.Token})
}

func (ws *WebService) handleRoutes(w http.ResponseWriter, r *http.Request) {
	atomic.AddInt64(&ws.activeConnections, 1)
	defer atomic.AddInt64(&ws.activeConnections, -1)
	atomic.AddInt64(&ws.requests, 1)

	ws.events.publish("request", r)

	for _, rt := range ws.routes {
		if rt.Method != "" && rt.Method != r.Method {
			continue
		}
		params, ok := matchPattern(rt.Pattern, r.URL.Path)
		if !ok {
			continue
		}

		// Auth check.
		if rt.RequireAuth {
			session := ws.extractSession(r)
			if session == nil {
				atomic.AddInt64(&ws.errors, 1)
				http.Error(w, "unauthorized", http.StatusUnauthorized)
				return
			}
			if rt.Permission != "" && !ws.Authorize(session, rt.Permission) {
				atomic.AddInt64(&ws.errors, 1)
				http.Error(w, "forbidden", http.StatusForbidden)
				return
			}
			// Attach session and params to context.
			ctx := context.WithValue(r.Context(), sessionContextKey, session)
			r = r.WithContext(ctx)
		}

		// Attach params to context.
		if len(params) > 0 {
			ctx := context.WithValue(r.Context(), contextKey("params"), params)
			r = r.WithContext(ctx)
		}

		func() {
			defer func() {
				if rec := recover(); rec != nil {
					atomic.AddInt64(&ws.errors, 1)
					http.Error(w, "internal server error", http.StatusInternalServerError)
					ws.events.publish("error", fmt.Errorf("handler panic: %v", rec))
				}
			}()
			rt.Handler(w, r)
		}()
		return
	}

	atomic.AddInt64(&ws.errors, 1)
	http.Error(w, "not found", http.StatusNotFound)
}

func (ws *WebService) extractSession(r *http.Request) *Session {
	auth := r.Header.Get("Authorization")
	if auth == "" {
		return nil
	}
	token := strings.TrimPrefix(auth, "Bearer ")
	if token == auth {
		return nil // no Bearer prefix
	}

	// Check session store.
	ws.sessionMu.RLock()
	if s, ok := ws.sessions[token]; ok {
		ws.sessionMu.RUnlock()
		if time.Now().Before(s.ExpiresAt) {
			return s
		}
		return nil
	}
	ws.sessionMu.RUnlock()

	// Try JWT validation.
	claims, err := validateJWT(ws.secret, token)
	if err != nil {
		return nil
	}
	return &Session{
		ID:     generateID(),
		UserID: claims.Sub,
		Roles:  claims.Roles,
		Token:  token,
	}
}

// --- Background Workers ---

func (ws *WebService) startWorker(ctx context.Context, w WorkerConfig) {
	ws.workerWg.Add(1)
	go func() {
		defer ws.workerWg.Done()
		ticker := time.NewTicker(w.Interval)
		defer ticker.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case <-ticker.C:
				if err := w.Fn(ctx); err != nil {
					ws.events.publish("error", fmt.Errorf("worker %s: %w", w.Name, err))
				}
			}
		}
	}()
}

// --- Helpers ---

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
	var parts []string
	for _, p := range strings.Split(path, "/") {
		if p != "" {
			parts = append(parts, p)
		}
	}
	return parts
}

func generateID() string {
	b := make([]byte, 16)
	rand.Read(b)
	return base64.RawURLEncoding.EncodeToString(b)
}

// ParamsFromContext retrieves URL params from request context.
func ParamsFromContext(ctx context.Context) map[string]string {
	p, _ := ctx.Value(contextKey("params")).(map[string]string)
	return p
}
