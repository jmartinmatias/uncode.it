// The Go fetcher on the cases of scripts/fetcher_diff.py, on the real clock (see scripts/diff_clock_go).
//
// A tick is two units. Every attempt answers on a tick: one that is cut is told so a unit before the tick
// of its limit, and gives the error back on that tick. The limits are a unit short, so at a tie they come
// first.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/fetcher"
	clock "github.com/jmartinmatias/uncode.it/scripts/diff_clock_go"
)

type kase struct {
	Max    int     `json:"max"`
	Base   int     `json:"base"`
	Tell   bool    `json:"tell"`
	Per    *int    `json:"per"`
	Whole  *int    `json:"whole"`
	Fb     *string `json:"fb"`
	Option bool    `json:"option"`
	Gap    int     `json:"gap"`
	Pauses []int   `json:"pauses"`
	Nets   []net   `json:"nets"`
}

type net struct {
	Outs []string `json:"outs"`
	Durs []int    `json:"durs"`
}

type answer struct {
	Row   string `json:"row"`
	After int    `json:"after"` // fetches of which an attempt was sent after WithTimeout had answered
}

// lost is an error of the network; those in the 700s say of themselves that they are timeouts.
type lost struct{ code int }

func (e *lost) Error() string { return fmt.Sprintf("lost %d", e.code) }
func (e *lost) Timeout() bool { return e.code/100 == 7 }

func name(err error) string {
	var own *lost
	var fe *fetcher.FetchError
	switch {
	case errors.As(err, &own):
		return fmt.Sprintf("e%d", own.code)
	case errors.Is(err, context.DeadlineExceeded):
		return "slow"
	case errors.As(err, &fe) && fe.StatusCode != 0:
		return fmt.Sprintf("e%d", fe.StatusCode)
	case errors.As(err, &fe) && fe.Message == "global timeout exceeded":
		return "late"
	}
	return fmt.Sprintf("other(%v)", err)
}

// one fetch of a case
type fetch struct {
	p       *clock.Play
	from    int // the tick it starts at
	net     net
	mu      sync.Mutex
	starts  []int
	told    []string
	used    int
	limitAt int // the tick of the limit on the chain, or -1
}

// now is the tick of something that happens on one. A unit after a tick, something was late, and the playing is
// thrown away; diff_clock_go sees by itself only the half of a unit.
func (f *fetch) now() int {
	units := f.p.Units()
	if units%2 == 1 {
		f.p.Late()
	}
	return units/2 - f.from
}

// network is the transport: attempt k gives the k-th answer after its time, or the context's error. On an
// even attempt the time goes by, and the network fails, while the body is read.
func (f *fetch) RoundTrip(req *http.Request) (*http.Response, error) {
	start := f.now() + f.from
	f.mu.Lock()
	f.starts = append(f.starts, start-f.from)
	k := len(f.starts)
	f.mu.Unlock()
	out, dur := "e999", 0
	if k <= len(f.net.Outs) {
		out, dur = f.net.Outs[k-1], f.net.Durs[k-1]
	}
	code, _ := strconv.Atoi(out[1:])
	done := make(chan struct{})
	go func() {
		f.p.At(2 * (start + dur))
		close(done)
	}()
	wait := func() error {
		select {
		case <-done:
			if out[0] == 'e' && code >= 600 {
				return &lost{code}
			}
			return nil
		case <-req.Context().Done():
			f.p.At(2 * f.p.Tick())
			return req.Context().Err()
		}
	}
	resp := &http.Response{StatusCode: 200, Header: http.Header{}, Request: req, Body: io.NopCloser(strings.NewReader(out[1:]))}
	if out[0] == 'e' && code < 600 {
		resp.StatusCode = code
	}
	if k%2 == 0 {
		resp.Body = io.NopCloser(io.MultiReader(reader(func([]byte) (int, error) {
			if err := wait(); err != nil {
				return 0, err
			}
			return 0, io.EOF
		}), strings.NewReader(out[1:])))
		return resp, nil
	}
	if err := wait(); err != nil {
		return nil, err
	}
	return resp, nil
}

type reader func([]byte) (int, error)

func (r reader) Read(b []byte) (int, error) { return r(b) }

func (f *fetch) run(c kase, url string) string {
	second := func() (*fetcher.FetchResult, error) {
		f.mu.Lock()
		defer f.mu.Unlock()
		f.used++
		if *c.Fb == "v77" {
			return &fetcher.FetchResult{StatusCode: 200, Body: []byte("77")}, nil
		}
		return nil, &lost{877}
	}
	opts := fetcher.Options{MaxRetries: c.Max - 1, BackoffMs: f.p.Ms(2 * c.Base), HTTPClient: &http.Client{Transport: f}}
	if c.Per != nil {
		opts.TimeoutMs = f.p.Ms(2**c.Per - 1)
	}
	if c.Tell {
		opts.OnRetry = func(err error, k int) {
			at := f.now()
			f.mu.Lock()
			defer f.mu.Unlock()
			f.told = append(f.told, fmt.Sprintf("%d:%s@%d", k, name(err), at))
		}
	}
	inOptions := c.Fb != nil && c.Option && c.Whole == nil
	if inOptions {
		opts.FallbackFn = func(given string) (*fetcher.FetchResult, error) {
			if given != url {
				return nil, fmt.Errorf("the fallback was given %q, not %q", given, url)
			}
			return second()
		}
	}
	cut := false // whether the limit on the chain gave the answer
	first := func() (*fetcher.FetchResult, error) { return fetcher.Fetch(url, opts) }
	if c.Whole != nil {
		chain := first
		first = func() (*fetcher.FetchResult, error) {
			r, err := fetcher.WithTimeout(f.p.Ms(2**c.Whole-1), chain)
			cut = err != nil && name(err) == "late"
			return r, err
		}
	}
	var r *fetcher.FetchResult
	var err error
	if c.Fb != nil && !inOptions {
		r, err = fetcher.Fallback(first, second)
	} else {
		r, err = first()
	}
	at := f.p.Tick() - f.from // a limit is a unit before its tick
	if !cut {
		at = f.now()
	}
	if err != nil {
		return fmt.Sprintf("%s@%d", name(err), at)
	}
	return fmt.Sprintf("v%s@%d", r.Body, at)
}

func words(xs []string) string {
	if len(xs) == 0 {
		return "-"
	}
	return strings.Join(xs, " ")
}

// row shows what happened before the limit on the chain. What the chain did after it is only counted:
// WithTimeout has no way to stop it.
func (f *fetch) row(answer string, after *int) string {
	f.mu.Lock()
	defer f.mu.Unlock()
	var starts, told []string
	for _, s := range f.starts {
		if f.limitAt < 0 || s < f.limitAt {
			starts = append(starts, strconv.Itoa(s))
		}
	}
	for _, t := range f.told {
		at, _ := strconv.Atoi(t[strings.Index(t, "@")+1:])
		if f.limitAt < 0 || at < f.limitAt {
			told = append(told, t)
		}
	}
	if len(starts) < len(f.starts) {
		*after++
	}
	used := []string{"-", "fallback", "fallback twice"}[f.used]
	return fmt.Sprintf("%s | %s | %s | %s", answer, words(starts), words(told), used)
}

func one(p *clock.Play, c kase) answer {
	fetches, answers := make([]*fetch, len(c.Nets)), make([]string, len(c.Nets))
	var wg sync.WaitGroup
	for n := range c.Nets {
		f := &fetch{p: p, from: n * c.Gap, net: c.Nets[n], limitAt: -1}
		if c.Whole != nil {
			f.limitAt = *c.Whole
		}
		fetches[n] = f
		wg.Add(1)
		go func(n int) {
			defer wg.Done()
			p.At(2 * f.from)
			answers[n] = f.run(c, fmt.Sprintf("http://x/%d", n))
		}(n)
	}
	wg.Wait()
	if c.Whole != nil { // the chain may still be going: wait until it cannot be
		longest := 0
		for n, net := range c.Nets {
			total := n * c.Gap
			for _, t := range append(append([]int{}, net.Durs...), c.Pauses...) {
				total += t
			}
			longest = max(longest, total)
		}
		time.Sleep(time.Duration(2*(longest+1)-p.Units()) * p.Unit)
	}
	var a answer
	rows := make([]string, len(fetches))
	for n, f := range fetches {
		rows[n] = f.row(answers[n], &a.After)
	}
	a.Row = strings.Join(rows, " ; ")
	return a
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	answers := clock.All(cases, one)
	for i := 0; runtime.NumGoroutine() > 1 && i < 100; i++ { // every chain has ended: so must all that was started
		time.Sleep(20 * time.Millisecond)
	}
	if n := runtime.NumGoroutine() - 1; n > 0 {
		fmt.Fprintf(os.Stderr, "%d goroutines are left that will never end\n", n)
		os.Exit(1)
	}
	if err := json.NewEncoder(os.Stdout).Encode(answers); err != nil {
		panic(err)
	}
}
