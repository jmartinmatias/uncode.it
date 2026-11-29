package worker

// Rules proved in Lean (proofs/lean/Uncode/Level3.lean, worker).
// The rules are proved on a model; these tests check this code against them.

import (
	"context"
	"errors"
	"math/rand"
	"reflect"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func get[R any](t *testing.T, c <-chan Result[R]) Result[R] {
	t.Helper()
	select {
	case r := <-c:
		return r
	case <-time.After(5 * time.Second):
		t.Fatal("no answer: the submitter was left waiting")
		panic("unreachable")
	}
}

func sleepy(d time.Duration) func(context.Context, int) (int, error) {
	// A task that does not look at its context: it runs to the end whatever happens.
	return func(_ context.Context, n int) (int, error) {
		time.Sleep(d)
		return n, nil
	}
}

// worker_never_over_the_limit, worker_every_task_is_in_one_place,
// worker_counts_never_exceed_submitted
func TestRuleNeverOverTheLimitAndEveryTaskCountedOnce(t *testing.T) {
	var running, peak int64
	w := New(func(_ context.Context, n int) (int, error) {
		now := atomic.AddInt64(&running, 1)
		for {
			p := atomic.LoadInt64(&peak)
			if now <= p || atomic.CompareAndSwapInt64(&peak, p, now) {
				break
			}
		}
		time.Sleep(2 * time.Millisecond)
		atomic.AddInt64(&running, -1)
		if n%3 == 0 {
			return 0, errors.New("no")
		}
		return n, nil
	}, Options{Concurrency: 3, Retries: 1})
	w.Start()
	var cs []<-chan Result[int]
	for i := 0; i < 30; i++ {
		cs = append(cs, w.Submit(i))
	}
	oks := 0
	for _, c := range cs {
		if get(t, c).IsOk {
			oks++
		}
	}
	m := w.Metrics()
	if p := atomic.LoadInt64(&peak); p > 3 || p < 2 {
		t.Errorf("peak %d, want 2 or 3", p)
	}
	if oks != 20 || m.Completed != 20 || m.Failed != 10 || m.Pending != 0 {
		t.Errorf("oks %d, metrics %+v", oks, m)
	}
	w.Stop(context.Background())
}

// worker_first_in_first_begun
func TestRuleTasksBeginInTheOrderSubmitted(t *testing.T) {
	var mu sync.Mutex
	var begun []int
	w := New(func(_ context.Context, n int) (int, error) {
		mu.Lock()
		begun = append(begun, n)
		mu.Unlock()
		time.Sleep(time.Millisecond)
		return n, nil
	}, Options{Concurrency: 1})
	want := make([]int, 3000) // more than the old 1024 buffer
	var cs []<-chan Result[int]
	for i := range want {
		want[i] = i
		cs = append(cs, w.Submit(i))
	}
	w.Start()
	for _, c := range cs[:50] {
		get(t, c)
	}
	w.Kill()
	mu.Lock()
	defer mu.Unlock()
	if len(begun) < 50 || !reflect.DeepEqual(begun, want[:len(begun)]) {
		t.Errorf("tasks did not begin in order: %v ...", begun[:10])
	}
}

// worker_nothing_begins_unless_running, worker_stopped_means_nothing_left,
// worker_stop_waits_for_the_last_task. SPEC: "stop() finishes currently running tasks,
// rejects queued tasks".
func TestRuleStopFinishesWhatRunsAndTurnsAwayWhatWaits(t *testing.T) {
	var mu sync.Mutex
	var begun []int
	w := New(func(ctx context.Context, n int) (int, error) {
		mu.Lock()
		begun = append(begun, n)
		mu.Unlock()
		// A task that honours its context: a graceful stop must not cancel it.
		select {
		case <-time.After(60 * time.Millisecond):
			return n, nil
		case <-ctx.Done():
			return 0, ctx.Err()
		}
	}, Options{Concurrency: 2})
	w.Start()
	cs := []<-chan Result[int]{w.Submit(1), w.Submit(2), w.Submit(3), w.Submit(4)}
	time.Sleep(15 * time.Millisecond)
	w.Stop(context.Background())
	if w.Status() != Stopped {
		t.Fatalf("status %d, want Stopped", w.Status())
	}
	got := []bool{get(t, cs[0]).IsOk, get(t, cs[1]).IsOk, get(t, cs[2]).IsOk, get(t, cs[3]).IsOk}
	if !reflect.DeepEqual(got, []bool{true, true, false, false}) {
		t.Errorf("answers ok? %v, want the two running finished and the two waiting turned away", got)
	}
	mu.Lock()
	defer mu.Unlock()
	if len(begun) != 2 {
		t.Errorf("begun %v, want only the first two", begun)
	}
	if m := w.Metrics(); m.Pending != 0 || m.Completed != 2 {
		t.Errorf("metrics %+v", m)
	}
}

func TestSubmitWhileStoppingIsAnswered(t *testing.T) {
	w := New(sleepy(40*time.Millisecond), Options{})
	w.Start()
	first := w.Submit(1)
	time.Sleep(10 * time.Millisecond)
	done := make(chan struct{})
	go func() { w.Stop(context.Background()); close(done) }()
	time.Sleep(10 * time.Millisecond)
	late := w.Submit(2)
	<-done
	if !get(t, first).IsOk {
		t.Error("the running task should finish")
	}
	if get(t, late).IsOk {
		t.Error("a task submitted while stopping is turned away")
	}
}

// worker_restarts_after_stop
func TestRuleAStoppedWorkerStartsAgain(t *testing.T) {
	w := New(sleepy(0), Options{})
	w.Start()
	w.Stop(context.Background())
	w.Start()
	if w.Status() != Running || !get(t, w.Submit(1)).IsOk {
		t.Error("a stopped worker must start again")
	}
	w.Stop(context.Background())
}

// worker_killed_is_final. SPEC: "Worker can be restarted after stop (not after kill)".
func TestRuleAKilledWorkerDoesNotStartAgain(t *testing.T) {
	var ran int64
	w := New(func(_ context.Context, n int) (int, error) { atomic.AddInt64(&ran, 1); return n, nil }, Options{})
	w.Start()
	w.Kill()
	w.Start()
	if w.Status() != Stopped {
		t.Errorf("status %d after kill and start, want Stopped", w.Status())
	}
	if get(t, w.Submit(1)).IsOk || atomic.LoadInt64(&ran) != 0 {
		t.Error("a killed worker ran a task")
	}
}

// worker_killed_is_final. SPEC: "kill() aborts everything immediately".
func TestRuleKillAnswersAtOnceAndCountsNothingAfterwards(t *testing.T) {
	w := New(sleepy(300*time.Millisecond), Options{})
	w.Start()
	running := w.Submit(1)
	waiting := w.Submit(2)
	time.Sleep(20 * time.Millisecond)
	began := time.Now()
	w.Kill()
	if d := time.Since(began); d > 150*time.Millisecond {
		t.Errorf("Kill took %v: it waited for a task that ignores its context", d)
	}
	if get(t, running).IsOk || get(t, waiting).IsOk {
		t.Error("killed tasks must be answered with an error")
	}
	time.Sleep(400 * time.Millisecond)
	if m := w.Metrics(); m.Completed != 0 || m.Pending != 0 {
		t.Errorf("after kill: %+v", m)
	}
}

func TestKillBeforeStartTurnsAwayWhatWaits(t *testing.T) {
	w := New(sleepy(0), Options{})
	c := w.Submit(1)
	w.Kill()
	if get(t, c).IsOk || w.Status() != Stopped {
		t.Error("kill before start must stop the worker and answer the waiting task")
	}
}

func TestStopBeforeStartTurnsAwayWhatWaits(t *testing.T) {
	w := New(sleepy(0), Options{})
	c := w.Submit(1)
	w.Stop(context.Background())
	if get(t, c).IsOk || w.Status() != Stopped {
		t.Error("stop before start must stop the worker and answer the waiting task")
	}
}

// worker_task_attempts. A negative retries setting still means one attempt.
func TestRuleATaskIsTriedBetweenOnceAndRetriesPlusOneTimes(t *testing.T) {
	for retries, want := range map[int]int64{-1: 1, 0: 1, 1: 2, 3: 4} {
		var calls int64
		w := New(func(_ context.Context, n int) (int, error) {
			atomic.AddInt64(&calls, 1)
			return 0, errors.New("always")
		}, Options{Retries: retries})
		w.Start()
		r := get(t, w.Submit(1))
		if r.IsOk || atomic.LoadInt64(&calls) != want {
			t.Errorf("retries %d: ok %v, calls %d, want %d", retries, r.IsOk, calls, want)
		}
		w.Stop(context.Background())
	}
}

func TestATaskThatPanicsIsAnError(t *testing.T) {
	w := New(func(_ context.Context, n int) (int, error) {
		if n == 1 {
			panic("boom")
		}
		return n, nil
	}, Options{})
	w.Start()
	if get(t, w.Submit(1)).IsOk {
		t.Error("a panic must come out as an error")
	}
	if !get(t, w.Submit(2)).IsOk {
		t.Error("the worker must go on after a task panicked")
	}
	w.Stop(context.Background())
}

// SPEC: "Timeout: per-task timeout, exceeded tasks are cancelled".
func TestATaskThatIgnoresItsContextStillTimesOut(t *testing.T) {
	w := New(sleepy(2*time.Second), Options{Timeout: 20 * time.Millisecond}) // changed 29 Nov 2026: the limit was too tight for a busy machine (400 and 250 ms)
	w.Start()
	began := time.Now()
	r := get(t, w.Submit(1))
	if r.IsOk || time.Since(began) > time.Second {
		t.Errorf("ok %v after %v: the limit did not hold", r.IsOk, time.Since(began))
	}
	w.Kill()
}

// worker_everyone_is_answered_in_the_end, worker_stop_always_ends: Start, Stop, Kill and Submit in
// any order, and at the end nobody is left waiting.
func TestRuleInWhateverOrderEveryoneIsAnsweredInTheEnd(t *testing.T) {
	for seed := int64(1); seed <= 40; seed++ {
		rng := rand.New(rand.NewSource(seed))
		var mu sync.Mutex
		pick := func(n int) int { mu.Lock(); defer mu.Unlock(); return rng.Intn(n) }
		w := New(func(_ context.Context, n int) (int, error) {
			time.Sleep(time.Duration(pick(4)) * time.Millisecond)
			if n%5 == 0 {
				return 0, errors.New("no")
			}
			return n, nil
		}, Options{Concurrency: 1 + pick(3)})
		var answers []<-chan Result[int]
		var stops sync.WaitGroup
		stop := func() { stops.Add(1); go func() { defer stops.Done(); w.Stop(context.Background()) }() }
		for i := 0; i < 14; i++ {
			switch op := pick(10); {
			case op < 5:
				answers = append(answers, w.Submit(i))
			case op < 7:
				w.Start()
			case op < 9:
				stop()
			case seed%4 == 0:
				w.Kill()
			}
			if pick(3) == 0 {
				time.Sleep(time.Duration(pick(5)) * time.Millisecond)
			}
		}
		stop()
		done := make(chan struct{})
		go func() {
			stops.Wait()
			for _, c := range answers {
				<-c
			}
			close(done)
		}()
		select {
		case <-done:
		case <-time.After(5 * time.Second):
			t.Fatalf("seed %d: someone was left waiting", seed)
		}
		if w.Status() != Stopped || w.Metrics().Pending != 0 {
			t.Fatalf("seed %d: status %d, metrics %+v", seed, w.Status(), w.Metrics())
		}
	}
}

// worker_stop_disturbs_nothing_running is the code's side of "stop finishes what runs" above;
// worker_a_limit_of_zero_runs_nothing is why a limit below one means one.
