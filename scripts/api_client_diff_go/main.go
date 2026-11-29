// The Go api-client on the cases of scripts/api_client_diff.py.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"strings"

	ac "github.com/jmartinmatias/uncode.it/implementations/go/level-3/api-client"
)

type kase struct {
	K       int    `json:"k"`
	Retries int    `json:"retries"`
	Calls   int    `json:"calls"`
	Answers string `json:"answers"`
	Base    string `json:"base"`
	Path    string `json:"path"`
}

type fake struct {
	answers []byte
	tries   int
	url     string
}

func (f *fake) RoundTrip(r *http.Request) (*http.Response, error) {
	f.tries++
	f.url = r.URL.String()
	a := byte('o')
	if len(f.answers) > 0 {
		a, f.answers = f.answers[0], f.answers[1:]
	}
	switch a {
	case 'n':
		return nil, errors.New("connection refused")
	case 't':
		<-r.Context().Done()
		return nil, r.Context().Err()
	}
	status := map[byte]int{'o': 200, 'c': 404, 's': 503}[a]
	return &http.Response{StatusCode: status, Body: io.NopCloser(strings.NewReader(`{"v":1}`)), Header: http.Header{}, Request: r}, nil
}

func said(err error) string {
	var he *ac.HTTPError
	switch {
	case errors.Is(err, ac.ErrCircuitOpen):
		return "refused"
	case errors.As(err, &he):
		if he.StatusCode < 500 {
			return "client"
		}
		return "s"
	case errors.Is(err, context.DeadlineExceeded):
		return "t"
	default:
		return "n"
	}
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	type row struct {
		Calls string  `json:"calls"`
		URL   *string `json:"url"`
	}
	out := []row{}
	for _, c := range cases {
		f := &fake{answers: []byte(c.Answers)}
		opts := []ac.Option{ac.WithHTTPClient(&http.Client{Transport: f}), ac.WithRetries(c.Retries), ac.WithBackoff(0), ac.WithTimeout(5)}
		if c.K > 0 {
			opts = append(opts, ac.WithCircuitBreaker(c.K, 1_000_000_000))
		}
		client := ac.New(c.Base, opts...)
		parts := []string{}
		var first *string
		for i := 0; i < c.Calls; i++ {
			before := f.tries
			path := "/again"
			if i == 0 {
				path = c.Path
			}
			_, err := client.Get(context.Background(), path)
			word := "ok"
			if err != nil {
				word = said(err)
			}
			parts = append(parts, fmt.Sprintf("%s%d", word, f.tries-before))
			if i == 0 && f.tries > before {
				u := f.url
				first = &u
			}
		}
		out = append(out, row{Calls: strings.Join(parts, ","), URL: first})
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
