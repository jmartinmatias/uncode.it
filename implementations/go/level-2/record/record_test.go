package record

import (
	"errors"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
)

const t0, t5 = "2026-11-22T10:00:00Z", "2026-11-22T10:05:00Z"

func mk(t *testing.T, who, what, rule, when string, detail any) Record {
	t.Helper()
	r, err := Make(who, what, rule, when, detail)
	if err != nil {
		t.Fatal(err)
	}
	return r
}

func demo(t *testing.T) ([]chain.Link, [3]Record) {
	t.Helper()
	rs := [3]Record{
		mk(t, "agent:support-1", "refund order 1042", "refunds-under-50", t0, map[string]any{"amount": 12.5}),
		mk(t, "person:ana", "approve refund 1042", "four-eyes", t5, nil),
		mk(t, "agent:support-1", "send refund 1042", "approved-refunds", t5, map[string]any{"amount": 12.5}),
	}
	log := chain.Empty()
	for _, r := range rs {
		next, err := Add(log, r)
		if err != nil {
			t.Fatal(err)
		}
		log = next
	}
	return log, rs
}

func h(t *testing.T, v any) string {
	t.Helper()
	s, err := hash.Hash(v)
	if err != nil {
		t.Fatal(err)
	}
	return s
}

func TestSharedVectors(t *testing.T) {
	log, rs := demo(t)
	if got := h(t, rs[0].Value()); got != "4f8a66b2be788b97984439f4e17f0005c296cd207e19fb93e353914d2edd5193" {
		t.Errorf("record hash = %s", got)
	}
	if got := chain.Head(log); got != "8daa09edd8120bdd7e668ad95b054e7928b0d8521c0f8d278567f5326a346d34" {
		t.Errorf("head = %s", got)
	}
	if got := h(t, ReceiptOf(log).Value()); got != "5af59cef1042e9a9382a9fcf4e1b54a25d1eca12a17c182f3c776c80a8d96a49" {
		t.Errorf("receipt hash = %s", got)
	}
}

func TestLogChecksOutAndReceipt(t *testing.T) {
	log, _ := demo(t)
	if c := Verify(log); c != (Check{true, -1, ""}) || !Verify(chain.Empty()).Ok {
		t.Fatalf("check = %+v", c)
	}
	if rc := ReceiptOf(log); rc != (Receipt{3, chain.Head(log), t0, t5}) {
		t.Fatalf("receipt = %+v", rc)
	}
	if rc := ReceiptOf(chain.Empty()); rc.Count != 0 || rc.Head != chain.Genesis || rc.Value()["from"] != nil {
		t.Fatalf("empty receipt = %+v", rc)
	}
}

func TestBadRecordsAreRefused(t *testing.T) {
	for _, a := range [][4]string{{"", "x", "r", t0}, {"a", "", "r", t0}, {"a", "x", "", t0}, {"a", "x", "r", "22/11/2026"},
		{"a", "x", "r", "2026-11-22 10:00:00"}, {"a", "x", "r", "2026-11-22T10:00:00+01:00"},
		{"a", "x", "r", "２０２６-11-22T10:00:00Z"}, {"a", "x", "r", t0 + "\n"}, {"a", "x", "r", ""}} {
		if _, err := Make(a[0], a[1], a[2], a[3], nil); err == nil {
			t.Errorf("Make(%q) was accepted", a)
		}
	}
	log, _ := demo(t)
	if _, err := Add(log, Record{Who: "a"}); !errors.Is(err, ErrNotARecord) {
		t.Errorf("a half-filled record was added: %v", err)
	}
}

func TestTimeCannotGoBackwards(t *testing.T) {
	log, _ := demo(t)
	if _, err := Add(log, mk(t, "a", "x", "r", "2026-11-22T09:59:59Z", nil)); !errors.Is(err, ErrBackwards) {
		t.Fatalf("want ErrBackwards, got %v", err)
	}
	same, err := Add(log, mk(t, "a", "x", "r", t5, nil))
	if err != nil || !Verify(same).Ok || len(log) != 3 {
		t.Fatal("the same second must be allowed, and the old log left alone")
	}
}

func TestProblemsAreFound(t *testing.T) {
	log, _ := demo(t)
	forged := append([]chain.Link{}, log...)
	eve := mk(t, "person:eve", "approve refund 1042", "four-eyes", t5, nil)
	forged[1].Entry = eve.Value()
	if c := Verify(forged); c != (Check{false, 1, "broken link"}) {
		t.Errorf("edited record: %+v", c)
	}
	text, _ := chain.Append(log, "free text")
	if c := Verify(text); c != (Check{false, 3, "not a record"}) {
		t.Errorf("free text: %+v", c)
	}
	extra := eve.Value()
	extra["extra"] = 1
	six, _ := chain.Append(log, extra)
	if c := Verify(six); c != (Check{false, 3, "not a record"}) {
		t.Errorf("six fields: %+v", c)
	}
	late, _ := chain.Append(log, mk(t, "a", "x", "r", "2026-11-22T09:00:00Z", nil).Value())
	if c := Verify(late); c != (Check{false, 3, "time goes backwards"}) {
		t.Errorf("late record: %+v", c)
	}
}

func TestWhoDidWhat(t *testing.T) {
	log, rs := demo(t)
	if len(By(log, "who", "agent:support-1")) != 2 || len(By(log, "who", "nobody")) != 0 ||
		len(By(log, "detail", map[string]any{"amount": 12.5})) != 2 {
		t.Fatal("By gave the wrong records")
	}
	if got := By(log, "rule", "four-eyes"); len(got) != 1 || got[0].Who != rs[1].Who {
		t.Fatalf("By rule = %+v", got)
	}
}

func TestADetailThatCannotBeHashedIsRefused(t *testing.T) {
	if _, err := Add(chain.Empty(), mk(t, "a", "x", "r", t0, func() {})); err == nil {
		t.Fatal("a function as detail must be refused")
	}
}

// Found by scripts/record_diff.py (29 Nov 2026): Go took the first or last entry only, so a
// non-record at either end hid every time; Python crashed and TypeScript read a time out of
// whatever was there.
func TestALogWithEntriesThatAreNotRecordsUsesItsRecordsOnly(t *testing.T) {
	_, rs := demo(t)
	log := chain.Empty()
	for _, e := range []any{map[string]any{"who": "agent:support-1"}, rs[0].Value(), rs[1].Value(), "free text"} {
		var err error
		if log, err = chain.Append(log, e); err != nil {
			t.Fatal(err)
		}
	}
	if got := By(log, "who", "agent:support-1"); len(got) != 1 || got[0].What != rs[0].What {
		t.Fatalf("By = %+v", got)
	}
	if rc := ReceiptOf(log); rc.Count != 4 || rc.From != rs[0].When || rc.To != rs[1].When {
		t.Fatalf("receipt = %+v", rc)
	}
	if _, err := Add(log, mk(t, "a", "x", "r", rs[0].When, nil)); err != ErrBackwards {
		t.Fatalf("a record dated before the last record must be refused, got %v", err)
	}
	lone, _ := chain.Append(chain.Empty(), "free text")
	if v := ReceiptOf(lone).Value(); v["from"] != nil || v["to"] != nil {
		t.Fatalf("a log with no record has no times, got %v", v)
	}
}
