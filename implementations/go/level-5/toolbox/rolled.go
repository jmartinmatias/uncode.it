package toolbox

// A log in several files (7 Dec 2026; specs/level-5/toolbox/SPEC.md, "A log in several files";
// the rules are proved in Lean on a model, `toolbox_roll_*` in proofs/lean/Uncode/Level5.lean, and
// this code is tested against them). A keeper's log may go on in a new file. The newest file
// starts with a carry record that holds every open request in full; of a finished one its id, its
// rule and how it ended; and, under who asked and the key, every finished request that was asked
// with a key, with the number of the file it ended in. So, from the newest file alone:
//
//	the requests of a key   are those the carry record names under it, those it carries open,
//	                        and those asked in the newest file;
//	where a request stands  is in the newest file, which the carry record makes enough.
//
// What the carry record does not hold of a finished call (its args, when it started and ended,
// its result) is read from the one older file the carry record names, and from the files before
// that one only when the call was started in one file and ended in a later one.

import (
	"fmt"
	"os"
	"path/filepath"
	"sync"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

// loadFile reads one file of a log. Every read this package makes of a file goes through it (the
// keeper's own reads, inside its Update, Find and Pending, do not), so a test can count them.
var loadFile = keeper.LoadRolled

// The id of a finished request -> the data it was asked with. An id is a stamp: it names one
// request, and a finished request does not change, so it is read once for each process.
var (
	askedData = map[string]any{}
	askedMu   sync.Mutex
)

// realPath is the file a log path stands for, as the keeper has it: a symbolic link is followed once.
func realPath(path string) string {
	if fi, err := os.Lstat(path); err == nil && fi.Mode()&os.ModeSymlink != 0 {
		if r, err := filepath.EvalSymlinks(path); err == nil {
			return r
		}
	}
	return path
}

func exists(file string) bool {
	_, err := os.Lstat(file)
	return err == nil
}

// number reads a whole number of a carry record.
func number(x any) int {
	switch n := x.(type) {
	case float64:
		return int(n)
	case int:
		return n
	}
	return 0
}

// fileBefore is the number of the file a file goes on from, 0 when it goes on from none.
func fileBefore(log []chain.Link) int {
	if before := gate.Carried(log); before != nil {
		return number(before["file"])
	}
	return 0
}

// carriedOpen gives the requests a file's carry record carries open, oldest first.
func carriedOpen(log []chain.Link) []map[string]any {
	before := gate.Carried(log)
	if before == nil {
		return nil
	}
	rows, _ := before["open"].([]any)
	out := make([]map[string]any, 0, len(rows))
	for _, item := range rows {
		if row, isMap := item.(map[string]any); isMap {
			out = append(out, row)
		}
	}
	return out
}

// keyedCall is one request asked with a key: its id, the data it was asked with, and the number
// of the older file it ended in (0 when it is in the newest file).
type keyedCall struct {
	id   string
	data map[string]any
	file int
}

// endedIn is what the carry record of the newest file names under this asker and key: the
// finished requests, each with the file it ended in, in the order they ended.
func endedIn(log []chain.Link, who, key string) []keyedCall {
	before := gate.Carried(log)
	if before == nil {
		return nil
	}
	keys, _ := before["keys"].(map[string]any)
	by, _ := keys[who].(map[string]any)
	pairs, _ := by[key].([]any)
	out := make([]keyedCall, 0, len(pairs))
	for _, item := range pairs {
		pair, _ := item.([]any)
		if len(pair) != 2 {
			continue
		}
		id, _ := pair[0].(string)
		out = append(out, keyedCall{id: id, file: number(pair[1])})
	}
	return out
}

// olderFile is the older file with this number. When the stamp it must end at is known (the file
// after it names it), it is checked. While a roll-over is under way (inside the keeper's update,
// or after a kill half way through one) the file before the new one still stands at the name of
// the log, and `<log>.<number>` is not there yet or holds an earlier length: then the file at the
// name of the log is the one.
func olderFile(real string, n int, stamp any) ([]chain.Link, error) {
	name := fmt.Sprintf("%s.%d", real, n)
	candidates := []string{name}
	if stamp != nil {
		candidates = append(candidates, real)
	}
	for _, file := range candidates {
		if !exists(file) {
			continue
		}
		part, err := loadFile(file)
		if err != nil {
			if file == name && stamp != nil {
				continue
			}
			return nil, err
		}
		if stamp == nil || chain.Head(part) == stamp {
			if fileBefore(part) != n-1 {
				return nil, fmt.Errorf("keeper: %s is not file %d of the log", file, n)
			}
			return part, nil
		}
	}
	if !exists(name) {
		return nil, fmt.Errorf("keeper: %s is missing: the log goes on from it", name)
	}
	return nil, fmt.Errorf("keeper: %s does not end at the stamp the file after it names: it was changed, cut or replaced", name)
}

// fileOf is the older file with this number, of the log whose newest file is log. The file just
// before the newest must end at the stamp the carry record names; an older one is read as the
// keeper's Find reads it, by its name and its own head.
func fileOf(path string, log []chain.Link, n int) ([]chain.Link, error) {
	before := gate.Carried(log)
	var stamp any
	if before != nil && number(before["file"]) == n {
		stamp = before["from"]
	}
	return olderFile(realPath(path), n, stamp)
}

// held is the data of the request with this id as one file holds it: from its request record, or
// from the carry record that carried it in. false when the file does not hold it.
func held(part []chain.Link, id string) (any, bool) {
	for _, link := range part {
		if link.Seal != id {
			continue
		}
		entry, _ := link.Entry.(map[string]any)
		if detail, _ := entry["detail"].(map[string]any); detail["kind"] == "request" {
			return detail["data"], true
		}
	}
	for _, row := range carriedOpen(part) {
		if row["id"] == id {
			return row["data"], true
		}
	}
	return nil, false
}

// asked is the data a finished request was asked with, read from the file the carry record says
// it ended in. What it gives is shared: it is read, never changed.
func asked(path string, log []chain.Link, id string, n int) (any, error) {
	askedMu.Lock()
	data, known := askedData[id]
	askedMu.Unlock()
	if known {
		return data, nil
	}
	part, err := fileOf(path, log, n)
	if err != nil {
		return nil, err
	}
	data, there := held(part, id)
	if !there {
		return nil, fmt.Errorf("keeper: %s.%d does not hold the request %s the carry record names under a key", realPath(path), n, short(id))
	}
	askedMu.Lock()
	askedData[id] = data
	askedMu.Unlock()
	return data, nil
}

func short(id string) string {
	if len(id) > 12 {
		return id[:12]
	}
	return id
}

// keyOf is the key a request's data names, when the data is an object with a text key.
func keyOf(data any) (map[string]any, string, bool) {
	d, isMap := data.(map[string]any)
	if !isMap {
		return nil, "", false
	}
	key, isText := d["key"].(string)
	return d, key, isText
}

// withKey gives every request who asked with this key in the whole log, of which log is the
// newest file. First those that ended in older files, in the order they ended; then those
// carried open; then those asked in the newest file. That is the order they were asked in
// whenever a later request of a key did not end in an earlier file than an earlier one, which the
// toolbox never writes: it asks again under a key only when the request before it has ended.
func withKey(path string, log []chain.Link, who, key string) ([]keyedCall, error) {
	out := []keyedCall{}
	for _, c := range endedIn(log, who, key) {
		data, err := asked(path, log, c.id, c.file)
		if err != nil {
			return nil, err
		}
		c.data, _ = data.(map[string]any)
		out = append(out, c)
	}
	for _, row := range carriedOpen(log) {
		if d, k, has := keyOf(row["data"]); has && k == key && row["who"] == who {
			id, _ := row["id"].(string)
			out = append(out, keyedCall{id: id, data: d})
		}
	}
	for _, link := range log {
		entry, _ := link.Entry.(map[string]any)
		detail, _ := entry["detail"].(map[string]any)
		if detail["kind"] != "request" || entry["who"] != who {
			continue
		}
		if d, k, has := keyOf(detail["data"]); has && k == key {
			out = append(out, keyedCall{id: link.Seal, data: d})
		}
	}
	return out, nil
}

// standing says where a request stands, read from the newest file alone: the status of one that
// is in it, how one that finished in an older file ended (the carry record says), or "".
func standing(rules gate.Rules, log []chain.Link, id string) (string, error) {
	requests, err := gate.Requests(rules, log)
	if err != nil {
		return "", err
	}
	for _, q := range requests {
		if q.ID == id {
			return q.Status, nil
		}
	}
	if before := gate.Carried(log); before != nil {
		finished, _ := before["finished"].(map[string]any)
		for _, item := range finished {
			by, _ := item.(map[string]any)
			for how, item := range by {
				ids, _ := item.([]any)
				for _, x := range ids {
					if x == id {
						return how, nil
					}
				}
			}
		}
	}
	return "", nil
}

// told says whether this file says how the request began: its request, its start or its denial.
func told(part []chain.Link, id string) bool {
	for _, link := range part {
		entry, _ := link.Entry.(map[string]any)
		detail, _ := entry["detail"].(map[string]any)
		switch detail["kind"] {
		case "request":
			if link.Seal == id {
				return true
			}
		case "start", "denial":
			if detail["ref"] == id {
				return true
			}
		}
	}
	return false
}

// filesOf gives the files that tell the story of one request of who, oldest first. One that is in
// the newest file and was not started is read from that file alone. One that ended in an older
// file is read from that file, which the carry record names under its key; without a key, by
// going back from the newest file. Either way the files before are read only as far back as its
// start, or its request when it never started.
func filesOf(path string, rules gate.Rules, who, id, key string) ([][]chain.Link, error) {
	log, err := loadFile(path)
	if err != nil {
		return nil, err
	}
	top := fileBefore(log) + 1
	if top == 1 {
		return [][]chain.Link{log}, nil
	}
	requests, err := gate.Requests(rules, log)
	if err != nil {
		return nil, err
	}
	status, here := "", false
	for _, q := range requests {
		if q.ID == id {
			status, here = q.Status, true
		}
	}
	if status == gate.Waiting || status == gate.Allowed {
		return [][]chain.Link{log}, nil // nothing was done to it yet, and who approved it is carried with it
	}
	files, n := [][]chain.Link{log}, top
	if !here && key != "" {
		for _, c := range endedIn(log, who, key) {
			if c.id == id { // it ended in an older file, and the carry record says which
				part, err := fileOf(path, log, c.file)
				if err != nil {
					return nil, err
				}
				files, n = [][]chain.Link{part}, c.file
				break
			}
		}
	}
	real := realPath(path)
	for n > 1 && !told(files[0], id) {
		n--
		before := gate.Carried(files[0])
		if before == nil {
			break
		}
		part, err := olderFile(real, n, before["from"])
		if err != nil {
			return nil, err
		}
		files = append([][]chain.Link{part}, files...)
	}
	return files, nil
}

// stories gives the stories of the tool calls in these files of one log, oldest first. A request
// carried from one file to the next is told once, as it stands in the last of them.
func stories(rules gate.Rules, files [][]chain.Link, who string) ([]Story, error) {
	index := map[string]int{}
	out := []Story{}
	for _, log := range files {
		requests, err := gate.Requests(rules, log)
		if err != nil {
			return nil, err
		}
		for _, q := range requests {
			tool, args, key, isCall := callData(q)
			if !isCall || (who != "" && q.Who != who) {
				continue
			}
			s := Story{ID: q.ID, Who: q.Who, Key: key, Tool: tool, Rule: q.Rule, Args: args, Status: q.Status, AskedAt: q.When,
				ApprovedBy: append([]string{}, q.Approvals...)}
			if i, known := index[q.ID]; known {
				was := out[i]
				s.DeniedBy, s.StartedAt, s.EndedAt, s.Result, s.Reason, s.ResolvedBy = was.DeniedBy, was.StartedAt, was.EndedAt, was.Result, was.Reason, was.ResolvedBy
				out[i] = s
			} else {
				index[q.ID] = len(out)
				out = append(out, s)
			}
		}
		tell(out, index, log)
	}
	return out, nil
}
