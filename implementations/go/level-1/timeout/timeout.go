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

// Timeout runs operation concurrently and returns its result if it completes
// within ms milliseconds. If the timer fires first, a TimeoutError is returned
// and onTimeout (if provided) is called.
//
// ms <= 0 causes an immediate TimeoutError without starting the operation.
// The operation's own errors propagate unchanged (not wrapped as TimeoutError).
// A panic in the operation is the operation's error.
//
// The operation is given nothing to look at, so it runs to its end after the limit, and what it gives
// is dropped. An operation that takes long should be told to stop: use TimeoutWithContext.
func Timeout[T any](operation func() (T, error), ms int, onTimeout ...func()) (T, error) {
	var zero T
	dur := millis(ms)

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
		v, err := runSafe(operation)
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

// TimeoutWithContext runs a context-aware operation with a deadline. When the limit passes the
// operation is told to stop: its context is done. Go cannot stop one that does not look at it.
func TimeoutWithContext[T any](ctx context.Context, operation func(context.Context) (T, error), ms int, onTimeout ...func()) (T, error) {
	var zero T
	dur := millis(ms)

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
		val  T
		err  error
		late bool
	}
	ch := make(chan result, 1)

	go func() {
		v, err := runSafe(func() (T, error) { return operation(ctx) })
		ch <- result{v, err, ctx.Err() != nil}
	}()

	select {
	case r := <-ch:
		// The operation ended after its context was done, and this goroutine only wakes up now (the
		// machine stalled): the limit came first. What came out until 25 Dec 2026 was the context's own
		// error, from an operation that did as it was told.
		if !r.late {
			return r.val, r.err
		}
	case <-ctx.Done():
	}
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

// millis turns ms into a duration. Above about 292 years the multiplication wraps round to a
// negative one, and the work timed out at once. Such a wait is as long as a duration can be.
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
				err = fmt.Errorf("panic in timed operation: %w", e)
			} else {
				err = fmt.Errorf("panic in timed operation: %v", p)
			}
		}
	}()
	return f()
}
