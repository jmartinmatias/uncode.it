// Check a gate log again, with the Go bricks. One line of JSON out. See verify/README.md.
package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-1/chain"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

// kept is a stamp kept earlier and the line of the file it is on.
type kept struct {
	line  int
	stamp string
}

var startsWithStamp = regexp.MustCompile(`^[0-9a-f]{64}([ \t\r]|$)`)

// keptStamps reads a file of stamps kept earlier (see keep.py): the first 64 characters of each
// line that is not blank. What follows a space is for people.
func keptStamps(path string) ([]kept, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var stamps []kept
	for i, line := range strings.Split(string(data), "\n") {
		if strings.Trim(line, " \t\r") == "" {
			continue
		}
		if !startsWithStamp.MatchString(line) {
			return nil, fmt.Errorf("line %d of the kept stamps does not start with a stamp", i+1)
		}
		stamps = append(stamps, kept{i + 1, line[:64]})
	}
	if len(stamps) == 0 {
		return nil, errors.New("the file of kept stamps holds none")
	}
	return stamps, nil
}

// lastKept is where the last of the kept stamps is in the log, counted in records from the first
// file on, and the fault when one of them is not there. The audit has made sure that every stamp
// of the log is the right one, so a record that carries a kept stamp has the same history behind it.
func lastKept(files [][]chain.Link, stamps []kept) (int, string) {
	places, count, last := map[string]int{chain.Genesis: 0}, 0, 0
	for _, links := range files {
		for _, link := range links {
			count++
			places[link.Seal] = count
		}
	}
	for _, k := range stamps {
		place, there := places[k.stamp]
		if !there {
			return 0, fmt.Sprintf("the log does not hold the stamp %s kept earlier (line %d): it was cut or written anew since", k.stamp[:16], k.line)
		}
		last = max(last, place)
	}
	return last, ""
}

// namesTwice reads one value and says whether an object in it gives a name twice.
func namesTwice(dec *json.Decoder) (bool, error) {
	tok, err := dec.Token()
	delim, opens := tok.(json.Delim)
	if err != nil || !opens {
		return false, err
	}
	names := map[string]bool{}
	for dec.More() {
		if delim == '{' {
			key, err := dec.Token()
			name, _ := key.(string)
			if err != nil || names[name] {
				return names[name], err
			}
			names[name] = true
		}
		if twice, err := namesTwice(dec); twice || err != nil {
			return twice, err
		}
	}
	_, err = dec.Token()
	return false, err
}

// uncovered says why the file holds words that no stamp covers, or "". (25 Dec 2026: a remark put
// beside a sealed record, or a second "entry" in front of the real one, was read past, and the log
// was verified with its head pinned while the file said something else.)
func uncovered(path string) string {
	name := filepath.Base(path)
	data, err := os.ReadFile(path)
	if err != nil {
		return err.Error()
	}
	if twice, err := namesTwice(json.NewDecoder(bytes.NewReader(data))); err != nil {
		return err.Error()
	} else if twice {
		return name + " gives a name twice in one object, so two readers can read two logs in it"
	}
	var stored map[string]json.RawMessage
	if err := json.Unmarshal(data, &stored); err != nil {
		return err.Error()
	}
	for field := range stored {
		if field != "log" && field != "rolled" && field != "goes_on" && field != "head" && field != "limit" {
			return name + " holds a field beside the log that no stamp covers"
		}
	}
	var links []map[string]json.RawMessage
	if err := json.Unmarshal(records(stored), &links); err != nil {
		return err.Error()
	}
	for at, link := range links {
		for field := range link {
			if field != "entry" && field != "prev" && field != "seal" {
				return fmt.Sprintf("%s: record %d holds a field that no stamp covers", name, at)
			}
		}
	}
	return ""
}

// records are the records of a file, under the name that file has them.
func records(stored map[string]json.RawMessage) json.RawMessage {
	for _, name := range []string{"log", "rolled", "goes_on"} {
		if stored[name] != nil {
			return stored[name]
		}
	}
	return nil
}

func main() {
	if len(os.Args) != 3 && len(os.Args) != 4 {
		fmt.Println("usage: verify <log.json> <rules.json> [<stamps.txt>]")
		os.Exit(2)
	}
	out := map[string]any{"checker": "go", "ok": false, "records": 0, "head": "", "reason": ""}
	path := keeper.RealPath(os.Args[1]) // (27 Dec 2026) the file behind a link, as in the audit: the older files stand beside that one
	// A log may be in several files (7 Dec 2026): the file given is the newest, its records are
	// under "goes_on" (until 26 Dec 2026 "rolled"), its first record says how many records the
	// older files hold, and the older files stand beside it as <log>.1, <log>.2 and so on. The
	// keeper's Audit reads them all and computes every carry record again from the file before it.
	// The names are read as they are written: a struct would take "HEAD" for "head", and a remark of that
	// name made this checker report another head than the other two (24 Dec 2026).
	var stored map[string]json.RawMessage
	if data, err := os.ReadFile(path); err == nil && json.Unmarshal(data, &stored) == nil {
		var links []json.RawMessage
		var head string
		_ = json.Unmarshal(records(stored), &links)
		_ = json.Unmarshal(stored["head"], &head)
		out["records"], out["head"] = len(links), head
		if stored["log"] == nil && len(links) > 0 {
			var link, entry, detail map[string]json.RawMessage
			var kind string
			if json.Unmarshal(links[0], &link) == nil && json.Unmarshal(link["entry"], &entry) == nil && json.Unmarshal(entry["detail"], &detail) == nil &&
				json.Unmarshal(detail["kind"], &kind) == nil && kind == "carry" {
				before, _ := strconv.Atoi(string(detail["records"])) // a count written 8.0 is no count: the keeper refuses the log
				out["records"], out["files"] = len(links)+before, 0
				if file, err := strconv.Atoi(string(detail["file"])); err == nil {
					out["files"] = file + 1
				}
			}
		}
	}
	rules, err := keeper.ReadRules(os.Args[2])
	if data, unread := os.ReadFile(os.Args[2]); err == nil && unread == nil {
		// (27 Dec 2026) the last one counted, and whoever read the file could see another rule above it
		if twice, _ := namesTwice(json.NewDecoder(bytes.NewReader(data))); twice {
			err = errors.New(filepath.Base(os.Args[2]) + " gives a name twice in one object, so two readers can read two rules in it")
		}
	}
	if err != nil {
		out["reason"] = "could not check: " + err.Error()
	} else {
		v := keeper.Audit(path, rules)
		out["ok"], out["reason"] = v.Ok, v.Reason
		if !v.Ok {
			out["at"] = v.At
		} else if len(os.Args) == 4 {
			stamps, err := keptStamps(os.Args[3])
			var files [][]chain.Link
			if err == nil {
				files, err = keeper.Parts(path)
			}
			if err != nil {
				out["ok"], out["reason"] = false, "could not check: "+err.Error()
			} else {
				place, fault := lastKept(files, stamps)
				out["kept"], out["reason"], out["ok"] = place, fault, fault == ""
			}
		}
		files, _ := out["files"].(int)
		for n := 0; v.Ok && out["ok"] == true && n < max(files, 1); n++ {
			name := path
			if n > 0 {
				name = fmt.Sprintf("%s.%d", path, n)
			}
			reason := uncovered(name)
			out["ok"], out["reason"] = reason == "", reason
		}
	}
	line, _ := json.Marshal(out)
	fmt.Println(string(line))
	if out["ok"] != true {
		os.Exit(1)
	}
}
