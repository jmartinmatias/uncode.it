package keeper

import (
	"encoding/json"
	"os"
	"strings"
	"testing"

	"path/filepath"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

// A pid that is used again is not the process that held the lock (24 Dec 2026). A container that is
// started again has the same host name, process 1 again and mostly the same namespace number: the
// program that had died counted as alive for as long as the new one ran.
func TestAPidThatIsUsedAgainIsNotTheProcessThatHeldTheLock(t *testing.T) {
	stat, err := os.ReadFile("/proc/self/stat")
	if err != nil {
		t.Skip("this system does not say when a process was started")
	}
	mine := strings.Fields(string(stat)[strings.LastIndex(string(stat), ")")+1:])[19]
	rules := gate.Rules{"notes": {}}
	p := filepath.Join(t.TempDir(), "log.json")
	if err := Init(p); err != nil {
		t.Fatal(err)
	}
	lock, id := p+".lock", strings.Repeat("a", 64)
	marker := p + ".running." + id[:16]
	var held struct{ Start string }
	if _, err := Update(p, func(log []chain.Link) ([]chain.Link, error) {
		data, _ := os.ReadFile(lock)
		return log, json.Unmarshal(data, &held)
	}); err != nil || held.Start != mine {
		t.Errorf("the lock says start %q, want %q (%v)", held.Start, mine, err)
	}
	owner := func(file string, start any) {
		host, _ := os.Hostname()
		o := map[string]any{"pid": os.Getpid(), "host": host, "at": ts(0), "ns": nsHere(), "token": "x"}
		if start != nil {
			o["start"] = start
		}
		data, _ := json.Marshal(o)
		if err := os.WriteFile(file, data, 0o600); err != nil {
			t.Fatal(err)
		}
	}
	for _, start := range []any{mine, "", 7, nil} { // this very process, or a record that does not say
		owner(lock, start)
		owner(marker, start)
		if o, live := LockOwner(p), Running(p, id); o.Alive == nil || !*o.Alive || ClearDeadLock(p) || live == nil || !*live {
			t.Errorf("start %v: this live process counts as dead", start)
		}
	}
	owner(lock, "1")
	owner(marker, "1") // an earlier process with this pid
	if o, live := LockOwner(p), Running(p, id); o.Alive == nil || *o.Alive || live == nil || *live {
		t.Error("a process that is gone counts as alive, because its pid is used again")
	}
	if _, err := Request(p, rules, "agent:a", "x", "notes", nil); err == nil || !strings.Contains(err.Error(), "no longer running") {
		t.Errorf("the lock of the dead: %v", err)
	}
	if !ClearDeadLock(p) {
		t.Error("the lock of the dead was not cleared")
	}
	if _, err := Request(p, rules, "agent:a", "x", "notes", nil); err != nil {
		t.Error(err)
	}
}
