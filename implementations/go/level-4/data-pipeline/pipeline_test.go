package datapipeline

import (
	"context"
	"fmt"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestDataPipelineBasic(t *testing.T) {
	source := func(ctx context.Context, out chan<- Record) error {
		for i := 0; i < 5; i++ {
			select {
			case out <- Record{ID: fmt.Sprintf("r%d", i), Data: i}:
			case <-ctx.Done():
				return ctx.Err()
			}
		}
		return nil
	}

	stages := []StageConfig{
		{
			Name: "double",
			Fn: func(ctx context.Context, r Record) (Record, error) {
				r.Data = r.Data.(int) * 2
				return r, nil
			},
		},
	}

	var mu sync.Mutex
	var results []Record
	dest := func(ctx context.Context, r Record) error {
		mu.Lock()
		results = append(results, r)
		mu.Unlock()
		return nil
	}

	dp := New(source, stages, dest)
	ctx := context.Background()
	if err := dp.Start(ctx); err != nil {
		t.Fatalf("Start: %v", err)
	}

	stopCtx, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()
	if err := dp.Stop(stopCtx); err != nil {
		t.Fatalf("Stop: %v", err)
	}

	mu.Lock()
	defer mu.Unlock()
	if len(results) != 5 {
		t.Fatalf("expected 5 results, got %d", len(results))
	}

	for _, r := range results {
		v := r.Data.(int)
		if v%2 != 0 {
			t.Errorf("expected even value, got %d", v)
		}
	}
}

func TestDataPipelineMultiStage(t *testing.T) {
	source := func(ctx context.Context, out chan<- Record) error {
		for i := 1; i <= 3; i++ {
			out <- Record{ID: fmt.Sprintf("r%d", i), Data: i}
		}
		return nil
	}

	stages := []StageConfig{
		{
			Name: "add-10",
			Fn: func(ctx context.Context, r Record) (Record, error) {
				r.Data = r.Data.(int) + 10
				return r, nil
			},
		},
		{
			Name: "multiply-3",
			Fn: func(ctx context.Context, r Record) (Record, error) {
				r.Data = r.Data.(int) * 3
				return r, nil
			},
		},
	}

	var mu sync.Mutex
	var results []int
	dest := func(ctx context.Context, r Record) error {
		mu.Lock()
		results = append(results, r.Data.(int))
		mu.Unlock()
		return nil
	}

	dp := New(source, stages, dest)
	dp.Start(context.Background())
	dp.Stop(context.Background())

	mu.Lock()
	defer mu.Unlock()
	if len(results) != 3 {
		t.Fatalf("expected 3 results, got %d", len(results))
	}

	// Values should be (1+10)*3=33, (2+10)*3=36, (3+10)*3=39
	expected := map[int]bool{33: true, 36: true, 39: true}
	for _, v := range results {
		if !expected[v] {
			t.Errorf("unexpected value %d", v)
		}
	}
}

func TestDataPipelineParallelWorkers(t *testing.T) {
	source := func(ctx context.Context, out chan<- Record) error {
		for i := 0; i < 10; i++ {
			out <- Record{ID: fmt.Sprintf("r%d", i), Data: i}
		}
		return nil
	}

	stages := []StageConfig{
		{
			Name:    "process",
			Workers: 3,
			Fn: func(ctx context.Context, r Record) (Record, error) {
				return r, nil
			},
		},
	}

	var count int64
	dest := func(ctx context.Context, r Record) error {
		atomic.AddInt64(&count, 1)
		return nil
	}

	dp := New(source, stages, dest)
	dp.Start(context.Background())
	dp.Stop(context.Background())

	if atomic.LoadInt64(&count) != 10 {
		t.Errorf("expected 10 processed, got %d", count)
	}
}

func TestDataPipelineErrorPolicySkip(t *testing.T) {
	source := func(ctx context.Context, out chan<- Record) error {
		for i := 0; i < 5; i++ {
			out <- Record{ID: fmt.Sprintf("r%d", i), Data: i}
		}
		return nil
	}

	stages := []StageConfig{
		{
			Name: "fail-even",
			Fn: func(ctx context.Context, r Record) (Record, error) {
				if r.Data.(int)%2 == 0 {
					return r, fmt.Errorf("even number")
				}
				return r, nil
			},
		},
	}

	var count int64
	dest := func(ctx context.Context, r Record) error {
		atomic.AddInt64(&count, 1)
		return nil
	}

	dp := New(source, stages, dest, WithErrorPolicy(PolicySkip))
	dp.Start(context.Background())
	dp.Stop(context.Background())

	// Only odd numbers should pass: 1, 3 = 2
	if atomic.LoadInt64(&count) != 2 {
		t.Errorf("expected 2 processed, got %d", count)
	}

	status := dp.Status()
	if status.Failed != 3 {
		t.Errorf("expected 3 failed, got %d", status.Failed)
	}
}

func TestDataPipelineErrorPolicyDeadLetter(t *testing.T) {
	source := func(ctx context.Context, out chan<- Record) error {
		for i := 0; i < 5; i++ {
			out <- Record{ID: fmt.Sprintf("r%d", i), Data: i}
		}
		return nil
	}

	stages := []StageConfig{
		{
			Name: "fail-zero",
			Fn: func(ctx context.Context, r Record) (Record, error) {
				if r.Data.(int) == 0 {
					return r, fmt.Errorf("zero not allowed")
				}
				return r, nil
			},
		},
	}

	dest := func(ctx context.Context, r Record) error { return nil }

	dp := New(source, stages, dest, WithErrorPolicy(PolicyDeadLetter))
	dp.Start(context.Background())
	dp.Stop(context.Background())

	dl := dp.DeadLetters()
	if len(dl) != 1 {
		t.Errorf("expected 1 dead letter, got %d", len(dl))
	}
}

func TestDataPipelineDeduplication(t *testing.T) {
	source := func(ctx context.Context, out chan<- Record) error {
		// Send duplicate records.
		out <- Record{ID: "dup1", Data: 1}
		out <- Record{ID: "dup1", Data: 1} // duplicate
		out <- Record{ID: "dup2", Data: 2}
		out <- Record{ID: "dup2", Data: 2} // duplicate
		out <- Record{ID: "dup3", Data: 3}
		return nil
	}

	stages := []StageConfig{
		{
			Name: "passthrough",
			Fn: func(ctx context.Context, r Record) (Record, error) {
				return r, nil
			},
		},
	}

	var count int64
	dest := func(ctx context.Context, r Record) error {
		atomic.AddInt64(&count, 1)
		return nil
	}

	dp := New(source, stages, dest, WithDeduplication(true))
	dp.Start(context.Background())
	dp.Stop(context.Background())

	if atomic.LoadInt64(&count) != 3 {
		t.Errorf("expected 3 unique records, got %d", count)
	}
}

func TestDataPipelineStatus(t *testing.T) {
	source := func(ctx context.Context, out chan<- Record) error {
		for i := 0; i < 3; i++ {
			out <- Record{ID: fmt.Sprintf("r%d", i), Data: i}
		}
		return nil
	}

	stages := []StageConfig{
		{Name: "pass", Fn: func(ctx context.Context, r Record) (Record, error) { return r, nil }},
	}

	dest := func(ctx context.Context, r Record) error { return nil }

	dp := New(source, stages, dest)
	dp.Start(context.Background())
	dp.Stop(context.Background())

	status := dp.Status()
	if status.Processed != 3 {
		t.Errorf("expected 3 processed, got %d", status.Processed)
	}
}

func TestDataPipelineEvents(t *testing.T) {
	source := func(ctx context.Context, out chan<- Record) error {
		out <- Record{ID: "r1", Data: 1}
		return nil
	}

	stages := []StageConfig{
		{Name: "pass", Fn: func(ctx context.Context, r Record) (Record, error) { return r, nil }},
	}

	dest := func(ctx context.Context, r Record) error { return nil }

	dp := New(source, stages, dest)

	var processed int64
	dp.On("record:processed", func(_ any) { atomic.AddInt64(&processed, 1) })

	dp.Start(context.Background())
	dp.Stop(context.Background())

	if atomic.LoadInt64(&processed) != 1 {
		t.Errorf("expected 1 processed event, got %d", processed)
	}
}

func TestDataPipelineErrorPolicyStop(t *testing.T) {
	source := func(ctx context.Context, out chan<- Record) error {
		for i := 0; i < 10; i++ {
			select {
			case out <- Record{ID: fmt.Sprintf("r%d", i), Data: i}:
			case <-ctx.Done():
				return ctx.Err()
			}
		}
		return nil
	}

	stages := []StageConfig{
		{
			Name: "fail-on-5",
			Fn: func(ctx context.Context, r Record) (Record, error) {
				if r.Data.(int) == 5 {
					return r, fmt.Errorf("stop here")
				}
				return r, nil
			},
		},
	}

	var count int64
	dest := func(ctx context.Context, r Record) error {
		atomic.AddInt64(&count, 1)
		return nil
	}

	dp := New(source, stages, dest, WithErrorPolicy(PolicyStop))
	dp.Start(context.Background())

	stopCtx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	dp.Stop(stopCtx)

	// Should have processed fewer than 10 due to stop on error.
	if atomic.LoadInt64(&count) >= 10 {
		t.Error("expected pipeline to stop before processing all records")
	}
}

// ─── Found while writing the data pipeline's rules (29 Nov 2026) ───

func idsSource(ids ...string) SourceFunc {
	return func(ctx context.Context, out chan<- Record) error {
		for _, id := range ids {
			out <- Record{ID: id, Data: id}
		}
		return nil
	}
}

func same(ctx context.Context, r Record) (Record, error) { return r, nil }

type recorder struct {
	mu  sync.Mutex
	ids []string
}

func (r *recorder) load(ctx context.Context, rec Record) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.ids = append(r.ids, rec.ID)
	return nil
}

func runToEnd(t *testing.T, p *DataPipeline) {
	t.Helper()
	if err := p.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	if err := p.Stop(ctx); err != nil {
		t.Fatal(err)
	}
}

func TestDedupWithTwoStagesLoadsEachRecordOnce(t *testing.T) {
	var r recorder
	p := New(idsSource("a", "b", "a"), []StageConfig{{Name: "x", Fn: same}, {Name: "y", Fn: same}}, r.load, WithDeduplication(true))
	runToEnd(t, p)
	if fmt.Sprint(r.ids) != "[a b]" || p.Status().Skipped != 1 {
		t.Fatalf("loaded %v, status %+v", r.ids, p.Status())
	}
}

func TestStopOnAFailedLoadLoadsNothingAfter(t *testing.T) {
	var r recorder
	dest := func(ctx context.Context, rec Record) error {
		if rec.ID == "2" {
			return fmt.Errorf("disk")
		}
		return r.load(ctx, rec)
	}
	p := New(idsSource("1", "2", "3", "4"), []StageConfig{{Name: "x", Fn: same}}, dest, WithErrorPolicy(PolicyStop))
	runToEnd(t, p)
	if fmt.Sprint(r.ids) != "[1]" || p.Status().Failed != 1 {
		t.Fatalf("loaded %v, status %+v", r.ids, p.Status())
	}
}

func TestARunThatEndedIsNotRunning(t *testing.T) {
	var r recorder
	done := make(chan struct{})
	p := New(idsSource("1"), []StageConfig{{Name: "x", Fn: same}}, r.load)
	p.On("pipeline:complete", func(any) { close(done) })
	if err := p.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	select {
	case <-done:
	case <-time.After(5 * time.Second):
		t.Fatal("no pipeline:complete without Stop")
	}
	if p.Status().Running {
		t.Fatal("still running after the run ended")
	}
}

func TestAStageCanFilter(t *testing.T) {
	var r recorder
	odd := func(ctx context.Context, rec Record) (Record, error) {
		if rec.ID == "2" {
			return rec, ErrDrop
		}
		return rec, nil
	}
	p := New(idsSource("1", "2", "3"), []StageConfig{{Name: "x", Fn: odd}}, r.load)
	runToEnd(t, p)
	if fmt.Sprint(r.ids) != "[1 3]" || p.Status().Failed != 0 || p.Status().Skipped != 1 {
		t.Fatalf("loaded %v, status %+v", r.ids, p.Status())
	}
}

// Decision 12, 30 Nov 2026: replay(from, to) takes positions in the source's output, and Go has it.
func TestReplayTakesPositionsInTheSourcesOutput(t *testing.T) {
	source := func(ctx context.Context, out chan<- Record) error {
		for i, id := range []string{"a", "b", "c", "d", "e"} {
			out <- Record{ID: id, Data: i}
		}
		return nil
	}
	var mu sync.Mutex
	var loaded []string
	dest := func(ctx context.Context, r Record) error {
		mu.Lock()
		loaded = append(loaded, r.ID)
		mu.Unlock()
		return nil
	}
	dp := New(source, nil, dest, WithDeduplication(true), WithErrorPolicy(PolicyStop))
	dp.Start(context.Background())
	dp.Stop(context.Background())
	if got := strings.Join(loaded, ""); got != "abcde" {
		t.Fatalf("first run loaded %q", got)
	}
	if err := dp.Replay(context.Background(), 1, 3); err != nil {
		t.Fatal(err)
	}
	if got := strings.Join(loaded, ""); got != "abcdebc" {
		t.Fatalf("replay(1, 3) must reprocess positions 1 and 2 only, loaded %q", got)
	}
	dp.Start(context.Background())
	dp.Stop(context.Background())
	if got := strings.Join(loaded, ""); got != "abcdebc" {
		t.Fatalf("after a replay deduplication still holds, loaded %q", got)
	}
	if err := dp.Replay(context.Background(), -1, 2); err == nil {
		t.Fatal("a position below 0 must be refused")
	}
}
