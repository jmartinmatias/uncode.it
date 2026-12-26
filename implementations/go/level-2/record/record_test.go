package record

import (
	"errors"
	"maps"
	"testing"
	"time"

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
	if rc := ReceiptOf(log); rc != (Receipt{3, chain.Head(log), t0, t5, 3}) {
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

// 6 Dec 2026: a receipt gave no sign that the log held entries that are not records. It now counts
// the records; as plain data "records" is there only for such a log, so the shared vector stands.
func TestTheReceiptCountsTheRecordsOnlyWhenSomeEntriesAreNotRecords(t *testing.T) {
	log, _ := demo(t)
	if rc := ReceiptOf(log); rc.Records != 3 {
		t.Fatalf("records = %d", rc.Records)
	}
	if _, has := ReceiptOf(log).Value()["records"]; has {
		t.Fatal("a log of records only must keep the receipt it had")
	}
	if _, has := ReceiptOf(chain.Empty()).Value()["records"]; has {
		t.Fatal("the empty log must keep the receipt it had")
	}
	mixed, _ := chain.Append(log, "free text")
	if rc := ReceiptOf(mixed); rc.Count != 4 || rc.Records != 3 || rc.Value()["records"] != 3 {
		t.Fatalf("mixed receipt = %+v", rc)
	}
	lone, _ := chain.Append(chain.Empty(), "free text")
	if v := ReceiptOf(lone).Value(); v["records"] != 0 || v["count"] != 1 {
		t.Fatalf("lone receipt = %v", v)
	}
}

func TestTheLastRecordIsFoundBehindEntriesThatAreNotRecords(t *testing.T) {
	log, _ := demo(t)
	for _, e := range []any{"free text", map[string]any{"who": "a"}, nil} {
		log, _ = chain.Append(log, e)
	}
	if _, err := Add(log, mk(t, "a", "x", "r", t0, nil)); err != ErrBackwards {
		t.Fatalf("want ErrBackwards, got %v", err)
	}
	if next, err := Add(log, mk(t, "a", "x", "r", t5, nil)); err != nil || len(next) != 7 {
		t.Fatalf("the same second must be allowed: %v", err)
	}
}

// 6 Dec 2026: in Python and TypeScript every add read the whole log to find the time of the last
// record, so building a log took quadratic time. Go already walked back from the end; this keeps
// it so. The chain copies the log on every append, so the measure is a ratio against the chain:
// 4,000 adds may take no more than 3 times as long as 4,000 plain appends of the same records
// (4,000 and not 20,000 as in Python and TypeScript: under the race detector the chain's own
// copying makes 20,000 take two minutes).
func TestBuildingALongLogDoesNotTakeQuadraticTime(t *testing.T) {
	r := mk(t, "a", "x", "r", t0, nil)
	clock := func(step func([]chain.Link) ([]chain.Link, error)) time.Duration {
		log, start := chain.Empty(), time.Now()
		for i := 0; i < 4000; i++ {
			next, err := step(log)
			if err != nil {
				t.Fatal(err)
			}
			log = next
		}
		return time.Since(start)
	}
	plain := clock(func(log []chain.Link) ([]chain.Link, error) { return chain.Append(log, r.Value()) })
	if again := clock(func(log []chain.Link) ([]chain.Link, error) { return chain.Append(log, r.Value()) }); again < plain {
		plain = again
	}
	if adds := clock(func(log []chain.Link) ([]chain.Link, error) { return Add(log, r) }); adds > 3*plain {
		t.Fatalf("4,000 adds took %v, 4,000 plain appends %v", adds, plain)
	}
}

// 6 Dec 2026: hash reads every byte that is not UTF-8 as U+FFFD, so "pay \xff" and "pay \xfe" sealed
// alike and one could replace the other in a log without Verify noticing.
func TestTextThatIsNotValidUnicodeIsRefused(t *testing.T) {
	bad := "pay \xff"
	for i, a := range []Record{{"a" + bad, "x", "r", t0, nil}, {"a", bad, "r", t0, nil}, {"a", "x", "\xc3", t0, nil},
		{"a", "x", "r", t0, "note " + bad}, {"a", "x", "r", t0, map[string]any{"k": []any{"deep", map[string]any{"n": bad}}}},
		{"a", "x", "r", t0, map[string]any{"key" + bad: 1}}} {
		if _, err := Make(a.Who, a.What, a.Rule, a.When, a.Detail); !errors.Is(err, ErrNotUnicode) {
			t.Errorf("case %d: Make gave %v", i, err)
		}
		if a.Valid() {
			t.Errorf("case %d: Valid said true", i)
		}
		log, _ := demo(t)
		if _, err := Add(log, a); !errors.Is(err, ErrNotARecord) {
			t.Errorf("case %d: Add gave %v", i, err)
		}
		slipped, _ := chain.Append(log, a.Value())
		if c := Verify(slipped); c != (Check{false, 3, "not a record"}) {
			t.Errorf("case %d: Verify gave %+v", i, c)
		}
		if rc := ReceiptOf(slipped); rc.Records != 3 || rc.Count != 4 {
			t.Errorf("case %d: receipt %+v", i, rc)
		}
	}
	if _, err := Make("a", "pay \U0001F600 \ufffd", "r", t0, map[string]any{"é": "ü"}); err != nil {
		t.Fatalf("valid text was refused: %v", err)
	}
}

func nested(depth int, leaf any, objects bool) any {
	v := leaf
	for i := 0; i < depth; i++ {
		if objects {
			v = map[string]any{"k": v}
		} else {
			v = []any{v}
		}
	}
	return v
}

// 7 Dec 2026: how deep the detail may be.
func TestDetailUpToTheLimitIsRecordedAndChecksOut(t *testing.T) {
	if MaxDetailDepth != 198 {
		t.Fatalf("MaxDetailDepth is %d", MaxDetailDepth)
	}
	for _, objects := range []bool{false, true} {
		for _, depth := range []int{MaxDetailDepth - 1, MaxDetailDepth} {
			r := mk(t, "a", "x", "r", t5, nested(depth, "a", objects))
			log, _ := demo(t)
			log, err := Add(log, r)
			if err != nil || !r.Valid() || Verify(log) != (Check{true, -1, ""}) || len(By(log, "detail", nested(depth, "a", objects))) != 1 {
				t.Errorf("detail %d deep: %v, %+v", depth, err, Verify(log))
			}
			if _, err := Make("a", "x", "r", t5, nested(depth, "\xff", objects)); !errors.Is(err, ErrNotUnicode) {
				t.Errorf("text that is not valid %d levels down: %v", depth, err)
			}
			if (Record{"a", "x", "r", t5, nested(depth, "\xff", objects)}).Valid() {
				t.Errorf("text that is not valid %d levels down is a record", depth)
			}
		}
	}
	// shared vector: the same in Python and TypeScript
	log, err := Add(chain.Empty(), mk(t, "a", "x", "r", t0, nested(MaxDetailDepth, "a", false)))
	if err != nil || chain.Head(log) != "ec4769db9ef80c12d7b6f5a9cc9c9b8fe2db5c0dcf5e1a8eb683cf2cf58532d7" {
		t.Errorf("shared vector: %v, %s", err, chain.Head(log))
	}
}

// Text that is not valid was taken when it lay more than 1000 levels down, and Python stopped with a
// bare RecursionError on valid detail about 490 levels deep.
func TestDetailDeeperThanTheLimitIsRefused(t *testing.T) {
	if ErrTooDeep.Error() != "record: detail nested deeper than 198 lists and objects cannot be recorded" {
		t.Error(ErrTooDeep)
	}
	for _, depth := range []int{199, 200, 201, 480, 600, 1001, 100_000} {
		for _, objects := range []bool{false, true} {
			for _, leaf := range []any{"a", "\xff", 1} {
				detail := nested(depth, leaf, objects)
				if _, err := Make("a", "x", "r", t5, detail); !errors.Is(err, ErrTooDeep) {
					t.Errorf("depth %d: Make gave %v", depth, err)
				}
				x := Record{"a", "x", "r", t5, detail}
				log, _ := demo(t)
				if _, err := Add(log, x); x.Valid() || !errors.Is(err, ErrNotARecord) {
					t.Errorf("depth %d: Add gave %v", depth, err)
				}
				if _, err := chain.Append(log, x.Value()); err == nil {
					t.Errorf("depth %d: the chain sealed it", depth)
				}
				slipped := append(log[:len(log):len(log)], chain.Link{Entry: x.Value(), Prev: chain.Head(log), Seal: "0"})
				if c := Verify(slipped); c.Ok || c.At != 3 {
					t.Errorf("depth %d: Verify gave %+v", depth, c)
				}
				if rc := ReceiptOf(slipped); rc.Records != 3 || len(By(slipped, "who", "a")) != 0 {
					t.Errorf("depth %d: receipt %+v", depth, rc)
				}
			}
		}
	}
}

// Detail that holds itself passed Make, and Add then ended the process with a stack overflow.
func TestDetailThatHoldsItselfIsRefused(t *testing.T) {
	loop := []any{"a", nil}
	loop[1] = loop
	if _, err := Make("a", "x", "r", t5, loop); !errors.Is(err, ErrTooDeep) {
		t.Errorf("Make gave %v", err)
	}
	if _, err := Add(chain.Empty(), Record{"a", "x", "r", t5, loop}); !errors.Is(err, ErrNotARecord) {
		t.Errorf("Add gave %v", err)
	}
}

// 25 Dec 2026.
func TestRecordsTheCallerHasCheckedAreNotCheckedAgain(t *testing.T) {
	log, rs := demo(t)
	early, err := chain.Append(log, rs[0].Value())
	if err != nil {
		t.Fatal(err)
	}
	for known := range 4 {
		if c := Verify(log, known); !c.Ok {
			t.Fatal(known, c)
		}
		for at := range log {
			entries := chain.Entries(log)
			more := maps.Clone(rs[at].Value())
			more["more"] = 1
			entries[at] = more
			worse, err := chain.Build(entries)
			if err != nil {
				t.Fatal(err)
			}
			want := Check{Ok: true, At: -1}
			if at >= known {
				want = Check{At: at, Reason: "not a record"}
			}
			if got := Verify(worse, known); got != want {
				t.Fatalf("known %d, changed %d: %+v", known, at, got)
			}
		}
	}
	if c := Verify(early, 3); c != (Check{At: 3, Reason: "time goes backwards"}) || c != Verify(early) { // the time goes on from them
		t.Fatalf("%+v", c)
	}
}
