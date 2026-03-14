// Package fetcher provides resilient HTTP fetching with retry, timeout, and fallback.
package fetcher

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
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
	return fmt.Sprintf("fetch error %d: %s", e.StatusCode, e.Message)
}

// Options configures the fetcher behavior.
type Options struct {
	// Timeout in milliseconds per attempt (0 = no timeout)
	TimeoutMs int
	// Headers to include in the request
	Headers map[string]string
	// MaxRetries is the number of retry attempts after the first failure (0 = no retries)
	MaxRetries int
	// BackoffMs is the base backoff duration in milliseconds (doubles each retry)
	BackoffMs int
	// OnRetry is called before each retry attempt with (error, attemptNumber)
	OnRetry func(err error, attempt int)
	// FallbackFn is called if all retries are exhausted, returns alternative response
	FallbackFn func(url string) (*FetchResult, error)
	// MaxBodySize limits the response body size in bytes. 0 uses DefaultMaxBodySize.
	MaxBodySize int64
}

// FetchResult holds the HTTP response.
type FetchResult struct {
	StatusCode int
	Body       []byte
	Headers    http.Header
}

// validateURL checks that the URL uses http or https scheme.
func validateURL(rawURL string) error {
	parsed, err := url.Parse(rawURL)
	if err != nil {
		return fmt.Errorf("invalid URL: %w", err)
	}
	scheme := strings.ToLower(parsed.Scheme)
	if scheme != "http" && scheme != "https" {
		return &FetchError{
			StatusCode: 0,
			Message:    fmt.Sprintf("unsupported URL scheme %q: only http and https are allowed", parsed.Scheme),
		}
	}
	return nil
}

// Fetch performs an HTTP GET with resilience options.
// Retries on any error (network or 5xx), stops on 4xx.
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

	var lastErr error
	for attempt := 0; attempt <= opt.MaxRetries; attempt++ {
		if attempt > 0 {
			// Notify retry callback
			if opt.OnRetry != nil {
				opt.OnRetry(lastErr, attempt)
			}
			// Exponential backoff
			backoff := opt.BackoffMs
			if backoff <= 0 {
				backoff = 100
			}
			sleepMs := backoff
			for i := 1; i < attempt; i++ {
				sleepMs *= 2
			}
			time.Sleep(time.Duration(sleepMs) * time.Millisecond)
		}

		result, err := doFetch(rawURL, opt)
		if err == nil {
			return result, nil
		}

		// Don't retry on 4xx client errors
		if fe, ok := err.(*FetchError); ok && fe.StatusCode >= 400 && fe.StatusCode < 500 {
			lastErr = err
			break
		}
		lastErr = err
	}

	// All retries exhausted - try fallback
	if opt.FallbackFn != nil {
		return opt.FallbackFn(rawURL)
	}

	return nil, lastErr
}

// doFetch performs a single HTTP GET request.
func doFetch(rawURL string, opt Options) (*FetchResult, error) {
	var (
		ctx    context.Context
		cancel context.CancelFunc
	)

	if opt.TimeoutMs > 0 {
		ctx, cancel = context.WithTimeout(context.Background(), time.Duration(opt.TimeoutMs)*time.Millisecond)
		defer cancel()
	} else {
		ctx = context.Background()
	}

	req, err := http.NewRequestWithContext(ctx, http.MethodGet, rawURL, nil)
	if err != nil {
		return nil, err
	}

	for k, v := range opt.Headers {
		req.Header.Set(k, v)
	}

	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	// Apply body size limit to prevent unbounded memory consumption.
	maxBody := opt.MaxBodySize
	if maxBody <= 0 {
		maxBody = DefaultMaxBodySize
	}
	limitedReader := io.LimitReader(resp.Body, maxBody+1)

	body, err := io.ReadAll(limitedReader)
	if err != nil {
		return nil, err
	}
	if int64(len(body)) > maxBody {
		return nil, &FetchError{
			StatusCode: 0,
			Message:    fmt.Sprintf("response body exceeds maximum size of %d bytes", maxBody),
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
	return json.Unmarshal(result.Body, target)
}

// WithTimeout wraps a Fetch call with a global timeout over all retries.
func WithTimeout(timeoutMs int, fn func() (*FetchResult, error)) (*FetchResult, error) {
	type outcome struct {
		result *FetchResult
		err    error
	}
	ch := make(chan outcome, 1)
	go func() {
		r, e := fn()
		ch <- outcome{r, e}
	}()
	select {
	case out := <-ch:
		return out.result, out.err
	case <-time.After(time.Duration(timeoutMs) * time.Millisecond):
		return nil, &FetchError{StatusCode: 0, Message: "global timeout exceeded"}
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
