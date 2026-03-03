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
		// Wait for slower to finish too
		time.Sleep(80 * time.Millisecond)
		close(finished)
		var results []string
		for r := range finished {
			results = append(results, r)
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
