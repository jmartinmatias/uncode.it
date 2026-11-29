package pipeline

import (
	"context"
	"errors"
	"fmt"
	"reflect"
	"sync"
	"testing"
	"time"
)

func TestHappyPath(t *testing.T) {
	t.Run("single stage transforms input", func(t *testing.T) {
		p := New().AddStage("double", func(_ context.Context, in any) (any, error) {
			return in.(int) * 2, nil
		}, nil)

		out, err := p.Run(context.Background(), 5)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if out.(int) != 10 {
			t.Errorf("expected 10, got %v", out)
		}
	})

	t.Run("multiple stages chain correctly", func(t *testing.T) {
		p := New().
			AddStage("add1", func(_ context.Context, in any) (any, error) {
				return in.(int) + 1, nil
			}, nil).
			AddStage("double", func(_ context.Context, in any) (any, error) {
				return in.(int) * 2, nil
			}, nil).
			AddStage("toString", func(_ context.Context, in any) (any, error) {
				return fmt.Sprintf("%d", in.(int)), nil
			}, nil)

		out, err := p.Run(context.Background(), 4)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if out.(string) != "10" {
			t.Errorf("expected '10', got %v", out)
		}
	})
}

func TestImmutability(t *testing.T) {
	t.Run("AddStage returns new pipeline without mutating original", func(t *testing.T) {
		p1 := New().AddStage("a", func(_ context.Context, in any) (any, error) {
			return in, nil
		}, nil)
		p2 := p1.AddStage("b", func(_ context.Context, in any) (any, error) {
			return in, nil
		}, nil)

		if len(p1.DryRun()) != 1 {
			t.Errorf("p1 should have 1 stage, got %d", len(p1.DryRun()))
		}
		if len(p2.DryRun()) != 2 {
			t.Errorf("p2 should have 2 stages, got %d", len(p2.DryRun()))
		}
	})
}

func TestRollback(t *testing.T) {
	t.Run("rollback completed stages in reverse on failure", func(t *testing.T) {
		var mu sync.Mutex
		var rolled []string

		p := New().
			AddStage("s1", func(_ context.Context, in any) (any, error) {
				return "s1-done", nil
			}, &StageOptions{
				Rollback: func(in any, err error) {
					mu.Lock()
					rolled = append(rolled, "s1")
					mu.Unlock()
				},
			}).
			AddStage("s2", func(_ context.Context, in any) (any, error) {
				return "s2-done", nil
			}, &StageOptions{
				Rollback: func(in any, err error) {
					mu.Lock()
					rolled = append(rolled, "s2")
					mu.Unlock()
				},
			}).
			AddStage("s3", func(_ context.Context, in any) (any, error) {
				return nil, errors.New("boom")
			}, nil)

		_, err := p.Run(context.Background(), "start")
		if err == nil {
			t.Fatal("expected error")
		}

		var pErr *PipelineError
		if !errors.As(err, &pErr) {
			t.Fatalf("expected PipelineError, got %T", err)
		}
		if pErr.Stage != "s3" {
			t.Errorf("expected stage 's3', got %q", pErr.Stage)
		}

		mu.Lock()
		defer mu.Unlock()
		if !reflect.DeepEqual(rolled, []string{"s2", "s1"}) {
			t.Errorf("expected rollback [s2, s1], got %v", rolled)
		}
	})
}

func TestRetry(t *testing.T) {
	t.Run("retries stage on failure then succeeds", func(t *testing.T) {
		attempts := 0
		p := New().AddStage("flaky", func(_ context.Context, in any) (any, error) {
			attempts++
			if attempts < 3 {
				return nil, errors.New("transient")
			}
			return "ok", nil
		}, &StageOptions{Retry: 4})

		out, err := p.Run(context.Background(), nil)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if out.(string) != "ok" {
			t.Errorf("expected 'ok', got %v", out)
		}
		if attempts != 3 {
			t.Errorf("expected 3 attempts, got %d", attempts)
		}
	})

	t.Run("exhausts retries then fails", func(t *testing.T) {
		p := New().AddStage("failing", func(_ context.Context, in any) (any, error) {
			return nil, errors.New("always fails")
		}, &StageOptions{Retry: 2})

		_, err := p.Run(context.Background(), nil)
		if err == nil {
			t.Fatal("expected error")
		}
	})
}

func TestTimeout(t *testing.T) {
	t.Run("stage times out", func(t *testing.T) {
		p := New().AddStage("slow", func(ctx context.Context, in any) (any, error) {
			select {
			case <-time.After(500 * time.Millisecond):
				return "done", nil
			case <-ctx.Done():
				return nil, ctx.Err()
			}
		}, &StageOptions{Timeout: 10 * time.Millisecond})

		_, err := p.Run(context.Background(), nil)
		if err == nil {
			t.Fatal("expected timeout error")
		}
		var pErr *PipelineError
		if !errors.As(err, &pErr) {
			t.Fatalf("expected PipelineError, got %T", err)
		}
		if pErr.Stage != "slow" {
			t.Errorf("expected stage 'slow', got %q", pErr.Stage)
		}
	})
}

func TestValidation(t *testing.T) {
	t.Run("validation failure stops pipeline", func(t *testing.T) {
		executed := false
		p := New().AddStage("validated", func(_ context.Context, in any) (any, error) {
			executed = true
			return in, nil
		}, &StageOptions{
			Validate: func(in any) error {
				if in.(int) < 0 {
					return errors.New("must be non-negative")
				}
				return nil
			},
		})

		_, err := p.Run(context.Background(), -1)
		if err == nil {
			t.Fatal("expected validation error")
		}
		if executed {
			t.Error("stage should not execute when validation fails")
		}
	})

	t.Run("validation success allows stage to run", func(t *testing.T) {
		p := New().AddStage("validated", func(_ context.Context, in any) (any, error) {
			return in.(int) * 2, nil
		}, &StageOptions{
			Validate: func(in any) error {
				if in.(int) < 0 {
					return errors.New("must be non-negative")
				}
				return nil
			},
		})

		out, err := p.Run(context.Background(), 5)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if out.(int) != 10 {
			t.Errorf("expected 10, got %v", out)
		}
	})
}

func TestDryRun(t *testing.T) {
	t.Run("returns stage names in order", func(t *testing.T) {
		noop := func(_ context.Context, in any) (any, error) { return in, nil }
		p := New().
			AddStage("parse", noop, nil).
			AddStage("validate", noop, nil).
			AddStage("transform", noop, nil)

		names := p.DryRun()
		want := []string{"parse", "validate", "transform"}
		if !reflect.DeepEqual(names, want) {
			t.Errorf("DryRun = %v, want %v", names, want)
		}
	})

	t.Run("empty pipeline returns empty slice", func(t *testing.T) {
		p := New()
		names := p.DryRun()
		if len(names) != 0 {
			t.Errorf("expected empty, got %v", names)
		}
	})
}

func TestEvents(t *testing.T) {
	t.Run("emits stage start and stage complete events", func(t *testing.T) {
		var mu sync.Mutex
		var starts, completes []string

		p := New().
			AddStage("a", func(_ context.Context, in any) (any, error) { return "a-out", nil }, nil).
			AddStage("b", func(_ context.Context, in any) (any, error) { return "b-out", nil }, nil)

		p.OnStageStart(func(stageName string, input any) {
			mu.Lock()
			starts = append(starts, stageName)
			mu.Unlock()
		})
		p.OnStageComplete(func(stageName string, input any) {
			mu.Lock()
			completes = append(completes, stageName)
			mu.Unlock()
		})

		_, _ = p.Run(context.Background(), nil)

		mu.Lock()
		defer mu.Unlock()
		if !reflect.DeepEqual(starts, []string{"a", "b"}) {
			t.Errorf("starts = %v, want [a b]", starts)
		}
		if !reflect.DeepEqual(completes, []string{"a", "b"}) {
			t.Errorf("completes = %v, want [a b]", completes)
		}
	})

	t.Run("emits stage error and pipeline error on failure", func(t *testing.T) {
		var stageErr, pipeErr bool

		p := New().AddStage("fail", func(_ context.Context, in any) (any, error) {
			return nil, errors.New("boom")
		}, nil)

		p.OnStageError(func(_ string, _ error) { stageErr = true })
		p.OnPipelineError(func(_ error) { pipeErr = true })

		_, _ = p.Run(context.Background(), nil)

		if !stageErr {
			t.Error("expected stage error event")
		}
		if !pipeErr {
			t.Error("expected pipeline error event")
		}
	})

	t.Run("emits pipeline complete on success", func(t *testing.T) {
		var completed bool
		p := New().AddStage("ok", func(_ context.Context, in any) (any, error) {
			return "done", nil
		}, nil)
		p.OnPipelineComplete(func(result any) {
			if result.(string) == "done" {
				completed = true
			}
		})

		_, _ = p.Run(context.Background(), nil)

		if !completed {
			t.Error("expected pipeline complete event")
		}
	})
}

func TestContextCancellation(t *testing.T) {
	t.Run("cancelled context stops pipeline", func(t *testing.T) {
		ctx, cancel := context.WithCancel(context.Background())
		cancel()

		p := New().AddStage("never", func(_ context.Context, in any) (any, error) {
			t.Fatal("should not execute")
			return nil, nil
		}, nil)

		_, err := p.Run(ctx, nil)
		if err == nil {
			t.Fatal("expected error from cancelled context")
		}
	})
}

func TestRollbackReceivesCorrectInput(t *testing.T) {
	t.Run("rollback functions receive the input their stage received", func(t *testing.T) {
		var rollbackInput any
		p := New().
			AddStage("s1", func(_ context.Context, in any) (any, error) {
				return in.(int) + 10, nil
			}, &StageOptions{
				Rollback: func(in any, err error) {
					rollbackInput = in
				},
			}).
			AddStage("s2", func(_ context.Context, in any) (any, error) {
				return nil, errors.New("fail")
			}, nil)

		_, _ = p.Run(context.Background(), 5)

		// s1 received 5, so its rollback should get 5
		if rollbackInput.(int) != 5 {
			t.Errorf("expected rollback input 5, got %v", rollbackInput)
		}
	})

	// Found while writing the pipeline's rules (29 Nov 2026, BUGS rows 213-216).
	t.Run("a stage that panics fails the pipeline and rolls back", func(t *testing.T) {
		var rolled []string
		_, err := New().
			AddStage("s1", func(ctx context.Context, in any) (any, error) { return in, nil },
				&StageOptions{Rollback: func(any, error) { rolled = append(rolled, "s1") }}).
			AddStage("p", func(ctx context.Context, in any) (any, error) { panic("boom") }, nil).
			Run(context.Background(), 1)
		var pe *PipelineError
		if !errors.As(err, &pe) || pe.Stage != "p" || !errors.Is(err, ErrPanicked) {
			t.Fatalf("expected a PipelineError at p wrapping ErrPanicked, got %v", err)
		}
		if len(rolled) != 1 {
			t.Errorf("expected s1 rolled back, got %v", rolled)
		}
	})

	t.Run("a retry below zero counts as none", func(t *testing.T) {
		tries := 0
		New().AddStage("f", func(ctx context.Context, in any) (any, error) { tries++; return nil, errors.New("no") },
			&StageOptions{Retry: -3}).Run(context.Background(), 1)
		if tries != 1 {
			t.Errorf("expected 1 try, got %d", tries)
		}
	})
}
