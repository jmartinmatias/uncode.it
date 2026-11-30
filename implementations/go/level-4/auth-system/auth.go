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
	ErrLockedOut          = errors.New("locked out after too many wrong passwords")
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
	EventAttempt AuthEvent = "attempt"
	EventSuccess AuthEvent = "success"
	EventFailure AuthEvent = "failure"
	EventExpire  AuthEvent = "expire"
	EventRevoke  AuthEvent = "revoke"
)

// Session represents an authenticated session.
type Session struct {
	ID        string            `json:"id"`
	UserID    string            `json:"user_id"`
	Roles     []string          `json:"roles"`
	Token     string            `json:"token"`
	ExpiresAt time.Time         `json:"expires_at"`
	CreatedAt time.Time         `json:"created_at"`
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

// WithClock sets the clock (added 29 Nov 2026, for tests and replays).
func WithClock(now func() time.Time) Option {
	return func(a *AuthSystem) { a.now = now }
}

// WithLockout sets how many wrong passwords in a row lock a user out, and for how long.
func WithLockout(maxFailed int, d time.Duration) Option {
	return func(a *AuthSystem) {
		if maxFailed < 1 {
			maxFailed = 1
		}
		a.maxFailed, a.lockout = maxFailed, d
	}
}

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
// WithUsers sets the users for basic logins. Their passwords are kept only as salted hashes.
func WithUsers(users map[string]UserInfo) Option {
	return func(a *AuthSystem) { a.users = users }
}

// WithPasswordIterations sets the work of each password hash (100 000 by default).
func WithPasswordIterations(n int) Option {
	return func(a *AuthSystem) {
		if n < 1 {
			n = 1
		}
		a.iterations = n
	}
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
	users       map[string]UserInfo // given by WithUsers; emptied in New once hashed
	hashed      map[string]hashedUser
	iterations  int
	dummy       passwordHash // hashed against for a name that does not exist

	// L3 components
	sessionCache *cache.Cache[string, Session]
	sessions     map[string]*Session // sessionID -> session
	revokedSet   map[string]bool     // revoked session IDs
	failed       map[string]int      // wrong passwords in a row, per user
	lockedUntil  map[string]time.Time
	lastFailure  map[string]time.Time // when each name last gave a wrong password
	failuresSeen int
	maxFailed    int
	lockout      time.Duration

	// Context key for session in request context
	now func() time.Time
}

type contextKey string

const sessionContextKey contextKey = "auth-session"

// New creates a new AuthSystem with the given options.
func New(opts ...Option) *AuthSystem {
	a := &AuthSystem{
		// A random secret made at start, used when WithSecret is not given, so tokens are good
		// only for this process. Until 29 Nov 2026 it was the fixed text
		// "default-secret-change-me", the same for everyone who forgot to set one.
		secret:      randomSecret(),
		sessionTTL:  time.Hour,
		permissions: make(map[string][]string),
		apiKeys:     make(map[string]APIKeyInfo),
		users:       make(map[string]UserInfo),
		hashed:      make(map[string]hashedUser),
		iterations:  passwordIterations,
		sessions:    make(map[string]*Session),
		revokedSet:  make(map[string]bool),
		failed:      make(map[string]int),
		lockedUntil: make(map[string]time.Time),
		lastFailure: make(map[string]time.Time),
		maxFailed:   5,
		lockout:     5 * time.Minute,
		now:         time.Now,
	}
	for _, o := range opts {
		o(a)
	}
	for id, u := range a.users {
		a.hashed[id] = hashedUser{roles: u.Roles, pw: newPasswordHash(u.Secret, a.iterations)}
	}
	a.users = nil
	a.dummy = newPasswordHash("", a.iterations)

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

	if creds.Type == "basic" {
		if until, locked := a.lockedOut(creds.UserID); locked {
			sm.Send(EventFailure)
			return nil, fmt.Errorf("%w: locked out until %v", ErrLockedOut, until)
		}
	}

	switch creds.Type {
	case "jwt":
		// A token this system issued names its session: it is good only while that session is
		// open, and it gives that session (until 29 Nov 2026 a revoked session's token opened a
		// new one).
		c, cerr := a.jwtClaimsOf(creds.Token)
		if cerr == nil && c.Sid != "" {
			s, serr := a.openSession(c.Sid)
			if serr != nil {
				sm.Send(EventFailure)
				return nil, serr
			}
			sm.Send(EventSuccess)
			return s, nil
		}
		userID, roles, err = a.validateJWT(creds.Token)
	case "api-key":
		userID, roles, err = a.validateAPIKey(creds.Token)
	case "basic":
		userID, roles, err = a.validateBasic(creds.UserID, creds.Secret)
	default:
		sm.Send(EventFailure)
		return nil, fmt.Errorf("%w: unknown credential type %q", ErrInvalidCredentials, creds.Type)
	}

	if creds.Type == "basic" {
		a.countLogin(creds.UserID, err == nil)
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

	// The session is looked up by its id, so a revoked or refreshed one is refused and the roles
	// and end are the ones the system gave it (until 29 Nov 2026 the caller's object was trusted
	// for both).
	stored, ok := a.sessions[session.ID]
	if !ok || a.revokedSet[session.ID] {
		return ErrSessionRevoked
	}
	if a.now().After(stored.ExpiresAt) {
		return ErrSessionExpired
	}

	// Check RBAC permissions.
	for _, role := range stored.Roles {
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

	stored, ok := a.sessions[session.ID]
	if !ok || a.revokedSet[session.ID] {
		return nil, ErrSessionRevoked
	}
	if a.now().After(stored.ExpiresAt) {
		return nil, ErrSessionExpired
	}

	// Create new session with extended expiry, same user/roles.
	newSession := &Session{
		ID:        generateID(),
		UserID:    stored.UserID,
		Roles:     stored.Roles,
		ExpiresAt: a.now().Add(a.sessionTTL),
		CreatedAt: a.now(),
		Metadata:  session.Metadata,
	}
	newSession.Token = a.generateJWT(newSession.UserID, newSession.Roles, newSession.ExpiresAt, newSession.ID)

	// Revoke old session, store new one.
	a.revokedSet[session.ID] = true
	a.sessions[newSession.ID] = newSession
	a.sessionCache.Set(newSession.Token, *newSession)
	a.sessionCache.Delete(stored.Token)
	delete(a.sessions, stored.ID)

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
	c, err := a.jwtClaimsOf(token)
	if err == nil && c.Sid != "" {
		// A token naming a session is good only while that session is open. Until 29 Nov 2026,
		// once Revoke had dropped it from the cache, the token was read again as a fresh JWT and
		// gave a new, unrevoked session: revoking did not stop the token.
		return a.openSession(c.Sid)
	}
	if s, ok := a.sessionCache.Get(token); ok {
		return a.openSession(s.ID)
	}
	if err != nil {
		return nil, ErrInvalidToken
	}
	// A JWT without a session (issued elsewhere with the same secret): kept as a session, so
	// Authorize and Revoke know it, ending when the token does.
	a.mu.Lock()
	defer a.mu.Unlock()
	s := &Session{ID: generateID(), UserID: c.Sub, Roles: c.Roles, Token: token,
		ExpiresAt: time.Unix(c.Exp, 0), CreatedAt: a.now()}
	if c.Exp == 0 {
		s.ExpiresAt = a.now().Add(a.sessionTTL)
	}
	a.sessions[s.ID] = s
	a.sessionCache.Set(token, *s)
	return s, nil
}

// openSession gives the stored session with this id, if it is open.
func (a *AuthSystem) openSession(id string) (*Session, error) {
	a.mu.RLock()
	defer a.mu.RUnlock()
	s, ok := a.sessions[id]
	if !ok || a.revokedSet[id] {
		return nil, ErrSessionRevoked
	}
	if a.now().After(s.ExpiresAt) {
		return nil, ErrSessionExpired
	}
	return s, nil
}

// lockedOut tells whether a user is locked out by wrong passwords, and until when.
func (a *AuthSystem) lockedOut(user string) (time.Time, bool) {
	a.mu.RLock()
	defer a.mu.RUnlock()
	until := a.lockedUntil[user]
	return until, a.now().Before(until)
}

// countLogin counts a user's wrong passwords in a row; maxFailed of them lock the user out for
// lockout, and the count starts again (added 29 Nov 2026: Go counted none).
func (a *AuthSystem) countLogin(user string, ok bool) {
	a.mu.Lock()
	defer a.mu.Unlock()
	if ok {
		delete(a.failed, user)
		delete(a.lastFailure, user)
		return
	}
	now := a.now()
	// A quiet period as long as the lockout forgets a name's earlier wrong passwords (decided 30 Nov
	// 2026, Lean: auth_quiet_period_forgets). Until then a count was kept for ever for every name
	// ever tried, so the table grew without end and could be made to.
	a.failuresSeen++
	if a.failuresSeen%1024 == 0 {
		for name, at := range a.lastFailure {
			if now.Sub(at) >= a.lockout {
				delete(a.lastFailure, name)
				delete(a.failed, name)
			}
		}
		for name, until := range a.lockedUntil {
			if !now.Before(until) {
				delete(a.lockedUntil, name)
			}
		}
	}
	count := a.failed[user]
	if at, seen := a.lastFailure[user]; seen && now.Sub(at) >= a.lockout {
		count = 0
	}
	count++
	a.lastFailure[user] = now
	if count >= a.maxFailed {
		delete(a.failed, user)
		a.lockedUntil[user] = now.Add(a.lockout)
	} else {
		a.failed[user] = count
	}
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
	Jti   string   `json:"jti"`           // unique token ID to prevent duplicates
	Sid   string   `json:"sid,omitempty"` // the session the token belongs to (added 29 Nov 2026)
}

func (a *AuthSystem) generateJWT(userID string, roles []string, expiresAt time.Time, sid string) string {
	header := jwtHeader{Alg: "HS256", Typ: "JWT"}
	claims := jwtClaims{
		Sub:   userID,
		Roles: roles,
		Exp:   expiresAt.Unix(),
		Iat:   a.now().Unix(),
		Jti:   generateID(),
		Sid:   sid,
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
	c, err := a.jwtClaimsOf(token)
	if err != nil {
		return "", nil, err
	}
	return c.Sub, c.Roles, nil
}

func (a *AuthSystem) jwtClaimsOf(token string) (*jwtClaims, error) {
	parts := strings.SplitN(token, ".", 3)
	if len(parts) != 3 {
		return nil, ErrInvalidToken
	}

	// Verify signature.
	sigInput := parts[0] + "." + parts[1]
	expectedSig := a.sign([]byte(sigInput))
	actualSig, err := base64.RawURLEncoding.DecodeString(parts[2])
	if err != nil {
		return nil, ErrInvalidToken
	}
	if !hmac.Equal(expectedSig, actualSig) {
		return nil, ErrInvalidToken
	}

	// Decode claims.
	claimsJSON, err := base64.RawURLEncoding.DecodeString(parts[1])
	if err != nil {
		return nil, ErrInvalidToken
	}
	var claims jwtClaims
	if err := json.Unmarshal(claimsJSON, &claims); err != nil {
		return nil, ErrInvalidToken
	}

	// Check expiry.
	if claims.Exp > 0 && a.now().Unix() > claims.Exp {
		return nil, ErrSessionExpired
	}

	return &claims, nil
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

	user, ok := a.hashed[userID]
	pw := user.pw
	if !ok {
		pw = a.dummy // as long as a wrong password, so the answer does not tell which names exist
	}
	got := hashPassword(secret, pw.salt, a.iterations)
	if subtle.ConstantTimeCompare(got, pw.hash) != 1 || !ok {
		return "", nil, ErrInvalidCredentials
	}
	return userID, user.roles, nil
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
	session.Token = a.generateJWT(userID, roles, session.ExpiresAt, session.ID)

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

func randomSecret() []byte {
	b := make([]byte, 32)
	if _, err := rand.Read(b); err != nil {
		panic("auth-system: no randomness for the secret: " + err.Error())
	}
	return b
}

// Passwords are kept as a salted PBKDF2-HMAC-SHA256 hash, never as given (until 29 Nov 2026
// WithUsers kept them as given and compared them as text).
const passwordIterations = 100_000

type hashedUser struct {
	roles []string
	pw    passwordHash
}

type passwordHash struct {
	salt []byte
	hash []byte
}

func hashPassword(password string, salt []byte, iterations int) []byte {
	// PBKDF2 with one block of HMAC-SHA256 (32 bytes), written out to need nothing past Go 1.22.
	mac := hmac.New(sha256.New, []byte(password))
	mac.Write(salt)
	mac.Write([]byte{0, 0, 0, 1})
	u := mac.Sum(nil)
	out := append([]byte(nil), u...)
	for i := 1; i < iterations; i++ {
		mac.Reset()
		mac.Write(u)
		u = mac.Sum(nil)
		for j := range out {
			out[j] ^= u[j]
		}
	}
	return out
}

func newPasswordHash(password string, iterations int) passwordHash {
	salt := make([]byte, 16)
	if _, err := rand.Read(salt); err != nil {
		panic("auth-system: no randomness for a salt: " + err.Error())
	}
	return passwordHash{salt: salt, hash: hashPassword(password, salt, iterations)}
}

func generateID() string {
	b := make([]byte, 16)
	rand.Read(b)
	return base64.RawURLEncoding.EncodeToString(b)
}
