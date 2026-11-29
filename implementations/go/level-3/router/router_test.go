package router

import (
	"errors"
	"fmt"
	"strings"
	"testing"
)

func TestExactMatch(t *testing.T) {
	t.Run("matches exact string", func(t *testing.T) {
		r := NewStringRouter[string]().
			Exact("/hello", func(input string, params Params) (string, error) {
				return "matched hello", nil
			})

		got, err := r.Handle("/hello")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "matched hello" {
			t.Errorf("got %q, want %q", got, "matched hello")
		}
	})

	t.Run("does not match different string", func(t *testing.T) {
		r := NewStringRouter[string]().
			Exact("/hello", func(input string, params Params) (string, error) {
				return "matched", nil
			})

		_, err := r.Handle("/world")
		if !errors.Is(err, ErrNoMatch) {
			t.Errorf("expected ErrNoMatch, got %v", err)
		}
	})
}

func TestPathPatterns(t *testing.T) {
	t.Run("extracts single param", func(t *testing.T) {
		r := NewStringRouter[string]().
			Path("/users/:id", func(input string, params Params) (string, error) {
				return fmt.Sprintf("user-%s", params["id"]), nil
			})

		got, err := r.Handle("/users/123")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "user-123" {
			t.Errorf("got %q, want %q", got, "user-123")
		}
	})

	t.Run("extracts multiple params", func(t *testing.T) {
		r := NewStringRouter[string]().
			Path("/users/:userId/posts/:postId", func(input string, params Params) (string, error) {
				return fmt.Sprintf("u=%s,p=%s", params["userId"], params["postId"]), nil
			})

		got, err := r.Handle("/users/42/posts/7")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "u=42,p=7" {
			t.Errorf("got %q, want %q", got, "u=42,p=7")
		}
	})

	t.Run("does not match wrong segment count", func(t *testing.T) {
		r := NewStringRouter[string]().
			Path("/users/:id", func(input string, params Params) (string, error) {
				return "matched", nil
			})

		_, err := r.Handle("/users/123/extra")
		if !errors.Is(err, ErrNoMatch) {
			t.Errorf("expected ErrNoMatch, got %v", err)
		}
	})

	t.Run("literal segments must match exactly", func(t *testing.T) {
		r := NewStringRouter[string]().
			Path("/users/:id", func(input string, params Params) (string, error) {
				return "matched", nil
			})

		_, err := r.Handle("/posts/123")
		if !errors.Is(err, ErrNoMatch) {
			t.Errorf("expected ErrNoMatch, got %v", err)
		}
	})
}

func TestRegexPatterns(t *testing.T) {
	t.Run("matches regex with named groups", func(t *testing.T) {
		r := NewStringRouter[string]().
			Regex(`^/items/(?P<id>\d+)$`, func(input string, params Params) (string, error) {
				return fmt.Sprintf("item-%s", params["id"]), nil
			})

		got, err := r.Handle("/items/456")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "item-456" {
			t.Errorf("got %q, want %q", got, "item-456")
		}
	})

	t.Run("regex does not match non-matching input", func(t *testing.T) {
		r := NewStringRouter[string]().
			Regex(`^/items/(?P<id>\d+)$`, func(input string, params Params) (string, error) {
				return "matched", nil
			})

		_, err := r.Handle("/items/abc")
		if !errors.Is(err, ErrNoMatch) {
			t.Errorf("expected ErrNoMatch, got %v", err)
		}
	})

	t.Run("regex without named groups returns empty params", func(t *testing.T) {
		r := NewStringRouter[string]().
			Regex(`^/health$`, func(input string, params Params) (string, error) {
				return "ok", nil
			})

		got, err := r.Handle("/health")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "ok" {
			t.Errorf("got %q, want %q", got, "ok")
		}
	})
}

func TestPredicateMatch(t *testing.T) {
	t.Run("matches when predicate returns true", func(t *testing.T) {
		r := NewStringRouter[string]().
			Predicate("starts-with-api", func(input string) bool {
				return strings.HasPrefix(input, "/api")
			}, func(input string, params Params) (string, error) {
				return "api-handler", nil
			})

		got, err := r.Handle("/api/something")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "api-handler" {
			t.Errorf("got %q, want %q", got, "api-handler")
		}
	})

	t.Run("does not match when predicate returns false", func(t *testing.T) {
		r := NewStringRouter[string]().
			Predicate("starts-with-api", func(input string) bool {
				return strings.HasPrefix(input, "/api")
			}, func(input string, params Params) (string, error) {
				return "api-handler", nil
			})

		_, err := r.Handle("/web/page")
		if !errors.Is(err, ErrNoMatch) {
			t.Errorf("expected ErrNoMatch, got %v", err)
		}
	})
}

func TestFirstMatchWins(t *testing.T) {
	t.Run("first matching route wins", func(t *testing.T) {
		r := NewStringRouter[string]().
			Exact("/test", func(input string, params Params) (string, error) {
				return "first", nil
			}).
			Exact("/test", func(input string, params Params) (string, error) {
				return "second", nil
			})

		got, err := r.Handle("/test")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "first" {
			t.Errorf("got %q, want %q — first match should win", got, "first")
		}
	})

	t.Run("order matters across route types", func(t *testing.T) {
		r := NewStringRouter[string]().
			Path("/users/:id", func(input string, params Params) (string, error) {
				return "path", nil
			}).
			Exact("/users/admin", func(input string, params Params) (string, error) {
				return "exact", nil
			})

		got, err := r.Handle("/users/admin")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		// Path pattern was registered first, so it wins
		if got != "path" {
			t.Errorf("got %q, want %q", got, "path")
		}
	})
}

func TestFallback(t *testing.T) {
	t.Run("fallback handles unmatched input", func(t *testing.T) {
		r := NewStringRouter[string]().
			Exact("/hello", func(input string, params Params) (string, error) {
				return "hello", nil
			}).
			Fallback(func(input string, params Params) (string, error) {
				return "not found", nil
			})

		got, err := r.Handle("/missing")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "not found" {
			t.Errorf("got %q, want %q", got, "not found")
		}
	})

	t.Run("no fallback and no match returns error", func(t *testing.T) {
		r := NewStringRouter[string]().
			Exact("/hello", func(input string, params Params) (string, error) {
				return "hello", nil
			})

		_, err := r.Handle("/missing")
		if !errors.Is(err, ErrNoMatch) {
			t.Errorf("expected ErrNoMatch, got %v", err)
		}
	})
}

func TestMatch(t *testing.T) {
	t.Run("Match returns route info without executing", func(t *testing.T) {
		handlerCalled := false
		r := NewStringRouter[string]().
			Path("/users/:id", func(input string, params Params) (string, error) {
				handlerCalled = true
				return "executed", nil
			})

		m, ok := r.Match("/users/42")
		if !ok {
			t.Fatal("expected match")
		}
		if handlerCalled {
			t.Error("handler should not be called by Match")
		}
		if m.Params["id"] != "42" {
			t.Errorf("params[id] = %q, want %q", m.Params["id"], "42")
		}
		if m.Pattern != "/users/:id" {
			t.Errorf("pattern = %q, want %q", m.Pattern, "/users/:id")
		}
	})

	t.Run("Match returns false on no match", func(t *testing.T) {
		r := NewStringRouter[string]().
			Exact("/hello", func(input string, params Params) (string, error) {
				return "hello", nil
			})

		_, ok := r.Match("/missing")
		if ok {
			t.Error("expected no match")
		}
	})
}

func TestNestedRouter(t *testing.T) {
	t.Run("sub-router matches at prefix", func(t *testing.T) {
		apiRouter := NewStringRouter[string]().
			Path("/:resource", func(input string, params Params) (string, error) {
				return fmt.Sprintf("api-%s", params["resource"]), nil
			})

		r := NewStringRouter[string]().
			Mount("/api", apiRouter)

		got, err := r.Handle("/api/users")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "api-users" {
			t.Errorf("got %q, want %q", got, "api-users")
		}
	})

	t.Run("sub-router with deeper paths", func(t *testing.T) {
		usersRouter := NewStringRouter[string]().
			Path("/:id", func(input string, params Params) (string, error) {
				return fmt.Sprintf("user-%s", params["id"]), nil
			}).
			Exact("/", func(input string, params Params) (string, error) {
				return "users-list", nil
			})

		r := NewStringRouter[string]().
			Mount("/users", usersRouter)

		got, err := r.Handle("/users/42")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "user-42" {
			t.Errorf("got %q, want %q", got, "user-42")
		}
	})

	t.Run("sub-router fallback", func(t *testing.T) {
		apiRouter := NewStringRouter[string]().
			Exact("/health", func(input string, params Params) (string, error) {
				return "healthy", nil
			}).
			Fallback(func(input string, params Params) (string, error) {
				return "api-not-found", nil
			})

		r := NewStringRouter[string]().
			Mount("/api", apiRouter)

		got, err := r.Handle("/api/unknown")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "api-not-found" {
			t.Errorf("got %q, want %q", got, "api-not-found")
		}
	})

	t.Run("Match includes prefix in pattern for sub-router", func(t *testing.T) {
		sub := NewStringRouter[string]().
			Path("/:id", func(input string, params Params) (string, error) {
				return "", nil
			})

		r := NewStringRouter[string]().
			Mount("/items", sub)

		m, ok := r.Match("/items/99")
		if !ok {
			t.Fatal("expected match")
		}
		if m.Params["id"] != "99" {
			t.Errorf("params[id] = %q, want %q", m.Params["id"], "99")
		}
		if m.Pattern != "/items/:id" {
			t.Errorf("pattern = %q, want %q", m.Pattern, "/items/:id")
		}
	})
}

func TestImmutability(t *testing.T) {
	t.Run("route registration returns new router", func(t *testing.T) {
		r1 := NewStringRouter[string]().
			Exact("/a", func(input string, params Params) (string, error) {
				return "a", nil
			})

		r2 := r1.Exact("/b", func(input string, params Params) (string, error) {
			return "b", nil
		})

		// r1 should not have route /b
		_, err := r1.Handle("/b")
		if !errors.Is(err, ErrNoMatch) {
			t.Error("r1 should not match /b")
		}

		// r2 should have both
		got, err := r2.Handle("/a")
		if err != nil {
			t.Fatalf("r2 unexpected error for /a: %v", err)
		}
		if got != "a" {
			t.Errorf("r2 got %q for /a, want %q", got, "a")
		}

		got, err = r2.Handle("/b")
		if err != nil {
			t.Fatalf("r2 unexpected error for /b: %v", err)
		}
		if got != "b" {
			t.Errorf("r2 got %q for /b, want %q", got, "b")
		}
	})
}

func TestHandlerError(t *testing.T) {
	t.Run("handler error propagates", func(t *testing.T) {
		r := NewStringRouter[string]().
			Exact("/fail", func(input string, params Params) (string, error) {
				return "", errors.New("handler failed")
			})

		_, err := r.Handle("/fail")
		if err == nil {
			t.Fatal("expected error")
		}
		if err.Error() != "handler failed" {
			t.Errorf("error = %q, want %q", err.Error(), "handler failed")
		}
	})
}

func TestCustomInputType(t *testing.T) {
	type Request struct {
		Method string
		Path   string
	}

	t.Run("works with custom input types", func(t *testing.T) {
		r := New[Request, string](func(req Request) string {
			return req.Path
		}).
			Path("/users/:id", func(input Request, params Params) (string, error) {
				return fmt.Sprintf("%s user %s", input.Method, params["id"]), nil
			})

		got, err := r.Handle(Request{Method: "GET", Path: "/users/42"})
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "GET user 42" {
			t.Errorf("got %q, want %q", got, "GET user 42")
		}
	})
}

func TestMixedRouteTypes(t *testing.T) {
	t.Run("exact, path, regex, and predicate together", func(t *testing.T) {
		r := NewStringRouter[string]().
			Exact("/health", func(input string, params Params) (string, error) {
				return "exact-health", nil
			}).
			Path("/users/:id", func(input string, params Params) (string, error) {
				return fmt.Sprintf("path-user-%s", params["id"]), nil
			}).
			Regex(`^/files/(?P<name>.+)\.txt$`, func(input string, params Params) (string, error) {
				return fmt.Sprintf("regex-file-%s", params["name"]), nil
			}).
			Predicate("admin", func(input string) bool {
				return strings.Contains(input, "admin")
			}, func(input string, params Params) (string, error) {
				return "predicate-admin", nil
			}).
			Fallback(func(input string, params Params) (string, error) {
				return "fallback", nil
			})

		tests := []struct {
			input string
			want  string
		}{
			{"/health", "exact-health"},
			{"/users/55", "path-user-55"},
			{"/files/report.txt", "regex-file-report"},
			{"/secret/admin/panel", "predicate-admin"},
			{"/unknown", "fallback"},
		}

		for _, tt := range tests {
			t.Run(tt.input, func(t *testing.T) {
				got, err := r.Handle(tt.input)
				if err != nil {
					t.Fatalf("unexpected error: %v", err)
				}
				if got != tt.want {
					t.Errorf("got %q, want %q", got, tt.want)
				}
			})
		}
	})
}

func TestEmptyRouter(t *testing.T) {
	t.Run("empty router with no routes returns ErrNoMatch", func(t *testing.T) {
		r := NewStringRouter[string]()
		_, err := r.Handle("/anything")
		if !errors.Is(err, ErrNoMatch) {
			t.Errorf("expected ErrNoMatch, got %v", err)
		}
	})
}

func TestPathEdgeCases(t *testing.T) {
	t.Run("root path matches", func(t *testing.T) {
		r := NewStringRouter[string]().
			Exact("/", func(input string, params Params) (string, error) {
				return "root", nil
			})

		got, err := r.Handle("/")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "root" {
			t.Errorf("got %q, want %q", got, "root")
		}
	})

	t.Run("trailing slash handled by exact match", func(t *testing.T) {
		r := NewStringRouter[string]().
			Exact("/users/", func(input string, params Params) (string, error) {
				return "with-slash", nil
			}).
			Exact("/users", func(input string, params Params) (string, error) {
				return "no-slash", nil
			})

		got, err := r.Handle("/users/")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if got != "with-slash" {
			t.Errorf("got %q, want %q", got, "with-slash")
		}
	})
}

// Found while writing the router's rules (29 Nov 2026, BUGS rows 219-226).
func TestFixed29Nov2026(t *testing.T) {
	str := func(s string) HandlerFunc[string, string] {
		return func(string, Params) (string, error) { return s, nil }
	}
	t.Run("a path is matched exactly, as in Python and TypeScript", func(t *testing.T) {
		r := NewStringRouter[string]().Path("/users/:id", str("user"))
		for _, in := range []string{"/users/42/", "users/42", "/users//42"} {
			if _, err := r.Handle(in); !errors.Is(err, ErrNoMatch) {
				t.Errorf("%q should not fit /users/:id", in)
			}
		}
		m, _ := NewStringRouter[string]().Path("/files/:name.json", str("f")).Match("/files/a.json")
		if m.Params["name"] != "a" {
			t.Errorf("expected name a, got %v", m.Params)
		}
	})
	t.Run("unnamed regex groups are given as _<position>", func(t *testing.T) {
		m, ok := NewStringRouter[string]().Regex(`^/u/(?P<id>\d+)/(\w+)(/z)?$`, str("u")).Match("/u/7/x")
		if !ok || len(m.Params) != 2 || m.Params["id"] != "7" || m.Params["_1"] != "x" {
			t.Errorf("got %v", m.Params)
		}
	})
	t.Run("Match gives the fallback when nothing fits", func(t *testing.T) {
		m, ok := NewStringRouter[string]().Fallback(str("404")).Match("/x")
		if !ok || m.Handler == nil {
			t.Error("expected the fallback")
		}
	})
	t.Run("a handler or predicate that panics does not take the caller down", func(t *testing.T) {
		r := NewStringRouter[string]().
			Predicate("bad", func(string) bool { panic("p") }, str("never")).
			Exact("/boom", func(string, Params) (string, error) { panic("h") })
		if _, err := r.Handle("/boom"); !errors.Is(err, ErrPanicked) {
			t.Errorf("expected ErrPanicked, got %v", err)
		}
	})
	t.Run("a parameter check that fails passes to the next route", func(t *testing.T) {
		digits := func(v string) bool { return strings.Trim(v, "0123456789") == "" }
		r := NewStringRouter[string]().
			PathWith("/users/:id", str("by id"), map[string]func(string) bool{"id": digits}).
			Path("/users/:name", str("by name"))
		a, _ := r.Handle("/users/42")
		b, _ := r.Handle("/users/me")
		if a != "by id" || b != "by name" {
			t.Errorf("got %q, %q", a, b)
		}
	})
}

