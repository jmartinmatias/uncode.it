// Added 29 Nov 2026: Act saved "start" and only then made the marker that says which live process
// runs the request, so in between a reader saw a started request that no live process ran (and
// Stuck called a person). A reader polls while requests are carried out: it must never see one
// started with Running false while Act has not returned.
package keeper

import (
	"fmt"
	"sync/atomic"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

func TestNoStartedRequestWithoutItsRunner(t *testing.T) {
	p, r := fresh(t), rules(t)
	var acting atomic.Value
	acting.Store("")
	stop := make(chan struct{})
	seen := make(chan string, 1)
	go func() {
		for {
			select {
			case <-stop:
				close(seen)
				return
			default:
			}
			id := acting.Load().(string)
			if id == "" {
				continue
			}
			q, err := Find(p, r, id)
			if err != nil || q.Status != gate.Started {
				continue
			}
			// Read the status again after Running: while the marker is there from before "start" is
			// saved until after "done" is, started, then no runner, then still started cannot happen.
			if run := Running(p, q.ID); run == nil || *run {
				continue
			}
			if again, err := Find(p, r, id); err == nil && again.Status == gate.Started {
				seen <- q.ID
				close(seen)
				return
			}
		}
	}()
	for i := 0; i < 150; i++ {
		id, err := Request(p, r, "agent:a", fmt.Sprintf("note %d", i), "notes", map[string]any{"i": i})
		if err != nil {
			t.Fatal(err)
		}
		acting.Store(id)
		if _, err := Act(p, r, id, func(gate.RequestInfo) (any, error) { return "ok", nil }); err != nil {
			t.Fatal(err)
		}
		acting.Store("")
	}
	close(stop)
	if id, ok := <-seen; ok {
		t.Fatalf("request %s was seen started with no live process running it", id[:12])
	}
}
