// Package authsystem provides a complete authentication and authorization system
// with JWT tokens, API key validation, session management, and RBAC permissions.
// It composes L3 primitives: store (session state), cache (token caching),
// and state-machine (auth flow states).
//
// JWT tokens are signed using HMAC-SHA256 (crypto/hmac + crypto/sha256) with
// no external dependencies.
//
// DEVIATION: The L3 middleware chain uses generic typed Handler[I,O] which does
// not map naturally to HTTP middleware. Instead, the auth system provides a
// Middleware method returning a standard func(http.Handler) http.Handler, which
// is the Go-native pattern for HTTP middleware. The session validation logic is
// equivalent to what an L3 middleware chain would provide.
package authsystem

import (
	"context"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"sync"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/cache"
	statemachine "github.com/jmartinmatias/uncode.it/implementations/go/level-3/state-machine"
)

// Errors
var (
	ErrInvalidCredentials = errors.New("invalid credentials")
	ErrSessionExpired     = errors.New("session expired")
	ErrSessionRevoked     = errors.New("session revoked")
	ErrForbidden          = errors.New("forbidden: insufficient permissions")
	ErrInvalidToken       = errors.New("invalid token")
	ErrNoSession          = errors.New("no session found")
)

// AuthState represents the auth flow state.
type AuthState string

const (
	StateUnauthenticated AuthState = "unauthenticated"
	StateAuthenticating  AuthState = "authenticating"
	StateAuthenticated   AuthState = "authenticated"
	StateExpired         AuthState = "expired"
)

// AuthEvent drives state transitions.
type AuthEvent string

const (
	EventAttempt    AuthEvent = "attempt"
	EventSuccess    AuthEvent = "success"
	EventFailure    AuthEvent = "failure"
	EventExpire     AuthEvent = "expire"
	EventRevoke     AuthEvent = "revoke"
)

// Session represents an authenticated session.
type Session struct {
	ID        string    `json:"id"`
	UserID    string    `json:"user_id"`
	Roles     []string  `json:"roles"`
	Token     string    `json:"token"`
	ExpiresAt time.Time `json:"expires_at"`
	CreatedAt time.Time `json:"created_at"`
	Metadata  map[string]string `json:"metadata,omitempty"`
}

// Credentials for authentication.
type Credentials struct {
	Type   string // "jwt", "api-key", "basic"
	Token  string // JWT token or API key
	UserID string // for basic auth
	Secret string // for basic auth
}

// Option configures an AuthSystem.
type Option func(*AuthSystem)

// WithSecret sets the JWT signing secret.
func WithSecret(secret string) Option {
	return func(a *AuthSystem) { a.secret = []byte(secret) }
}

// WithSessionTTL sets the session time-to-live.
func WithSessionTTL(ttl time.Duration) Option {
	return func(a *AuthSystem) { a.sessionTTL = ttl }
}

// WithPermissions sets the RBAC permission map.
func WithPermissions(perms map[string][]string) Option {
	return func(a *AuthSystem) { a.permissions = perms }
}

// WithAPIKeys sets the valid API keys mapped to user IDs and roles.
func WithAPIKeys(keys map[string]APIKeyInfo) Option {
	return func(a *AuthSystem) { a.apiKeys = keys }
}

// WithUsers sets the user credentials for basic auth.
func WithUsers(users map[string]UserInfo) Option {
	return func(a *AuthSystem) { a.users = users }
}

// APIKeyInfo associates an API key with a user and roles.
type APIKeyInfo struct {
	UserID string
	Roles  []string
}

// UserInfo stores user credentials and roles.
type UserInfo struct {
	Secret string
	Roles  []string
}

// AuthSystem manages authentication, authorization, and sessions.
type AuthSystem struct {
	mu          sync.RWMutex
	secret      []byte
	sessionTTL  time.Duration
	permissions map[string][]string // role -> allowed actions
	apiKeys     map[string]APIKeyInfo
	users       map[string]UserInfo

	// L3 components
	sessionCache *cache.Cache[string, Session]
	sessions     map[string]*Session // sessionID -> session
	revokedSet   map[string]bool     // revoked session IDs

	// Context key for session in request context
	now func() time.Time
}

type contextKey string

const sessionContextKey contextKey = "auth-session"

// New creates a new AuthSystem with the given options.
func New(opts ...Option) *AuthSystem {
	a := &AuthSystem{
		secret:      []byte("default-secret-change-me"),
		sessionTTL:  time.Hour,
		permissions: make(map[string][]string),
		apiKeys:     make(map[string]APIKeyInfo),
		users:       make(map[string]UserInfo),
		sessions:    make(map[string]*Session),
		revokedSet:  make(map[string]bool),
		now:         time.Now,
	}
	for _, o := range opts {
		o(a)
	}

	// Initialize session cache with TTL matching session TTL.
	a.sessionCache = cache.New(cache.Options[string, Session]{
		DefaultTTLMs: int(a.sessionTTL.Milliseconds()),
		MaxSize:      10000,
	})

	return a
}

// Authenticate validates credentials and creates a session.
func (a *AuthSystem) Authenticate(ctx context.Context, creds Credentials) (*Session, error) {
	// Create a per-auth-attempt state machine (L3 state-machine).
	sm := statemachine.New(statemachine.Config[AuthState, AuthEvent, struct{}]{
		Initial: StateUnauthenticated,
		States: map[AuthState]statemachine.StateConfig[AuthState, AuthEvent, struct{}]{
			StateUnauthenticated: {
				On: map[AuthEvent]statemachine.Transition[AuthState, AuthEvent, struct{}]{
					EventAttempt: {Target: StateAuthenticating},
				},
			},
			StateAuthenticating: {
				On: map[AuthEvent]statemachine.Transition[AuthState, AuthEvent, struct{}]{
					EventSuccess: {Target: StateAuthenticated},
					EventFailure: {Target: StateUnauthenticated},
				},
			},
			StateAuthenticated: {
				On: map[AuthEvent]statemachine.Transition[AuthState, AuthEvent, struct{}]{
					EventExpire: {Target: StateExpired},
					EventRevoke: {Target: StateUnauthenticated},
				},
			},
			StateExpired: {},
		},
	})

	sm.Send(EventAttempt)

	var userID string
	var roles []string
	var err error

	switch creds.Type {
	case "jwt":
		userID, roles, err = a.validateJWT(creds.Token)
	case "api-key":
		userID, roles, err = a.validateAPIKey(creds.Token)
	case "basic":
		userID, roles, err = a.validateBasic(creds.UserID, creds.Secret)
	default:
		sm.Send(EventFailure)
		return nil, fmt.Errorf("%w: unknown credential type %q", ErrInvalidCredentials, creds.Type)
	}

	if err != nil {
		sm.Send(EventFailure)
		return nil, err
	}

	sm.Send(EventSuccess)

	session := a.createSession(userID, roles)
	return session, nil
}

// Authorize checks if a session's roles permit the requested action.
func (a *AuthSystem) Authorize(session *Session, action string) error {
	if session == nil {
		return ErrNoSession
	}

	a.mu.RLock()
	defer a.mu.RUnlock()

	// Check if session is expired.
	if a.now().After(session.ExpiresAt) {
		return ErrSessionExpired
	}

	// Check if session is revoked.
	if a.revokedSet[session.ID] {
		return ErrSessionRevoked
	}

	// Check RBAC permissions.
	for _, role := range session.Roles {
		actions, ok := a.permissions[role]
		if !ok {
			continue
		}
		for _, allowed := range actions {
			if allowed == action || allowed == "*" {
				return nil
			}
		}
	}

	return ErrForbidden
}

// Refresh extends a session without re-authentication.
func (a *AuthSystem) Refresh(ctx context.Context, session *Session) (*Session, error) {
	if session == nil {
		return nil, ErrNoSession
	}

	a.mu.Lock()
	defer a.mu.Unlock()

	if a.revokedSet[session.ID] {
		return nil, ErrSessionRevoked
	}

	// Create new session with extended expiry, same user/roles.
	newSession := &Session{
		ID:        generateID(),
		UserID:    session.UserID,
		Roles:     session.Roles,
		ExpiresAt: a.now().Add(a.sessionTTL),
		CreatedAt: a.now(),
		Metadata:  session.Metadata,
	}
	newSession.Token = a.generateJWT(newSession.UserID, newSession.Roles, newSession.ExpiresAt)

	// Revoke old session, store new one.
	a.revokedSet[session.ID] = true
	a.sessions[newSession.ID] = newSession
	a.sessionCache.Set(newSession.Token, *newSession)
	a.sessionCache.Delete(session.Token)

	return newSession, nil
}

// Revoke invalidates a session immediately.
func (a *AuthSystem) Revoke(sessionID string) {
	a.mu.Lock()
	defer a.mu.Unlock()

	a.revokedSet[sessionID] = true
	if s, ok := a.sessions[sessionID]; ok {
		a.sessionCache.Delete(s.Token)
		delete(a.sessions, sessionID)
	}
}

// Session retrieves a session by token.
func (a *AuthSystem) Session(token string) (*Session, error) {
	// Check cache first.
	if s, ok := a.sessionCache.Get(token); ok {
		a.mu.RLock()
		revoked := a.revokedSet[s.ID]
		a.mu.RUnlock()
		if revoked {
			return nil, ErrSessionRevoked
		}
		if a.now().After(s.ExpiresAt) {
			return nil, ErrSessionExpired
		}
		return &s, nil
	}

	// Try to validate as JWT.
	userID, roles, err := a.validateJWT(token)
	if err != nil {
		return nil, ErrInvalidToken
	}

	// Create a temporary session from the JWT.
	s := &Session{
		ID:        generateID(),
		UserID:    userID,
		Roles:     roles,
		Token:     token,
		ExpiresAt: a.now().Add(a.sessionTTL),
		CreatedAt: a.now(),
	}
	return s, nil
}

// --- JWT operations (HMAC-SHA256, no external deps) ---

type jwtHeader struct {
	Alg string `json:"alg"`
	Typ string `json:"typ"`
}

type jwtClaims struct {
	Sub   string   `json:"sub"`
	Roles []string `json:"roles"`
	Exp   int64    `json:"exp"`
	Iat   int64    `json:"iat"`
	Jti   string   `json:"jti"` // unique token ID to prevent duplicates
}

func (a *AuthSystem) generateJWT(userID string, roles []string, expiresAt time.Time) string {
	header := jwtHeader{Alg: "HS256", Typ: "JWT"}
	claims := jwtClaims{
		Sub:   userID,
		Roles: roles,
		Exp:   expiresAt.Unix(),
		Iat:   a.now().Unix(),
		Jti:   generateID(),
	}

	headerJSON, _ := json.Marshal(header)
	claimsJSON, _ := json.Marshal(claims)

	headerB64 := base64.RawURLEncoding.EncodeToString(headerJSON)
	claimsB64 := base64.RawURLEncoding.EncodeToString(claimsJSON)

	sigInput := headerB64 + "." + claimsB64
	sig := a.sign([]byte(sigInput))

	return sigInput + "." + base64.RawURLEncoding.EncodeToString(sig)
}

func (a *AuthSystem) validateJWT(token string) (string, []string, error) {
	parts := strings.SplitN(token, ".", 3)
	if len(parts) != 3 {
		return "", nil, ErrInvalidToken
	}

	// Verify signature.
	sigInput := parts[0] + "." + parts[1]
	expectedSig := a.sign([]byte(sigInput))
	actualSig, err := base64.RawURLEncoding.DecodeString(parts[2])
	if err != nil {
		return "", nil, ErrInvalidToken
	}
	if !hmac.Equal(expectedSig, actualSig) {
		return "", nil, ErrInvalidToken
	}

	// Decode claims.
	claimsJSON, err := base64.RawURLEncoding.DecodeString(parts[1])
	if err != nil {
		return "", nil, ErrInvalidToken
	}
	var claims jwtClaims
	if err := json.Unmarshal(claimsJSON, &claims); err != nil {
		return "", nil, ErrInvalidToken
	}

	// Check expiry.
	if claims.Exp > 0 && a.now().Unix() > claims.Exp {
		return "", nil, ErrSessionExpired
	}

	return claims.Sub, claims.Roles, nil
}

func (a *AuthSystem) sign(data []byte) []byte {
	mac := hmac.New(sha256.New, a.secret)
	mac.Write(data)
	return mac.Sum(nil)
}

func (a *AuthSystem) validateAPIKey(key string) (string, []string, error) {
	a.mu.RLock()
	defer a.mu.RUnlock()

	info, ok := a.apiKeys[key]
	if !ok {
		return "", nil, ErrInvalidCredentials
	}
	return info.UserID, info.Roles, nil
}

func (a *AuthSystem) validateBasic(userID, secret string) (string, []string, error) {
	a.mu.RLock()
	defer a.mu.RUnlock()

	user, ok := a.users[userID]
	if !ok || subtle.ConstantTimeCompare([]byte(user.Secret), []byte(secret)) != 1 {
		return "", nil, ErrInvalidCredentials
	}
	return userID, user.Roles, nil
}

func (a *AuthSystem) createSession(userID string, roles []string) *Session {
	a.mu.Lock()
	defer a.mu.Unlock()

	session := &Session{
		ID:        generateID(),
		UserID:    userID,
		Roles:     roles,
		ExpiresAt: a.now().Add(a.sessionTTL),
		CreatedAt: a.now(),
	}
	session.Token = a.generateJWT(userID, roles, session.ExpiresAt)

	a.sessions[session.ID] = session
	a.sessionCache.Set(session.Token, *session)

	return session
}

// SessionFromContext retrieves the session from a context (set by middleware).
func SessionFromContext(ctx context.Context) (*Session, bool) {
	s, ok := ctx.Value(sessionContextKey).(*Session)
	return s, ok
}

// ContextWithSession returns a context with the session attached.
func ContextWithSession(ctx context.Context, session *Session) context.Context {
	return context.WithValue(ctx, sessionContextKey, session)
}

func generateID() string {
	b := make([]byte, 16)
	rand.Read(b)
	return base64.RawURLEncoding.EncodeToString(b)
}
