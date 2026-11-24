package fetcher

import (
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func TestSuccessOnFirstTry(t *testing.T) {
	t.Run("success on first try", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusOK)
			fmt.Fprint(w, "hello")
		}))
		defer server.Close()

		result, err := Fetch(server.URL)
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		if result == nil {
			t.Fatal("expected non-nil result")
		}
		if result.StatusCode != 200 {
			t.Errorf("status = %d, want 200", result.StatusCode)
		}
		if string(result.Body) != "hello" {
			t.Errorf("body = %q, want 'hello'", string(result.Body))
		}
	})
}

func TestRetryOnFailure(t *testing.T) {
	t.Run("fails then succeeds on retry", func(t *testing.T) {
		var attempt int32
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			n := atomic.AddInt32(&attempt, 1)
			if n < 3 {
				w.WriteHeader(http.StatusInternalServerError)
				return
			}
			w.WriteHeader(http.StatusOK)
			fmt.Fprint(w, "ok")
		}))
		defer server.Close()

		result, err := Fetch(server.URL, Options{MaxRetries: 3, BackoffMs: 1})
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		if result == nil || string(result.Body) != "ok" {
			t.Errorf("expected 'ok', got %v", result)
		}
		if atomic.LoadInt32(&attempt) < 3 {
			t.Errorf("expected at least 3 attempts, got %d", atomic.LoadInt32(&attempt))
		}
	})
}

func TestAllRetriesFail(t *testing.T) {
	t.Run("all retries fail returns error", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusInternalServerError)
		}))
		defer server.Close()

		result, err := Fetch(server.URL, Options{MaxRetries: 2, BackoffMs: 1})
		if err == nil {
			t.Error("expected error")
		}
		if result != nil {
			t.Error("expected nil result on all failures")
		}
	})
}

func TestFourXXDoesNotRetry(t *testing.T) {
	t.Run("4xx does not retry", func(t *testing.T) {
		var callCount int32
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			atomic.AddInt32(&callCount, 1)
			w.WriteHeader(http.StatusNotFound)
		}))
		defer server.Close()

		_, err := Fetch(server.URL, Options{MaxRetries: 3, BackoffMs: 1})
		if err == nil {
			t.Error("expected error for 404")
		}
		if atomic.LoadInt32(&callCount) != 1 {
			t.Errorf("expected 1 call (no retry on 4xx), got %d", atomic.LoadInt32(&callCount))
		}
	})
}

func TestTimeout(t *testing.T) {
	t.Run("timeout triggers error", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			time.Sleep(200 * time.Millisecond)
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		result, err := Fetch(server.URL, Options{TimeoutMs: 50, MaxRetries: 0})
		if err == nil {
			t.Error("expected timeout error")
		}
		if result != nil {
			t.Error("expected nil result on timeout")
		}
	})
}

func TestFallback(t *testing.T) {
	t.Run("fallback used after retries exhausted", func(t *testing.T) {
		// Primary server always fails
		primary := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusInternalServerError)
		}))
		defer primary.Close()

		// Secondary server succeeds
		secondary := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusOK)
			fmt.Fprint(w, "fallback")
		}))
		defer secondary.Close()

		secondaryURL := secondary.URL
		result, err := Fetch(primary.URL, Options{
			MaxRetries: 1,
			BackoffMs:  1,
			FallbackFn: func(url string) (*FetchResult, error) {
				return Fetch(secondaryURL)
			},
		})
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		if result == nil || string(result.Body) != "fallback" {
			t.Errorf("expected 'fallback', got %v", result)
		}
	})
}

func TestOnRetryCallback(t *testing.T) {
	t.Run("onRetry is called for each retry", func(t *testing.T) {
		var retryCounts []int
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusInternalServerError)
		}))
		defer server.Close()

		Fetch(server.URL, Options{
			MaxRetries: 2,
			BackoffMs:  1,
			OnRetry: func(err error, attempt int) {
				retryCounts = append(retryCounts, attempt)
			},
		})

		if len(retryCounts) != 2 {
			t.Errorf("expected 2 retry callbacks, got %d: %v", len(retryCounts), retryCounts)
		}
		if len(retryCounts) >= 1 && retryCounts[0] != 1 {
			t.Errorf("first retry attempt = %d, want 1", retryCounts[0])
		}
		if len(retryCounts) >= 2 && retryCounts[1] != 2 {
			t.Errorf("second retry attempt = %d, want 2", retryCounts[1])
		}
	})
}

func TestNeverPanics(t *testing.T) {
	t.Run("never throws - returns error", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusInternalServerError)
		}))
		defer server.Close()

		// This should not panic
		result, err := Fetch(server.URL, Options{MaxRetries: 0})
		if err == nil {
			t.Error("expected error")
		}
		if result != nil {
			t.Error("expected nil result")
		}
	})
}

func TestCustomHeaders(t *testing.T) {
	t.Run("custom headers are sent", func(t *testing.T) {
		var receivedAuth string
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			receivedAuth = r.Header.Get("Authorization")
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		_, err := Fetch(server.URL, Options{
			Headers: map[string]string{"Authorization": "Bearer token123"},
		})
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		if receivedAuth != "Bearer token123" {
			t.Errorf("auth header = %q, want 'Bearer token123'", receivedAuth)
		}
	})
}

func TestFetchJSON(t *testing.T) {
	t.Run("fetch and decode JSON", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(http.StatusOK)
			json.NewEncoder(w).Encode(map[string]any{"name": "Alice", "age": 30})
		}))
		defer server.Close()

		var data map[string]any
		err := FetchJSON(server.URL, &data)
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		if data["name"] != "Alice" {
			t.Errorf("name = %v, want Alice", data["name"])
		}
	})
}

func TestFallbackFunction(t *testing.T) {
	t.Run("Fallback tries primary first, uses secondary on failure", func(t *testing.T) {
		primary := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusInternalServerError)
		}))
		defer primary.Close()

		secondary := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusOK)
			fmt.Fprint(w, "secondary")
		}))
		defer secondary.Close()

		primaryURL := primary.URL
		secondaryURL := secondary.URL
		result, err := Fallback(
			func() (*FetchResult, error) { return Fetch(primaryURL) },
			func() (*FetchResult, error) { return Fetch(secondaryURL) },
		)
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		if result == nil || string(result.Body) != "secondary" {
			t.Errorf("expected 'secondary', got %v", result)
		}
	})

	t.Run("Fallback uses primary when it succeeds", func(t *testing.T) {
		primary := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusOK)
			fmt.Fprint(w, "primary")
		}))
		defer primary.Close()

		primaryURL := primary.URL
		result, err := Fallback(
			func() (*FetchResult, error) { return Fetch(primaryURL) },
			func() (*FetchResult, error) { return Fetch("http://localhost:1") },
		)
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		if result == nil || string(result.Body) != "primary" {
			t.Errorf("expected 'primary', got %v", result)
		}
	})
}

func TestMapResponse(t *testing.T) {
	t.Run("map response transforms body", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.WriteHeader(http.StatusOK)
			fmt.Fprint(w, "hello")
		}))
		defer server.Close()

		fetched, fetchErr := Fetch(server.URL)
		result, err := MapResponse(fetched, fetchErr, func(r *FetchResult) (*FetchResult, error) {
			return &FetchResult{
				StatusCode: r.StatusCode,
				Body:       []byte("transformed: " + string(r.Body)),
				Headers:    r.Headers,
			}, nil
		})
		if err != nil {
			t.Errorf("unexpected error: %v", err)
		}
		if string(result.Body) != "transformed: hello" {
			t.Errorf("body = %q, want 'transformed: hello'", string(result.Body))
		}
	})

	t.Run("map response passes through error", func(t *testing.T) {
		called := false
		result, err := MapResponse(nil, fmt.Errorf("original error"), func(r *FetchResult) (*FetchResult, error) {
			called = true
			return r, nil
		})
		if err == nil {
			t.Error("expected error")
		}
		if result != nil {
			t.Error("expected nil result")
		}
		if called {
			t.Error("fn should not be called when err is non-nil")
		}
	})
}

func TestWithTimeout(t *testing.T) {
	t.Run("global timeout works", func(t *testing.T) {
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			time.Sleep(200 * time.Millisecond)
			w.WriteHeader(http.StatusOK)
		}))
		defer server.Close()

		serverURL := server.URL
		_, err := WithTimeout(50, func() (*FetchResult, error) {
			return Fetch(serverURL, Options{TimeoutMs: 5000})
		})
		if err == nil {
			t.Error("expected timeout error")
		}
	})
}

func TestRetryResetsPerAttempt(t *testing.T) {
	t.Run("timeout resets per attempt - first slow, second fast", func(t *testing.T) {
		var attempt int32
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			n := atomic.AddInt32(&attempt, 1)
			if n == 1 {
				time.Sleep(200 * time.Millisecond) // first attempt times out
			}
			w.WriteHeader(http.StatusOK)
			fmt.Fprint(w, "ok")
		}))
		defer server.Close()

		result, err := Fetch(server.URL, Options{
			TimeoutMs:  50,
			MaxRetries: 1,
			BackoffMs:  1,
		})
		if err != nil {
			t.Errorf("expected success on retry, got error: %v", err)
		}
		if result == nil || string(result.Body) != "ok" {
			t.Errorf("expected 'ok', got %v", result)
		}
	})
}

func TestFetchErrorType(t *testing.T) {
	t.Run("FetchError has status and message", func(t *testing.T) {
		fe := &FetchError{StatusCode: 404, Message: "Not Found"}
		errStr := fe.Error()
		if errStr != "fetch error 404: Not Found" {
			t.Errorf("error = %q, want 'fetch error 404: Not Found'", errStr)
		}
	})
}

// Rules proved in Lean (fetcher section of proofs/lean/Uncode/Level2.lean, built on the level 1
// retry and timeout proofs), about a model. These tests hold this code to them.
func TestProvedRules(t *testing.T) {
	// A fake server: request i (from 1) waits plan[i-1].ms and answers plan[i-1].status.
	type step struct {
		ms     int
		status int
	}
	serve := func(plan []step) (*httptest.Server, *int32) {
		var sent int32
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			n := int(atomic.AddInt32(&sent, 1))
			s := plan[len(plan)-1]
			if n <= len(plan) {
				s = plan[n-1]
			}
			if s.ms > 0 {
				time.Sleep(time.Duration(s.ms) * time.Millisecond)
			}
			w.WriteHeader(s.status)
			fmt.Fprintf(w, "attempt %d", n)
		}))
		return server, &sent
	}

	t.Run("a first success is the answer and no other attempt is made", func(t *testing.T) {
		server, sent := serve([]step{{0, 200}, {0, 500}})
		defer server.Close()
		r, err := Fetch(server.URL, Options{MaxRetries: 3, BackoffMs: 1})
		if err != nil || string(r.Body) != "attempt 1" || atomic.LoadInt32(sent) != 1 {
			t.Errorf("err=%v sent=%d", err, *sent)
		}
	})

	t.Run("never more attempts than the limit, and the error is the last attempt's own", func(t *testing.T) {
		server, sent := serve([]step{{0, 500}, {0, 502}, {0, 503}, {0, 504}, {0, 200}})
		defer server.Close()
		_, err := Fetch(server.URL, Options{MaxRetries: 3, BackoffMs: 1})
		var fe *FetchError
		if !errors.As(err, &fe) || fe.StatusCode != 504 || atomic.LoadInt32(sent) != 4 {
			t.Errorf("err=%v sent=%d", err, *sent)
		}
	})

	t.Run("without retry a fetch is its single attempt", func(t *testing.T) {
		server, sent := serve([]step{{0, 500}, {0, 200}})
		defer server.Close()
		_, err := Fetch(server.URL)
		if err == nil || atomic.LoadInt32(sent) != 1 {
			t.Errorf("err=%v sent=%d", err, *sent)
		}
	})

	t.Run("the fallback is not used on success, and decides after failure, also after a 4xx", func(t *testing.T) {
		calls := 0
		fb := func(string) (*FetchResult, error) {
			calls++
			return &FetchResult{StatusCode: 200, Body: []byte("from fallback")}, nil
		}
		fine, _ := serve([]step{{0, 200}})
		defer fine.Close()
		if r, err := Fetch(fine.URL, Options{FallbackFn: fb}); err != nil || string(r.Body) != "attempt 1" || calls != 0 {
			t.Errorf("on success: err=%v calls=%d", err, calls)
		}
		down, _ := serve([]step{{0, 500}})
		defer down.Close()
		if r, err := Fetch(down.URL, Options{MaxRetries: 1, BackoffMs: 1, FallbackFn: fb}); err != nil || string(r.Body) != "from fallback" || calls != 1 {
			t.Errorf("after 5xx: err=%v calls=%d", err, calls)
		}
		// Until 24 Nov 2026 a 4xx answer returned at once and skipped the fallback.
		missing, sent := serve([]step{{0, 404}})
		defer missing.Close()
		if r, err := Fetch(missing.URL, Options{MaxRetries: 3, BackoffMs: 1, FallbackFn: fb}); err != nil || string(r.Body) != "from fallback" || atomic.LoadInt32(sent) != 1 {
			t.Errorf("after 4xx: err=%v sent=%d", err, *sent)
		}
	})

	t.Run("a limit per attempt: slow first attempt, quick good second, the fetch succeeds", func(t *testing.T) {
		server, _ := serve([]step{{200, 200}, {0, 200}})
		defer server.Close()
		r, err := Fetch(server.URL, Options{TimeoutMs: 40, MaxRetries: 2, BackoffMs: 1})
		if err != nil || string(r.Body) != "attempt 2" {
			t.Errorf("err=%v", err)
		}
	})

	t.Run("one limit over the whole chain: the same run times out", func(t *testing.T) {
		server, _ := serve([]step{{200, 500}, {0, 200}})
		defer server.Close()
		_, err := WithTimeout(40, func() (*FetchResult, error) { return Fetch(server.URL, Options{MaxRetries: 2, BackoffMs: 1}) })
		if err == nil || !strings.Contains(err.Error(), "timeout") {
			t.Errorf("err=%v", err)
		}
	})

	t.Run("Fallback does not start the second unless the first failed", func(t *testing.T) {
		started := 0
		second := func() (*FetchResult, error) { started++; return &FetchResult{StatusCode: 200}, nil }
		Fallback(func() (*FetchResult, error) { return &FetchResult{StatusCode: 200}, nil }, second)
		if started != 0 {
			t.Error("second ran though the first succeeded")
		}
		Fallback(func() (*FetchResult, error) { return nil, errors.New("down") }, second)
		if started != 1 {
			t.Errorf("second ran %d times", started)
		}
	})
}
