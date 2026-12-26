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
	"sort"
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
	sort.Slice(ids, func(a, b int) bool { return ids[a].(string) < ids[b].(string) })
	delete(d, "ended")
	delete(d, "first")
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
		// (26 Dec 2026, a second reader) sealed again, it is a good record by itself: but it is not the one file 6 names
		{resealed(t, good, func(d map[string]any) { d["ended"] = []any{} }), "log.json.5 does not start with the record the file after it names"},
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

// resealed is the bytes of a file whose first record is changed so and sealed again; the rest of it, its
// last stamp too, is as it was.
func resealed(t *testing.T, data []byte, change func(d map[string]any)) []byte {
	t.Helper()
	var stored map[string]any
	if err := json.Unmarshal(data, &stored); err != nil {
		t.Fatal(err)
	}
	link := stored["goes_on"].([]any)[0].(map[string]any)
	change(link["entry"].(map[string]any)["detail"].(map[string]any))
	link["seal"] = must(chain.Build([]any{link["entry"]}))(t)[0].Seal
	return append(must(json.MarshalIndent(stored, "", " "))(t), '\n')
}

func TestFindTellsNothingOfARequestWhoseFileWasCut(t *testing.T) {
	inForms(t, testFindTellsNothingOfARequestWhoseFileWasCut)
}

func testFindTellsNothingOfARequestWhoseFileWasCut(t *testing.T, form string) {
	// (26 Dec 2026) It read the file and did not ask whether it is the one the log goes on from: one cut before the
	// end of the request told that the request, done long ago, was still waiting to be carried out.
	log := rollLog(t, 4)
	first := note(t, log, 0)
	for n := 1; n < 9; n++ {
		note(t, log, n)
	}
	if q := must(Find(log, rollRules, first))(t); q.Status != gate.Done {
		t.Fatal(q)
	}
	if err := Save(log+".1", must(Load(log + ".1"))(t)[:1]); err != nil {
		t.Fatal(err)
	}
	for _, prefix := range []string{first, first[:8]} {
		_, err := Find(log, rollRules, prefix)
		refused(t, err, "log.json.1 does not end at the stamp the file after it names")
	}
}

func TestASlipAnOlderFileNoLongerNamesIsNotTakenASecondTime(t *testing.T) {
	// The file that says the slip was taken is changed and sealed again, the slip handed in once more, and the file put back.
	log, inbox := rollLog(t, 4), filepath.Join(t.TempDir(), "in")
	must(Submit(inbox, "agent:a", "handed in", "notes", map[string]any{"n": 1}, when(0)))(t)
	name := filepath.Join(inbox, must(os.ReadDir(inbox))(t)[0].Name())
	slip := bytesOf(t, name)
	taken := must(Ingest(log, rollRules, inbox, nil, when(0)))(t).Taken
	must(Act(log, rollRules, taken[0].ID, func(gate.RequestInfo) (any, error) { return 1, nil }, when(0)))(t)
	for n := 1; n < 9; n++ {
		note(t, log, n)
	}
	file := ""
	for n := 2; file == ""; n++ {
		if name := fmt.Sprintf("%s.%d", log, n); bytes.Contains(bytesOf(t, name), []byte(`"slip": "`+taken[0].Slip)) {
			file = name
		}
	}
	good, was := bytesOf(t, file), bytesOf(t, log)
	os.WriteFile(file, resealed(t, good, func(d map[string]any) {
		kept := []any{}
		for _, row := range d["ended"].([]any) {
			if _, has := row.(map[string]any)["slip"]; !has {
				kept = append(kept, row)
			}
		}
		d["ended"] = kept
	}), 0o644)
	os.WriteFile(name, slip, 0o644)
	_, err := Ingest(log, rollRules, inbox, nil, when(20))
	refused(t, err, "does not start with the record the file after it names")
	if !bytes.Equal(bytesOf(t, log), was) || !bytes.Equal(bytesOf(t, name), slip) {
		t.Fatal("something was written")
	}
	os.WriteFile(file, good, 0o644)
	if known := must(Ingest(log, rollRules, inbox, nil, when(20)))(t).Known; known != 1 || !bytes.Equal(bytesOf(t, log), was) {
		t.Fatal("it was taken a second time")
	}
}

func TestAWriterWhoseLockWasDeletedLeavesTheFilesOfALogAnotherRolledOver(t *testing.T) {
	// Until 26 Dec 2026 it put the other's new file in the place of the full one, said that nothing was written, and
	// the records of the full file were gone. Not seen: its lock stands there again when it looks.
	for seen, words := range map[bool]string{true: "was taken from this writer before it saved", false: "was written by another writer while this one was at work; nothing was written"} {
		log := rollLog(t, 6)
		note(t, log, 0)
		note(t, log, 1)
		full := bytesOf(t, log)
		_, err := UpdateWith(log, rollRules, func(links []chain.Link) ([]chain.Link, error) {
			lock := bytesOf(t, log+".lock")
			os.Remove(log + ".lock")
			must(Request(log, rollRules, "agent:b", "other", "notes", nil, when(2)))(t)
			if !seen {
				os.WriteFile(log+".lock", lock, 0o644)
			}
			return gate.Request(rollRules, links, "agent:a", "late", "notes", when(3), nil)
		})
		refused(t, err, words)
		if !bytes.Equal(bytesOf(t, log+".1"), full) || namesIn(t, filepath.Dir(log)) != "log.json log.json.1" {
			t.Fatal("the full file is not as it was")
		}
		goodAudit(t, log, rollRules)
		if asked := must(Requests(log, rollRules))(t); len(asked) != 3 || asked[2].What != "other" {
			t.Fatal(asked)
		}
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
		return NewPast(log).StartsWith(of(map[string]any{"file": 2, "from": chain.Head(old), "first": old[0].Seal, "records": 6, "ended": []any{}}), a)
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
