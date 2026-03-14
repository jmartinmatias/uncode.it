package retry

import (
	"fmt"
	"time"
)

// Options configures retry behavior.
type Options struct {
	// MaxAttempts is the total number of attempts (default 3).
	MaxAttempts int
	// DelayMs is the base delay in milliseconds between attempts (default 1000).
	DelayMs int
	// Backoff is one of "fixed", "exponential", "linear" (default "exponential").
	Backoff string
	// ShouldRetry, if set, is called after each failure to decide whether to retry.
	// Receives (error, attempt) where attempt starts at 1.
	// Defaults to always returning true.
	ShouldRetry func(error, int) bool
	// OnRetry, if set, is called before each retry with (error, attempt).
	OnRetry func(error, int)
}

func applyDefaults(opts Options) Options {
	if opts.MaxAttempts <= 0 {
		opts.MaxAttempts = 3
	}
	if opts.DelayMs < 0 {
		opts.DelayMs = 1000
	}
	if opts.Backoff == "" {
		opts.Backoff = "exponential"
	}
	if opts.ShouldRetry == nil {
		opts.ShouldRetry = func(_ error, _ int) bool { return true }
	}
	return opts
}

func computeDelay(base int, attempt int, backoff string) time.Duration {
	switch backoff {
	case "linear":
		return time.Duration(base*attempt) * time.Millisecond
	case "exponential":
		// delay * 2^(attempt-1)
		multiplier := 1
		for i := 1; i < attempt; i++ {
			multiplier *= 2
		}
		return time.Duration(base*multiplier) * time.Millisecond
	default: // "fixed"
		return time.Duration(base) * time.Millisecond
	}
}

// Retry executes operation up to MaxAttempts times, sleeping between failures.
// Returns the first successful result or the last error if all attempts fail.
//
// Blocking delay: inter-attempt delays use time.Sleep, which blocks the calling
// goroutine and cannot be interrupted. For context-aware cancellation during
// delays, run Retry inside a goroutine and select on ctx.Done(), or use
// ShouldRetry to check context cancellation before each retry.
func Retry[T any](operation func() (T, error), opts ...Options) (T, error) {
	o := Options{}
	if len(opts) > 0 {
		o = opts[0]
	}
	o = applyDefaults(o)

	var lastErr error
	var zero T

	for attempt := 1; attempt <= o.MaxAttempts; attempt++ {
		result, err := operation()
		if err == nil {
			return result, nil
		}
		lastErr = err

		if attempt == o.MaxAttempts {
			break
		}

		if !o.ShouldRetry(err, attempt) {
			break
		}

		if o.OnRetry != nil {
			o.OnRetry(err, attempt)
		}

		delay := computeDelay(o.DelayMs, attempt, o.Backoff)
		if delay > 0 {
			time.Sleep(delay)
		}
	}

	return zero, fmt.Errorf("%w", lastErr)
}
