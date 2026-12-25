// Package fetcher provides resilient HTTP fetching with retry, timeout,
// fallback, and response transformation.
package fetcher

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"net/http"
	"net/url"
	"strings"
	"time"
)

// DefaultMaxBodySize is the maximum response body size (10 MB).
const DefaultMaxBodySize int64 = 10 * 1024 * 1024

// FetchError represents an HTTP or fetch-level error.
type FetchError struct {
	StatusCode int
	Message    string
}

func (e *FetchError) Error() string {
	if e.StatusCode != 0 {
		return fmt.Sprintf("fetch error %d: %s", e.StatusCode, e.Message)
	}
	return fmt.Sprintf("fetch error: %s", e.Message)
}

// Options configures the fetcher behaviour.
type Options struct {
	// TimeoutMs per attempt in milliseconds (0 = no timeout).
	TimeoutMs int
	// Headers to include in the request.
	Headers map[string]string
	// MaxRetries is the number of retry attempts after the first failure (0 = no retries).
	MaxRetries int
	// BackoffMs is the base backoff duration in milliseconds (doubles each retry).
	BackoffMs int
	// OnRetry is called before each retry attempt with (error, attemptNumber).
	OnRetry func(err error, attempt int)
	// FallbackFn is called if all retries are exhausted.
	FallbackFn func(url string) (*FetchResult, error)
	// MaxBodySize limits the response body size in bytes. 0 uses DefaultMaxBodySize.
	MaxBodySize int64
	// HTTPClient overrides the default HTTP client (useful for testing).
	HTTPClient *http.Client
}

// FetchResult holds the HTTP response.
type FetchResult struct {
	StatusCode int
	Body       []byte
	Headers    http.Header
}

// validateURL checks that the URL uses http or https scheme.
func validateURL(raw string) error {
	parsed, err := url.Parse(raw)
	if err != nil {
		return fmt.Errorf("invalid URL: %w", err)
	}
	scheme := strings.ToLower(parsed.Scheme)
	if scheme != "http" && scheme != "https" {
		return &FetchError{
			Message: fmt.Sprintf("unsupported URL scheme %q: only http and https are allowed", parsed.Scheme),
		}
	}
	if parsed.Host == "" {
		return &FetchError{
			Message: "missing host in URL",
		}
	}
	return nil
}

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

// Fetch performs an HTTP GET with resilience options.
// Retries on network errors and 5xx; stops immediately on 4xx.
// Rejects URLs that are not http or https.
func Fetch(rawURL string, opts ...Options) (*FetchResult, error) {
	if err := validateURL(rawURL); err != nil {
		return nil, err
	}

	opt := Options{}
	if len(opts) > 0 {
		opt = opts[0]
	}
	if opt.MaxRetries < 0 {
		opt.MaxRetries = 0
	}

	client := opt.HTTPClient
	if client == nil {
		client = http.DefaultClient
	}
	client = carefulRedirects(client)

	var lastErr error
	for attempt := 0; attempt <= opt.MaxRetries; attempt++ {
		if attempt > 0 {
			if opt.OnRetry != nil {
				opt.OnRetry(lastErr, attempt)
			}
			backoff := opt.BackoffMs
			if backoff <= 0 {
				backoff = 100
			}
			delay := backoff
			for i := 1; i < attempt; i++ {
				delay *= 2
			}
			time.Sleep(time.Duration(delay) * time.Millisecond)
		}

		result, err := doFetch(rawURL, opt, client)
		if err == nil {
			return result, nil
		}

		// Don't retry 4xx client errors.
		lastErr = err
		if fe, ok := err.(*FetchError); ok && fe.StatusCode >= 400 && fe.StatusCode < 500 {
			// Not worth trying again. The fallback, if there is one, still decides:
			// until 24 Nov 2026 a 4xx answer skipped it.
			break
		}
	}

	if opt.FallbackFn != nil {
		return opt.FallbackFn(rawURL)
	}

	return nil, lastErr
}

// doFetch performs a single HTTP GET request.
func doFetch(rawURL string, opt Options, client *http.Client) (*FetchResult, error) {
	ctx := context.Background()
	var cancel context.CancelFunc
	if opt.TimeoutMs > 0 {
		ctx, cancel = context.WithTimeout(ctx, millis(opt.TimeoutMs))
		defer cancel()
	}

	req, err := http.NewRequestWithContext(ctx, http.MethodGet, rawURL, nil)
	if err != nil {
		return nil, fmt.Errorf("create request: %w", err)
	}

	for k, v := range opt.Headers {
		req.Header.Set(k, v)
	}

	resp, err := client.Do(req)
	if err != nil {
		return nil, fmt.Errorf("request failed: %w", err)
	}
	defer resp.Body.Close()

	maxBody := opt.MaxBodySize
	if maxBody <= 0 {
		maxBody = DefaultMaxBodySize
	}
	body, err := io.ReadAll(io.LimitReader(resp.Body, maxBody+1))
	if err != nil {
		return nil, fmt.Errorf("read body: %w", err)
	}
	if int64(len(body)) > maxBody {
		return nil, &FetchError{
			Message: fmt.Sprintf("response body exceeds maximum size of %d bytes", maxBody),
		}
	}

	if resp.StatusCode >= 400 {
		return nil, &FetchError{
			StatusCode: resp.StatusCode,
			Message:    http.StatusText(resp.StatusCode),
		}
	}

	return &FetchResult{
		StatusCode: resp.StatusCode,
		Body:       body,
		Headers:    resp.Header,
	}, nil
}

// FetchJSON fetches a URL and decodes the JSON body into target.
func FetchJSON(rawURL string, target any, opts ...Options) error {
	result, err := Fetch(rawURL, opts...)
	if err != nil {
		return err
	}
	if err := json.Unmarshal(result.Body, target); err != nil {
		return fmt.Errorf("decode JSON: %w", err)
	}
	return nil
}

// WithTimeout wraps a Fetch call with a global timeout over all retries. A panic in fn is fn's error.
func WithTimeout(timeoutMs int, fn func() (*FetchResult, error)) (*FetchResult, error) {
	type outcome struct {
		result *FetchResult
		err    error
	}
	ch := make(chan outcome, 1)
	go func() {
		r, e := runSafe(fn)
		ch <- outcome{r, e}
	}()
	select {
	case out := <-ch:
		return out.result, out.err
	case <-time.After(millis(timeoutMs)):
		return nil, &FetchError{Message: "global timeout exceeded"}
	}
}

// MapResponse transforms a FetchResult if the fetch succeeded.
func MapResponse(result *FetchResult, err error, fn func(*FetchResult) (*FetchResult, error)) (*FetchResult, error) {
	if err != nil {
		return nil, err
	}
	return fn(result)
}

// Fallback tries primaryFn; if it fails, tries secondaryFn.
func Fallback(primaryFn, secondaryFn func() (*FetchResult, error)) (*FetchResult, error) {
	result, err := primaryFn()
	if err == nil {
		return result, nil
	}
	return secondaryFn()
}

// millis turns ms into a duration. Above about 292 years the multiplication wraps round to a
// negative one, and the request timed out at once. Such a wait is as long as a duration can be.
func millis(ms int) time.Duration {
	if int64(ms) > int64(math.MaxInt64/time.Millisecond) {
		return time.Duration(math.MaxInt64)
	}
	return time.Duration(ms) * time.Millisecond
}

// runSafe calls f. A panic in it becomes f's error: f runs on a goroutine of its own, where nobody
// could recover it, so it ended the whole program, also after the caller had its answer.
func runSafe[T any](f func() (T, error)) (v T, err error) {
	defer func() {
		if p := recover(); p != nil {
			var zero T
			v = zero
			if e, ok := p.(error); ok {
				err = fmt.Errorf("panic in timed fetch: %w", e)
			} else {
				err = fmt.Errorf("panic in timed fetch: %v", p)
			}
		}
	}()
	return f()
}
