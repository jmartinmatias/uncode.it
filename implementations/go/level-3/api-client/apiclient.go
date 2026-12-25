// Package apiclient provides a resilient HTTP client with circuit breaker,
// retry with exponential backoff, authentication, and middleware support.
//
// All methods return (*Response, error) -- they never panic. The client is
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
	"math"
	"net/http"
	"net/url"
	"strings"
	"sync"
	"time"

	circuitbreaker "github.com/jmartinmatias/uncode.it/implementations/go/level-2/circuit-breaker"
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
		if a.Token != "" {
			req.Header.Set("Authorization", "Bearer "+a.Token)
		}
	case AuthBasic:
		encoded := base64.StdEncoding.EncodeToString([]byte(a.Username + ":" + a.Password))
		req.Header.Set("Authorization", "Basic "+encoded)
	case AuthAPIKey:
		h := a.Header
		if h == "" {
			h = "X-API-Key"
		}
		if a.Token != "" {
			req.Header.Set(h, a.Token)
		}
	}
}

// ---------- Circuit Breaker (backed by L2 circuit-breaker) ----------
//
// The L2 circuit-breaker exposes a Call(input)-based API that wraps a single
// function. The api-client needs to interleave circuit-breaker checks with
// HTTP-specific logic: 4xx responses count as CB successes (not server faults),
// while 5xx responses count as CB failures. The retry loop also wraps the CB.
//
// To bridge this gap, we use a cbWrapper that passes a swappable closure to
// the L2 CircuitBreaker. Before each attempt, we set the closure to the
// current HTTP operation. The L2 CB handles state transitions, thresholds,
// timeout, and half-open recovery — we just control what "success" vs "failure"
// means by returning or not returning an error from the closure.
//
// NOTE: L1/retry is NOT imported here. The api-client's retry loop is tightly
// coupled with circuit-breaker gating, HTTP status-code semantics (4xx vs 5xx),
// and context-aware backoff with select{}. L1 retry's Retry[T] function manages
// the full loop internally with time.Sleep, which cannot be interrupted by
// context cancellation. This is an intentional language-specific deviation.

// ErrCircuitOpen is returned when the circuit breaker is open and rejects a call.
// Re-exported from the L2 circuit-breaker package for API compatibility.
var ErrCircuitOpen = circuitbreaker.ErrOpenCircuit

// cbWrapper provides circuit-breaker functionality backed by the L2 circuit-breaker.
// It uses a swappable operation function so that each request attempt can be fed
// through the same breaker instance.
type cbWrapper struct {
	inner *circuitbreaker.CircuitBreaker
	mu    sync.Mutex
	opFn  func(any) (any, error)
}

func newCircuitBreaker(failureThreshold int, timeoutMs int) *cbWrapper {
	w := &cbWrapper{}
	// The proxy delegates to w.opFn, which is swapped before each call.
	proxy := func(input any) (any, error) {
		w.mu.Lock()
		fn := w.opFn
		w.mu.Unlock()
		return fn(input)
	}
	w.inner = circuitbreaker.New(proxy, circuitbreaker.Options{
		FailureThreshold: failureThreshold,
		SuccessThreshold: 1,
		TimeoutMs:        timeoutMs,
	})
	return w
}

// execute runs fn through the circuit breaker. If the circuit is open, it returns
// ErrCircuitOpen (= circuitbreaker.ErrOpenCircuit). Otherwise fn is invoked and
// its error determines whether the CB records a success or failure.
func (w *cbWrapper) execute(fn func() (any, error)) (any, error) {
	w.mu.Lock()
	w.opFn = func(_ any) (any, error) { return fn() }
	w.mu.Unlock()
	return w.inner.Call(nil)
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
	cb         *cbWrapper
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

// ---------- Redirects ----------

// goAnywhere are the headers that may follow a redirect to another place; every other may carry a
// credential.
var goAnywhere = map[string]bool{"Accept": true, "Accept-Language": true, "Content-Type": true, "User-Agent": true, "Referer": true}

// samePlace is the same scheme, host and port; or the same host, from http to https on their usual ports.
func samePlace(a, b *url.URL) bool {
	if a.Scheme == b.Scheme && a.Host == b.Host {
		return true
	}
	return a.Hostname() == b.Hostname() && a.Scheme == "http" && b.Scheme == "https" &&
		(a.Port() == "" || a.Port() == "80") && (b.Port() == "" || b.Port() == "443")
}

// carefulRedirects is the client given, but once a redirect goes to another place the caller's
// headers do not go along. net/http takes off Authorization and Cookie there and leaves every other
// header on: until 25 Dec 2026 an API key in a header of its own went to whatever host the answer
// named. The client's own CheckRedirect is still asked.
func carefulRedirects(client *http.Client) *http.Client {
	careful := *client
	careful.CheckRedirect = func(req *http.Request, via []*http.Request) error {
		for i, from := range via {
			to := req
			if i+1 < len(via) {
				to = via[i+1]
			}
			if !samePlace(from.URL, to.URL) {
				for name := range req.Header {
					if !goAnywhere[name] {
						req.Header.Del(name)
					}
				}
				break
			}
		}
		if client.CheckRedirect != nil {
			return client.CheckRedirect(req, via)
		}
		if len(via) >= 10 {
			return errors.New("stopped after 10 redirects")
		}
		return nil
	}
	return &careful
}

// ---------- Core request ----------

// Request performs an HTTP request with retry, circuit breaker, and middleware.
//
// NOTE: L1/retry is not used here. The retry loop is tightly integrated with
// circuit-breaker gating (via L2 CB), HTTP status semantics (4xx vs 5xx),
// and context-aware exponential backoff using select{}. L1 retry uses
// time.Sleep which is not interruptible by context cancellation, and its
// ShouldRetry callback does not have access to HTTP response status codes.
// Keeping the inline retry loop is an intentional choice for correctness.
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
			// WithBackoff(0) means no wait, as a delay of 0 does in Python and TypeScript (until
			// 29 Nov 2026 it was taken as 200 ms).
			backoff := c.backoffMs
			if backoff < 0 {
				backoff = 0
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

		// Use the L2 circuit breaker if configured. The CB's execute() method
		// handles open-circuit rejection and success/failure recording.
		// doSingleAttempt returns (*Response, nil) for 4xx so the CB records
		// success; we re-check the status code here to surface HTTPError.
		if c.cb != nil {
			result, err := c.cb.execute(func() (any, error) {
				return c.doSingleAttempt(ctx, method, fullURL, bodyReader, opts.Headers)
			})
			if err != nil {
				// If circuit is open, stop immediately (no retry).
				if errors.Is(err, ErrCircuitOpen) {
					return nil, err
				}
				lastErr = err
				// A try that ran out of its own time is tried again, as in Python and TypeScript;
				// only the caller's context ending stops the tries (until 29 Nov 2026 any timeout
				// did).
				if ctx.Err() != nil {
					break
				}
				continue
			}
			resp := result.(*Response)
			// 4xx was returned as (resp, nil) to CB so it records success,
			// but we still need to return HTTPError to the caller.
			if resp.StatusCode >= 400 && resp.StatusCode < 500 {
				return resp, &HTTPError{StatusCode: resp.StatusCode, Body: resp.Body}
			}
			return resp, nil
		}

		// No circuit breaker — direct attempt.
		resp, err := c.doSingleAttempt(ctx, method, fullURL, bodyReader, opts.Headers)
		if err != nil {
			lastErr = err
			if ctx.Err() != nil {
				break
			}
			continue
		}
		// 4xx without CB — still need to surface HTTPError.
		if resp.StatusCode >= 400 && resp.StatusCode < 500 {
			return resp, &HTTPError{StatusCode: resp.StatusCode, Body: resp.Body}
		}
		return resp, nil
	}

	return nil, lastErr
}

// doSingleAttempt performs one HTTP request attempt and interprets the response.
// It returns (*Response, nil) for 2xx and 4xx, and (*nil, error) for 5xx and
// transport failures. This design ensures the L2 circuit breaker records 4xx
// as successes (the server responded — it's a client error, not a server fault)
// while 5xx are recorded as failures. The caller (Request) re-checks the status
// code to surface HTTPError for 4xx responses.
func (c *Client) doSingleAttempt(ctx context.Context, method, fullURL string, bodyReader func() (io.Reader, error), extraHeaders map[string]string) (*Response, error) {
	resp, err := c.doRequest(ctx, method, fullURL, bodyReader, extraHeaders)
	if err != nil {
		return nil, err
	}

	// 4xx — client error, not a server fault.
	if resp.StatusCode >= 400 && resp.StatusCode < 500 {
		// Return as a special value so the CB records success (no error returned
		// to the CB). The caller handles the HTTPError.
		return resp, nil
	}

	// 5xx — server error, CB should count as failure.
	if resp.StatusCode >= 500 {
		return nil, &HTTPError{StatusCode: resp.StatusCode, Body: resp.Body}
	}

	return resp, nil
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
		reqCtx, cancel = context.WithTimeout(ctx, millis(c.timeoutMs))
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
		return carefulRedirects(c.httpClient).Do(r)
	}

	var httpResp *http.Response
	if len(c.middleware) > 0 {
		chain := c.buildChain(doer)
		httpResp, err = chain(req)
	} else {
		httpResp, err = doer(req)
	}
	if err != nil {
		return nil, err
	}
	defer httpResp.Body.Close()

	// Limit response body to prevent unbounded memory consumption (10 MB).
	const maxBody = 10 * 1024 * 1024
	body, err := io.ReadAll(io.LimitReader(httpResp.Body, maxBody+1))
	if err != nil {
		return nil, fmt.Errorf("read body: %w", err)
	}
	if int64(len(body)) > maxBody {
		return nil, fmt.Errorf("response body exceeds %d bytes", maxBody)
	}

	return &Response{
		StatusCode: httpResp.StatusCode,
		Body:       body,
		Headers:    httpResp.Header,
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
		// Spaces as %20, as in Python and TypeScript (until 29 Nov 2026 '+'); keys sorted.
		u += "?" + strings.ReplaceAll(v.Encode(), "+", "%20")
	}
	return u
}

// millis turns ms into a duration. Above about 292 years the multiplication wraps round to a
// negative one, and every request timed out at once. Such a wait is as long as a duration can be.
func millis(ms int) time.Duration {
	if int64(ms) > int64(math.MaxInt64/time.Millisecond) {
		return time.Duration(math.MaxInt64)
	}
	return time.Duration(ms) * time.Millisecond
}
