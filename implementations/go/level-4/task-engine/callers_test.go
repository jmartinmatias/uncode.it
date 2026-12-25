package taskengine

import (
	"context"
	"errors"
	"fmt"
	"testing"
	"time"
)

func done(context.Context, map[string]any) (any, error) { return 1, nil }

// begin runs the workflow and gives its id once its first step has started.
func begin(t *testing.T, e *TaskEngine, name string) (string, chan error) {
	t.Helper()
	started := make(chan string, 1)
	defer e.On("step:start", func(d any) {
		select {
		case started <- d.(map[string]any)["run"].(string):
		default:
		}
	})()
	ended := make(chan error, 1)
	go func() { _, err := e.Run(context.Background(), name, nil); ended <- err }()
	select {
	case id := <-started:
		return id, ended
	case <-time.After(5 * time.Second):
		t.Fatal("no step started")
		return "", nil
	}
}

func await(t *testing.T, ended chan error) error {
	t.Helper()
	select {
	case err := <-ended:
		return err
	case <-time.After(5 * time.Second):
		t.Fatal("Run waits for ever")
		return nil
	}
}

func status(e *TaskEngine, id string) WorkflowStatus {
	run, err := e.RunID(id)
	if err != nil {
		return WorkflowStatus(err.Error())
	}
	return run.Status
}

func must(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}

// Until 25 Dec 2026 Resume woke one of the steps that waited, and the others waited for ever.
func TestResumeWakesEveryStepThatWaits(t *testing.T) {
	e, gate := New(), make(chan struct{})
	must(t, e.Define("w", []Step{
		{Name: "first", Fn: func(context.Context, map[string]any) (any, error) { <-gate; return 1, nil }},
		{Name: "a", Fn: done, DependsOn: []string{"first"}},
		{Name: "b", Fn: done, DependsOn: []string{"first"}},
		{Name: "c", Fn: done, DependsOn: []string{"first"}},
	}))
	id, ended := begin(t, e, "w")
	must(t, e.Pause(id))
	close(gate)
	time.Sleep(50 * time.Millisecond) // the three reach their wait
	if run, _ := e.RunID(id); len(run.Results) != 1 {
		t.Errorf("%d steps ended while paused", len(run.Results))
	}
	must(t, e.Resume(id))
	if err := await(t, ended); err != nil || status(e, id) != StatusCompleted {
		t.Errorf("ended with %v, %s", err, status(e, id))
	}
}

// Inject took a paused run for a running one, and it could then never be resumed.
func TestInjectLeavesAPausedRunPaused(t *testing.T) {
	e := New()
	must(t, e.Define("w", []Step{{Name: "a", Type: StepHuman}, {Name: "b", Type: StepHuman}, {Name: "c", Fn: done, DependsOn: []string{"a", "b"}}}))
	waiting, completed := make(chan struct{}, 2), make(chan struct{}, 3)
	e.On("waiting", func(any) { waiting <- struct{}{} })
	e.On("step:complete", func(any) { completed <- struct{}{} })
	id, ended := begin(t, e, "w")
	<-waiting
	<-waiting
	must(t, e.Inject(id, "a", nil))
	<-completed
	must(t, e.Pause(id))
	must(t, e.Inject(id, "b", nil))
	<-completed
	if s := status(e, id); s != StatusPaused {
		t.Errorf("paused, then injected: %s", s)
	}
	must(t, e.Resume(id))
	if err := await(t, ended); err != nil {
		t.Error(err)
	}
}

// SPEC: "Cancel: stops execution, marks workflow as cancelled". It ended as failed.
func TestACancelledRunStaysCancelled(t *testing.T) {
	e := New()
	must(t, e.Define("w", []Step{{Name: "a", Fn: func(ctx context.Context, _ map[string]any) (any, error) { <-ctx.Done(); return nil, ctx.Err() }}}))
	must(t, e.Define("quick", []Step{{Name: "a", Fn: done}}))
	var told []string
	e.On("workflow:failed", func(any) { told = append(told, "failed") })
	id, ended := begin(t, e, "w")
	must(t, e.Cancel(id))
	if err := await(t, ended); !errors.Is(err, context.Canceled) || status(e, id) != StatusCancelled || len(told) != 0 {
		t.Errorf("ended with %v, %s, told %v", err, status(e, id), told)
	}
	id, ended = begin(t, e, "quick")
	must(t, await(t, ended))
	must(t, e.Cancel(id))
	if s := status(e, id); s != StatusCompleted {
		t.Errorf("a completed run, then Cancel: %s", s)
	}
}

func TestARunPausedDuringItsLastStepCompletes(t *testing.T) {
	e, gate, told := New(), make(chan struct{}), 0
	must(t, e.Define("w", []Step{{Name: "a", Fn: func(context.Context, map[string]any) (any, error) { <-gate; return 1, nil }}}))
	e.On("workflow:complete", func(any) { told++ })
	id, ended := begin(t, e, "w")
	must(t, e.Pause(id))
	close(gate)
	if err := await(t, ended); err != nil || status(e, id) != StatusCompleted || told != 1 {
		t.Errorf("ended with %v, %s, told %d times", err, status(e, id), told)
	}
}

// The results were read by the caller and written by the engine at once, which ends the program.
func TestResultsMayBeReadDuringARun(t *testing.T) {
	e := New()
	var steps []Step
	for i := 0; i < 1000; i++ {
		steps = append(steps, Step{Name: fmt.Sprint(i), Fn: done})
	}
	must(t, e.Define("w", steps))
	id, ended := begin(t, e, "w")
	for n := 0; ; {
		select {
		case err := <-ended:
			must(t, err)
			return
		default:
			run, err := e.RunID(id)
			must(t, err)
			for _, r := range append(e.List(""), run) {
				for range r.Results {
					n++
				}
			}
		}
	}
}

// A step that does not listen ends after Run has given its answer: the answer does not change.
func TestALateStepLeavesTheAnswerAlone(t *testing.T) {
	e, gate, late := New(), make(chan struct{}), make(chan struct{})
	must(t, e.Define("w", []Step{{Name: "a", Fn: func(context.Context, map[string]any) (any, error) { <-gate; return 1, nil }}}))
	started := make(chan string, 1)
	e.On("step:start", func(d any) { started <- d.(map[string]any)["run"].(string) })
	e.On("step:complete", func(any) { close(late) })
	answer := make(chan map[string]*StepResult)
	go func() { r, _ := e.Run(context.Background(), "w", nil); answer <- r }()
	id := <-started
	must(t, e.Cancel(id))
	results := <-answer
	close(gate)
	<-late
	time.Sleep(20 * time.Millisecond)
	if run, _ := e.RunID(id); len(results) != 0 || len(run.Results) != 0 {
		t.Errorf("the answer was changed: %v, %v", results, run.Results)
	}
}
