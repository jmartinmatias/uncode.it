package keeper

// Back through the carry records (26 Dec 2026; specs/level-4/keeper/SPEC.md, "The carry record"). Since that
// day a carry record names what ended in the one file before it, so whoever looks for a request that ended
// longer ago goes back from one carry record to the one before. After the tests of the same names in
// implementations/python/level-4/keeper/test_keeper_rollover.py.

import (
	"bytes"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

// farBack is a log in more than ten files, all of them of the new form; the first call has a key.
func farBack(t *testing.T) (log, first string) {
	t.Helper()
	log = rollLog(t, 5)
	first = keyedCall(t, log, "agent:a", "first", 0)
	for n := 1; n < 16; n++ {
		note(t, log, n)
	}
	ask(t, log, "last", "notes", nil, 20)
	if len(must(Parts(log))(t)) <= 10 {
		t.Fatal(sizes(t, log))
	}
	return log, first
}

// The old form named every finished request of every file before: on 20 000 calls the carry records were 122
// of the 158 MB of the log, and the first action of a program read them all.
func TestTheCarryRecordDoesNotGrowWithTheLog(t *testing.T) {
	log, _ := farBack(t)
	all, small, large := 0, 1<<30, 0
	for n, part := range must(Parts(log))(t)[1:] {
		ended := len(gate.Carried(part)["ended"].([]any))
		if all += ended; ended > 3 {
			t.Fatal(n, ended)
		}
		if size := len(must(json.Marshal(part[0].Entry))(t)); n >= 2 {
			small, large = min(small, size), max(large, size)
		}
	}
	if all < 15 || large-small >= 1200 { // the sixteenth may have ended in the newest file
		t.Fatal(all, small, large)
	}
}

func TestALogOfTheOldFormGoesOnInTheNewOneAndNeverBack(t *testing.T) {
	log := rollLog(t, 5)
	writeForm(t, "old")
	first := keyedCall(t, log, "agent:a", "first", 0)
	for n := 1; n < 6; n++ {
		note(t, log, n)
	}
	writeForm(t, "new")
	names := nameIn(storedOf(t, log))
	files := map[string][]byte{}
	for n := 1; n < len(must(Parts(log))(t)); n++ {
		files[fmt.Sprintf("%s.%d", log, n)] = bytesOf(t, fmt.Sprintf("%s.%d", log, n))
	}
	for n := 6; n < 12; n++ {
		note(t, log, n)
		names += " " + nameIn(storedOf(t, log))
	}
	if !strings.HasPrefix(names, "rolled") || !strings.HasSuffix(names, "goes_on") || strings.Contains(names, "goes_on rolled") {
		t.Fatal(names)
	}
	for file, was := range files {
		if !bytes.Equal(bytesOf(t, file), was) {
			t.Fatal(file, "was written to")
		}
	}
	goodAudit(t, log, rollRules)
	wantFound(t, log, map[string]string{"agent:a/first": at(first, 1)})
	_, err := Act(log, rollRules, first, func(gate.RequestInfo) (any, error) { t.Error("it ran"); return nil, nil }, when(30))
	refused(t, err, "that request is done, not allowed")
	// a record of the old form after one of the new says it names everything, and nobody could hold it to that
	entry := entriesOf(t, log)[0].(map[string]any)
	d := entry["detail"].(map[string]any)
	ids := []any{}
	for _, row := range d["ended"].([]any) {
		ids = append(ids, row.(map[string]any)["id"])
	}
	delete(d, "ended")
	d["finished"], d["slips"], d["keys"], d["machines"] = map[string]any{"notes": map[string]any{"done": ids}}, []any{}, map[string]any{}, map[string]any{}
	writeLinks(t, log, "rolled", []any{entry}, nil)
	rulesFile := filepath.Join(filepath.Dir(log), "rules.json")
	os.WriteFile(rulesFile, []byte(rollRulesJSON), 0o644)
	bothRefuse(t, log, rulesFile, "the carry record names every finished request, and the one of the file before it does not (in "+log+")", true)
	if allCheckOut(log, rollRules, false) != "" {
		t.Fatal("it is taken for a log that checks out")
	}
}

func TestLookingBackReadsNoFurtherThanItMustAndEachFileOnce(t *testing.T) {
	log, first := farBack(t)
	newest, older := must(LoadRolled(log))(t), len(must(Parts(log))(t))-1
	lastID := gate.Carried(newest)["ended"].([]any)[0].(map[string]any)["id"].(string)
	past := NewPast(log)
	if must(past.Where(newest, lastID))(t) != older || len(past.held) != 0 {
		t.Fatal("the newest carry record names it: no other is read", len(past.held))
	}
	if rows := must(past.Keyed(newest, "agent:a", "first"))(t); fmt.Sprint(rows) != at(first, 1) || len(past.held) != older-1 { // the first file starts with no carry record
		t.Fatal(rows, len(past.held))
	}
	for n := 1; n <= older; n++ { // what this look has read it does not read again
		if err := os.Rename(fmt.Sprintf("%s.%d", log, n), fmt.Sprintf("%s.away.%d", log, n)); err != nil {
			t.Fatal(err)
		}
	}
	if must(past.Where(newest, first))(t) != 1 || must(past.took(newest, strings.Repeat("a", 64)))(t) || must(past.Steps(newest, "agent:a", "none"))(t) != 0 {
		t.Fatal("not what it was")
	}
	_, err := NewPast(log).Keyed(newest, "agent:a", "first")
	refused(t, err, fmt.Sprintf("log.json.%d is missing: the log goes on from it", older))
}

// openRow is an open request a carry record can hold, with this text as what was asked.
func openRow(text string) map[string]any {
	return map[string]any{"id": strings.Repeat("b", 64), "who": "agent:a", "what": "wire", "rule": "wires", "when": when(0), "data": text,
		"status": "waiting", "approvals": []any{}, "checked": nil}
}

func TestLookingBackFindsTheSameInAFileThatWasLaidOutByAnotherHand(t *testing.T) {
	log, first := farBack(t)
	file := log + ".5"
	good, head := bytesOf(t, file), storedOf(t, file)["head"].(string)
	read, ok := firstLink(file, 5, head)
	if !ok || !reflect.DeepEqual(read, must(LoadRolled(file))(t)[0]) {
		t.Fatal("a file as a keeper writes it is read by its start", ok)
	}
	var small, wide bytes.Buffer
	if json.Compact(&small, good) != nil || json.Indent(&wide, good, "", "  ") != nil {
		t.Fatal("no JSON")
	}
	for _, text := range [][]byte{small.Bytes(), wide.Bytes(), append(append([]byte{}, good...), "\n\n"...), append([]byte("\n"), good...)} {
		os.WriteFile(file, text, 0o644)
		if _, ok := firstLink(file, 5, head); ok {
			t.Fatalf("%.80q is taken for a file as a keeper writes it", text)
		}
		wantFound(t, log, map[string]string{"agent:a/first": at(first, 1)}) // the whole file is read
	}
	// what a keeper writes is read by its start, however long the first record is and wherever it is cut
	os.WriteFile(file, good, 0o644)
	for _, long := range []int{1, 90001, 1 << 19} {
		entries := entriesOf(t, file)
		entries[0].(map[string]any)["detail"].(map[string]any)["open"] = []any{openRow(strings.Repeat("\u20ac", long))}
		links, limit := must(chain.Build(entries))(t), 5
		for _, named := range []*int{nil, &limit} {
			other := filepath.Join(t.TempDir(), "other")
			if err := writeTo(other, links, nil, named); err != nil {
				t.Fatal(err)
			}
			if link, ok := firstLink(other, 5, chain.Head(links)); !ok || !reflect.DeepEqual(link, links[0]) {
				t.Fatal(long, ok)
			}
			if _, ok := firstLink(other, 6, chain.Head(links)); ok {
				t.Fatal("it is taken for file 6")
			}
			if _, ok := firstLink(other, 5, strings.Repeat("a", 64)); ok {
				t.Fatal("it is taken for a file that ends at another stamp")
			}
		}
	}
}

func TestLookingBackIsStoppedByAnOlderFileThatIsMissingChangedOrNotTheOne(t *testing.T) {
	log, first := farBack(t)
	newest, file := must(LoadRolled(log))(t), log+".5"
	good := bytesOf(t, file)
	swap := func(a, b string) []byte {
		if !bytes.Contains(good, []byte(a)) {
			t.Fatal(a)
		}
		return bytes.Replace(good, []byte(a), []byte(b), 1)
	}
	for _, c := range []struct {
		data  []byte
		words string
	}{
		{nil, "log.json.5 is missing: the log goes on from it"},
		{swap(`"who": "agent:a"`, `"who": "agent:z"`), "log.json.5: broken link at its first record: the carry record was changed"},
		{swap(`"file": 4`, `"file": 3`), "is not file 5 of the log"},
		{swap(`"how": "done"`, `"how": "over"`), "does not end at the stamp the file after it names"},
		{bytesOf(t, log+".6"), "does not end at the stamp the file after it names"},
		{[]byte{}, "log.json.5"},
		{good[:len(good)/2], "log.json.5"},
	} {
		os.Remove(file)
		if c.data != nil {
			os.WriteFile(file, c.data, 0o644)
		}
		_, err := NewPast(log).Keyed(newest, "agent:a", "first")
		refused(t, err, c.words)
		os.WriteFile(file, good, 0o644)
		wantFound(t, log, map[string]string{"agent:a/first": at(first, 1)})
	}
}

func TestARecordOfTheSecondFormInAnOlderFileIsRefusedInWordsWhenItsFinishedRequestsAreNotWellFormed(t *testing.T) {
	log, a, b := filepath.Join(t.TempDir(), "log.json"), strings.Repeat("a", 64), strings.Repeat("b", 64)
	of := func(detail map[string]any) []chain.Link {
		detail["kind"], detail["open"] = "carry", []any{}
		return must(chain.Build([]any{map[string]any{"who": "keeper", "what": "carry", "rule": "carry", "when": when(0), "detail": detail}}))(t)
	}
	look := func(finished any) ([]Ended, error) {
		old := of(map[string]any{"file": 1, "from": strings.Repeat("0", 64), "records": 3, "finished": finished, "slips": []any{}, "keys": map[string]any{}, "machines": map[string]any{}})
		os.Remove(log + ".2")
		if err := writeTo(log+".2", old, nil, nil); err != nil {
			t.Fatal(err)
		}
		return NewPast(log).StartsWith(of(map[string]any{"file": 2, "from": chain.Head(old), "records": 6, "ended": []any{}}), a)
	}
	type m = map[string]any
	if hits := must(look(m{"notes": m{"done": []any{a, b}}}))(t); len(hits) != 1 || hits[0].ID != a || hits[0].Rule != "notes" || hits[0].How != "done" {
		t.Fatal(hits)
	}
	for _, bad := range []any{1.5, []any{}, m{"notes": 1.5}, m{"notes": m{}}, m{"": m{"done": []any{a}}}, m{"notes": m{"over": []any{a}}}, m{"notes": m{"done": a}},
		m{"notes": m{"done": []any{}}}, m{"notes": m{"done": []any{1}}}, m{"notes": m{"done": []any{"x"}}}, m{"notes": m{"done": []any{b, a}}}, m{"notes": m{"done": []any{a, a}}}} {
		_, err := look(bad)
		words := "log.json.2 does not hold a log"
		if _, isMap := bad.(m); !isMap {
			words = "log.json.2 does not end at the stamp"
		}
		refused(t, err, words)
	}
}

func TestARefusalOfARequestThatEndedLongAgoIsToldByTheStartOfItsIDToo(t *testing.T) {
	inForms(t, testARefusalOfARequestThatEndedLongAgoIsToldByTheStartOfItsIDToo)
}

func testARefusalOfARequestThatEndedLongAgoIsToldByTheStartOfItsIDToo(t *testing.T, form string) {
	log, plain := rollLog(t, 4), rollLog(t)
	first := note(t, log, 0)
	note(t, plain, 0)
	for n := 1; n < 9; n++ {
		note(t, log, n)
	}
	act := func(path, prefix string) error {
		_, err := Act(path, rollRules, prefix, func(gate.RequestInfo) (any, error) { t.Error("it ran"); return nil, nil }, when(20))
		return err
	}
	for _, prefix := range []string{first, first[:12], first[:6]} {
		refused(t, act(log, prefix), "keeper: that request is done, not allowed")
		_, err := Answer(log, rollRules, "approve", prefix, "person:ana", "", when(20))
		refused(t, err, "gate: no approval needed")
		if q := must(Find(log, rollRules, prefix))(t); q.What != "note-0" {
			t.Fatal(q)
		}
	}
	for _, prefix := range []string{first[:5], strings.Repeat("0", 64), ""} {
		if a, b := act(log, prefix), act(plain, prefix); a == nil || b == nil || a.Error() != b.Error() {
			t.Fatal(prefix, a, b)
		}
	}
}
