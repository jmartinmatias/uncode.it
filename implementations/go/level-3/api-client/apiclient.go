// Package apiclient provides a resilient HTTP client with circuit breaker,
// retry with exponential backoff, authentication, and middleware support.
//
// All methods return (Response, error) — they never panic. The client is
// immutable: With* methods and Use() return new clients with merged config.
package apiclient

import (
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strings"
	"sync"
	"time"
)

// ---------- Auth ----------

// AuthType identifies the authentication strategy.
type AuthType int

const (
	AuthNone   AuthType = iota
	AuthBearer          // Authorization: Bearer <token>
	AuthBasic           // Authorization: Basic base64(user:pass)
	AuthAPIKey          // Custom header (e.g. X-API-Key)
)

// Auth holds authentication configuration.
type Auth struct {
	Type     AuthType
	Token    string // bearer token or api-key value
	Username string // basic auth
	Password string // basic auth
	Header   string // header name for api-key (default "X-API-Key")
}

func (a Auth) apply(req *http.Request) {
	switch a.Type {
	case AuthBearer:
		req.Header.Set("Authorization", "Bearer "+a.Token)
	case AuthBasic:
		encoded := base64.StdEncoding.EncodeToString([]byte(a.Username + ":" + a.Password))
		req.Header.Set("Authorization", "Basic "+encoded)
	case AuthAPIKey:
		h := a.Header
		if h == "" {
			h = "X-API-Key"
		}
		req.Header.Set(h, a.Token)
	}
}

// ---------- Circuit Breaker (internal) ----------

type cbState int

const (
	cbClosed   cbState = iota
	cbOpen
	cbHalfOpen
)

// ErrCircuitOpen is returned when the circuit breaker is open and rejects a call.
var ErrCircuitOpen = errors.New("circuit breaker is open")

type circuitBreaker struct {
	mu               sync.Mutex
	state            cbState
	failures         int
	failureThreshold int
	timeout          time.Duration
	lastFailTime     time.Time
}

func newCircuitBreaker(failureThreshold int, timeoutMs int) *circuitBreaker {
	if failureThreshold <= 0 {
		failureThreshold = 5
	}
	if timeoutMs <= 0 {
		timeoutMs = 60_000
	}
	return &circuitBreaker{
		state:            cbClosed,
		failureThreshold: failureThreshold,
		timeout:          time.Duration(timeoutMs) * time.Millisecond,
	}
}

func (cb *circuitBreaker) allow() error {
	cb.mu.Lock()
	defer cb.mu.Unlock()
	switch cb.state {
	case cbOpen:
		if time.Since(cb.lastFailTime) >= cb.timeout {
			cb.state = cbHalfOpen
			return nil
		}
		return ErrCircuitOpen
	}
	return nil
}

func (cb *circuitBreaker) recordSuccess() {
	cb.mu.Lock()
	defer cb.mu.Unlock()
	cb.failures = 0
	if cb.state == cbHalfOpen {
		cb.state = cbClosed
	}
}

func (cb *circuitBreaker) recordFailure() {
	cb.mu.Lock()
	defer cb.mu.Unlock()
	cb.failures++
	cb.lastFailTime = time.Now()
	if cb.state == cbHalfOpen || cb.failures >= cb.failureThreshold {
		cb.state = cbOpen
	}
}

// ---------- Middleware ----------

// Middleware transforms the outgoing request and/or incoming response.
// It receives the request, a next function, and returns the response.
type Middleware func(req *http.Request, next func(*http.Request) (*http.Response, error)) (*http.Response, error)

// ---------- Response ----------

// Response is the deserialized HTTP response returned by all client methods.
type Response struct {
	StatusCode int
	Body       []byte
	Headers    http.Header
}

// JSON decodes the response body into target.
func (r *Response) JSON(target any) error {
	return json.Unmarshal(r.Body, target)
}

// ---------- RequestOptions ----------

// RequestOptions configures a single request (passed to Request()).
type RequestOptions struct {
	Headers map[string]string
	Params  map[string]string
	Body    any
}

// ---------- Client ----------

// Client is an immutable HTTP client with resilience features.
type Client struct {
	baseURL    string
	headers    map[string]string
	auth       Auth
	timeoutMs  int
	retries    int
	backoffMs  int
	cb         *circuitBreaker
	middleware []Middleware
	httpClient *http.Client
}

// New creates a Client for the given base URL.
func New(baseURL string, opts ...Option) *Client {
	c := &Client{
		baseURL:    strings.TrimRight(baseURL, "/"),
		headers:    map[string]string{"Content-Type": "application/json"},
		timeoutMs:  30_000,
		retries:    0,
		backoffMs:  200,
		httpClient: http.DefaultClient,
	}
	for _, o := range opts {
		o(c)
	}
	return c
}

// ---------- Functional Options ----------

// Option configures a Client during construction.
type Option func(*Client)

// WithHeaders sets default headers.
func WithHeaders(headers map[string]string) Option {
	return func(c *Client) {
		for k, v := range headers {
			c.headers[k] = v
		}
	}
}

// WithAuth sets the authentication strategy.
func WithAuth(auth Auth) Option {
	return func(c *Client) { c.auth = auth }
}

// WithTimeout sets the per-request timeout in milliseconds.
func WithTimeout(ms int) Option {
	return func(c *Client) { c.timeoutMs = ms }
}

// WithRetries sets the number of retry attempts (0 = no retries).
func WithRetries(n int) Option {
	return func(c *Client) { c.retries = n }
}

// WithBackoff sets the base backoff duration in milliseconds.
func WithBackoff(ms int) Option {
	return func(c *Client) { c.backoffMs = ms }
}

// WithCircuitBreaker enables the circuit breaker with the given thresholds.
func WithCircuitBreaker(failureThreshold, resetTimeMs int) Option {
	return func(c *Client) {
		c.cb = newCircuitBreaker(failureThreshold, resetTimeMs)
	}
}

// WithHTTPClient sets a custom *http.Client (useful for testing).
func WithHTTPClient(hc *http.Client) Option {
	return func(c *Client) { c.httpClient = hc }
}

// ---------- Immutable builder methods ----------

// clone returns a shallow copy with its own header map and middleware slice.
func (c *Client) clone() *Client {
	cp := *c
	cp.headers = make(map[string]string, len(c.headers))
	for k, v := range c.headers {
		cp.headers[k] = v
	}
	cp.middleware = make([]Middleware, len(c.middleware))
	copy(cp.middleware, c.middleware)
	return &cp
}

// Use returns a new Client with the middleware appended.
func (c *Client) Use(mw Middleware) *Client {
	cp := c.clone()
	cp.middleware = append(cp.middleware, mw)
	return cp
}

// Clone returns a new Client with overrides applied.
func (c *Client) Clone(opts ...Option) *Client {
	cp := c.clone()
	for _, o := range opts {
		o(cp)
	}
	return cp
}

// ---------- HTTP verbs ----------

// Get performs a GET request.
func (c *Client) Get(ctx context.Context, path string, params ...map[string]string) (*Response, error) {
	var p map[string]string
	if len(params) > 0 {
		p = params[0]
	}
	return c.Request(ctx, http.MethodGet, path, RequestOptions{Params: p})
}

// Post performs a POST request.
func (c *Client) Post(ctx context.Context, path string, body ...any) (*Response, error) {
	var b any
	if len(body) > 0 {
		b = body[0]
	}
	return c.Request(ctx, http.MethodPost, path, RequestOptions{Body: b})
}

// Put performs a PUT request.
func (c *Client) Put(ctx context.Context, path string, body ...any) (*Response, error) {
	var b any
	if len(body) > 0 {
		b = body[0]
	}
	return c.Request(ctx, http.MethodPut, path, RequestOptions{Body: b})
}

// Delete performs a DELETE request.
func (c *Client) Delete(ctx context.Context, path string) (*Response, error) {
	return c.Request(ctx, http.MethodDelete, path, RequestOptions{})
}

// Patch performs a PATCH request.
func (c *Client) Patch(ctx context.Context, path string, body ...any) (*Response, error) {
	var b any
	if len(body) > 0 {
		b = body[0]
	}
	return c.Request(ctx, http.MethodPatch, path, RequestOptions{Body: b})
}

// ---------- Core request ----------

// Request performs an HTTP request with retry, circuit breaker, and middleware.
func (c *Client) Request(ctx context.Context, method, path string, opts RequestOptions) (*Response, error) {
	fullURL := c.buildURL(path, opts.Params)

	var bodyReader func() (io.Reader, error)
	if opts.Body != nil {
		data, err := json.Marshal(opts.Body)
		if err != nil {
			return nil, fmt.Errorf("marshal body: %w", err)
		}
		bodyReader = func() (io.Reader, error) { return bytes.NewReader(data), nil }
	} else {
		bodyReader = func() (io.Reader, error) { return nil, nil }
	}

	var lastErr error
	for attempt := 0; attempt <= c.retries; attempt++ {
		if attempt > 0 {
			backoff := c.backoffMs
			if backoff <= 0 {
				backoff = 200
			}
			sleepMs := backoff
			for i := 1; i < attempt; i++ {
				sleepMs *= 2
			}
			select {
			case <-ctx.Done():
				return nil, ctx.Err()
			case <-time.After(time.Duration(sleepMs) * time.Millisecond):
			}
		}

		// Circuit breaker check
		if c.cb != nil {
			if err := c.cb.allow(); err != nil {
				return nil, err
			}
		}

		resp, err := c.doRequest(ctx, method, fullURL, bodyReader, opts.Headers)
		if err != nil {
			if c.cb != nil {
				c.cb.recordFailure()
			}
			lastErr = err
			// Don't retry on context cancellation
			if errors.Is(err, context.Canceled) || errors.Is(err, context.DeadlineExceeded) {
				break
			}
			continue
		}

		// 4xx — real errors, don't retry
		if resp.StatusCode >= 400 && resp.StatusCode < 500 {
			if c.cb != nil {
				c.cb.recordSuccess() // 4xx is not a server failure
			}
			return resp, &HTTPError{StatusCode: resp.StatusCode, Body: resp.Body}
		}

		// 5xx — transient, retry
		if resp.StatusCode >= 500 {
			if c.cb != nil {
				c.cb.recordFailure()
			}
			lastErr = &HTTPError{StatusCode: resp.StatusCode, Body: resp.Body}
			continue
		}

		// Success
		if c.cb != nil {
			c.cb.recordSuccess()
		}
		return resp, nil
	}

	return nil, lastErr
}

// HTTPError represents an HTTP error response.
type HTTPError struct {
	StatusCode int
	Body       []byte
}

func (e *HTTPError) Error() string {
	return fmt.Sprintf("HTTP %d: %s", e.StatusCode, string(e.Body))
}

func (c *Client) doRequest(ctx context.Context, method, fullURL string, bodyReader func() (io.Reader, error), extraHeaders map[string]string) (*Response, error) {
	br, err := bodyReader()
	if err != nil {
		return nil, err
	}

	reqCtx := ctx
	var cancel context.CancelFunc
	if c.timeoutMs > 0 {
		reqCtx, cancel = context.WithTimeout(ctx, time.Duration(c.timeoutMs)*time.Millisecond)
		defer cancel()
	}

	req, err := http.NewRequestWithContext(reqCtx, method, fullURL, br)
	if err != nil {
		return nil, err
	}

	// Default headers
	for k, v := range c.headers {
		req.Header.Set(k, v)
	}
	// Per-request headers
	for k, v := range extraHeaders {
		req.Header.Set(k, v)
	}
	// Auth
	c.auth.apply(req)

	// Middleware chain
	doer := func(r *http.Request) (*http.Response, error) {
		return c.httpClient.Do(r)
	}

	var resp *http.Response
	if len(c.middleware) > 0 {
		chain := c.buildChain(doer)
		resp, err = chain(req)
	} else {
		resp, err = doer(req)
	}
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	body, err := io.ReadAll(resp.Body)
	if err != nil {
		return nil, err
	}

	return &Response{
		StatusCode: resp.StatusCode,
		Body:       body,
		Headers:    resp.Header,
	}, nil
}

func (c *Client) buildChain(final func(*http.Request) (*http.Response, error)) func(*http.Request) (*http.Response, error) {
	chain := final
	for i := len(c.middleware) - 1; i >= 0; i-- {
		mw := c.middleware[i]
		next := chain
		chain = func(r *http.Request) (*http.Response, error) {
			return mw(r, next)
		}
	}
	return chain
}

func (c *Client) buildURL(path string, params map[string]string) string {
	path = strings.TrimLeft(path, "/")
	u := c.baseURL + "/" + path

	if len(params) > 0 {
		v := url.Values{}
		for k, val := range params {
			v.Set(k, val)
		}
		u += "?" + v.Encode()
	}
	return u
}
