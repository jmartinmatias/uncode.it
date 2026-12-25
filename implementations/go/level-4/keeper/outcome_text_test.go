package keeper

// Only a death leaves a request started. Text no record takes did too (24 Dec 2026): the effect had
// ended, its outcome could not be recorded, and Act said "the effect ran and its outcome is not recorded".

import (
	"errors"
	"path/filepath"
	"reflect"
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

type quietError struct{ text string }

func (e *quietError) Error() string { return e.text } // panics on a nil *quietError

func TestAnOutcomeInTextNoRecordTakesIsRecordedAllTheSame(t *testing.T) {
	rules := gate.Rules{"notes": {}}
	var none *quietError
	note := map[string]any{"result_not_recorded": "text that is not valid Unicode cannot be kept in a log"}
	for name, c := range map[string]struct {
		result   any
		failure  error
		attempts int
		status   string
		kept     any
	}{
		"an accented letter cut at byte 300":       {nil, errors.New(strings.Repeat("a", 299) + "é y más"), 1, gate.Failed, strings.Repeat("a", 299)},
		"an accented letter cut after two tries":   {nil, errors.New(strings.Repeat("a", 269) + strings.Repeat("é", 20)), 2, gate.Failed, strings.Repeat("a", 269) + " (after 2 attempts)"},
		"an error in Latin-1":                      {nil, errors.New("exit 1: caf\xe9"), 1, gate.Failed, "exit 1: caf\ufffd"},
		"an error that is a nil pointer":           {nil, none, 1, gate.Failed, "<nil>"},
		"a result in Latin-1":                      {"caf\xe9", nil, 1, gate.Done, note},
		"a result in Latin-1, inside plain values": {map[string]any{"out": []any{"caf\xe9"}}, nil, 1, gate.Done, note},
	} {
		p := filepath.Join(t.TempDir(), "log.json")
		if err := Init(p); err != nil {
			t.Fatal(err)
		}
		id, err := Request(p, rules, "agent:a", "x", "notes", nil, ts(0))
		if err != nil {
			t.Fatal(err)
		}
		out, err := ActWith(p, rules, id, func(gate.RequestInfo) (any, error) { return c.result, c.failure }, Tries{Attempts: c.attempts}, ts(1))
		if err != nil || out.Ok != (c.failure == nil) {
			t.Errorf("%s: %+v, %v", name, out, err)
		}
		q, _ := Find(p, rules, id)
		log, _ := Load(p)
		detail := log[len(log)-1].Entry.(map[string]any)["detail"].(map[string]any)
		kept := detail["result"]
		if c.failure != nil {
			kept = detail["reason"]
		}
		if q.Status != c.status || !reflect.DeepEqual(kept, c.kept) {
			t.Errorf("%s: %s, %#v", name, q.Status, kept)
		}
	}
}
