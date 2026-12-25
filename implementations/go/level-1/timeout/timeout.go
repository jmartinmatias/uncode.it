// Package timeout provides bounded execution: wraps an operation with a time
// limit, failing with a distinct TimeoutError if it exceeds the deadline.
package timeout

import (
	"context"
	"fmt"
	"math"
	"time"
)

// TimeoutError is returned when an operation exceeds its time limit.
// It is a distinct error type so callers can match it with errors.As.
type TimeoutError struct {
	Duration time.Duration
	Message  string
}

func (e *TimeoutError) Error() string {
	return e.Message
}

// limit is ms as a wait. Above about 292 years the multiplication wraps round, often to a wait below
// zero, and the call timed out at once (until 25 Dec 2026): such a limit waits as long as a timer can.
func limit(ms int) time.Duration {
	if int64(ms) > int64(math.MaxInt64/time.Millisecond) {
		return time.Duration(math.MaxInt64)
	}
	return time.Duration(ms) * time.Millisecond
}

// Timeout runs operation concurrently and returns its result if it completes
// within ms milliseconds. If the timer fires first, a TimeoutError is returned
// and onTimeout (if provided) is called.
//
// ms <= 0 causes an immediate TimeoutError without starting the operation.
// The operation's own errors propagate unchanged (not wrapped as TimeoutError).
//
// For cancellable operations, use TimeoutWithContext.
func Timeout[T any](operation func() (T, error), ms int, onTimeout ...func()) (T, error) {
	var zero T
	dur := limit(ms)

	if ms <= 0 {
		if len(onTimeout) > 0 {
			onTimeout[0]()
		}
		return zero, &TimeoutError{
			Duration: dur,
			Message:  fmt.Sprintf("operation timed out after %dms", ms),
		}
	}

	type result struct {
		val T
		err error
	}
	ch := make(chan result, 1)

	go func() {
		v, err := operation()
		ch <- result{v, err}
	}()

	timer := time.NewTimer(dur)
	defer timer.Stop()

	select {
	case r := <-ch:
		return r.val, r.err
	case <-timer.C:
		if len(onTimeout) > 0 {
			onTimeout[0]()
		}
		return zero, &TimeoutError{
			Duration: dur,
			Message:  fmt.Sprintf("operation timed out after %dms", ms),
		}
	}
}

// TimeoutWithContext runs a context-aware operation with a deadline.
// When the timeout expires, the context is cancelled for cooperative cancellation.
func TimeoutWithContext[T any](ctx context.Context, operation func(context.Context) (T, error), ms int, onTimeout ...func()) (T, error) {
	var zero T
	dur := limit(ms)

	if ms <= 0 {
		if len(onTimeout) > 0 {
			onTimeout[0]()
		}
		return zero, &TimeoutError{
			Duration: dur,
			Message:  fmt.Sprintf("operation timed out after %dms", ms),
		}
	}

	parent := ctx
	ctx, cancel := context.WithTimeout(ctx, dur)
	defer cancel()

	type result struct {
		val T
		err error
	}
	ch := make(chan result, 1)

	go func() {
		v, err := operation(ctx)
		ch <- result{v, err}
	}()

	select {
	case r := <-ch:
		return r.val, r.err
	case <-ctx.Done():
		// The caller cancelled, or its own deadline came first: that is the caller's answer, not
		// this timeout's. Until 29 Nov 2026 a cancellation after 10 ms was reported as "timed out
		// after 1000ms", and onTimeout ran.
		if err := parent.Err(); err != nil {
			return zero, err
		}
		if len(onTimeout) > 0 {
			onTimeout[0]()
		}
		return zero, &TimeoutError{
			Duration: dur,
			Message:  fmt.Sprintf("operation timed out after %dms", ms),
		}
	}
}

// IsTimeout reports whether err is a TimeoutError.
func IsTimeout(err error) bool {
	var te *TimeoutError
	return err != nil && fmt.Errorf("%w", err) != nil && isTimeoutError(err, &te)
}

func isTimeoutError(err error, te **TimeoutError) bool {
	for err != nil {
		if t, ok := err.(*TimeoutError); ok {
			*te = t
			return true
		}
		if u, ok := err.(interface{ Unwrap() error }); ok {
			err = u.Unwrap()
		} else {
			return false
		}
	}
	return false
}
