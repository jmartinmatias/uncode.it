package timeout

import (
	"fmt"
	"time"
)

// TimeoutError is returned when an operation exceeds its time limit.
type TimeoutError struct {
	Message string
}

func (e *TimeoutError) Error() string {
	return e.Message
}

// Timeout runs operation concurrently and returns its result if it completes
// within ms milliseconds. If the timer fires first, TimeoutError is returned
// and onTimeout (if provided) is called.
// ms <= 0 causes an immediate TimeoutError.
func Timeout[T any](operation func() (T, error), ms int, onTimeout ...func()) (T, error) {
	var zero T

	if ms <= 0 {
		msg := fmt.Sprintf("operation timed out after %dms", ms)
		if len(onTimeout) > 0 {
			onTimeout[0]()
		}
		return zero, &TimeoutError{Message: msg}
	}

	type result struct {
		val T
		err error
	}
	ch := make(chan result, 1)

	go func() {
		val, err := operation()
		ch <- result{val, err}
	}()

	select {
	case r := <-ch:
		return r.val, r.err
	case <-time.After(time.Duration(ms) * time.Millisecond):
		if len(onTimeout) > 0 {
			onTimeout[0]()
		}
		return zero, &TimeoutError{
			Message: fmt.Sprintf("operation timed out after %dms", ms),
		}
	}
}
