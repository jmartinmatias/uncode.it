package toolbox

import (
	"errors"
	"strings"
	"testing"
)

// Retry had no test in Go until 29 Nov 2026; this is the Python test, and one case more.
func TestRetryAsksOnceMoreAfterARealFailureOfARepeatableTool(t *testing.T) {
	p, rules := setup(t)
	tries, sent := 0, []any{}
	email := func(args any) (any, error) {
		tries++
		if tries <= 2 {
			return nil, errors.New("mail server down")
		}
		sent = append(sent, args)
		return "sent", nil
	}
	box, err := New(p, rules, "agent:a", map[string]Tool{
		"email": {Fn: email, Rule: "free", Repeatable: true},
		"pay":   {Fn: func(a any) (any, error) { return a, nil }, Rule: "free"},
	})
	if err != nil {
		t.Fatal(err)
	}
	if s, _ := box.Call("email", "hi", "e"); s.Status != "failed" {
		t.Fatalf("first: %s", s.Status)
	}
	again, err := box.Retry("e")
	if err != nil || again.Status != "allowed" || again.Key != "e" || again.Args != "hi" {
		t.Fatalf("retry: %+v %v", again, err)
	}
	if s, _ := box.Call("email", "hi", "e"); s.Status != "failed" {
		t.Fatalf("second: %s", s.Status)
	}
	if _, err := box.Retry("e"); err != nil {
		t.Fatal(err)
	}
	if s, _ := box.Call("email", "hi", "e"); s.Status != "done" || len(sent) != 1 {
		t.Fatalf("third: %s, sent %v", s.Status, sent)
	}
	for _, c := range []struct {
		do   func() error
		want string
	}{
		{func() error { _, err := box.Retry("e"); return err }, "not failed"},
		{func() error { _, err := box.Retry("nothing"); return err }, "no call"},
		{func() error { box.Call("pay", 1, "p"); _, err := box.Retry("p"); return err }, "not repeatable"},
	} {
		if err := c.do(); err == nil || !strings.Contains(err.Error(), c.want) {
			t.Fatalf("want %q, got %v", c.want, err)
		}
	}

	// Another requester's toolbox on the same log, with the same tools: its failed call is not
	// this one's to retry, and asking must not crash (until 29 Nov 2026 it dereferenced nil).
	other, _ := New(p, rules, "agent:b", map[string]Tool{
		"email": {Fn: func(any) (any, error) { return nil, errors.New("down") }, Rule: "free", Repeatable: true},
	})
	if s, _ := other.Call("email", "x", "shared"); s.Status != "failed" {
		t.Fatalf("other: %s", s.Status)
	}
	if _, err := box.Retry("shared"); err == nil {
		t.Fatal("retried another requester's call")
	}
}
