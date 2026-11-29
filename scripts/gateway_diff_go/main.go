// The Go api-gateway on the cases of scripts/gateway_diff.py.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"time"

	gw "github.com/jmartinmatias/uncode.it/implementations/go/level-4/api-gateway"
)

type req struct {
	T      int  `json:"t"`
	Client int  `json:"client"`
	User   *int `json:"user"`
	Get    bool `json:"get"`
	Path   int  `json:"path"`
}

type kase struct {
	Max    int    `json:"max"`
	Window int    `json:"window"`
	Ops    []*req `json:"ops"`
}

var paths = []string{"/health", "/a", "/b", "/boom", "/missing"}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	out := []string{}
	for _, c := range cases {
		clock := time.Unix(0, 0)
		g := gw.New(gw.WithPort(0), gw.WithCacheTTL(1<<40), gw.WithRateLimit(gw.RateLimitConfig{WindowMs: c.Window * 1000, Max: c.Max}),
			gw.WithClock(func() time.Time { return clock }))
		g.Use(func(next http.Handler) http.Handler {
			return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				if r.Header.Get("Authorization") == "" {
					http.Error(w, "no", http.StatusUnauthorized)
					return
				}
				next.ServeHTTP(w, r)
			})
		})
		for p := 1; p <= 3; p++ {
			p := p
			for _, m := range []string{"GET", "POST"} {
				g.Route(m, paths[p], func(w http.ResponseWriter, r *http.Request, _ map[string]string) {
					if p == 3 {
						if r.Method == "GET" {
							http.Error(w, "down", http.StatusInternalServerError)
							return
						}
						panic("boom")
					}
					fmt.Fprintf(w, "%d:%s", p, strings.TrimPrefix(r.Header.Get("Authorization"), "Bearer u"))
				})
			}
		}
		if err := g.Start(context.Background()); err != nil {
			panic(err)
		}
		said := []string{}
		for _, op := range c.Ops {
			if op == nil {
				g.Stop(context.Background())
				said = append(said, "-")
				continue
			}
			clock = time.Unix(int64(op.T), 0)
			method := "POST"
			if op.Get {
				method = "GET"
			}
			r := httptest.NewRequest(method, paths[op.Path], nil)
			r.RemoteAddr = fmt.Sprintf("10.0.0.%d:%d", op.Client, 1000+len(said))
			if op.User != nil {
				r.Header.Set("Authorization", fmt.Sprintf("Bearer u%d", *op.User))
			}
			w := httptest.NewRecorder()
			g.ServeHTTP(w, r)
			switch {
			case w.Code == 200 && op.Path == 0:
				said = append(said, "health")
			case w.Code == 200:
				kind := "miss"
				if w.Header().Get("X-Cache") == "HIT" {
					kind = "hit"
				}
				said = append(said, kind+":"+w.Body.String())
			default:
				hit := ""
				if w.Header().Get("X-Cache") == "HIT" {
					hit = "+hit"
				}
				said = append(said, fmt.Sprint(w.Code)+hit)
			}
		}
		g.Stop(context.Background())
		out = append(out, strings.Join(said, " "))
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
