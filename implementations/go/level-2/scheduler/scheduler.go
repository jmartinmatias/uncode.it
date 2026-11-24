// Package scheduler provides one-shot, repeating, and delayed task scheduling
// with cancellation support.
package scheduler

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"time"
)

// ErrCancelled is returned when a scheduled task is cancelled before it fires.
var ErrCancelled = errors.New("scheduled task cancelled")

// ---------------------------------------------------------------------------
// Schedule -- one-shot delayed task
// ---------------------------------------------------------------------------

type outcome[T any] struct {
	val T
	err error
}

// Scheduled holds the result of a one-shot scheduled task.
type Scheduled[T any] struct {
	done   chan struct{}
	result outcome[T]
	cancel context.CancelFunc
	once   sync.Once
}

// Schedule runs task after delayMs milliseconds. Returns a *Scheduled whose
// Await method blocks until the task completes or is cancelled.
func Schedule[T any](task func() T, delayMs int) *Scheduled[T] {
	ctx, cancel := context.WithCancel(context.Background())
	s := &Scheduled[T]{
		done:   make(chan struct{}),
		cancel: cancel,
	}
	go func() {
		select {
		case <-ctx.Done():
			s.once.Do(func() {
				var zero T
				s.result = outcome[T]{zero, ErrCancelled}
				close(s.done)
			})
		case <-time.After(time.Duration(delayMs) * time.Millisecond):
			s.once.Do(func() {
				s.result = runTask(task)
				close(s.done)
			})
		}
	}()
	return s
}

// Await blocks until the task completes and returns its result.
// Safe to call multiple times; all calls return the same result.
func (s *Scheduled[T]) Await() (T, error) {
	<-s.done
	return s.result.val, s.result.err
}

// Cancel cancels the pending task. No-op if the task already fired.
func (s *Scheduled[T]) Cancel() { s.cancel() }

// ---------------------------------------------------------------------------
// ScheduleRepeating -- interval-based task
// ---------------------------------------------------------------------------

// RepeatingTask represents a repeating task that can be stopped.
type RepeatingTask struct {
	ticker *time.Ticker
	done   chan struct{}
	stop   sync.Once
}

// ScheduleRepeating runs task every intervalMs milliseconds until Stop is called.
func ScheduleRepeating(task func(), intervalMs int) *RepeatingTask {
	rt := &RepeatingTask{
		ticker: time.NewTicker(time.Duration(atLeastOne(intervalMs)) * time.Millisecond),
		done:   make(chan struct{}),
	}
	go func() {
		for {
			select {
			case <-rt.ticker.C:
				runQuietly(task)
			case <-rt.done:
				return
			}
		}
	}()
	return rt
}

// Stop halts the repeating task. Safe to call multiple times (idempotent).
func (rt *RepeatingTask) Stop() {
	rt.stop.Do(func() {
		rt.ticker.Stop()
		close(rt.done)
	})
}

// ---------------------------------------------------------------------------
// Delay -- pure delay
// ---------------------------------------------------------------------------

// Delay returns a channel that is closed after ms milliseconds.
// It can be used with a select or simply read: <-Delay(ms).
func Delay(ms int) <-chan struct{} {
	ch := make(chan struct{})
	go func() {
		time.Sleep(time.Duration(ms) * time.Millisecond)
		close(ch)
	}()
	return ch
}

// runTask runs a one-time task. A panic in it becomes the task's error. Until 24 Nov 2026
// the panic was not caught: it ended the whole program, and Await never returned.
func runTask[T any](task func() T) (out outcome[T]) {
	defer func() {
		if p := recover(); p != nil {
			var zero T
			if e, ok := p.(error); ok {
				out = outcome[T]{zero, fmt.Errorf("panic in scheduled task: %w", e)}
			} else {
				out = outcome[T]{zero, fmt.Errorf("panic in scheduled task: %v", p)}
			}
		}
	}()
	return outcome[T]{task(), nil}
}

// runQuietly runs one turn of a repeating task. A panic in it is dropped, so one bad turn
// does not end the program or stop the later turns.
func runQuietly(task func()) {
	defer func() { _ = recover() }()
	task()
}

// atLeastOne turns an interval of zero or less into 1 ms. A ticker cannot be made with
// such an interval: until 24 Nov 2026 it panicked.
func atLeastOne(ms int) int {
	if ms < 1 {
		return 1
	}
	return ms
}
