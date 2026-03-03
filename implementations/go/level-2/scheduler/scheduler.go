// Package scheduler provides one-shot, repeating, and delayed task scheduling.
package scheduler

import (
	"errors"
	"time"
)

// ErrCancelled is the error returned when a scheduled task is cancelled before
// it fires.
var ErrCancelled = errors.New("scheduled task cancelled")

// ---------------------------------------------------------------------------
// schedule — one-shot delayed task
// ---------------------------------------------------------------------------

type result[T any] struct {
	val T
	err error
}

// Scheduled holds the outcome of a one-shot scheduled task.
type Scheduled[T any] struct {
	out    chan result[T]
	cancel chan struct{}
}

// Schedule runs task after delayMs milliseconds.
// Returns a *Scheduled whose Await method blocks until the task completes or
// is cancelled.
func Schedule[T any](task func() T, delayMs int) *Scheduled[T] {
	s := &Scheduled[T]{
		out:    make(chan result[T], 1),
		cancel: make(chan struct{}, 1),
	}
	go func() {
		select {
		case <-s.cancel:
			var zero T
			s.out <- result[T]{zero, ErrCancelled}
		case <-time.After(time.Duration(delayMs) * time.Millisecond):
			s.out <- result[T]{task(), nil}
		}
	}()
	return s
}

// Await blocks until the task completes and returns its result and any error.
func (s *Scheduled[T]) Await() (T, error) {
	r := <-s.out
	return r.val, r.err
}

// Cancel cancels the pending task.  If the task has already fired this is a
// no-op (the value is already in the out channel).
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
func (rt *RepeatingTask) Stop() {
	rt.ticker.Stop()
	close(rt.done)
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
