package keeper

// What is sealed is what the file will hold (24 Dec 2026). The seal was made over the value as
// handed in, and a nil slice, a nil map or a float32 is another value in JSON: the call was
// answered as done and the log never checked out again.

import (
	"bytes"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

func TestAValueThatJSONWritesAsAnotherValueIsSealedAsTheFileWillHoldIt(t *testing.T) {
	rules := gate.Rules{"notes": {}, "tested": {Check: true}}
	var rows []any
	odd := map[string]any{"rows": rows, "meta": map[string]any(nil), "rate": float32(0.1), "list": []any{rows, 1}}
	want := map[string]any{"rows": nil, "meta": nil, "rate": 0.1, "list": []any{nil, 1.0}}
	p := filepath.Join(t.TempDir(), "log.json")
	ok := func(_ any, err error) {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
	}
	ok(nil, Init(p))
	asked, err := Request(p, rules, "agent:a", "asked", "notes", odd, ts(0))
	ok(nil, err)
	if q, err := Find(p, rules, asked); err != nil || !reflect.DeepEqual(q.Data, want) {
		t.Errorf("asked with %v, %v", q.Data, err)
	}
	ok(Act(p, rules, asked, func(gate.RequestInfo) (any, error) { return odd, nil }, ts(1)))
	bare, err := Request(p, rules, "agent:a", "a bare nil slice", "notes", nil, ts(1))
	ok(nil, err)
	ok(Act(p, rules, bare, func(gate.RequestInfo) (any, error) { return rows, nil }, ts(1)))
	left, err := Request(p, rules, "agent:a", "resolved", "notes", nil, ts(2))
	ok(nil, err)
	ok(UpdateWith(p, rules, func(log []chain.Link) ([]chain.Link, error) { return gate.Start(rules, log, left, ts(3)) }))
	ok(Resolve(p, rules, left, "person:b", odd, "", ts(4)))
	looked, err := Request(p, rules, "agent:a", "checked", "tested", nil, ts(5))
	ok(nil, err)
	ok(Check(p, rules, looked, "person:b", func(gate.RequestInfo) (bool, any) { return true, odd }, "", ts(6)))
	ok(Submit(p+".inbox", "agent:a", "slip", "notes", odd, ts(7)))
	if took, err := Ingest(p, rules, p+".inbox", nil, ts(8)); err != nil || len(took.Taken) != 1 || len(took.Refused) != 0 {
		t.Errorf("ingest: %+v, %v", took, err)
	}
	ok(Request(p, rules, "agent:a", "and the log goes on", "notes", nil, ts(9)))
	if v := Audit(p, rules); !v.Ok {
		t.Errorf("audit: %+v", v)
	}
	log, _ := Load(p)
	if got := log[2].Entry.(map[string]any)["detail"].(map[string]any)["result"]; !reflect.DeepEqual(got, want) {
		t.Errorf("the result recorded is %v", got)
	}
}

func TestAChangeThatAddsSuchAValueItselfIsRefusedAndTheLogStays(t *testing.T) {
	rules := gate.Rules{"notes": {}}
	p := filepath.Join(t.TempDir(), "log.json")
	if err := Init(p); err != nil {
		t.Fatal(err)
	}
	before, _ := os.ReadFile(p)
	for _, odd := range []any{[]any(nil), map[string]any(nil), map[string]any{"a": []any{float32(0.1)}}} {
		_, err := UpdateWith(p, rules, func(log []chain.Link) ([]chain.Link, error) {
			return gate.Request(rules, log, "agent:a", "x", "notes", ts(0), odd)
		})
		if err == nil || !strings.Contains(err.Error(), "cannot be kept in a log as it is") {
			t.Errorf("%#v: %v", odd, err)
		}
	}
	if after, _ := os.ReadFile(p); !bytes.Equal(before, after) {
		t.Error("the log changed")
	}
	// a float32 that JSON writes as the same number is taken, as before
	if _, err := UpdateWith(p, rules, func(log []chain.Link) ([]chain.Link, error) {
		return gate.Request(rules, log, "agent:a", "x", "notes", ts(0), []any{float32(0.5), float32(3), []any{}, map[string]any{}})
	}); err != nil || !Audit(p, rules).Ok {
		t.Errorf("a float32 that reads back as it was: %v", err)
	}
}
