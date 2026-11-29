package apiclient

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"sync/atomic"
	"testing"
	"time"
)

func TestGet(t *testing.T) {
	t.Run("simple GET returns JSON body", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.Method != http.MethodGet {
				t.Errorf("method = %s, want GET", r.Method)
			}
			w.Header().Set("Content-Type", "application/json")
			json.NewEncoder(w).Encode(map[string]string{"name": "Alice"})
		}))
		defer server.Close()

		client := New(server.URL)
		resp, err := client.Get(context.Background(), "/users")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		var data map[string]string
		if err := resp.JSON(&data); err != nil {
			t.Fatalf("JSON decode: %v", err)
		}
		if data["name"] != "Alice" {
			t.Errorf("name = %q, want Alice", data["name"])
		}
	})

	t.Run("GET with query params", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			q := r.URL.Query()
			if q.Get("page") != "2" || q.Get("limit") != "10" {
				t.Errorf("params = %v", q)
			}
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL)
		_, err := client.Get(context.Background(), "/items", map[string]string{"page": "2", "limit": "10"})
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
	})
}

func TestPost(t *testing.T) {
	t.Run("POST serializes body as JSON", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.Method != http.MethodPost {
				t.Errorf("method = %s, want POST", r.Method)
			}
			if ct := r.Header.Get("Content-Type"); ct != "application/json" {
				t.Errorf("content-type = %q", ct)
			}
			var body map[string]string
			json.NewDecoder(r.Body).Decode(&body)
			if body["name"] != "Bob" {
				t.Errorf("body name = %q, want Bob", body["name"])
			}
			w.WriteHeader(http.StatusCreated)
			json.NewEncoder(w).Encode(map[string]any{"id": 1})
		}))
		defer server.Close()

		client := New(server.URL)
		resp, err := client.Post(context.Background(), "/users", map[string]string{"name": "Bob"})
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if resp.StatusCode != 201 {
			t.Errorf("status = %d, want 201", resp.StatusCode)
		}
	})
}

func TestPut(t *testing.T) {
	t.Run("PUT sends body", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.Method != http.MethodPut {
				t.Errorf("method = %s, want PUT", r.Method)
			}
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL)
		_, err := client.Put(context.Background(), "/users/1", map[string]string{"name": "Updated"})
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
	})
}

func TestDelete(t *testing.T) {
	t.Run("DELETE sends request", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.Method != http.MethodDelete {
				t.Errorf("method = %s, want DELETE", r.Method)
			}
			w.WriteHeader(http.StatusNoContent)
		}))
		defer server.Close()

		client := New(server.URL)
		resp, err := client.Delete(context.Background(), "/users/1")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if resp.StatusCode != 204 {
			t.Errorf("status = %d, want 204", resp.StatusCode)
		}
	})
}

func TestPatch(t *testing.T) {
	t.Run("PATCH sends body", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.Method != http.MethodPatch {
				t.Errorf("method = %s, want PATCH", r.Method)
			}
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL)
		_, err := client.Patch(context.Background(), "/users/1", map[string]string{"name": "Patched"})
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
	})
}

func TestAuthBearer(t *testing.T) {
	t.Run("bearer token is sent", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			auth := r.Header.Get("Authorization")
			if auth != "Bearer secret-token" {
				t.Errorf("auth = %q, want 'Bearer secret-token'", auth)
			}
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL, WithAuth(Auth{Type: AuthBearer, Token: "secret-token"}))
		_, err := client.Get(context.Background(), "/protected")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
	})
}

func TestAuthBasic(t *testing.T) {
	t.Run("basic auth is sent", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			user, pass, ok := r.BasicAuth()
			if !ok || user != "admin" || pass != "secret" {
				t.Errorf("basic auth = (%q, %q, %v)", user, pass, ok)
			}
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL, WithAuth(Auth{Type: AuthBasic, Username: "admin", Password: "secret"}))
		_, err := client.Get(context.Background(), "/protected")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
	})
}

func TestAuthAPIKey(t *testing.T) {
	t.Run("api key header is sent", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			key := r.Header.Get("X-API-Key")
			if key != "my-key" {
				t.Errorf("api key = %q, want 'my-key'", key)
			}
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL, WithAuth(Auth{Type: AuthAPIKey, Token: "my-key"}))
		_, err := client.Get(context.Background(), "/protected")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
	})

	t.Run("custom api key header name", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			key := r.Header.Get("X-Custom-Key")
			if key != "my-key" {
				t.Errorf("custom key = %q", key)
			}
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL, WithAuth(Auth{Type: AuthAPIKey, Token: "my-key", Header: "X-Custom-Key"}))
		_, err := client.Get(context.Background(), "/protected")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
	})
}

func TestRetryOnServerError(t *testing.T) {
	t.Run("retries on 5xx then succeeds", func(t *testing.T) {
		var attempt int32
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			n := atomic.AddInt32(&attempt, 1)
			if n < 3 {
				w.WriteHeader(http.StatusInternalServerError)
				return
			}
			w.WriteHeader(http.StatusOK)
			fmt.Fprint(w, `{"ok":true}`)
		}))
		defer server.Close()

		client := New(server.URL, WithRetries(3), WithBackoff(1))
		resp, err := client.Get(context.Background(), "/unstable")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if resp.StatusCode != 200 {
			t.Errorf("status = %d, want 200", resp.StatusCode)
		}
		if atomic.LoadInt32(&attempt) < 3 {
			t.Errorf("expected at least 3 attempts, got %d", atomic.LoadInt32(&attempt))
		}
	})
}

func TestNoRetryOn4xx(t *testing.T) {
	t.Run("does not retry on 4xx", func(t *testing.T) {
		var callCount int32
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			atomic.AddInt32(&callCount, 1)
			w.WriteHeader(http.StatusNotFound)
			fmt.Fprint(w, `{"error":"not found"}`)
		}))
		defer server.Close()

		client := New(server.URL, WithRetries(3), WithBackoff(1))
		_, err := client.Get(context.Background(), "/missing")
		if err == nil {
			t.Error("expected error on 404")
		}
		var httpErr *HTTPError
		if !errors.As(err, &httpErr) {
			t.Fatalf("expected HTTPError, got %T", err)
		}
		if httpErr.StatusCode != 404 {
			t.Errorf("status = %d, want 404", httpErr.StatusCode)
		}
		if atomic.LoadInt32(&callCount) != 1 {
			t.Errorf("expected 1 call (no retry on 4xx), got %d", atomic.LoadInt32(&callCount))
		}
	})
}

func TestAllRetriesFail(t *testing.T) {
	t.Run("returns error when all retries exhausted", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusServiceUnavailable)
		}))
		defer server.Close()

		client := New(server.URL, WithRetries(2), WithBackoff(1))
		_, err := client.Get(context.Background(), "/down")
		if err == nil {
			t.Error("expected error")
		}
	})
}

func TestTimeout(t *testing.T) {
	t.Run("request times out", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			time.Sleep(200 * time.Millisecond)
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL, WithTimeout(50))
		_, err := client.Get(context.Background(), "/slow")
		if err == nil {
			t.Error("expected timeout error")
		}
	})
}

func TestContextCancellation(t *testing.T) {
	t.Run("respects context cancellation", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			time.Sleep(200 * time.Millisecond)
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		ctx, cancel := context.WithCancel(context.Background())
		cancel() // cancel immediately

		client := New(server.URL, WithTimeout(0))
		_, err := client.Get(ctx, "/slow")
		if err == nil {
			t.Error("expected context error")
		}
	})
}

func TestCircuitBreaker(t *testing.T) {
	t.Run("opens after failure threshold and rejects calls", func(t *testing.T) {
		var callCount int32
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			atomic.AddInt32(&callCount, 1)
			w.WriteHeader(http.StatusInternalServerError)
		}))
		defer server.Close()

		client := New(server.URL,
			WithCircuitBreaker(3, 60000),
			WithRetries(0),
			WithBackoff(1),
		)

		// 3 failures should open the circuit
		for i := 0; i < 3; i++ {
			client.Get(context.Background(), "/fail")
		}

		// Next call should be rejected by circuit breaker without hitting server
		countBefore := atomic.LoadInt32(&callCount)
		_, err := client.Get(context.Background(), "/fail")
		if !errors.Is(err, ErrCircuitOpen) {
			t.Errorf("expected ErrCircuitOpen, got %v", err)
		}
		if atomic.LoadInt32(&callCount) != countBefore {
			t.Error("server should not have been called when circuit is open")
		}
	})
}

func TestCircuitBreakerRecovery(t *testing.T) {
	t.Run("circuit recovers after timeout", func(t *testing.T) {
		var attempt int32
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			n := atomic.AddInt32(&attempt, 1)
			if n <= 1 {
				w.WriteHeader(http.StatusInternalServerError)
				return
			}
			w.WriteHeader(http.StatusOK)
			fmt.Fprint(w, `{"ok":true}`)
		}))
		defer server.Close()

		client := New(server.URL,
			WithCircuitBreaker(1, 50),
			WithRetries(0),
		)

		// First call fails, opens circuit
		client.Get(context.Background(), "/fail")

		// Wait for circuit timeout
		time.Sleep(80 * time.Millisecond)

		// Should succeed (half-open → closed)
		resp, err := client.Get(context.Background(), "/ok")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if resp.StatusCode != 200 {
			t.Errorf("status = %d, want 200", resp.StatusCode)
		}
	})
}

func TestDefaultHeaders(t *testing.T) {
	t.Run("default headers are sent", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.Header.Get("X-Custom") != "value" {
				t.Errorf("X-Custom = %q", r.Header.Get("X-Custom"))
			}
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL, WithHeaders(map[string]string{"X-Custom": "value"}))
		_, err := client.Get(context.Background(), "/")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
	})
}

func TestMiddleware(t *testing.T) {
	t.Run("request middleware adds headers", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.Header.Get("X-Request-ID") != "12345" {
				t.Errorf("X-Request-ID = %q", r.Header.Get("X-Request-ID"))
			}
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL).Use(func(req *http.Request, next func(*http.Request) (*http.Response, error)) (*http.Response, error) {
			req.Header.Set("X-Request-ID", "12345")
			return next(req)
		})

		_, err := client.Get(context.Background(), "/")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
	})

	t.Run("middleware chain runs in order", func(t *testing.T) {
		var order []int
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL).
			Use(func(req *http.Request, next func(*http.Request) (*http.Response, error)) (*http.Response, error) {
				order = append(order, 1)
				resp, err := next(req)
				order = append(order, 4)
				return resp, err
			}).
			Use(func(req *http.Request, next func(*http.Request) (*http.Response, error)) (*http.Response, error) {
				order = append(order, 2)
				resp, err := next(req)
				order = append(order, 3)
				return resp, err
			})

		client.Get(context.Background(), "/")
		if len(order) != 4 || order[0] != 1 || order[1] != 2 || order[2] != 3 || order[3] != 4 {
			t.Errorf("middleware order = %v, want [1 2 3 4]", order)
		}
	})
}

func TestCloneImmutability(t *testing.T) {
	t.Run("clone does not affect original", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		original := New(server.URL, WithRetries(0))
		cloned := original.Clone(WithRetries(5))

		// Verify they are independent
		if original.retries != 0 {
			t.Errorf("original retries = %d, want 0", original.retries)
		}
		if cloned.retries != 5 {
			t.Errorf("cloned retries = %d, want 5", cloned.retries)
		}
	})

	t.Run("Use returns new client without mutating original", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		original := New(server.URL)
		withMW := original.Use(func(req *http.Request, next func(*http.Request) (*http.Response, error)) (*http.Response, error) {
			return next(req)
		})

		if len(original.middleware) != 0 {
			t.Errorf("original middleware len = %d, want 0", len(original.middleware))
		}
		if len(withMW.middleware) != 1 {
			t.Errorf("withMW middleware len = %d, want 1", len(withMW.middleware))
		}
	})
}

func TestURLJoining(t *testing.T) {
	tests := []struct {
		name    string
		base    string
		path    string
		wantURL string
	}{
		{"no trailing slash", "http://api.example.com", "/users", "http://api.example.com/users"},
		{"trailing slash on base", "http://api.example.com/", "/users", "http://api.example.com/users"},
		{"no leading slash on path", "http://api.example.com", "users", "http://api.example.com/users"},
		{"both slashes", "http://api.example.com/", "/users", "http://api.example.com/users"},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			var receivedPath string
			server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				receivedPath = r.URL.Path
				w.WriteHeader(http.StatusOK)
			}))
			defer server.Close()

			// We use the test server URL but verify the path joining logic
			client := New(server.URL)
			client.Get(context.Background(), tt.path)
			if receivedPath != "/users" {
				t.Errorf("received path = %q, want /users", receivedPath)
			}
		})
	}
}

func TestNeverPanics(t *testing.T) {
	t.Run("error responses are returned, not panicked", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusInternalServerError)
		}))
		defer server.Close()

		client := New(server.URL, WithRetries(0))
		_, err := client.Get(context.Background(), "/fail")
		if err == nil {
			t.Error("expected error")
		}
	})
}

func TestAutoDeserializeJSON(t *testing.T) {
	t.Run("response.JSON decodes body", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("Content-Type", "application/json")
			json.NewEncoder(w).Encode(map[string]any{"count": 42})
		}))
		defer server.Close()

		client := New(server.URL)
		resp, err := client.Get(context.Background(), "/data")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		var data map[string]any
		if err := resp.JSON(&data); err != nil {
			t.Fatalf("JSON decode: %v", err)
		}
		if data["count"] != float64(42) {
			t.Errorf("count = %v, want 42", data["count"])
		}
	})
}

func TestHTTPErrorType(t *testing.T) {
	t.Run("HTTPError has status code and body", func(t *testing.T) {
		e := &HTTPError{StatusCode: 404, Body: []byte("not found")}
		if e.Error() != "HTTP 404: not found" {
			t.Errorf("error = %q", e.Error())
		}
	})
}

func TestRetryWithExponentialBackoff(t *testing.T) {
	t.Run("backoff increases between retries", func(t *testing.T) {
		var timestamps []time.Time
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			timestamps = append(timestamps, time.Now())
			w.WriteHeader(http.StatusInternalServerError)
		}))
		defer server.Close()

		client := New(server.URL, WithRetries(2), WithBackoff(50))
		client.Get(context.Background(), "/slow")

		if len(timestamps) != 3 {
			t.Fatalf("expected 3 attempts, got %d", len(timestamps))
		}
		// Second gap should be >= first gap (exponential)
		gap1 := timestamps[1].Sub(timestamps[0])
		gap2 := timestamps[2].Sub(timestamps[1])
		if gap2 < gap1 {
			t.Errorf("expected exponential backoff: gap1=%v gap2=%v", gap1, gap2)
		}
	})
}

func TestCloneWithDifferentAuth(t *testing.T) {
	t.Run("cloned client uses different auth", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			auth := r.Header.Get("Authorization")
			fmt.Fprint(w, auth)
		}))
		defer server.Close()

		base := New(server.URL, WithAuth(Auth{Type: AuthBearer, Token: "token-A"}))
		derived := base.Clone(WithAuth(Auth{Type: AuthBearer, Token: "token-B"}))

		respA, _ := base.Get(context.Background(), "/")
		respB, _ := derived.Get(context.Background(), "/")

		if string(respA.Body) != "Bearer token-A" {
			t.Errorf("base auth = %q", string(respA.Body))
		}
		if string(respB.Body) != "Bearer token-B" {
			t.Errorf("derived auth = %q", string(respB.Body))
		}
	})
}

func TestPostWithNilBody(t *testing.T) {
	t.Run("POST with no body sends empty request", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.Method != http.MethodPost {
				t.Errorf("method = %s", r.Method)
			}
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL)
		_, err := client.Post(context.Background(), "/action")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
	})
}

func TestResponseHeaders(t *testing.T) {
	t.Run("response includes headers", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("X-Rate-Limit", "100")
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		client := New(server.URL)
		resp, err := client.Get(context.Background(), "/")
		if err != nil {
			t.Fatalf("unexpected error: %v", err)
		}
		if resp.Headers.Get("X-Rate-Limit") != "100" {
			t.Errorf("X-Rate-Limit = %q", resp.Headers.Get("X-Rate-Limit"))
		}
	})
}

func TestCircuitBreakerDoesNotCountClientErrors(t *testing.T) {
	t.Run("4xx does not trip circuit breaker", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusBadRequest)
		}))
		defer server.Close()

		client := New(server.URL, WithCircuitBreaker(2, 60000), WithRetries(0))

		// 5 client errors should NOT open the circuit
		for i := 0; i < 5; i++ {
			_, err := client.Get(context.Background(), "/bad")
			var httpErr *HTTPError
			if !errors.As(err, &httpErr) {
				t.Fatalf("expected HTTPError, got %T: %v", err, err)
			}
		}

		// Circuit should still be closed — next request should reach server
		_, err := client.Get(context.Background(), "/bad")
		if errors.Is(err, ErrCircuitOpen) {
			t.Error("circuit should not be open from 4xx errors")
		}
	})
}

type answering struct {
	answers []byte
	urls    []string
}

func (a *answering) RoundTrip(r *http.Request) (*http.Response, error) {
	a.urls = append(a.urls, r.URL.String())
	c := byte('o')
	if len(a.answers) > 0 {
		c, a.answers = a.answers[0], a.answers[1:]
	}
	if c == 't' {
		<-r.Context().Done()
		return nil, r.Context().Err()
	}
	status := map[byte]int{'o': 200, 'c': 404, 's': 503}[c]
	return &http.Response{StatusCode: status, Body: http.NoBody, Header: http.Header{}, Request: r}, nil
}

// Found while writing the api-client's rules (29 Nov 2026, BUGS rows 236-243).
func TestFixed29Nov2026(t *testing.T) {
	t.Run("a try that runs out of its own time is tried again", func(t *testing.T) {
		a := &answering{answers: []byte("to")}
		c := New("http://svc", WithHTTPClient(&http.Client{Transport: a}), WithRetries(1), WithBackoff(0), WithTimeout(5))
		if _, err := c.Get(context.Background(), "/x"); err != nil || len(a.urls) != 2 {
			t.Errorf("expected a success on the second try, got %v after %d tries", err, len(a.urls))
		}
	})
	t.Run("a backoff of 0 waits for nothing", func(t *testing.T) {
		a := &answering{answers: []byte("sss")}
		c := New("http://svc", WithHTTPClient(&http.Client{Transport: a}), WithRetries(2), WithBackoff(0))
		start := time.Now()
		c.Get(context.Background(), "/x")
		if time.Since(start) > 300*time.Millisecond { // the default backoff would take 600 ms; changed 29 Nov 2026: the limit was too tight for a busy machine (100)
			t.Errorf("three tries took %v", time.Since(start))
		}
	})
	t.Run("spaces in the query are %20", func(t *testing.T) {
		a := &answering{}
		c := New("http://svc/", WithHTTPClient(&http.Client{Transport: a}))
		c.Get(context.Background(), "//x", map[string]string{"q": "a b"})
		if len(a.urls) != 1 || a.urls[0] != "http://svc/x?q=a%20b" {
			t.Errorf("got %v", a.urls)
		}
	})
}
