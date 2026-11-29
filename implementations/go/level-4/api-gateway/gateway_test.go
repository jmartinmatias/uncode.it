package apigateway

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func TestGatewayStartStop(t *testing.T) {
	gw := New(WithPort(0))
	ctx := context.Background()

	if err := gw.Start(ctx); err != nil {
		t.Fatalf("Start: %v", err)
	}
	defer gw.Stop(ctx)

	status := gw.Status()
	if status.State != StateRunning {
		t.Errorf("expected running, got %s", status.State)
	}

	if err := gw.Stop(ctx); err != nil {
		t.Fatalf("Stop: %v", err)
	}

	status = gw.Status()
	if status.State != StateStopped {
		t.Errorf("expected stopped, got %s", status.State)
	}
}

func TestGatewayRouting(t *testing.T) {
	gw := New(WithPort(0))
	gw.Route("GET", "/hello", func(w http.ResponseWriter, r *http.Request, params map[string]string) {
		w.WriteHeader(http.StatusOK)
		fmt.Fprint(w, "hello world")
	})
	gw.Route("GET", "/users/:id", func(w http.ResponseWriter, r *http.Request, params map[string]string) {
		fmt.Fprintf(w, "user:%s", params["id"])
	})

	ctx := context.Background()
	if err := gw.Start(ctx); err != nil {
		t.Fatalf("Start: %v", err)
	}
	defer gw.Stop(ctx)

	base := "http://" + gw.Addr()

	// Test simple route
	resp, err := http.Get(base + "/hello")
	if err != nil {
		t.Fatalf("GET /hello: %v", err)
	}
	body, _ := io.ReadAll(resp.Body)
	resp.Body.Close()
	if string(body) != "hello world" {
		t.Errorf("expected 'hello world', got %q", body)
	}

	// Test parameterized route
	resp, err = http.Get(base + "/users/42")
	if err != nil {
		t.Fatalf("GET /users/42: %v", err)
	}
	body, _ = io.ReadAll(resp.Body)
	resp.Body.Close()
	if string(body) != "user:42" {
		t.Errorf("expected 'user:42', got %q", body)
	}

	// Test 404
	resp, err = http.Get(base + "/missing")
	if err != nil {
		t.Fatalf("GET /missing: %v", err)
	}
	resp.Body.Close()
	if resp.StatusCode != http.StatusNotFound {
		t.Errorf("expected 404, got %d", resp.StatusCode)
	}
}

func TestGatewayHealthEndpoint(t *testing.T) {
	gw := New(WithPort(0))
	ctx := context.Background()
	if err := gw.Start(ctx); err != nil {
		t.Fatalf("Start: %v", err)
	}
	defer gw.Stop(ctx)

	resp, err := http.Get("http://" + gw.Addr() + "/health")
	if err != nil {
		t.Fatalf("GET /health: %v", err)
	}
	body, _ := io.ReadAll(resp.Body)
	resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		t.Errorf("expected 200, got %d", resp.StatusCode)
	}
	if !strings.Contains(string(body), `"state":"running"`) {
		t.Errorf("expected running state in body, got %s", body)
	}
}

func TestGatewayRateLimiting(t *testing.T) {
	gw := New(
		WithPort(0),
		WithRateLimit(RateLimitConfig{WindowMs: 10000, Max: 2}),
	)
	gw.Route("GET", "/test", func(w http.ResponseWriter, r *http.Request, params map[string]string) {
		w.WriteHeader(http.StatusOK)
	})

	ctx := context.Background()
	if err := gw.Start(ctx); err != nil {
		t.Fatalf("Start: %v", err)
	}
	defer gw.Stop(ctx)

	base := "http://" + gw.Addr()

	// First two should succeed
	for i := 0; i < 2; i++ {
		resp, err := http.Get(base + "/test")
		if err != nil {
			t.Fatalf("request %d: %v", i, err)
		}
		resp.Body.Close()
		if resp.StatusCode != http.StatusOK {
			t.Errorf("request %d: expected 200, got %d", i, resp.StatusCode)
		}
	}

	// Third should be rate limited
	resp, err := http.Get(base + "/test")
	if err != nil {
		t.Fatalf("request 3: %v", err)
	}
	resp.Body.Close()
	if resp.StatusCode != http.StatusTooManyRequests {
		t.Errorf("expected 429, got %d", resp.StatusCode)
	}
}

func TestGatewayMiddleware(t *testing.T) {
	gw := New(WithPort(0))

	var called int64
	gw.Use(func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			atomic.AddInt64(&called, 1)
			w.Header().Set("X-Custom", "applied")
			next.ServeHTTP(w, r)
		})
	})

	gw.Route("GET", "/mw", func(w http.ResponseWriter, r *http.Request, params map[string]string) {
		fmt.Fprint(w, "ok")
	})

	ctx := context.Background()
	if err := gw.Start(ctx); err != nil {
		t.Fatalf("Start: %v", err)
	}
	defer gw.Stop(ctx)

	resp, err := http.Get("http://" + gw.Addr() + "/mw")
	if err != nil {
		t.Fatalf("GET /mw: %v", err)
	}
	resp.Body.Close()

	if atomic.LoadInt64(&called) != 1 {
		t.Errorf("expected middleware called once, got %d", called)
	}
	if resp.Header.Get("X-Custom") != "applied" {
		t.Error("expected X-Custom header from middleware")
	}
}

func TestGatewayCORS(t *testing.T) {
	gw := New(
		WithPort(0),
		WithCORS(CORSConfig{
			AllowedOrigins: []string{"http://example.com"},
			AllowedMethods: []string{"GET", "POST"},
		}),
	)
	gw.Route("GET", "/cors", func(w http.ResponseWriter, r *http.Request, params map[string]string) {
		fmt.Fprint(w, "ok")
	})

	ctx := context.Background()
	if err := gw.Start(ctx); err != nil {
		t.Fatalf("Start: %v", err)
	}
	defer gw.Stop(ctx)

	req, _ := http.NewRequest("GET", "http://"+gw.Addr()+"/cors", nil)
	req.Header.Set("Origin", "http://example.com")
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatalf("GET /cors: %v", err)
	}
	resp.Body.Close()

	if resp.Header.Get("Access-Control-Allow-Origin") != "http://example.com" {
		t.Error("expected CORS origin header")
	}
}

func TestGatewayResponseCache(t *testing.T) {
	var callCount int64
	gw := New(WithPort(0), WithCacheTTL(5000))
	gw.Route("GET", "/cached", func(w http.ResponseWriter, r *http.Request, params map[string]string) {
		atomic.AddInt64(&callCount, 1)
		fmt.Fprint(w, "cached-response")
	})

	ctx := context.Background()
	if err := gw.Start(ctx); err != nil {
		t.Fatalf("Start: %v", err)
	}
	defer gw.Stop(ctx)

	base := "http://" + gw.Addr()

	// First request — cache miss
	resp, _ := http.Get(base + "/cached")
	body, _ := io.ReadAll(resp.Body)
	resp.Body.Close()
	if string(body) != "cached-response" {
		t.Errorf("expected 'cached-response', got %q", body)
	}

	// Second request — cache hit
	resp, _ = http.Get(base + "/cached")
	resp.Body.Close()

	if resp.Header.Get("X-Cache") != "HIT" {
		t.Error("expected cache HIT on second request")
	}
	if atomic.LoadInt64(&callCount) != 1 {
		t.Errorf("expected handler called once, got %d", callCount)
	}
}

func TestGatewayEvents(t *testing.T) {
	gw := New(WithPort(0))
	gw.Route("GET", "/evt", func(w http.ResponseWriter, r *http.Request, params map[string]string) {
		fmt.Fprint(w, "ok")
	})

	var started, stopped int64
	gw.On("start", func(_ any) { atomic.AddInt64(&started, 1) })
	gw.On("stop", func(_ any) { atomic.AddInt64(&stopped, 1) })

	ctx := context.Background()
	gw.Start(ctx)
	time.Sleep(10 * time.Millisecond)
	gw.Stop(ctx)

	if atomic.LoadInt64(&started) != 1 {
		t.Error("expected start event")
	}
	if atomic.LoadInt64(&stopped) != 1 {
		t.Error("expected stop event")
	}
}

func TestGatewayGracefulShutdown(t *testing.T) {
	gw := New(WithPort(0))
	gw.Route("GET", "/slow", func(w http.ResponseWriter, r *http.Request, params map[string]string) {
		time.Sleep(50 * time.Millisecond)
		fmt.Fprint(w, "done")
	})

	ctx := context.Background()
	if err := gw.Start(ctx); err != nil {
		t.Fatalf("Start: %v", err)
	}

	// Start a slow request
	done := make(chan struct{})
	go func() {
		resp, err := http.Get("http://" + gw.Addr() + "/slow")
		if err == nil {
			body, _ := io.ReadAll(resp.Body)
			resp.Body.Close()
			if string(body) != "done" {
				t.Errorf("expected 'done', got %q", body)
			}
		}
		close(done)
	}()

	time.Sleep(10 * time.Millisecond)

	// Graceful shutdown with generous timeout
	shutdownCtx, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()
	if err := gw.Stop(shutdownCtx); err != nil {
		t.Errorf("Stop: %v", err)
	}

	<-done
}

// Found while writing the gateway's rules (29 Nov 2026, BUGS rows 276-283).
func TestFixed29Nov2026(t *testing.T) {
	clock := time.Unix(0, 0)
	g := New(WithPort(0), WithCacheTTL(60000), WithRateLimit(RateLimitConfig{WindowMs: 10000, Max: 2}),
		WithClock(func() time.Time { return clock }))
	g.Route("GET", "/me", func(w http.ResponseWriter, r *http.Request, _ map[string]string) {
		fmt.Fprint(w, r.Header.Get("Authorization"))
	})
	g.Route("GET", "/boom", func(w http.ResponseWriter, r *http.Request, _ map[string]string) { panic("x") })
	get := func(path, auth, addr string) *httptest.ResponseRecorder {
		r := httptest.NewRequest("GET", path, nil)
		r.Header.Set("Authorization", auth)
		r.RemoteAddr = addr
		w := httptest.NewRecorder()
		g.ServeHTTP(w, r)
		return w
	}
	if w := get("/me", "alice", "10.0.0.1:1"); w.Code != http.StatusServiceUnavailable {
		t.Errorf("before Start: %d", w.Code)
	}
	if err := g.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	defer g.Stop(context.Background())
	if a, b := get("/me", "alice", "10.0.0.1:1"), get("/me", "bob", "10.0.0.2:1"); a.Body.String() != "alice" || b.Body.String() != "bob" {
		t.Errorf("alice got %q, bob got %q", a.Body.String(), b.Body.String())
	}
	get("/boom", "carol", "10.0.0.3:1")
	if w := get("/boom", "carol", "10.0.0.3:2"); w.Code != 500 {
		t.Errorf("a panic was cached: %d", w.Code)
	}
	codes := []int{}
	for i := 0; i < 3; i++ {
		codes = append(codes, get("/me", "dave", fmt.Sprintf("10.0.0.4:%d", 100+i)).Code)
	}
	if fmt.Sprint(codes) != "[200 200 429]" {
		t.Errorf("one client on new connections: %v", codes)
	}
	clock = clock.Add(10 * time.Second)
	if w := get("/me", "dave", "10.0.0.4:200"); w.Code != 200 {
		t.Errorf("after the window: %d", w.Code)
	}
}

