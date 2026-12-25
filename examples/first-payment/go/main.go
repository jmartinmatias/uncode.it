// An agent that wants to pay a bill, in Go. Run it from this folder with the folder that holds rules.json:
//
//	go run . <folder>
//
// Run it again after a crash, or a hundred times: it asks once and pays once.
package main

import (
	"fmt"
	"log"
	"os"
	"path/filepath"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-4/keeper"
	"github.com/jmartinmatias/uncode.it/implementations/go/level-5/toolbox"
)

func main() {
	folder := os.Args[1]
	path := filepath.Join(folder, "log.json")
	sendMoney := func(args any) (any, error) { // the call to your bank goes here; this one writes a line
		bill := args.(map[string]any)
		f, err := os.OpenFile(filepath.Join(folder, "bank.txt"), os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o600)
		if err != nil {
			return nil, err
		}
		defer f.Close()
		_, err = fmt.Fprintf(f, "%v to %v\n", bill["amount"], bill["to"])
		return "sent", err
	}
	rules, err := keeper.ReadRules(filepath.Join(folder, "rules.json"))
	if err != nil {
		log.Fatal(err)
	}
	if _, err := keeper.OpenLog(path); err != nil { // makes the log on the first run, goes on with it on every later one
		log.Fatal(err)
	}
	box, err := toolbox.New(path, rules, "agent:a", map[string]toolbox.Tool{"send_money": {Fn: sendMoney, Rule: "money"}})
	if err != nil {
		log.Fatal(err)
	}
	call, err := box.Call("send_money", map[string]any{"to": "bob", "amount": 10}, "bill-71")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println(call.Status, call.ID)
}
