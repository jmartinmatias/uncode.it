// The Go worker of scripts/measure.py: times the chain, the gate, the keeper and the toolbox on
// one log and writes one line of JSON. Started by the driver; see its head for the method.
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"syscall"
	"time"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-5/toolbox"
)

const (
	slow     = 30.0
	verySlow = 300.0
	who      = "agent:a"
)

var (
	logFile  = flag.String("log", "", "the log to measure on")
	rulesAt  = flag.String("rules", "", "the rules file")
	work     = flag.String("work", "", "a folder on the disk")
	tmpfs    = flag.String("tmpfs", "", "a folder on a memory file system, or none")
	runsFlag = flag.Int("runs", 7, "runs of each operation")
	warmFlag = flag.Int("warmups", 2, "warm-ups before the runs")
	budget   = flag.Float64("budget", 0, "seconds this worker may use; 0 is no limit")
	only     = flag.String("only", "", "comma separated operations; empty is all")
)

func whenOf(i int) string {
	return time.Date(2026, 1, 1, 0, 0, 0, 0, time.UTC).Add(time.Duration(i) * time.Second).Format("2006-01-02T15:04:05Z")
}

func timed(fn func() error, setup func() error) (map[string]any, error) {
	once := func() (float64, error) {
		if setup != nil {
			if err := setup(); err != nil {
				return 0, err
			}
		}
		t := time.Now()
		err := fn()
		return time.Since(t).Seconds(), err
	}
	runs, warmups := *runsFlag, *warmFlag
	first, err := once()
	if err != nil {
		return nil, err
	}
	times := []float64{}
	more := 0
	switch {
	case first > verySlow || (warmups == 0 && runs == 1):
		times, warmups = append(times, first), 0
	case warmups == 0:
		times, more = append(times, first), runs-1
	default:
		if first > slow {
			if runs > 3 {
				runs = 3
			}
			warmups = 1
		}
		for i := 1; i < warmups; i++ {
			if _, err := once(); err != nil {
				return nil, err
			}
		}
		more = runs
	}
	for i := 0; i < more; i++ {
		t, err := once()
		if err != nil {
			return nil, err
		}
		times = append(times, t)
	}
	sorted := append([]float64{}, times...)
	sort.Float64s(sorted)
	mid := len(sorted) / 2
	median := sorted[mid]
	if len(sorted)%2 == 0 {
		median = (sorted[mid-1] + sorted[mid]) / 2
	}
	return map[string]any{"runs": times, "median": median, "min": sorted[0], "max": sorted[len(sorted)-1], "warmups": warmups}, nil
}

// copySynced copies the log into place and puts it on disk. Fdatasync, not fsync: the bricks
// call fsync, and only fsync is counted by strace.
func copySynced(from, to string) error {
	in, err := os.Open(from)
	if err != nil {
		return err
	}
	defer in.Close()
	out, err := os.Create(to)
	if err != nil {
		return err
	}
	defer out.Close()
	if _, err := io.Copy(out, in); err != nil {
		return err
	}
	return syscall.Fdatasync(int(out.Fd()))
}

func expect(got, want any, what string) error {
	if got != want {
		return fmt.Errorf("%s: got %v, expected %v", what, got, want)
	}
	return nil
}

func size(path string) int64 {
	info, err := os.Stat(path)
	if err != nil {
		return 0
	}
	return info.Size()
}

func main() {
	flag.Parse()
	began := time.Now()
	say := func(v any) {
		text, _ := json.Marshal(v)
		fmt.Println(string(text))
	}
	rules, err := keeper.ReadRules(*rulesAt)
	if err != nil {
		say(map[string]any{"fault": err.Error()})
		os.Exit(1)
	}
	if verdict := keeper.Audit(*logFile, rules); !verdict.Ok {
		say(map[string]any{"fault": fmt.Sprintf("audit refused the log: %+v", verdict)})
		os.Exit(1)
	}
	log, err := keeper.Load(*logFile)
	if err != nil {
		say(map[string]any{"fault": err.Error()})
		os.Exit(1)
	}
	n := len(log)
	data := func() any {
		return map[string]any{"tool": "note", "args": map[string]any{"text": "measured"}, "key": "m"}
	}
	entry := map[string]any{"who": who, "what": "note", "rule": "free", "when": whenOf(n), "detail": map[string]any{"kind": "request", "data": data()}}
	wanted := map[string]bool{}
	for _, name := range strings.Split(*only, ",") {
		if name != "" {
			wanted[name] = true
		}
	}
	out := map[string]map[string]any{}
	run := func(name string, fn func() error, setup func() error) {
		if len(wanted) > 0 && !wanted[name] {
			return
		}
		if *budget > 0 && time.Since(began).Seconds() > *budget {
			out[name] = map[string]any{"skipped": fmt.Sprintf("the %.0f s given to this language at this length were used up", *budget)}
			return
		}
		got, err := timed(fn, setup)
		if err != nil {
			got = map[string]any{"fault": err.Error()}
		}
		out[name] = got
	}
	run("chain.append", func() error {
		next, err := chain.Append(log, entry)
		if err != nil {
			return err
		}
		return expect(len(next), n+1, "length after append")
	}, nil)
	run("chain.verify", func() error { return expect(chain.Verify(log), true, "verify") }, nil)
	run("gate.request", func() error {
		next, err := gate.Request(rules, log, who, "note", "free", whenOf(n), data())
		if err != nil {
			return err
		}
		return expect(len(next), n+1, "length after request")
	}, nil)
	for _, place := range []struct{ name, folder string }{{"keeper", *work}, {"keeper.tmpfs", *tmpfs}} {
		if place.folder == "" {
			continue
		}
		path := filepath.Join(place.folder, fmt.Sprintf("go-%d.json", n))
		fresh := func() error { return copySynced(*logFile, path) }
		op := "keeper.request.tmpfs"
		if place.name == "keeper" {
			op = "keeper.request"
			if err := fresh(); err != nil {
				say(map[string]any{"fault": err.Error()})
				os.Exit(1)
			}
			run("keeper.load", func() error {
				got, err := keeper.Load(path)
				if err != nil {
					return err
				}
				return expect(len(got), n, "length loaded")
			}, nil)
		}
		run(op, func() error {
			id, err := keeper.Request(path, rules, who, "note", "free", data())
			if err != nil {
				return err
			}
			return expect(len(id), 64, "id length")
		}, fresh)
		if _, ok := out[op]["runs"]; ok {
			out[op]["file_bytes_before"] = size(*logFile)
			out[op]["file_bytes_after"] = size(path)
			if got, err := keeper.Load(path); err != nil || len(got) != n+1 {
				out[op] = map[string]any{"fault": fmt.Sprintf("after the keeper's request the log has %d records, expected %d (%v)", len(got), n+1, err)}
			}
		}
		if place.name == "keeper" {
			box, err := toolbox.New(path, rules, who, map[string]toolbox.Tool{
				"note": {Fn: func(any) (any, error) { return map[string]any{"ok": true}, nil }, Rule: "free"},
			})
			if err != nil {
				out["toolbox.call"] = map[string]any{"fault": err.Error()}
			} else {
				count := 0
				run("toolbox.call", func() error {
					count++
					story, err := box.Call("note", map[string]any{"text": "measured"}, fmt.Sprintf("m-%d", count))
					if err != nil {
						return err
					}
					return expect(story.Status, "done", "status of the call")
				}, fresh)
			}
		}
		os.Remove(path)
		os.Remove(path + ".lock")
	}
	say(map[string]any{"records": n, "ops": out})
}
