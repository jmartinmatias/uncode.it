package apigateway

import (
	"context"
	"fmt"
	"io"
	"net"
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

// 6 Dec 2026: only the Authorization and Cookie headers told callers apart, so a caller named by an
// X-API-Key header was served the first caller's answer and its cookie, and a cached answer carried
// the first asker's CORS origin on top of the current one.
func TestTheCacheNeverGivesOneCallersAnswerToAnother(t *testing.T) {
	g := New(WithPort(0), WithCacheTTL(60000), WithCORS(CORSConfig{AllowedOrigins: []string{"https://a.example", "https://b.example"}}))
	g.Route("GET", "/me", func(w http.ResponseWriter, r *http.Request, _ map[string]string) {
		fmt.Fprint(w, r.Header.Get("X-API-Key"))
	})
	g.Route("GET", "/login", func(w http.ResponseWriter, r *http.Request, _ map[string]string) {
		w.Header().Set("Set-Cookie", "sid="+r.Header.Get("X-API-Key"))
		fmt.Fprint(w, "in")
	})
	g.Route("GET", "/open", func(w http.ResponseWriter, r *http.Request, _ map[string]string) { fmt.Fprint(w, "page") })
	if err := g.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	defer g.Stop(context.Background())
	get := func(path, key, origin string) *httptest.ResponseRecorder {
		r := httptest.NewRequest("GET", path, nil)
		if key != "" {
			r.Header.Set("X-API-Key", key)
		}
		if origin != "" {
			r.Header.Set("Origin", origin)
		}
		w := httptest.NewRecorder()
		g.ServeHTTP(w, r)
		return w
	}
	if a, b := get("/me", "alice", ""), get("/me", "bob", ""); a.Body.String() != "alice" || b.Body.String() != "bob" {
		t.Fatalf("alice got %q, bob got %q", a.Body.String(), b.Body.String())
	}
	if w := get("/me", "alice", ""); w.Header().Get("X-Cache") != "HIT" {
		t.Fatal("the same caller asking again must be served from the cache")
	}
	get("/login", "alice", "")
	if w := get("/login", "alice", ""); w.Header().Get("X-Cache") == "HIT" {
		t.Fatal("an answer that sets a cookie must not be stored")
	}
}

func TestCacheVaryHeadersNarrowsWhatTellsCallersApart(t *testing.T) {
	g := New(WithPort(0), WithCacheTTL(60000), WithCacheVaryHeaders("X-API-Key"),
		WithCORS(CORSConfig{AllowedOrigins: []string{"https://a.example", "https://b.example"}}))
	g.Route("GET", "/me", func(w http.ResponseWriter, r *http.Request, _ map[string]string) {
		fmt.Fprint(w, r.Header.Get("X-API-Key"))
	})
	if err := g.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	defer g.Stop(context.Background())
	get := func(key, origin string) *httptest.ResponseRecorder {
		r := httptest.NewRequest("GET", "/me", nil)
		r.Header.Set("X-API-Key", key)
		r.Header.Set("Origin", origin)
		w := httptest.NewRecorder()
		g.ServeHTTP(w, r)
		return w
	}
	get("alice", "https://a.example")
	hit := get("alice", "https://b.example")
	if hit.Header().Get("X-Cache") != "HIT" || hit.Body.String() != "alice" {
		t.Fatalf("the same key from another origin must hit: %q %q", hit.Header().Get("X-Cache"), hit.Body.String())
	}
	if got := hit.Header().Values("Access-Control-Allow-Origin"); len(got) != 1 || got[0] != "https://b.example" {
		t.Fatalf("a cached answer must carry this request's origin only, got %v", got)
	}
	if w := get("bob", "https://a.example"); w.Body.String() != "bob" {
		t.Fatalf("another key must not be served alice's answer, got %q", w.Body.String())
	}
}

// 6 Dec 2026: a route matched "//admin/panel" as "/admin/panel" while a middleware testing the prefix did not see it.
func TestMiddlewareAndRoutesSeeTheSamePath(t *testing.T) {
	g := New(WithPort(0))
	g.Use(func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if strings.HasPrefix(r.URL.Path, "/admin") && r.Header.Get("X-Key") == "" {
				http.Error(w, "no", http.StatusUnauthorized)
				return
			}
			next.ServeHTTP(w, r)
		})
	})
	g.Route("GET", "/admin/panel", func(w http.ResponseWriter, r *http.Request, _ map[string]string) { fmt.Fprint(w, "panel") })
	if err := g.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	defer g.Stop(context.Background())
	for _, path := range []string{"/admin/panel", "//admin/panel", "/admin//panel", "///admin/panel/"} {
		r := httptest.NewRequest("GET", "http://x"+path, nil)
		w := httptest.NewRecorder()
		g.ServeHTTP(w, r)
		if w.Code != http.StatusUnauthorized {
			t.Errorf("GET %s without a key: %d, want 401", path, w.Code)
		}
	}
}

// 6 Dec 2026: a request body had no size limit, and a client that stalled its body held a handler for ever.
func TestRequestBodiesHaveALimitAndATimeLimit(t *testing.T) {
	g := New(WithPort(0), WithMaxBodyBytes(16), WithTimeouts(300*time.Millisecond, 0))
	read := make(chan error, 4)
	g.Route("POST", "/in", func(w http.ResponseWriter, r *http.Request, _ map[string]string) {
		_, err := io.ReadAll(r.Body)
		read <- err
		if err != nil {
			http.Error(w, "too large or too slow", http.StatusRequestEntityTooLarge)
		}
	})
	if err := g.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	defer g.Stop(context.Background())
	resp, err := http.Post("http://"+g.Addr()+"/in", "text/plain", strings.NewReader(strings.Repeat("x", 4096)))
	if err == nil {
		resp.Body.Close()
	}
	if got := <-read; got == nil {
		t.Fatal("a body over the limit must fail to read")
	}
	conn, err := net.Dial("tcp", g.Addr())
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	fmt.Fprint(conn, "POST /in HTTP/1.1\r\nHost: x\r\nContent-Length: 10\r\n\r\nabc") // then nothing more
	select {
	case got := <-read:
		if got == nil {
			t.Fatal("a stalled body must fail to read")
		}
	case <-time.After(10 * time.Second):
		t.Fatal("a stalled body still holds its handler after 10 s with a 300 ms limit")
	}
}

// 6 Dec 2026 (Lean: gateway_refused_logins_are_limited): the limit came after the middleware that
// checks credentials, so a client could try credentials at any rate.
func TestRefusedCredentialsAreRateLimited(t *testing.T) {
	var tried int64
	g := New(WithPort(0), WithRateLimit(RateLimitConfig{WindowMs: 10000, Max: 3}))
	g.Use(func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			atomic.AddInt64(&tried, 1)
			http.Error(w, "no", http.StatusUnauthorized)
		})
	})
	g.Route("GET", "/t", func(w http.ResponseWriter, r *http.Request, _ map[string]string) { fmt.Fprint(w, "ok") })
	if err := g.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	defer g.Stop(context.Background())
	codes := []int{}
	for i := 0; i < 8; i++ {
		r := httptest.NewRequest("GET", "/t", nil)
		r.RemoteAddr = "10.0.0.9:1234"
		w := httptest.NewRecorder()
		g.ServeHTTP(w, r)
		codes = append(codes, w.Code)
	}
	if fmt.Sprint(codes) != "[401 401 401 429 429 429 429 429]" || atomic.LoadInt64(&tried) != 3 {
		t.Fatalf("codes %v, credentials looked at %d times", codes, tried)
	}
}
