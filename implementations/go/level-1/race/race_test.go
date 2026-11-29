package race

import (
	"errors"
	"testing"
	"time"
)

func TestRace(t *testing.T) {
	t.Run("S1: fastest wins", func(t *testing.T) {
		fn := Race(
			func(input any) (string, error) {
				time.Sleep(50 * time.Millisecond)
				return "slow", nil
			},
			func(input any) (string, error) {
				time.Sleep(10 * time.Millisecond)
				return "fast", nil
			},
		)
		result, err := fn(1)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if result != "fast" {
			t.Errorf("got %q, want fast", result)
		}
	})

	t.Run("S2: all receive same input", func(t *testing.T) {
		var inputs []any
		ch := make(chan any, 2)
		fn := Race(
			func(input any) (string, error) {
				ch <- input
				time.Sleep(10 * time.Millisecond)
				return "a", nil
			},
			func(input any) (string, error) {
				ch <- input
				time.Sleep(20 * time.Millisecond)
				return "b", nil
			},
		)
		fn(42)
		time.Sleep(30 * time.Millisecond)
		// Drain channel
		for len(ch) > 0 {
			inputs = append(inputs, <-ch)
		}
		if len(inputs) != 2 {
			t.Errorf("got %d inputs, want 2", len(inputs))
		}
		for _, inp := range inputs {
			if inp != 42 {
				t.Errorf("input = %v, want 42", inp)
			}
		}
	})

	t.Run("S3: first to reject — race rejects", func(t *testing.T) {
		fn := Race(
			func(input any) (string, error) {
				time.Sleep(10 * time.Millisecond)
				return "", errors.New("fail")
			},
			func(input any) (string, error) {
				time.Sleep(100 * time.Millisecond)
				return "ok", nil
			},
		)
		_, err := fn(1)
		if err == nil {
			t.Fatal("expected error, got nil")
		}
		if err.Error() != "fail" {
			t.Errorf("got error %q, want fail", err.Error())
		}
	})

	t.Run("S4: single function", func(t *testing.T) {
		fn := Race(
			func(input any) (int, error) { return input.(int) * 2, nil },
		)
		result, err := fn(5)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if result != 10 {
			t.Errorf("got %d, want 10", result)
		}
	})

	t.Run("S5: empty race — TypeError", func(t *testing.T) {
		fn := Race[string]()
		_, err := fn(1)
		if err == nil {
			t.Fatal("expected error, got nil")
		}
	})

	t.Run("S6: losers continue executing (not cancelled)", func(t *testing.T) {
		finished := make(chan string, 2)
		fn := Race(
			func(input any) (string, error) {
				time.Sleep(10 * time.Millisecond)
				finished <- "fast"
				return "fast", nil
			},
			func(input any) (string, error) {
				time.Sleep(50 * time.Millisecond)
				finished <- "slow"
				return "slow", nil
			},
		)
		fn(1)
		// Wait for the slower one to finish too. (Until 29 Nov 2026 the test slept, then closed
		// the channel the slower one sends on: a late sender would panic, and the race detector
		// reports the close.)
		var results []string
		deadline := time.After(2 * time.Second)
		for len(results) < 2 {
			select {
			case r := <-finished:
				results = append(results, r)
			case <-deadline:
				t.Fatalf("got %v, the loser did not finish", results)
			}
		}
		if len(results) != 2 {
			t.Errorf("got %v, want [fast slow]", results)
		}
	})

	t.Run("concurrent execution (not sequential)", func(t *testing.T) {
		start := time.Now()
		fn := Race(
			func(input any) (string, error) {
				time.Sleep(40 * time.Millisecond)
				return "a", nil
			},
			func(input any) (string, error) {
				time.Sleep(40 * time.Millisecond)
				return "b", nil
			},
		)
		fn(1)
		elapsed := time.Since(start)
		if elapsed >= 70*time.Millisecond {
			t.Errorf("elapsed %v, expected concurrent execution < 70ms", elapsed)
		}
	})
}

func TestRaceSettled(t *testing.T) {
	t.Run("S7: ignores rejections, waits for first success", func(t *testing.T) {
		fn := RaceSettled(
			func(input any) (string, error) {
				time.Sleep(10 * time.Millisecond)
				return "", errors.New("fail")
			},
			func(input any) (string, error) {
				time.Sleep(50 * time.Millisecond)
				return "ok", nil
			},
		)
		result, err := fn(1)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if result != "ok" {
			t.Errorf("got %q, want ok", result)
		}
	})

	t.Run("S8: all reject — returns last error", func(t *testing.T) {
		fn := RaceSettled(
			func(input any) (string, error) {
				time.Sleep(10 * time.Millisecond)
				return "", errors.New("A")
			},
			func(input any) (string, error) {
				time.Sleep(50 * time.Millisecond)
				return "", errors.New("B")
			},
		)
		_, err := fn(1)
		if err == nil {
			t.Fatal("expected error, got nil")
		}
		// Error should be one of A or B
		if err.Error() != "A" && err.Error() != "B" {
			t.Errorf("got error %q, want A or B", err.Error())
		}
	})
}

// Spec S11, S12 and S14: the rules proved in Lean (23 Nov 2026). S13 is about promises and does not apply in Go.
func TestProvedRules(t *testing.T) {
	after := func(ms int, v string, err error) func(any) (string, error) {
		return func(any) (string, error) { time.Sleep(time.Duration(ms) * time.Millisecond); return v, err }
	}
	// Changed 29 Nov 2026: the gaps between who finishes first are several times wider; goroutines
	// started late on a busy machine could arrive out of turn (the same Rust test failed so once).
	t.Run("spec S11: settled, all fail: the last failure to arrive comes out, as it is", func(t *testing.T) {
		late := errors.New("A")
		if _, err := RaceSettled(after(300, "", late), after(5, "", errors.New("B")))(1); err != late {
			t.Fatalf("err %v", err)
		}
	})
	t.Run("spec S12: settled does not stop at an early failure", func(t *testing.T) {
		got, err := RaceSettled(after(5, "", errors.New("early")), after(200, "ok", nil), after(400, "", errors.New("late")))(1)
		if got != "ok" || err != nil {
			t.Fatalf("got %q %v", got, err)
		}
	})
	t.Run("the plain race is won by an error that arrives first", func(t *testing.T) {
		first := errors.New("first")
		if _, err := Race(after(5, "", first), after(300, "ok", nil))(1); err != first {
			t.Fatalf("err %v", err)
		}
	})
	t.Run("spec S14: no success and one that never finishes: settled never ends", func(t *testing.T) {
		never := func(any) (string, error) { select {} }
		ended := make(chan struct{})
		go func() { _, _ = RaceSettled(never, after(5, "", errors.New("x")))(1); close(ended) }()
		select {
		case <-ended:
			t.Fatal("it ended")
		case <-time.After(100 * time.Millisecond):
		}
	})
}
