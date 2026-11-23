package fallback

import (
	"errors"
	"testing"
)

func TestFallback(t *testing.T) {
	t.Run("S1: first succeeds others don't run", func(t *testing.T) {
		called := 0
		fn := Fallback(
			func(x any) (int, error) { called++; return x.(int) * 2, nil },
			func(x any) (int, error) { called++; return x.(int) * 3, nil },
		)
		result, err := fn(5)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if result != 10 {
			t.Errorf("got %d, want 10", result)
		}
		if called != 1 {
			t.Errorf("called %d times, want 1", called)
		}
	})

	t.Run("S2: first fails, second succeeds", func(t *testing.T) {
		fn := Fallback(
			func(x any) (int, error) { return 0, errors.New("nope") },
			func(x any) (int, error) { return x.(int) * 3, nil },
		)
		result, err := fn(5)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if result != 15 {
			t.Errorf("got %d, want 15", result)
		}
	})

	t.Run("S3: first two fail, third succeeds", func(t *testing.T) {
		fn := Fallback(
			func(x any) (string, error) { return "", errors.New("A") },
			func(x any) (string, error) { return "", errors.New("B") },
			func(x any) (string, error) { return "C", nil },
		)
		result, err := fn(1)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if result != "C" {
			t.Errorf("got %q, want C", result)
		}
	})

	t.Run("S4: all fail — returns last error", func(t *testing.T) {
		fn := Fallback(
			func(x any) (int, error) { return 0, errors.New("A") },
			func(x any) (int, error) { return 0, errors.New("B") },
		)
		_, err := fn(1)
		if err == nil {
			t.Fatal("expected error, got nil")
		}
		if err.Error() != "B" {
			t.Errorf("got error %q, want B", err.Error())
		}
	})

	t.Run("S5: each receives same original input", func(t *testing.T) {
		var calls []any
		fn := Fallback(
			func(x any) (int, error) { calls = append(calls, x); return 0, errors.New("A") },
			func(x any) (int, error) { calls = append(calls, x); return x.(int), nil },
		)
		fn(42)
		if len(calls) != 2 || calls[0] != 42 || calls[1] != 42 {
			t.Errorf("calls = %v, want [42 42]", calls)
		}
	})

	t.Run("S6: only runs until success", func(t *testing.T) {
		count := 0
		fn := Fallback(
			func(x any) (int, error) { count++; return 0, errors.New("A") },
			func(x any) (int, error) { count++; return x.(int), nil },
			func(x any) (int, error) { count++; return x.(int), nil },
		)
		fn(1)
		if count != 2 {
			t.Errorf("count = %d, want 2", count)
		}
	})

	t.Run("S7: single function — direct call equivalent", func(t *testing.T) {
		fn := Fallback(
			func(x any) (int, error) { return x.(int) + 1, nil },
		)
		result, err := fn(5)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if result != 6 {
			t.Errorf("got %d, want 6", result)
		}
	})

	t.Run("S8: single function that fails propagates", func(t *testing.T) {
		fn := Fallback(
			func(x any) (int, error) { return 0, errors.New("only") },
		)
		_, err := fn(1)
		if err == nil {
			t.Fatal("expected error")
		}
		if err.Error() != "only" {
			t.Errorf("got %q, want only", err.Error())
		}
	})

	t.Run("S9: empty fallback — TypeError", func(t *testing.T) {
		fn := Fallback[int]()
		_, err := fn(1)
		if err == nil {
			t.Fatal("expected error")
		}
	})

	t.Run("S12: different return types across fallbacks — first available wins", func(t *testing.T) {
		fn := Fallback(
			func(x any) (any, error) { return nil, errors.New("A") },
			func(x any) (any, error) { return 42, nil },
			func(x any) (any, error) { return "hello", nil },
		)
		result, err := fn(1)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if result != 42 {
			t.Errorf("got %v, want 42", result)
		}
	})
}

func TestFallbackAny(t *testing.T) {
	t.Run("first succeeds", func(t *testing.T) {
		fn := FallbackAny(
			func(x any) any { return x.(int) * 2 },
			func(x any) any { return x.(int) * 3 },
		)
		result := fn(5)
		if result != 10 {
			t.Errorf("got %v, want 10", result)
		}
	})

	t.Run("first panics, second succeeds", func(t *testing.T) {
		fn := FallbackAny(
			func(x any) any { panic("nope") },
			func(x any) any { return x.(int) * 3 },
		)
		result := fn(5)
		if result != 15 {
			t.Errorf("got %v, want 15", result)
		}
	})

	t.Run("all panic — last panic re-panics", func(t *testing.T) {
		fn := FallbackAny(
			func(x any) any { panic("A") },
			func(x any) any { panic("B") },
		)
		defer func() {
			r := recover()
			if r != "B" {
				t.Errorf("expected panic B, got %v", r)
			}
		}()
		fn(1)
	})

	t.Run("empty — panics TypeError", func(t *testing.T) {
		fn := FallbackAny()
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic, got nil")
			}
		}()
		fn(1)
	})
}

// Spec S13 and S14: the rules proved in Lean (23 Nov 2026). S15 is about promises and does not apply in Go.
func TestProvedRules(t *testing.T) {
	t.Run("spec S13: each function at most once, in order, none after the first success", func(t *testing.T) {
		calls := []int{0, 0, 0, 0}
		f := func(i int, ok bool) func(any) (string, error) {
			return func(x any) (string, error) {
				calls[i]++
				if !ok {
					return "", errors.New("e")
				}
				return x.(string) + string(rune('0'+i)), nil
			}
		}
		got, err := Fallback(f(0, false), f(1, false), f(2, true), f(3, true))("v")
		if err != nil || got != "v2" || calls[0] != 1 || calls[1] != 1 || calls[2] != 1 || calls[3] != 0 {
			t.Fatalf("got %q %v calls %v", got, err, calls)
		}
	})
	t.Run("spec S14: a zero result is a success", func(t *testing.T) {
		ran := false
		got, err := Fallback(
			func(any) (int, error) { return 0, nil },
			func(any) (int, error) { ran = true; return 7, nil },
		)(1)
		if err != nil || got != 0 || ran {
			t.Fatalf("got %d %v ran %v", got, err, ran)
		}
	})
	t.Run("all fail: the last error comes out and every function ran once", func(t *testing.T) {
		last := errors.New("last")
		calls := 0
		_, err := Fallback(
			func(any) (int, error) { calls++; return 0, errors.New("first") },
			func(any) (int, error) { calls++; return 0, last },
		)(1)
		if err != last || calls != 2 {
			t.Fatalf("err %v calls %d", err, calls)
		}
	})
}
