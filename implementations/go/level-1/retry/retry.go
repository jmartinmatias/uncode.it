// Package retry provides fault-tolerant execution with configurable
// retry strategies including fixed, exponential, and linear backoff.
package retry

import (
	"context"
	"fmt"
	"math"
	"time"
)

// Backoff strategy names.
const (
	BackoffFixed       = "fixed"
	BackoffExponential = "exponential"
	BackoffLinear      = "linear"
)

// Options configures retry behavior.
type Options struct {
	// MaxAttempts is the total number of attempts (default 3).
	MaxAttempts int
	// DelayMs is the base delay in milliseconds between attempts. With no Options at all the
	// default is 1000. In an Options value, 0 means no delay (Go cannot tell 0 from unset), and so
	// does a negative value.
	DelayMs int
	// Backoff is one of "fixed", "exponential", "linear" (default "exponential").
	Backoff string
	// ShouldRetry decides whether to retry after a failure.
	// Receives (error, attempt) where attempt starts at 1.
	ShouldRetry func(error, int) bool
	// OnRetry is called before each retry with (error, attempt).
	OnRetry func(error, int)
}

func withDefaults(o Options) Options {
	if o.MaxAttempts <= 0 {
		o.MaxAttempts = 3
	}
	if o.DelayMs < 0 {
		o.DelayMs = 0 // a negative delay means no delay; it was the default of 1000 ms
	}
	if o.Backoff == "" {
		o.Backoff = BackoffExponential
	}
	if o.ShouldRetry == nil {
		o.ShouldRetry = func(error, int) bool { return true }
	}
	return o
}

// delay is the wait after an attempt. One that a duration cannot hold (about 292 years) is as long
// as a duration can be; it used to wrap round, and then there was no wait at all.
func delay(base, attempt int, backoff string) time.Duration {
	const longest = int64(math.MaxInt64 / time.Millisecond)
	ms := int64(base)
	switch backoff {
	case BackoffLinear:
		if ms > longest/int64(attempt) {
			ms = longest
		} else {
			ms *= int64(attempt)
		}
	case BackoffExponential: // base * 2^(attempt-1)
		for i := 1; i < attempt && ms > 0 && ms <= longest; i++ {
			ms *= 2
		}
	}
	return time.Duration(min(ms, longest)) * time.Millisecond
}

// Retry executes operation up to MaxAttempts times, sleeping between failures.
// Returns the first successful result or the last error wrapped with context.
func Retry[T any](operation func() (T, error), opts ...Options) (T, error) {
	o := withDefaults(optFrom(opts))

	var lastErr error
	for attempt := 1; attempt <= o.MaxAttempts; attempt++ {
		result, err := operation()
		if err == nil {
			return result, nil
		}
		lastErr = err

		if attempt == o.MaxAttempts || !o.ShouldRetry(err, attempt) {
			break
		}

		if o.OnRetry != nil {
			o.OnRetry(err, attempt)
		}

		if d := delay(o.DelayMs, attempt, o.Backoff); d > 0 {
			time.Sleep(d)
		}
	}

	var zero T
	return zero, fmt.Errorf("retry: %w", lastErr)
}

// RetryWithContext is like Retry but respects context cancellation during delays.
func RetryWithContext[T any](ctx context.Context, operation func(context.Context) (T, error), opts ...Options) (T, error) {
	o := withDefaults(optFrom(opts))

	var lastErr error
	for attempt := 1; attempt <= o.MaxAttempts; attempt++ {
		if err := ctx.Err(); err != nil {
			var zero T
			return zero, fmt.Errorf("retry: %w", err)
		}

		result, err := operation(ctx)
		if err == nil {
			return result, nil
		}
		lastErr = err

		if attempt == o.MaxAttempts || !o.ShouldRetry(err, attempt) {
			break
		}

		if o.OnRetry != nil {
			o.OnRetry(err, attempt)
		}

		if d := delay(o.DelayMs, attempt, o.Backoff); d > 0 {
			t := time.NewTimer(d)
			select {
			case <-ctx.Done():
				t.Stop()
				var zero T
				return zero, fmt.Errorf("retry: %w", ctx.Err())
			case <-t.C:
			}
		}
	}

	var zero T
	return zero, fmt.Errorf("retry: %w", lastErr)
}

func optFrom(opts []Options) Options {
	if len(opts) > 0 {
		return opts[0]
	}
	// No options at all: the spec's defaults, including the 1000 ms base delay. Before, the
	// delay was 0 here, so a bare Retry(op) retried at once, three times in a row.
	return Options{DelayMs: 1000}
}
