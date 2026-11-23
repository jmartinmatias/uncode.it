package trycatch

import (
	"errors"
	"testing"
)

func TestTryCatch(t *testing.T) {
	t.Run("S1: successful execution passes through", func(t *testing.T) {
		fn := TryCatch(
			func(x int) (int, error) { return x * 2, nil },
			func(e error, x int) int { return 0 },
		)
		got := fn(5)
		if got != 10 {
			t.Errorf("got %d, want 10", got)
		}
	})

	t.Run("S2: error triggers handler", func(t *testing.T) {
		fn := TryCatch(
			func(x int) (int, error) { return 0, errors.New("boom") },
			func(e error, x int) int { return -1 },
		)
		got := fn(5)
		if got != -1 {
			t.Errorf("got %d, want -1", got)
		}
	})

	t.Run("S3: handler receives original input", func(t *testing.T) {
		fn := TryCatch(
			func(x int) (int, error) { return 0, errors.New("fail") },
			func(e error, x int) int { return x + 100 },
		)
		got := fn(5)
		if got != 105 {
			t.Errorf("got %d, want 105", got)
		}
	})

	t.Run("S4: handler receives the error message", func(t *testing.T) {
		fn := TryCatch(
			func(x string) (string, error) { return "", errors.New("specific") },
			func(e error, x string) string { return e.Error() },
		)
		got := fn("input")
		if got != "specific" {
			t.Errorf("got %q, want specific", got)
		}
	})

	t.Run("S11: null/undefined return not an error", func(t *testing.T) {
		fn := TryCatch(
			func(x int) (*int, error) { return nil, nil },
			func(e error, x int) *int { v := -1; return &v },
		)
		got := fn(1)
		if got != nil {
			t.Errorf("got %v, want nil", got)
		}
	})
}

func TestTryCatchPanic(t *testing.T) {
	t.Run("S1 panic: successful execution passes through", func(t *testing.T) {
		result := TryCatchPanic(
			func() int { return 10 },
			func(r any) int { return 0 },
		)
		if result != 10 {
			t.Errorf("got %d, want 10", result)
		}
	})

	t.Run("S2 panic: panic triggers handler", func(t *testing.T) {
		result := TryCatchPanic(
			func() int { panic("boom") },
			func(r any) int { return -1 },
		)
		if result != -1 {
			t.Errorf("got %d, want -1", result)
		}
	})
}

func TestTryCatchAny(t *testing.T) {
	t.Run("S1: successful execution passes through", func(t *testing.T) {
		fn := TryCatchAny(
			func(x int) int { return x * 2 },
			func(r any, x int) int { return 0 },
		)
		got := fn(5)
		if got != 10 {
			t.Errorf("got %d, want 10", got)
		}
	})

	t.Run("S2: panic triggers handler with -1", func(t *testing.T) {
		fn := TryCatchAny(
			func(x int) int { panic("boom") },
			func(r any, x int) int { return -1 },
		)
		got := fn(5)
		if got != -1 {
			t.Errorf("got %d, want -1", got)
		}
	})

	t.Run("S3: handler receives original input", func(t *testing.T) {
		fn := TryCatchAny(
			func(x int) int { panic("fail") },
			func(r any, x int) int { return x + 100 },
		)
		got := fn(5)
		if got != 105 {
			t.Errorf("got %d, want 105", got)
		}
	})

	t.Run("S4: handler receives panic value (error message)", func(t *testing.T) {
		fn := TryCatchAny(
			func(x string) string { panic(errors.New("specific")) },
			func(r any, x string) string {
				if err, ok := r.(error); ok {
					return err.Error()
				}
				return r.(string)
			},
		)
		got := fn("input")
		if got != "specific" {
			t.Errorf("got %q, want specific", got)
		}
	})

	t.Run("S5: handler that also panics propagates", func(t *testing.T) {
		fn := TryCatchAny(
			func(x int) int { panic("A") },
			func(r any, x int) int { panic("B") },
		)
		defer func() {
			r := recover()
			if r != "B" {
				t.Errorf("expected panic B, got %v", r)
			}
		}()
		fn(1)
	})

	t.Run("S10: non-error panic values (string)", func(t *testing.T) {
		fn := TryCatchAny(
			func(x int) any { panic("string error") },
			func(r any, x int) any { return r },
		)
		got := fn(1)
		if got != "string error" {
			t.Errorf("got %v, want 'string error'", got)
		}
	})

	t.Run("S10: non-error panic values (struct)", func(t *testing.T) {
		type codeErr struct{ Code int }
		fn := TryCatchAny(
			func(x int) int { panic(codeErr{404}) },
			func(r any, x int) int { return r.(codeErr).Code },
		)
		got := fn(1)
		if got != 404 {
			t.Errorf("got %d, want 404", got)
		}
	})
}

// Spec S12 and S13: the rules proved in Lean (23 Nov 2026). S14 is about promises and does not apply in Go.
func TestProvedRules(t *testing.T) {
	t.Run("spec S12: the handler runs once on failure and never on success", func(t *testing.T) {
		handled := 0
		guarded := TryCatch(func(x int) (int, error) {
			if x < 0 {
				return 0, errors.New("neg")
			}
			return x, nil
		}, func(error, int) int { handled++; return -1 })
		if guarded(-5) != -1 || handled != 1 || guarded(5) != 5 || handled != 1 {
			t.Fatalf("handled %d", handled)
		}
	})
	t.Run("spec S13: a handler that passes the error on changes nothing", func(t *testing.T) {
		boom := errors.New("boom")
		guarded := TryCatchErr(func(int) (int, error) { return 0, boom }, func(e error, _ int) (int, error) { return 0, e })
		if _, err := guarded(1); err != boom {
			t.Fatalf("err %v", err)
		}
	})
	t.Run("a handler that fails is what comes out", func(t *testing.T) {
		worse := errors.New("handler failed")
		guarded := TryCatchErr(func(int) (int, error) { return 0, errors.New("first") }, func(error, int) (int, error) { return 0, worse })
		if _, err := guarded(1); err != worse {
			t.Fatalf("err %v", err)
		}
	})
}
