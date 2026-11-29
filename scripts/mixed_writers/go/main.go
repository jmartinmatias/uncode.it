// One writer of scripts/mixed_writers.py, in Go: go run . <log> <who> <count>.
// Files <count> requests on the shared log and prints `ACK <id>` after each one is written.
package main

import (
	"fmt"
	"os"
	"strconv"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-3/gate"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
)

func main() {
	log, who := os.Args[1], os.Args[2]
	count, _ := strconv.Atoi(os.Args[3])
	rules := gate.Rules{"free": {}}
	if _, err := keeper.OpenLog(log); err != nil {
		panic(err)
	}
	for done := 0; done < count; {
		id, err := keeper.Request(log, rules, who, fmt.Sprintf("write %d", done), "free", nil)
		if err != nil {
			if strings.Contains(err.Error(), "no longer running") {
				if keeper.ClearDeadLock(log) { // left by a writer that was killed
					fmt.Fprintln(os.Stdout, "CLEARED")
				}
			}
			continue
		}
		fmt.Fprintf(os.Stdout, "ACK %s\n", id)
		os.Stdout.Sync()
		done++
	}
}
