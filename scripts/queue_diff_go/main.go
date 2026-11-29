// The Go queue on the cases of scripts/queue_diff.py: one consumer whose every message the test ends by hand.
// The queue works in its own goroutine, so after every event the test waits until the queue has done
// what it will do by itself: taken the next message if one waits and none is out, and gone quiet.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strconv"
	"strings"
	"sync"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/queue"
)

type kase struct {
	Cap     int      `json:"cap"`
	Retries int      `json:"retries"`
	Events  []string `json:"events"`
}

func show(xs []int) string {
	if len(xs) == 0 {
		return "-"
	}
	s := make([]string, len(xs))
	for i, x := range xs {
		s[i] = strconv.Itoa(x)
	}
	return strings.Join(s, ",")
}

func one(c kase) []string {
	retries := c.Retries
	if retries == 0 {
		retries = -1 // Go reads 0 as "the default" (3); a negative count means none
	}
	q := queue.New[int](&queue.Options{MaxSize: c.Cap, MaxRetries: retries, RetryDelay: time.Nanosecond})
	defer q.Close()
	var mu sync.Mutex
	var out *int
	var answer chan error
	var consumed []int
	q.Consume(func(m int) error {
		ch := make(chan error)
		mu.Lock()
		out, answer = &m, ch
		mu.Unlock()
		err := <-ch
		mu.Lock()
		out, answer = nil, nil
		mu.Unlock()
		return err
	})
	q.OnDequeue(func(m int) { mu.Lock(); consumed = append(consumed, m); mu.Unlock() })
	state := func() string {
		mu.Lock()
		defer mu.Unlock()
		o := "-"
		if out != nil {
			o = strconv.Itoa(*out)
		}
		front := "-"
		if f, ok := q.Peek(); ok {
			front = strconv.Itoa(f)
		}
		return fmt.Sprintf("%d:%s/%s/%s/%s", q.Size(), front, o, show(consumed), show(q.DeadLetters()))
	}
	settle := func() string { // the same state seen 5 times in a row, 1 ms apart
		last, same := state(), 0
		for same < 5 {
			time.Sleep(time.Millisecond)
			if now := state(); now == last {
				same++
			} else {
				last, same = now, 0
			}
		}
		return last
	}
	tell := func(err error) {
		mu.Lock()
		ch := answer
		mu.Unlock()
		if ch != nil {
			ch <- err
		}
	}
	row := []string{}
	for _, e := range c.Events {
		switch {
		case e[0] == 'p':
			n, _ := strconv.Atoi(e[1:])
			q.Push(n)
		case e[0] == 'b':
			var ms []int
			for _, x := range strings.Split(e[1:], ",") {
				n, _ := strconv.Atoi(x)
				ms = append(ms, n)
			}
			q.PushBatch(ms)
		case e == "ok":
			tell(nil)
		case e == "fail":
			tell(errors.New("no"))
		case e == "clear":
			q.Clear()
			settle()
			tell(nil) // the handler that was out comes back; the queue ignores it
		}
		row = append(row, settle())
	}
	// Let everything end before Close: empty the line, then answer whatever handler is out, until
	// none is. (Until 29 Nov 2026 a last answer could come before the handler was waiting for it,
	// and Close then waited for ever.)
	q.Clear()
	for i := 0; i < 1000; i++ {
		settle()
		mu.Lock()
		busy := answer != nil
		mu.Unlock()
		if !busy {
			break
		}
		tell(nil)
	}
	return row
}

func main() {
	var cases []kase
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		panic(err)
	}
	rows := make([][]string, len(cases))
	for i, c := range cases {
		rows[i] = one(c)
	}
	json.NewEncoder(os.Stdout).Encode(rows)
}
