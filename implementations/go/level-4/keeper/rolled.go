package keeper

// A log in several files (7 Dec 2026; specs/level-4/keeper/SPEC.md, "A log in several files"; the
// rules are proved in Lean on a model, `keeper_roll_*` in proofs/lean/Uncode/Level4.lean, and this
// code is tested against them). A log whose file names a limit goes on in a new file once the file
// holds that many records. The old file becomes <log>.<n>; the new file starts with a carry
// record and keeps its links under "rolled". The steps of a roll-over and what a kill leaves at
// each of them are in specs/level-neg2/STORAGE.md, "A log that goes on in a new file".

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"sort"
	"strconv"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-2/record"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
)

// DefaultLimit is how many records a file of a log may hold before the keeper goes on in a new
// file, for a log whose own file names no limit. 0: such a log never rolls over. (The owner's
// default is 1000. It is not switched on here: level 5 reads a log in several files since
// 7 Dec 2026, and switching the default on is left to the owner's word.)
var DefaultLimit = 0

var errLimit = errors.New("keeper: a limit is a whole number of records, at least 2, or 0 for a log that never rolls over")

// limitOK: a limit is a whole number of records, at least 2, or 0 for a log that never rolls over.
func limitOK(limit int) bool {
	return limit == 0 || (limit >= 2 && int64(limit) <= maxWhole)
}

// limitOf is the limit a caller named, nil when it named none.
func limitOf(limit []int) (*int, error) {
	if len(limit) == 0 {
		return nil, nil
	}
	if !limitOK(limit[0]) {
		return nil, errLimit
	}
	named := limit[0]
	return &named, nil
}

// whole reads a count out of a carry record: read from a file it is a float64.
func whole(x any) int {
	switch n := x.(type) {
	case float64:
		return int(n)
	case int:
		return n
	}
	return 0
}

func isStamp(x any) bool {
	s, isText := x.(string)
	return isText && len(s) == 64 && strings.Trim(s, "0123456789abcdef") == ""
}

// writtenWhole reads a number as it stands in the file: a whole number written without a
// fraction or an exponent (2, not 2.0), which is what the Python keeper takes for one.
func writtenWhole(x any) (int64, bool) {
	text, isNumber := x.(json.Number)
	if !isNumber {
		return 0, false
	}
	n, err := strconv.ParseInt(string(text), 10, 64)
	return n, err == nil
}

// carryOK says whether the detail of a carry record has the keeper's own fields; the gate judges
// the rest. first is the record as it is written in the file.
func carryOK(d map[string]any, first json.RawMessage) bool {
	dec := json.NewDecoder(bytes.NewReader(first))
	dec.UseNumber()
	var entry map[string]any
	if dec.Decode(&entry) != nil {
		return false
	}
	written, _ := entry["detail"].(map[string]any)
	file, a := writtenWhole(written["file"])
	records, b := writtenWhole(written["records"])
	rows, c := d["open"].([]any)
	_, e := d["finished"].(map[string]any)
	slips, f := d["slips"].([]any)
	if !a || !b || !c || !e || !f || file < 1 || records < file || !isStamp(d["from"]) {
		return false
	}
	for _, row := range rows {
		if _, isRow := row.(map[string]any); !isRow {
			return false
		}
	}
	last := ""
	for _, x := range slips {
		id, _ := x.(string)
		if !isStamp(x) || id <= last {
			return false
		}
		last = id
	}
	return keysOK(written["keys"], file) && machinesOK(written["machines"], file)
}

// fileOK: the number of an older file, as it is written: a whole number from 1 to top.
func fileOK(x any, top int64) (int64, bool) {
	n, isWhole := writtenWhole(x)
	return n, isWhole && n >= 1 && n <= top
}

// keysOK: {who: {key: [[id, file], ...]}}: no empty part, and the files of one key never go down.
func keysOK(x any, top int64) bool {
	keys, isMap := x.(map[string]any)
	if !isMap {
		return false
	}
	for who, item := range keys {
		by, isMap := item.(map[string]any)
		if who == "" || !isMap || len(by) == 0 {
			return false
		}
		for _, item := range by {
			ended, isList := item.([]any)
			if !isList || len(ended) == 0 {
				return false
			}
			last := int64(0)
			for _, item := range ended {
				pair, isList := item.([]any)
				if !isList || len(pair) != 2 || !isStamp(pair[0]) {
					return false
				}
				n, good := fileOK(pair[1], top)
				if !good || n < last {
					return false
				}
				last = n
			}
		}
	}
	return true
}

// machinesOK: {who: {machine: {last, file, steps}}}: the id of the last step, its file, how many steps.
func machinesOK(x any, top int64) bool {
	machines, isMap := x.(map[string]any)
	if !isMap {
		return false
	}
	for who, item := range machines {
		by, isMap := item.(map[string]any)
		if who == "" || !isMap || len(by) == 0 {
			return false
		}
		for _, item := range by {
			m, isMap := item.(map[string]any)
			if !isMap || len(m) != 3 || !isStamp(m["last"]) {
				return false
			}
			steps, isWhole := writtenWhole(m["steps"])
			if _, good := fileOK(m["file"], top); !good || !isWhole || steps < 1 {
				return false
			}
		}
	}
	return true
}

// FirstForm is what a file is refused with when its carry record is of the form of the morning of
// 7 Dec 2026, before it held the keys and the machines.
const FirstForm = `starts with a carry record of the first form, without "keys" and "machines": no released keeper wrote that form, and this keeper does not read it`

// firstForm says whether a carry record is of that form.
func firstForm(d map[string]any) bool {
	_, keys := d["keys"]
	_, machines := d["machines"]
	return !keys && !machines
}

// saysCarry says whether a record as it is written in a file is this carry record, and one the file may
// hold: the numbers of the keeper's own fields must be whole numbers as written (carryOK).
func saysCarry(text []byte, given any) bool {
	rest, same := says(text, given, 0)
	entry, _ := given.(map[string]any)
	detail, _ := entry["detail"].(map[string]any)
	return same && len(bytes.TrimLeft(rest, space)) == 0 &&
		unkept(map[string]any{"detail": map[string]any{"open": detail["open"]}}, linkDepth-1) == ""
}

const (
	space = " \t\r\n"
	asked = -1 // where says stands inside `open`, which holds what callers asked: any number may stand there
)

// says reads one value of JSON, known to be well formed, and gives what follows it and whether it is v. Its
// text is walked along v, so nothing is built of it. at is how many lists and objects of the carry
// record it lies in, or asked.
func says(text []byte, v any, at int) (rest []byte, same bool) {
	text = bytes.TrimLeft(text, space)
	// sign takes one sign, or a word, off what is left
	sign := func(w string) bool {
		text = bytes.TrimLeft(text, space)
		if !bytes.HasPrefix(text, []byte(w)) {
			return false
		}
		text = text[len(w):]
		return true
	}
	inside := func(name string) int {
		if at == asked || at == 1 && name == "open" {
			return asked
		}
		return at + 1
	}
	switch x := v.(type) {
	case nil:
		same = sign("null")
		return text, same
	case bool:
		same = sign(strconv.FormatBool(x))
		return text, same
	case float64:
		n := 0
		for n < len(text) && strings.IndexByte("0123456789-+.eE", text[n]) >= 0 {
			n++
		}
		if whole, err := strconv.ParseInt(string(text[:n]), 10, 64); err == nil {
			return text[n:], float64(whole) == x
		}
		f, err := strconv.ParseFloat(string(text[:n]), 64)
		return text[n:], err == nil && at == asked && f == x
	case string:
		s, rest := jsonText(text)
		return rest, rest != nil && string(s) == x
	case []any:
		if !sign("[") {
			return nil, false
		}
		for i, item := range x {
			if i > 0 && !sign(",") {
				return nil, false
			}
			if text, same = says(text, item, inside("")); !same {
				return nil, false
			}
		}
		same = sign("]")
		return text, same
	case map[string]any:
		if !sign("{") {
			return nil, false
		}
		seen := make(map[string]bool, len(x))
		for i := range len(x) {
			if i > 0 && !sign(",") {
				return nil, false
			}
			name, rest := jsonText(bytes.TrimLeft(text, space))
			item, has := x[string(name)]
			if text = rest; rest == nil || !has || seen[string(name)] || !sign(":") {
				return nil, false
			}
			seen[string(name)] = true
			if text, same = says(text, item, inside(string(name))); !same {
				return nil, false
			}
		}
		same = sign("}")
		return text, same
	}
	return nil, false
}

// jsonText reads the JSON text that stands first in text: what it says, and what follows it. rest is nil
// when no text stands there.
func jsonText(text []byte) (s, rest []byte) {
	if len(text) == 0 || text[0] != '"' {
		return nil, nil
	}
	end, escaped := 1, false
	for ; end < len(text) && text[end] != '"'; end++ {
		if text[end] == '\\' {
			end, escaped = end+1, true
		}
	}
	if end >= len(text) {
		return nil, nil
	}
	if !escaped {
		return text[1:end], text[end+1:]
	}
	var read string
	if json.Unmarshal(text[:end+1], &read) != nil {
		return nil, nil
	}
	return []byte(read), text[end+1:]
}

// slipMade is the id of the slip that Ingest made this request of, or "" when it made it of none:
// the data is exactly {slip, asked_at, payload} and, put back together as a slip, has that very id.
func slipMade(who, what, rule, data any) string {
	d, isMap := data.(map[string]any)
	payload, a := d["payload"]
	asked, b := d["asked_at"]
	if !isMap || len(d) != 3 || !a || !b {
		return ""
	}
	id, err := hash.Hash(map[string]any{"who": who, "what": what, "rule": rule, "data": payload, "asked_at": asked})
	if err != nil || d["slip"] != id {
		return ""
	}
	return id
}

// carry is the file that goes on from old, before anything is added to it: one carry record.
func carry(rules gate.Rules, old []chain.Link) ([]chain.Link, error) {
	e, err := handedOn(rules, old, false)
	if err != nil {
		return nil, err
	}
	when, _ := e["when"].(string)
	r, err := record.Make("keeper", "carry", "carry", when, e["detail"])
	if err != nil {
		return nil, err
	}
	return chain.Append(chain.Empty(), r.Value())
}

// handedOn is what the carry record after old says. It holds what a call reads from the history and would no longer find: the number of the file before
// and its last stamp; how many records all the files before hold; every open request in full; of
// every finished request its id, under its rule and how it ended; and the ids of the slips whose
// requests are finished. Its time is the time of the last record before it. It is a function of
// the rules and of old alone, so a checker computes it again and compares.
//
// (7 Dec 2026, the same day) Two more fields, so that the toolbox and the kept machine of level 5
// read the newest file and at most one older file, where they read every older file once:
//
//	keys      {who: {key: [[id, file], ...]}}: the finished requests whose data is an object with
//	          a text `key`, under who asked and that key, each with the number of the file it
//	          ended in, in the order they ended;
//	machines  {who: {machine: {last, file, steps}}}: for the requests that are done and whose data
//	          is an object with a text `machine`: the id of the last of them, the number of the
//	          file it was done in, and how many there are.
//
// Both are what the carry record of old held, and what the requests that ended in old add, taken
// in the order gate.Requests gives them: those carried into old first, then those asked in it.
//
// known: the carry record old starts with is one this function gave, not one read from a file.
func handedOn(rules gate.Rules, old []chain.Link, known bool) (map[string]any, error) {
	checked := 0
	if known {
		checked = 1
	}
	rows, err := gate.Requests(rules, old, checked)
	if err != nil {
		return nil, err
	}
	state, err := gate.CarryState(rules, old, rows)
	if err != nil {
		return nil, err
	}
	file, records, taken := 0, 0, map[string]bool{}
	keys, machines := map[string]any{}, map[string]any{}
	if before := gate.Carried(old); before != nil {
		file, records = whole(before["file"]), whole(before["records"])
		slips, _ := before["slips"].([]any)
		for _, x := range slips {
			if id, isText := x.(string); isText {
				taken[id] = true
			}
		}
		// what the file before carried: nothing of old is written to
		held, _ := before["keys"].(map[string]any)
		for who, item := range held {
			by, _ := item.(map[string]any)
			mine := map[string]any{}
			for key, item := range by {
				ended, _ := item.([]any)
				mine[key] = ended[:len(ended):len(ended)] // with no room behind it: what is added goes to a new list
			}
			keys[who] = mine
		}
		held, _ = before["machines"].(map[string]any)
		for who, item := range held {
			by, _ := item.(map[string]any)
			mine := map[string]any{}
			for name, m := range by {
				mine[name] = m
			}
			machines[who] = mine
		}
	}
	number := float64(file + 1)
	under := func(all map[string]any, who string) map[string]any {
		by, _ := all[who].(map[string]any)
		if by == nil {
			by = map[string]any{}
			all[who] = by
		}
		return by
	}
	for _, row := range rows {
		if row.Status == gate.Waiting || row.Status == gate.Allowed || row.Status == gate.Started {
			continue
		}
		if id := slipMade(row.Who, row.What, row.Rule, row.Data); id != "" {
			taken[id] = true
		}
		data, isMap := row.Data.(map[string]any)
		if !isMap {
			continue
		}
		if key, isText := data["key"].(string); isText {
			by := under(keys, row.Who)
			ended, _ := by[key].([]any)
			by[key] = append(ended, []any{row.ID, number})
		}
		if name, isText := data["machine"].(string); isText && row.Status == gate.Done {
			by := under(machines, row.Who)
			m, _ := by[name].(map[string]any)
			by[name] = map[string]any{"last": row.ID, "file": number, "steps": float64(whole(m["steps"]) + 1)}
		}
	}
	ids := make([]string, 0, len(taken))
	for id := range taken {
		ids = append(ids, id)
	}
	sort.Strings(ids)
	slips := make([]any, len(ids))
	for i, id := range ids {
		slips[i] = id
	}
	when := ""
	if len(old) > 0 {
		last, _ := old[len(old)-1].Entry.(map[string]any)
		when, _ = last["when"].(string)
	}
	detail := map[string]any{"kind": "carry", "file": number, "from": chain.Head(old), "records": float64(records + len(old)),
		"open": state["open"], "finished": state["finished"], "slips": slips, "keys": keys, "machines": machines}
	return map[string]any{"who": "keeper", "what": "carry", "rule": "carry", "when": when, "detail": detail}, nil
}

func sameFile(a, b string) bool {
	x, err := os.Stat(a)
	if err != nil {
		return false
	}
	y, err := os.Stat(b)
	return err == nil && os.SameFile(x, y)
}

// staleCopy says whether file holds an earlier length of this very log: what a roll-over that was
// killed leaves behind when a keeper that does not roll has written to the log since.
func staleCopy(file string, old []chain.Link) bool {
	links, _, err := readFile(file)
	return err == nil && len(links) > 0 && len(links) <= len(old) && reflect.DeepEqual(links, old[:len(links)])
}

// keepOld is the first half of a roll-over: it gives the file of the log a second name,
// `<log>.<number>`, and puts that name on disk. Nothing is copied: the name is a hard link to the
// same file, whose content was synced when it was saved. The name is made under a name of this
// writer's own first and renamed into place, so `<log>.<number>` is this file or is not there.
// After this the log is still not rolled: no file names `<log>.<number>` as the file before it.
func keepOld(path string, number int, old []chain.Link) error {
	target := fmt.Sprintf("%s.%d", path, number)
	mine := own(path + ".tmp.")
	err := linkFile(path, mine)
	if err == nil {
		if _, there := os.Lstat(target); there == nil && !sameFile(target, path) && !staleCopy(target, old) {
			os.Remove(mine)
			return fmt.Errorf("keeper: cannot go on from %s in a new file: %s is in the way and is not an earlier length of this log; move it away", path, target)
		}
		err = renameFile(mine, target)
	}
	os.Remove(mine) // still there when the name already was this file: such a rename does nothing
	if err == nil {
		err = syncDir(filepath.Dir(path))
	}
	if err != nil {
		return fmt.Errorf("keeper: cannot go on from %s in a new file: %s could not be put on disk (%v); nothing was written", path, target, err)
	}
	return nil
}

// LoadRolled reads the file at path and checks it against its recorded head: the whole log, or
// the newest file of a log in several files, which starts with a carry record.
func LoadRolled(path string) ([]chain.Link, error) {
	log, _, err := readFile(path)
	return log, err
}

// OlderFile is the older file with this number of the log at path, for the toolbox and the kept
// machine. When the stamp it must end at is known (the file after it names it), it is checked.
// While a roll-over is under way (inside Update, or after a kill half way through one) the file
// before the new one still stands at the name of the log, and `<log>.<number>` is not there yet or
// holds an earlier length: then the file at the name of the log is the one. load reads one file:
// LoadRolled, or a caller's own that counts.
func OlderFile(path string, n int, stamp any, load func(string) ([]chain.Link, error)) ([]chain.Link, error) {
	path = RealPath(path)
	name := fmt.Sprintf("%s.%d", path, n)
	candidates := []string{name}
	if stamp != nil {
		candidates = append(candidates, path)
	}
	for _, file := range candidates {
		if _, err := os.Lstat(file); err != nil {
			continue
		}
		part, err := load(file)
		if err != nil {
			if file == name && stamp != nil {
				continue
			}
			return nil, err
		}
		if stamp == nil || chain.Head(part) == stamp {
			if whole(gate.Carried(part)["file"]) != n-1 {
				return nil, fmt.Errorf("keeper: %s is not file %d of the log", file, n)
			}
			return part, nil
		}
	}
	if _, err := os.Lstat(name); err != nil {
		return nil, fmt.Errorf("keeper: %s is missing: the log goes on from it", name)
	}
	return nil, fmt.Errorf("keeper: %s does not end at the stamp the file after it names: it was changed, cut or replaced", name)
}

// Parts gives every file of the log, oldest first, each as Load gives a log: the newest is the
// file at path, the others stand beside it as `<path>.1`, `<path>.2` and so on. Each file is
// checked against its own head, and each must end at the stamp the carry record after it names and
// be the file with the number that record names. A file that is missing is an error. What the
// records and the carry records say is not judged here: Audit does that.
func Parts(path string) ([][]chain.Link, error) {
	log, _, err := readFile(path)
	if err != nil {
		return nil, err
	}
	path = RealPath(path)
	out := [][]chain.Link{log}
	for before := gate.Carried(log); before != nil; {
		number := whole(before["file"])
		older := fmt.Sprintf("%s.%d", path, number)
		if _, err := os.Lstat(older); err != nil {
			return nil, fmt.Errorf("keeper: %s is missing: the log goes on from it", older)
		}
		if log, _, err = readFile(older); err != nil {
			return nil, err
		}
		if chain.Head(log) != before["from"] {
			return nil, fmt.Errorf("keeper: %s does not end at the stamp the file after it names: it was changed, cut or replaced", older)
		}
		earlier := gate.Carried(log)
		if whole(earlier["file"]) != number-1 {
			return nil, fmt.Errorf("keeper: %s is not file %d of the log", older, number)
		}
		out, before = append(out, log), earlier
	}
	for i, j := 0, len(out)-1; i < j; i, j = i+1, j-1 {
		out[i], out[j] = out[j], out[i]
	}
	return out, nil
}

// SetLimit says after how many records a file of this log is full (at least 2; 0: never; with no
// number the limit is taken away and the keeper's default counts). The limit is kept in the file
// of the log, beside its head, and every save of this keeper keeps it. It decides when a writer
// rolls over, and nothing else: a checker does not read it.
func SetLimit(path string, limit ...int) error {
	named, err := limitOf(limit)
	if err != nil {
		return err
	}
	path = RealPath(path)
	lock, token, err := lockOf(path, Wait)
	if err != nil {
		return err
	}
	defer release(lock, token)
	log, _, err := readFile(path)
	if err != nil {
		return err
	}
	return write(path, log, lock, token, named)
}

// same: equal as the seals see it.
func same(a, b any) bool {
	x, err := hash.Hash(a)
	if err != nil {
		return false
	}
	y, err := hash.Hash(b)
	return err == nil && x == y
}

// carryFault says what is wrong with the carry record log starts with, given the file before it,
// or "". The carry record is not believed: it is computed again from the file before and compared.
func carryFault(rules gate.Rules, before, log []chain.Link) string {
	fresh, err := carry(rules, before)
	if err != nil {
		return err.Error()
	}
	want, _ := fresh[0].Entry.(map[string]any)
	got, _ := log[0].Entry.(map[string]any)
	if same(want, got) {
		return ""
	}
	w, _ := want["detail"].(map[string]any)
	g, _ := got["detail"].(map[string]any)
	type ending [3]string // rule, how it ended, id
	ended := func(d map[string]any) map[ending]bool {
		out := map[ending]bool{}
		finished, _ := d["finished"].(map[string]any)
		for rule, item := range finished {
			by, _ := item.(map[string]any)
			for how, item := range by {
				ids, _ := item.([]any)
				for _, x := range ids {
					id, _ := x.(string)
					out[ending{rule, how, id}] = true
				}
			}
		}
		return out
	}
	// the first, in text order, of what a holds and b does not
	first := func(a, b map[ending]bool) *ending {
		var found *ending
		for e := range a {
			e := e
			if !b[e] && (found == nil || e[0] < found[0] || (e[0] == found[0] && (e[1] < found[1] || (e[1] == found[1] && e[2] < found[2])))) {
				found = &e
			}
		}
		return found
	}
	short := func(id string) string {
		if len(id) > 12 {
			return id[:12]
		}
		return id
	}
	we, ge := ended(w), ended(g)
	if extra := first(ge, we); extra != nil {
		return fmt.Sprintf("the carry record claims a finished request the file before it does not show (%s as %s)", short(extra[2]), extra[1])
	}
	if missing := first(we, ge); missing != nil {
		return fmt.Sprintf("the carry record leaves out a finished request of the file before it (%s, %s)", short(missing[2]), missing[1])
	}
	open := func(d map[string]any) ([]string, map[string]any) {
		rows, _ := d["open"].([]any)
		ids, by := []string{}, map[string]any{}
		for _, item := range rows {
			row, _ := item.(map[string]any)
			id, _ := row["id"].(string)
			ids, by[id] = append(ids, id), row
		}
		return ids, by
	}
	wids, wo := open(w)
	gids, gopen := open(g)
	for _, id := range wids {
		row, held := gopen[id]
		if !held {
			return fmt.Sprintf("the carry record drops an open request of the file before it (%s)", short(id))
		}
		if !same(wo[id], row) {
			return fmt.Sprintf("the carry record alters an open request of the file before it (%s)", short(id))
		}
	}
	for _, id := range gids {
		if _, held := wo[id]; !held {
			return fmt.Sprintf("the carry record holds an open request the file before it does not (%s)", short(id))
		}
	}
	if !reflect.DeepEqual(wids, gids) {
		return "the carry record does not hold the open requests in their order"
	}
	if !same(w["slips"], g["slips"]) {
		return "the carry record does not hold the slips the file before it took"
	}
	if !same(w["records"], g["records"]) {
		return "the carry record does not count the records before it rightly"
	}
	if !same(w["keys"], g["keys"]) {
		// each request named under a key, with the file it is said to have ended in (the smallest, when it is named twice)
		keyed := func(d map[string]any) (map[string]int, []string) {
			out, ids := map[string]int{}, []string{}
			keys, _ := d["keys"].(map[string]any)
			for _, item := range keys {
				by, _ := item.(map[string]any)
				for _, item := range by {
					ended, _ := item.([]any)
					for _, item := range ended {
						pair, _ := item.([]any)
						if len(pair) != 2 {
							continue
						}
						id, _ := pair[0].(string)
						n, known := out[id]
						if !known {
							ids = append(ids, id)
						}
						if file := whole(pair[1]); !known || file < n {
							out[id] = file
						}
					}
				}
			}
			sort.Strings(ids)
			return out, ids
		}
		wk, wids := keyed(w)
		gk, gids := keyed(g)
		for _, id := range gids {
			if _, held := wk[id]; !held {
				return fmt.Sprintf("the carry record names under a key a request the files before it do not show (%s)", short(id))
			}
		}
		for _, id := range wids {
			if _, held := gk[id]; !held {
				return fmt.Sprintf("the carry record leaves out a request asked with a key (%s)", short(id))
			}
		}
		for _, id := range wids {
			if gk[id] != wk[id] {
				return fmt.Sprintf("the carry record names another file than the one a request ended in (%s: %d for %d)", short(id), gk[id], wk[id])
			}
		}
		return "the carry record does not hold the keys of the files before it"
	}
	if !same(w["machines"], g["machines"]) {
		type machine struct {
			last        string
			file, steps int
		}
		moved := func(d map[string]any) (map[[2]string]machine, [][2]string) {
			out, names := map[[2]string]machine{}, [][2]string{}
			machines, _ := d["machines"].(map[string]any)
			for who, item := range machines {
				by, _ := item.(map[string]any)
				for name, item := range by {
					m, _ := item.(map[string]any)
					last, _ := m["last"].(string)
					out[[2]string{who, name}] = machine{last, whole(m["file"]), whole(m["steps"])}
					names = append(names, [2]string{who, name})
				}
			}
			sort.Slice(names, func(i, j int) bool {
				return names[i][0] < names[j][0] || (names[i][0] == names[j][0] && names[i][1] < names[j][1])
			})
			return out, names
		}
		wm, wnames := moved(w)
		gm, gnames := moved(g)
		for _, at := range wnames {
			want, got := wm[at], gm[at]
			if _, held := gm[at]; !held {
				return fmt.Sprintf("the carry record leaves out a machine of the files before it (last step %s)", short(want.last))
			}
			if got.last != want.last {
				return fmt.Sprintf("the carry record names a last step of a machine that is not its last (%s for %s)", short(got.last), short(want.last))
			}
			if got.file != want.file {
				return fmt.Sprintf("the carry record names another file than the one the last step of a machine is in (%s: %d for %d)", short(want.last), got.file, want.file)
			}
			if got.steps != want.steps {
				return fmt.Sprintf("the carry record does not count the steps of a machine rightly (%s: %d for %d)", short(want.last), got.steps, want.steps)
			}
		}
		for _, at := range gnames {
			if _, held := wm[at]; !held {
				return fmt.Sprintf("the carry record holds a machine the files before it do not (last step %s)", short(gm[at].last))
			}
		}
	}
	return "the carry record is not the one the file before it gives"
}
