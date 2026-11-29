// Added 29 Nov 2026: the server had no timeouts, so a client that sent its headers slowly held its
// connection open for ever ("slowloris"); and the login read its body without a limit.
package webservice

import (
	"context"
	"net"
	"net/http"
	"strings"
	"testing"
	"time"
)

func started(t *testing.T) (*WebService, string) {
	ws := New(Config{Name: "test-service", Port: 0, Secret: "test-secret", Auth: AuthConfig{SessionTTL: time.Hour, Users: map[string]UserInfo{"alice": {Secret: "pass123"}}}})
	if err := ws.Start(context.Background()); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { ws.Stop(context.Background()) })
	return ws, ws.listener.Addr().String()
}

func TestASlowClientIsCutOff(t *testing.T) {
	old := readHeaderTimeout
	readHeaderTimeout = 200 * time.Millisecond
	defer func() { readHeaderTimeout = old }()
	_, addr := started(t)
	conn, err := net.Dial("tcp", addr)
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	conn.Write([]byte("GET /health HTTP/1.1\r\nHost: x\r\n"))
	conn.SetReadDeadline(time.Now().Add(3 * time.Second))
	buf := make([]byte, 512)
	for {
		if _, err := conn.Read(buf); err != nil {
			if ne, ok := err.(net.Error); ok && ne.Timeout() {
				t.Fatal("the connection was still open after 3 s")
			}
			return
		}
	}
}

func TestTheLoginReadsAtMostOneMiB(t *testing.T) {
	_, addr := started(t)
	body := `{"user_id": "` + strings.Repeat("a", 2<<20) + `", "secret": "x"}`
	res, err := http.Post("http://"+addr+"/auth/login", "application/json", strings.NewReader(body))
	if err != nil {
		t.Fatal(err)
	}
	res.Body.Close()
	if res.StatusCode != http.StatusBadRequest {
		t.Fatalf("a 2 MiB login is refused as too big (400), got %d", res.StatusCode)
	}
}
