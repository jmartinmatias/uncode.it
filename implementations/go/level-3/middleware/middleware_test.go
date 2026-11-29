package middleware

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"testing"
)

func TestBasicMiddleware(t *testing.T) {
	t.Run("handler runs without middleware", func(t *testing.T) {
		chain := New[int, int](func(ctx context.Context, input int) (int, error) {
			return input * 2, nil
		})
		got, err := chain.Run(5)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != 10 {
			t.Errorf("got %d, want 10", got)
		}
	})
}

func TestMiddlewareOrdering(t *testing.T) {
	t.Run("middleware execute in onion order", func(t *testing.T) {
		var order []string

		chain := New[string, string](func(ctx context.Context, input string) (string, error) {
			order = append(order, "handler")
			return input, nil
		})

		chain = chain.Use(func(ctx context.Context, input string, next Handler[string, string]) (string, error) {
			order = append(order, "mw1-before")
			out, err := next(ctx, input)
			order = append(order, "mw1-after")
			return out, err
		})

		chain = chain.Use(func(ctx context.Context, input string, next Handler[string, string]) (string, error) {
			order = append(order, "mw2-before")
			out, err := next(ctx, input)
			order = append(order, "mw2-after")
			return out, err
		})

		_, err := chain.Run("test")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}

		want := "mw1-before,mw2-before,handler,mw2-after,mw1-after"
		got := strings.Join(order, ",")
		if got != want {
			t.Errorf("order = %q, want %q", got, want)
		}
	})
}

func TestInputModification(t *testing.T) {
	t.Run("middleware can modify input before next", func(t *testing.T) {
		chain := New[int, int](func(ctx context.Context, input int) (int, error) {
			return input, nil
		})

		chain = chain.Use(func(ctx context.Context, input int, next Handler[int, int]) (int, error) {
			return next(ctx, input+10)
		})

		got, err := chain.Run(5)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != 15 {
			t.Errorf("got %d, want 15", got)
		}
	})
}

func TestOutputModification(t *testing.T) {
	t.Run("middleware can modify output after next", func(t *testing.T) {
		chain := New[int, int](func(ctx context.Context, input int) (int, error) {
			return input, nil
		})

		chain = chain.Use(func(ctx context.Context, input int, next Handler[int, int]) (int, error) {
			out, err := next(ctx, input)
			if err != nil {
				return out, err
			}
			return out * 3, nil
		})

		got, err := chain.Run(5)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != 15 {
			t.Errorf("got %d, want 15", got)
		}
	})
}

func TestShortCircuit(t *testing.T) {
	t.Run("middleware can short-circuit by not calling next", func(t *testing.T) {
		handlerCalled := false

		chain := New[int, int](func(ctx context.Context, input int) (int, error) {
			handlerCalled = true
			return input, nil
		})

		chain = chain.Use(func(ctx context.Context, input int, next Handler[int, int]) (int, error) {
			if input < 0 {
				return 0, errors.New("rejected: negative input")
			}
			return next(ctx, input)
		})

		_, err := chain.Run(-1)
		if err == nil {
			t.Fatal("expected error")
		}
		if handlerCalled {
			t.Error("handler should not be called on short-circuit")
		}
	})

	t.Run("short-circuit returns value without error", func(t *testing.T) {
		chain := New[int, int](func(ctx context.Context, input int) (int, error) {
			return input * 2, nil
		})

		chain = chain.Use(func(ctx context.Context, input int, next Handler[int, int]) (int, error) {
			if input == 0 {
				return 42, nil // short-circuit with a value, no error
			}
			return next(ctx, input)
		})

		got, err := chain.Run(0)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != 42 {
			t.Errorf("got %d, want 42", got)
		}
	})
}

func TestErrorPropagation(t *testing.T) {
	t.Run("handler error propagates through middleware", func(t *testing.T) {
		chain := New[int, int](func(ctx context.Context, input int) (int, error) {
			return 0, errors.New("handler error")
		})

		chain = chain.Use(func(ctx context.Context, input int, next Handler[int, int]) (int, error) {
			return next(ctx, input)
		})

		_, err := chain.Run(5)
		if err == nil {
			t.Fatal("expected error")
		}
		if err.Error() != "handler error" {
			t.Errorf("error = %q, want %q", err.Error(), "handler error")
		}
	})

	t.Run("middleware error stops chain", func(t *testing.T) {
		innerCalled := false

		chain := New[int, int](func(ctx context.Context, input int) (int, error) {
			innerCalled = true
			return input, nil
		})

		// Outer middleware (mw1, first Use = outermost) — errors without calling next
		chain = chain.Use(func(ctx context.Context, input int, next Handler[int, int]) (int, error) {
			return 0, errors.New("mw1 error")
		})

		// Inner middleware (mw2) — should not be reached
		chain = chain.Use(func(ctx context.Context, input int, next Handler[int, int]) (int, error) {
			innerCalled = true
			return next(ctx, input)
		})

		_, err := chain.Run(5)
		if err == nil {
			t.Fatal("expected error")
		}
		if innerCalled {
			t.Error("inner middleware/handler should not be called")
		}
	})
}

func TestCompose(t *testing.T) {
	t.Run("compose merges middleware chains", func(t *testing.T) {
		var order []string

		chain1 := New[string, string](func(ctx context.Context, input string) (string, error) {
			return "ignored", nil
		}).Use(func(ctx context.Context, input string, next Handler[string, string]) (string, error) {
			order = append(order, "c1-mw")
			return next(ctx, input)
		})

		chain2 := New[string, string](func(ctx context.Context, input string) (string, error) {
			order = append(order, "handler")
			return input + "-done", nil
		}).Use(func(ctx context.Context, input string, next Handler[string, string]) (string, error) {
			order = append(order, "c2-mw")
			return next(ctx, input)
		})

		composed := Compose(chain1, chain2)
		got, err := composed.Run("hello")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}

		wantOrder := "c1-mw,c2-mw,handler"
		gotOrder := strings.Join(order, ",")
		if gotOrder != wantOrder {
			t.Errorf("order = %q, want %q", gotOrder, wantOrder)
		}
		if got != "hello-done" {
			t.Errorf("got %q, want %q", got, "hello-done")
		}
	})

	t.Run("compose with empty chains", func(t *testing.T) {
		result := Compose[string, string]()
		if result == nil {
			t.Fatal("compose with no chains should return non-nil chain")
		}
	})
}

func TestImmutability(t *testing.T) {
	t.Run("use returns new chain without modifying original", func(t *testing.T) {
		original := New[int, int](func(ctx context.Context, input int) (int, error) {
			return input, nil
		})

		withMW := original.Use(func(ctx context.Context, input int, next Handler[int, int]) (int, error) {
			return next(ctx, input+100)
		})

		// Original should not be affected
		got1, _ := original.Run(5)
		got2, _ := withMW.Run(5)

		if got1 != 5 {
			t.Errorf("original chain: got %d, want 5", got1)
		}
		if got2 != 105 {
			t.Errorf("modified chain: got %d, want 105", got2)
		}
	})
}

func TestContextPropagation(t *testing.T) {
	t.Run("context flows through the chain", func(t *testing.T) {
		type ctxKey string

		chain := New[string, string](func(ctx context.Context, input string) (string, error) {
			val, ok := ctx.Value(ctxKey("user")).(string)
			if !ok {
				return "", errors.New("no user in context")
			}
			return fmt.Sprintf("hello %s", val), nil
		})

		chain = chain.Use(func(ctx context.Context, input string, next Handler[string, string]) (string, error) {
			newCtx := context.WithValue(ctx, ctxKey("user"), "alice")
			return next(newCtx, input)
		})

		got, err := chain.Run("request")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "hello alice" {
			t.Errorf("got %q, want %q", got, "hello alice")
		}
	})

	t.Run("RunWithContext passes external context", func(t *testing.T) {
		type ctxKey string

		chain := New[string, string](func(ctx context.Context, input string) (string, error) {
			val, _ := ctx.Value(ctxKey("token")).(string)
			return val, nil
		})

		ctx := context.WithValue(context.Background(), ctxKey("token"), "abc123")
		got, err := chain.RunWithContext(ctx, "request")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "abc123" {
			t.Errorf("got %q, want %q", got, "abc123")
		}
	})
}

func TestMultipleMiddlewareInputOutput(t *testing.T) {
	t.Run("multiple middleware each modify input and output", func(t *testing.T) {
		chain := New[int, int](func(ctx context.Context, input int) (int, error) {
			return input, nil
		})

		// mw1 (outermost): add 1 to input, multiply output by 10
		chain = chain.Use(func(ctx context.Context, input int, next Handler[int, int]) (int, error) {
			out, err := next(ctx, input+1)
			return out * 10, err
		})

		// mw2 (inner): multiply input by 2, add 100 to output
		chain = chain.Use(func(ctx context.Context, input int, next Handler[int, int]) (int, error) {
			out, err := next(ctx, input*2)
			return out + 100, err
		})

		// input=5 -> mw1 adds 1 -> 6 -> mw2 multiplies by 2 -> 12 -> handler returns 12
		// output: handler returns 12 -> mw2 adds 100 -> 112 -> mw1 multiplies by 10 -> 1120
		got, err := chain.Run(5)
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != 1120 {
			t.Errorf("got %d, want 1120", got)
		}
	})
}

func TestDifferentInputOutputTypes(t *testing.T) {
	t.Run("chain with different input and output types", func(t *testing.T) {
		chain := New[string, int](func(ctx context.Context, input string) (int, error) {
			return len(input), nil
		})

		chain = chain.Use(func(ctx context.Context, input string, next Handler[string, int]) (int, error) {
			out, err := next(ctx, input+"!")
			return out * 2, err
		})

		got, err := chain.Run("hello")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		// "hello" + "!" = "hello!" (len 6), * 2 = 12
		if got != 12 {
			t.Errorf("got %d, want 12", got)
		}
	})
}

// Until 29 Nov 2026 a layer that panicked took the panic up to the caller of Run, instead of
// stopping the chain with an error (SPEC: "If middleware throws, chain stops, error captured").
func TestALayerThatPanicsStopsTheChainWithAnError(t *testing.T) {
	inner := false
	c := New(func(ctx context.Context, n int) (int, error) { inner = true; return n, nil }).
		Use(func(ctx context.Context, n int, next Handler[int, int]) (int, error) { panic("boom") })
	v, err := c.Run(1)
	if !errors.Is(err, ErrPanicked) || v != 0 || inner {
		t.Fatalf("got %v, %v, inner ran: %v", v, err, inner)
	}
	h := New(func(ctx context.Context, n int) (int, error) { panic("in the handler") })
	if _, err := h.Run(1); !errors.Is(err, ErrPanicked) {
		t.Fatalf("a panicking handler: %v", err)
	}
}
