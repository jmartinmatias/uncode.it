package toolbox

// A log in several files (7 Dec 2026; specs/level-5/toolbox/SPEC.md, "A log in several files";
// the rules are proved in Lean on a model, `toolbox_roll_*` in proofs/lean/Uncode/Level5.lean, and
// this code is tested against them). A keeper's log may go on in a new file. That file starts with
// a carry record that holds every open request in full, and of each request that ended in the file
// before it its id, who asked, its rule, how it ended and the key it was asked with (26 Dec 2026; in
// a log from before that day, of every request that ended in any file before it). So, from the newest
// file and the carry records the older ones start with (keeper.Past reads them, from the newest back):
//
//	the requests of a key   are those the carry records name under it, those the newest carries
//	                        open, and those asked in the newest file;
//	where a request stands  is in the newest file, or in the carry record that names it.
//
// What a carry record does not hold of a finished call (its args, when it started and ended, its
// result) is read from the one older file the record names, and from the files before that one only
// when the call was started in one file and ended in a later one.

import (
	"fmt"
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

// fileOf is the older file with this number, of the log whose newest file is log. The file just
// before the newest must end at the stamp the carry record names; an older one is read as the
// keeper's Find reads it, by its name and its own head.
func fileOf(path string, log []chain.Link, n int) ([]chain.Link, error) {
	before := gate.Carried(log)
	var stamp any
	if before != nil && number(before["file"]) == n {
		stamp = before["from"]
	}
	return keeper.OlderFile(path, n, stamp, loadFile)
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
		return nil, fmt.Errorf("keeper: %s.%d does not hold the request %s the carry record names under a key", keeper.RealPath(path), n, short(id))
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
// newest file; past looks into the files before it. First those that ended in older files, in the
// order of the files; then those
// carried open; then those asked in the newest file. That is the order they were asked in
// whenever a later request of a key did not end in an earlier file than an earlier one, which the
// toolbox never writes: it asks again under a key only when the request before it has ended.
func withKey(path string, log []chain.Link, who, key string, past *keeper.Past) ([]keyedCall, error) {
	ended, err := past.Keyed(log, who, key)
	if err != nil {
		return nil, err
	}
	out := []keyedCall{}
	for _, e := range ended {
		data, err := asked(path, log, e.ID, e.File)
		if err != nil {
			return nil, err
		}
		call := keyedCall{id: e.ID, file: e.File}
		call.data, _ = data.(map[string]any)
		out = append(out, call)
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

// standing says where a request stands: the status of one that is in log, the newest file; how one
// that finished in an older file ended (a carry record says); or "".
func standing(rules gate.Rules, log []chain.Link, id string, past *keeper.Past) (string, error) {
	requests, err := gate.Requests(rules, log)
	if err != nil {
		return "", err
	}
	for _, q := range requests {
		if q.ID == id {
			return q.Status, nil
		}
	}
	ended, err := past.StartsWith(log, id)
	if err != nil || len(ended) == 0 {
		return "", err
	}
	return ended[0].How, nil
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

// endedAt is the older file a request ended in, 0 when no carry record says.
func endedAt(past *keeper.Past, log []chain.Link, who, id, key string) (int, error) {
	if key == "" {
		return past.Where(log, id)
	}
	ended, err := past.Keyed(log, who, key)
	for _, e := range ended {
		if e.ID == id {
			return e.File, err
		}
	}
	return 0, err
}

// filesOf gives the files that tell the story of one request of who, oldest first. One that is in
// the newest file and was not started is read from that file alone. One that ended in an older
// file is read from that file, which a carry record names; where that is of the old form and the
// call has no key, by going back from the newest file. Either way the files before are read only as
// far back as its start, or its request when it never started.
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
	if !here {
		ended, err := endedAt(keeper.NewPast(path), log, who, id, key)
		if err != nil {
			return nil, err
		}
		if ended > 0 { // it ended in an older file, and a carry record says which
			part, err := fileOf(path, log, ended)
			if err != nil {
				return nil, err
			}
			files, n = [][]chain.Link{part}, ended
		}
	}
	for n > 1 && !told(files[0], id) {
		n--
		before := gate.Carried(files[0])
		if before == nil {
			break
		}
		part, err := keeper.OlderFile(path, n, before["from"], loadFile)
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
