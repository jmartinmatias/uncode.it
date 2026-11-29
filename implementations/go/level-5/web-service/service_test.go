package webservice

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net"
	"net/http"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestNewWebService(t *testing.T) {
	ws := New(Config{Name: "test-service", Port: 0})
	if ws == nil {
		t.Fatal("expected non-nil service")
	}
	status := ws.Status()
	if status.State != StateStopped {
		t.Errorf("expected stopped, got %s", status.State)
	}
}

func TestStartStop(t *testing.T) {
	ws := New(Config{Name: "test-service", Port: 0})
	ctx := context.Background()

	if err := ws.Start(ctx); err != nil {
		t.Fatalf("start failed: %v", err)
	}
	defer ws.Stop(ctx)

	if ws.Addr() == "" {
		t.Fatal("expected non-empty address")
	}

	status := ws.Status()
	if status.State != StateRunning {
		t.Errorf("expected running, got %s", status.State)
	}

	shutdownCtx, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()
	if err := ws.Stop(shutdownCtx); err != nil {
		t.Fatalf("stop failed: %v", err)
	}

	status = ws.Status()
	if status.State != StateStopped {
		t.Errorf("expected stopped after stop, got %s", status.State)
	}
}

func TestHealthEndpoint(t *testing.T) {
	ws := New(Config{Name: "test-service", Port: 0})
	ctx := context.Background()

	if err := ws.Start(ctx); err != nil {
		t.Fatalf("start failed: %v", err)
	}
	defer ws.Stop(ctx)

	resp, err := http.Get(fmt.Sprintf("http://%s/health", ws.Addr()))
	if err != nil {
		t.Fatalf("health request failed: %v", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		t.Errorf("expected 200, got %d", resp.StatusCode)
	}

	var health HealthReport
	if err := json.NewDecoder(resp.Body).Decode(&health); err != nil {
		t.Fatalf("decode health: %v", err)
	}

	if health.State != StateRunning {
		t.Errorf("expected running state in health, got %s", health.State)
	}

	if len(health.Organs) == 0 {
		t.Error("expected organ health entries")
	}
}

func TestRouting(t *testing.T) {
	ws := New(Config{
		Name: "test-service",
		Port: 0,
		Routes: []RouteConfig{
			{
				Method:  "GET",
				Pattern: "/api/hello",
				Handler: func(w http.ResponseWriter, r *http.Request) {
					w.Write([]byte("hello world"))
				},
			},
			{
				Method:  "GET",
				Pattern: "/api/users/:id",
				Handler: func(w http.ResponseWriter, r *http.Request) {
					params := ParamsFromContext(r.Context())
					w.Write([]byte("user:" + params["id"]))
				},
			},
		},
	})
	ctx := context.Background()

	if err := ws.Start(ctx); err != nil {
		t.Fatalf("start failed: %v", err)
	}
	defer ws.Stop(ctx)

	base := fmt.Sprintf("http://%s", ws.Addr())

	// Test basic route.
	resp, err := http.Get(base + "/api/hello")
	if err != nil {
		t.Fatalf("request failed: %v", err)
	}
	body, _ := io.ReadAll(resp.Body)
	resp.Body.Close()
	if string(body) != "hello world" {
		t.Errorf("expected 'hello world', got %q", string(body))
	}

	// Test param extraction.
	resp, err = http.Get(base + "/api/users/42")
	if err != nil {
		t.Fatalf("request failed: %v", err)
	}
	body, _ = io.ReadAll(resp.Body)
	resp.Body.Close()
	if string(body) != "user:42" {
		t.Errorf("expected 'user:42', got %q", string(body))
	}

	// Test 404.
	resp, err = http.Get(base + "/api/notfound")
	if err != nil {
		t.Fatalf("request failed: %v", err)
	}
	resp.Body.Close()
	if resp.StatusCode != http.StatusNotFound {
		t.Errorf("expected 404, got %d", resp.StatusCode)
	}
}

func TestAuthentication(t *testing.T) {
	ws := New(Config{
		Name:   "test-service",
		Port:   0,
		Secret: "test-secret",
		Auth: AuthConfig{
			SessionTTL: time.Hour,
			Users: map[string]UserInfo{
				"alice": {Secret: "pass123", Roles: []string{"admin"}},
			},
			Permissions: map[string][]string{
				"admin": {"read", "write", "*"},
			},
		},
		Routes: []RouteConfig{
			{
				Method:      "GET",
				Pattern:     "/api/protected",
				RequireAuth: true,
				Permission:  "read",
				Handler: func(w http.ResponseWriter, r *http.Request) {
					session, _ := SessionFromContext(r.Context())
					w.Write([]byte("hello " + session.UserID))
				},
			},
		},
	})
	ctx := context.Background()

	if err := ws.Start(ctx); err != nil {
		t.Fatalf("start failed: %v", err)
	}
	defer ws.Stop(ctx)

	base := fmt.Sprintf("http://%s", ws.Addr())

	// Test login.
	loginBody := `{"user_id":"alice","secret":"pass123"}`
	resp, err := http.Post(base+"/auth/login", "application/json", strings.NewReader(loginBody))
	if err != nil {
		t.Fatalf("login request failed: %v", err)
	}
	var loginResp map[string]string
	json.NewDecoder(resp.Body).Decode(&loginResp)
	resp.Body.Close()

	token := loginResp["token"]
	if token == "" {
		t.Fatal("expected token in login response")
	}

	// Test protected route without auth.
	resp, err = http.Get(base + "/api/protected")
	if err != nil {
		t.Fatalf("request failed: %v", err)
	}
	resp.Body.Close()
	if resp.StatusCode != http.StatusUnauthorized {
		t.Errorf("expected 401 without auth, got %d", resp.StatusCode)
	}

	// Test protected route with auth.
	req, _ := http.NewRequest("GET", base+"/api/protected", nil)
	req.Header.Set("Authorization", "Bearer "+token)
	resp, err = http.DefaultClient.Do(req)
	if err != nil {
		t.Fatalf("request failed: %v", err)
	}
	body, _ := io.ReadAll(resp.Body)
	resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		t.Errorf("expected 200 with auth, got %d", resp.StatusCode)
	}
	if string(body) != "hello alice" {
		t.Errorf("expected 'hello alice', got %q", string(body))
	}

	// Test invalid login.
	loginBody = `{"user_id":"alice","secret":"wrong"}`
	resp, err = http.Post(base+"/auth/login", "application/json", strings.NewReader(loginBody))
	if err != nil {
		t.Fatalf("login request failed: %v", err)
	}
	resp.Body.Close()
	if resp.StatusCode != http.StatusUnauthorized {
		t.Errorf("expected 401 for bad credentials, got %d", resp.StatusCode)
	}
}

func TestMiddleware(t *testing.T) {
	var headerSet int32

	ws := New(Config{
		Name: "test-service",
		Port: 0,
		Routes: []RouteConfig{
			{
				Method:  "GET",
				Pattern: "/api/test",
				Handler: func(w http.ResponseWriter, r *http.Request) {
					w.Write([]byte("ok"))
				},
			},
		},
	})

	ws.Use(func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			atomic.AddInt32(&headerSet, 1)
			w.Header().Set("X-Custom", "middleware")
			next.ServeHTTP(w, r)
		})
	})

	ctx := context.Background()
	if err := ws.Start(ctx); err != nil {
		t.Fatalf("start failed: %v", err)
	}
	defer ws.Stop(ctx)

	resp, err := http.Get(fmt.Sprintf("http://%s/api/test", ws.Addr()))
	if err != nil {
		t.Fatalf("request failed: %v", err)
	}
	resp.Body.Close()

	if resp.Header.Get("X-Custom") != "middleware" {
		t.Error("middleware header not set")
	}
	if atomic.LoadInt32(&headerSet) == 0 {
		t.Error("middleware did not execute")
	}
}

func TestEventSystem(t *testing.T) {
	ws := New(Config{
		Name: "test-service",
		Port: 0,
		Routes: []RouteConfig{
			{
				Method:  "GET",
				Pattern: "/api/test",
				Handler: func(w http.ResponseWriter, r *http.Request) {
					w.Write([]byte("ok"))
				},
			},
		},
	})

	var startCalled, stopCalled int32
	ws.On("start", func(any) { atomic.AddInt32(&startCalled, 1) })
	ws.On("stop", func(any) { atomic.AddInt32(&stopCalled, 1) })

	ctx := context.Background()
	if err := ws.Start(ctx); err != nil {
		t.Fatalf("start failed: %v", err)
	}

	if atomic.LoadInt32(&startCalled) != 1 {
		t.Error("start event not fired")
	}

	ws.Stop(ctx)

	if atomic.LoadInt32(&stopCalled) != 1 {
		t.Error("stop event not fired")
	}
}

func TestBackgroundWorkers(t *testing.T) {
	var workerCount int32

	ws := New(Config{
		Name: "test-service",
		Port: 0,
		Workers: []WorkerConfig{
			{
				Name:     "test-worker",
				Interval: 10 * time.Millisecond,
				Fn: func(ctx context.Context) error {
					atomic.AddInt32(&workerCount, 1)
					return nil
				},
			},
		},
	})

	ctx := context.Background()
	if err := ws.Start(ctx); err != nil {
		t.Fatalf("start failed: %v", err)
	}

	// Wait for at least one worker execution.
	time.Sleep(50 * time.Millisecond)

	ws.Stop(ctx)

	count := atomic.LoadInt32(&workerCount)
	if count == 0 {
		t.Error("worker never executed")
	}
}

func TestConcurrentRequests(t *testing.T) {
	ws := New(Config{
		Name: "test-service",
		Port: 0,
		Routes: []RouteConfig{
			{
				Method:  "GET",
				Pattern: "/api/echo",
				Handler: func(w http.ResponseWriter, r *http.Request) {
					w.Write([]byte("echo"))
				},
			},
		},
	})

	ctx := context.Background()
	if err := ws.Start(ctx); err != nil {
		t.Fatalf("start failed: %v", err)
	}
	defer ws.Stop(ctx)

	var wg sync.WaitGroup
	var errors int32
	n := 20

	for i := 0; i < n; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			resp, err := http.Get(fmt.Sprintf("http://%s/api/echo", ws.Addr()))
			if err != nil {
				atomic.AddInt32(&errors, 1)
				return
			}
			resp.Body.Close()
			if resp.StatusCode != 200 {
				atomic.AddInt32(&errors, 1)
			}
		}()
	}

	wg.Wait()

	if errCount := atomic.LoadInt32(&errors); errCount > 0 {
		t.Errorf("%d/%d concurrent requests failed", errCount, n)
	}

	status := ws.Status()
	if status.Requests < int64(n) {
		t.Errorf("expected at least %d requests tracked, got %d", n, status.Requests)
	}
}

func TestGracefulShutdown(t *testing.T) {
	ws := New(Config{
		Name: "test-service",
		Port: 0,
		Routes: []RouteConfig{
			{
				Method:  "GET",
				Pattern: "/api/slow",
				Handler: func(w http.ResponseWriter, r *http.Request) {
					time.Sleep(50 * time.Millisecond)
					w.Write([]byte("done"))
				},
			},
		},
	})

	ctx := context.Background()
	if err := ws.Start(ctx); err != nil {
		t.Fatalf("start failed: %v", err)
	}

	// Start a slow request.
	done := make(chan struct{})
	go func() {
		resp, err := http.Get(fmt.Sprintf("http://%s/api/slow", ws.Addr()))
		if err == nil {
			resp.Body.Close()
		}
		close(done)
	}()

	// Small delay to ensure request is in-flight.
	time.Sleep(10 * time.Millisecond)

	// Graceful shutdown with generous timeout.
	shutdownCtx, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()
	if err := ws.Stop(shutdownCtx); err != nil {
		t.Errorf("graceful shutdown failed: %v", err)
	}

	<-done // request should complete
}

func TestAuthorization(t *testing.T) {
	ws := New(Config{
		Name:   "test-service",
		Port:   0,
		Secret: "test-secret",
		Auth: AuthConfig{
			SessionTTL: time.Hour,
			Users: map[string]UserInfo{
				"reader": {Secret: "pass", Roles: []string{"viewer"}},
			},
			Permissions: map[string][]string{
				"viewer": {"read"},
			},
		},
		Routes: []RouteConfig{
			{
				Method:      "GET",
				Pattern:     "/api/admin",
				RequireAuth: true,
				Permission:  "write",
				Handler: func(w http.ResponseWriter, r *http.Request) {
					w.Write([]byte("admin"))
				},
			},
		},
	})

	ctx := context.Background()
	if err := ws.Start(ctx); err != nil {
		t.Fatalf("start failed: %v", err)
	}
	defer ws.Stop(ctx)

	base := fmt.Sprintf("http://%s", ws.Addr())

	// Login as reader.
	resp, _ := http.Post(base+"/auth/login", "application/json",
		strings.NewReader(`{"user_id":"reader","secret":"pass"}`))
	var loginResp map[string]string
	json.NewDecoder(resp.Body).Decode(&loginResp)
	resp.Body.Close()

	// Try admin endpoint (should be forbidden).
	req, _ := http.NewRequest("GET", base+"/api/admin", nil)
	req.Header.Set("Authorization", "Bearer "+loginResp["token"])
	resp, _ = http.DefaultClient.Do(req)
	resp.Body.Close()
	if resp.StatusCode != http.StatusForbidden {
		t.Errorf("expected 403 for insufficient permissions, got %d", resp.StatusCode)
	}
}

// ─── Found while writing the service's lifecycle rules (29 Nov 2026) ───

func TestAPortThatIsTakenLeavesTheServiceStopped(t *testing.T) {
	l, err := net.Listen("tcp", ":0")
	if err != nil {
		t.Fatal(err)
	}
	defer l.Close()
	port := l.Addr().(*net.TCPAddr).Port
	svc := New(Config{Name: "s", Port: port})
	if err := svc.Start(context.Background()); err == nil {
		t.Fatal("started on a taken port")
	}
	if st := svc.Status().State; st != StateStopped {
		t.Fatalf("state %s after a failed start", st)
	}
}

func TestStartTwiceIsOneServer(t *testing.T) {
	svc := New(Config{Name: "s", Port: 0})
	if err := svc.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	first := svc.Addr()
	if err := svc.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	if svc.Addr() != first {
		t.Fatalf("a second server: %s then %s", first, svc.Addr())
	}
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	_ = svc.Stop(ctx)
}
