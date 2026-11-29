// The Go worker on the cases of scripts/worker_diff.py: tasks the test ends by hand, oldest running first.
// The worker runs tasks in goroutines, so after every event the test waits until nothing changes.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strconv"
	"sync"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/worker"
)

type kase struct {
	Limit  int      `json:"limit"`
	Events []string `json:"events"`
}

func one(c kase) []string {
	var mu sync.Mutex
	var running []chan bool
	rejected := 0
	w := worker.New[int, int](func(ctx context.Context, t int) (int, error) {
		end := make(chan bool, 1)
		mu.Lock()
		running = append(running, end)
		mu.Unlock()
		defer func() {
			mu.Lock()
			for i, ch := range running {
				if ch == end {
					running = append(running[:i], running[i+1:]...)
					break
				}
			}
			mu.Unlock()
		}()
		select {
		case ok := <-end:
			if ok {
				return t, nil
			}
			return 0, errors.New("failed")
		case <-ctx.Done():
			return 0, ctx.Err()
		}
	}, worker.Options{Concurrency: c.Limit, Retries: 0})
	names := map[worker.WorkerStatus]string{worker.Idle: "idle", worker.Running: "running", worker.Stopping: "stopping", worker.Stopped: "stopped"}
	state := func() string {
		mu.Lock()
		defer mu.Unlock()
		m := w.Metrics()
		// Go's Pending counts the running tasks too (SPEC: "still different"); the model's waiting does not.
		return fmt.Sprintf("%s/%d/%d/%d/%d/%d", names[w.Status()], m.Pending-int64(len(running)), len(running), m.Completed, m.Failed, rejected)
	}
	// A running worker has taken up every task it can: as many as the limit, or all it holds.
	// Until 29 Nov 2026 settle only waited for 5 ms without change, and on a busy machine (the
	// full suite runs every language side by side) the worker had not yet taken up a task by then:
	// 1 case in 400 disagreed with Lean, and passed alone.
	filled := func() bool {
		mu.Lock()
		defer mu.Unlock()
		if w.Status() != worker.Running {
			return true
		}
		m := w.Metrics()
		want := m.Pending
		if want > int64(c.Limit) {
			want = int64(c.Limit)
		}
		return int64(len(running)) == want
	}
	settle := func() string {
		last, same := state(), 0
		deadline := time.Now().Add(2 * time.Second)
		for same < 5 || (!filled() && time.Now().Before(deadline)) {
			time.Sleep(time.Millisecond)
			if now := state(); now == last {
				same++
			} else {
				last, same = now, 0
			}
		}
		return last
	}
	row := []string{}
	for _, e := range c.Events {
		switch {
		case e == "start":
			w.Start()
		case e == "stop":
			go w.Stop(context.Background())
		case e == "kill":
			w.Kill()
		case e[0] == 's':
			n, _ := strconv.Atoi(e[1:])
			ch := w.Submit(n)
			go func() {
				r := <-ch
				if errors.Is(r.Err, context.Canceled) {
					mu.Lock()
					rejected++
					mu.Unlock()
				}
			}()
		case e == "ok" || e == "fail":
			mu.Lock()
			if len(running) > 0 {
				running[0] <- e == "ok"
				running = running[1:]
			}
			mu.Unlock()
		}
		row = append(row, settle())
	}
	w.Kill()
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
