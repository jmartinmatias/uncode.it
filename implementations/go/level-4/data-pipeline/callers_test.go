package datapipeline

import (
	"context"
	"fmt"
	"strings"
	"testing"
	"time"
)

func give(n int) SourceFunc {
	return func(_ context.Context, out chan<- Record) error {
		for i := 0; i < n; i++ {
			out <- Record{ID: fmt.Sprint(i)}
		}
		return nil
	}
}

// runOnce runs the pipeline and gives what its stage:error events said.
func runOnce(t *testing.T, dp *DataPipeline) string {
	t.Helper()
	var told []string
	done := make(chan struct{})
	offError := dp.On("stage:error", func(d any) {
		m := d.(map[string]any)
		told = append(told, fmt.Sprintf("%v: %v", m["stage"], m["error"]))
	})
	offDone := dp.On("pipeline:complete", func(any) { close(done) })
	defer offError()
	defer offDone()
	if err := dp.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	select {
	case <-done:
	case <-time.After(20 * time.Second):
		t.Fatal("the run never ended")
	}
	if err := dp.Stop(context.Background()); err != nil {
		t.Fatal(err)
	}
	return strings.Join(told, ", ")
}

// Until 25 Dec 2026 each of the next three ended the whole program: only a stage's panic was caught.
func TestAPanicInTheSourceIsItsError(t *testing.T) {
	dp := New(func(_ context.Context, out chan<- Record) error {
		out <- Record{ID: "1"}
		panic("no db")
	}, nil, func(context.Context, Record) error { return nil })
	if told := runOnce(t, dp); told != "source: source panic: no db" {
		t.Errorf("told %q", told)
	}
	if s := dp.Status(); s.Processed != 1 || s.Running {
		t.Errorf("status %+v", s)
	}
}

func TestAPanicInTheDestinationIsAFailureOfTheRecord(t *testing.T) {
	for _, policy := range []ErrorPolicy{PolicySkip, PolicyDeadLetter, PolicyStop} {
		dp := New(give(3), nil, func(_ context.Context, r Record) error {
			if r.ID == "1" {
				panic("disk full")
			}
			return nil
		}, WithErrorPolicy(policy))
		told := runOnce(t, dp)
		s, want := dp.Status(), int64(2)
		if policy == PolicyStop {
			want = 1
		}
		if told != "destination: destination panic: disk full" || s.Failed != 1 || s.Processed != want {
			t.Errorf("%s: told %q, status %+v", policy, told, s)
		}
		if policy == PolicyDeadLetter && len(dp.DeadLetters()) != 1 {
			t.Errorf("%d dead letters", len(dp.DeadLetters()))
		}
	}
}

// The comment on SourceFunc told the source to close its channel.
func TestASourceMayCloseItsChannel(t *testing.T) {
	dp := New(func(ctx context.Context, out chan<- Record) error {
		defer close(out)
		return give(3)(ctx, out)
	}, nil, func(context.Context, Record) error { return nil })
	if told := runOnce(t, dp); told != "" || dp.Status().Processed != 3 {
		t.Errorf("told %q, status %+v", told, dp.Status())
	}
}

func TestABufferSizeBelowZeroIsNoBuffer(t *testing.T) {
	dp := New(give(3), []StageConfig{{Name: "same", Fn: func(_ context.Context, r Record) (Record, error) { return r, nil }}},
		func(context.Context, Record) error { return nil }, WithBufferSize(-1))
	if runOnce(t, dp); dp.Status().Processed != 3 {
		t.Errorf("status %+v", dp.Status())
	}
}

// The rule proved: no record goes in twice with deduplication on. Only the last 100,000 were remembered.
func TestNoRecordGoesInTwiceHoweverManyThereAre(t *testing.T) {
	const n = 100_001
	dp := New(give(n), nil, func(context.Context, Record) error { return nil }, WithDeduplication(true))
	runOnce(t, dp)
	runOnce(t, dp)
	if s := dp.Status(); s.Processed != n || s.Skipped != n {
		t.Errorf("status %+v", s)
	}
}

func TestDedupSizeBoundsWhatIsRemembered(t *testing.T) {
	var loaded []string
	dp := New(func(_ context.Context, out chan<- Record) error {
		for _, id := range []string{"1", "2", "3", "1", "3"} {
			out <- Record{ID: id}
		}
		return nil
	}, nil, func(_ context.Context, r Record) error { loaded = append(loaded, r.ID); return nil },
		WithDeduplication(true), WithDedupSize(2))
	runOnce(t, dp)
	if got := strings.Join(loaded, " "); got != "1 2 3 1" {
		t.Errorf("loaded %s", got)
	}
}
