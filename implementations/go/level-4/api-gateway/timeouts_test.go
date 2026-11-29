// Added 29 Nov 2026: the server had no timeouts, so a client that sent its headers slowly held its
// connection open for ever ("slowloris").
package apigateway

import (
	"context"
	"net"
	"testing"
	"time"
)

func TestASlowClientIsCutOff(t *testing.T) {
	old := readHeaderTimeout
	readHeaderTimeout = 200 * time.Millisecond
	defer func() { readHeaderTimeout = old }()
	ctx := context.Background()
	gw := New(WithPort(0))
	if err := gw.Start(ctx); err != nil {
		t.Fatal(err)
	}
	defer gw.Stop(ctx)
	conn, err := net.Dial("tcp", gw.Addr())
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	conn.Write([]byte("GET /health HTTP/1.1\r\nHost: x\r\n")) // the headers never end
	conn.SetReadDeadline(time.Now().Add(3 * time.Second))
	buf := make([]byte, 512)
	for {
		if _, err := conn.Read(buf); err != nil {
			if ne, ok := err.(net.Error); ok && ne.Timeout() {
				t.Fatal("the connection was still open after 3 s")
			}
			return // closed by the server
		}
	}
}
