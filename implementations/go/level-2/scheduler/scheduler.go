// Package scheduler provides one-shot, repeating, and delayed task scheduling.
//
// Limitations:
//   - Schedule uses time.After internally; very large delay values are subject
//     to the same constraints as time.Duration (max ~290 years).
//   - Await may be called multiple times safely; all calls receive the same result.
//   - Stop on a RepeatingTask is safe to call multiple times (idempotent).
//   - There is no error reporting for panics inside scheduled tasks; callers
//     should recover inside the task function if needed.
package scheduler

import (
	"errors"
	"sync"
	"time"
)

// ErrCancelled is the error returned when a scheduled task is cancelled before
// it fires.
var ErrCancelled = errors.New("scheduled task cancelled")

// ---------------------------------------------------------------------------
// schedule — one-shot delayed task
// ---------------------------------------------------------------------------

type outcome[T any] struct {
	val T
	err error
}

// Scheduled holds the outcome of a one-shot scheduled task.
type Scheduled[T any] struct {
	done   chan struct{}
	result outcome[T]
	cancel chan struct{}
	once   sync.Once // ensures result is written exactly once
}

// Schedule runs task after delayMs milliseconds.
// Returns a *Scheduled whose Await method blocks until the task completes or
// is cancelled.
func Schedule[T any](task func() T, delayMs int) *Scheduled[T] {
	s := &Scheduled[T]{
		done:   make(chan struct{}),
		cancel: make(chan struct{}, 1),
	}
	go func() {
		select {
		case <-s.cancel:
			s.once.Do(func() {
				var zero T
				s.result = outcome[T]{zero, ErrCancelled}
				close(s.done)
			})
		case <-time.After(time.Duration(delayMs) * time.Millisecond):
			s.once.Do(func() {
				s.result = outcome[T]{task(), nil}
				close(s.done)
			})
		}
	}()
	return s
}

// Await blocks until the task completes and returns its result and any error.
// Await may be called multiple times; all calls return the same result.
func (s *Scheduled[T]) Await() (T, error) {
	<-s.done
	return s.result.val, s.result.err
}

// Cancel cancels the pending task.  If the task has already fired this is a
// no-op (the value is already resolved).
func (s *Scheduled[T]) Cancel() {
	select {
	case s.cancel <- struct{}{}:
	default:
	}
}

// ---------------------------------------------------------------------------
// scheduleRepeating — interval-based task
// ---------------------------------------------------------------------------

// RepeatingTask represents a repeating task.
type RepeatingTask struct {
	ticker *time.Ticker
	done   chan struct{}
	stop   sync.Once
}

// ScheduleRepeating runs task at every intervalMs milliseconds until Stop is
// called.
func ScheduleRepeating(task func(), intervalMs int) *RepeatingTask {
	rt := &RepeatingTask{
		ticker: time.NewTicker(time.Duration(intervalMs) * time.Millisecond),
		done:   make(chan struct{}),
	}
	go func() {
		for {
			select {
			case <-rt.ticker.C:
				task()
			case <-rt.done:
				return
			}
		}
	}()
	return rt
}

// Stop halts the repeating task.  Subsequent ticks are suppressed.
// Stop is safe to call multiple times (idempotent).
func (rt *RepeatingTask) Stop() {
	rt.stop.Do(func() {
		rt.ticker.Stop()
		close(rt.done)
	})
}

// ---------------------------------------------------------------------------
// delay — pure delay
// ---------------------------------------------------------------------------

// Delay returns a channel that is closed after ms milliseconds.
func Delay(ms int) <-chan struct{} {
	ch := make(chan struct{})
	go func() {
		time.Sleep(time.Duration(ms) * time.Millisecond)
		close(ch)
	}()
	return ch
}
