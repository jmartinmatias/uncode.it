// The Go cli-tool on the command lines of scripts/cli_diff.py.
package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"

	cli "github.com/jmartinmatias/uncode.it/implementations/go/level-5/cli-tool"
)

func main() {
	var lines [][]string
	if err := json.NewDecoder(os.Stdin).Decode(&lines); err != nil {
		panic(err)
	}
	var seen *string
	handler := func(path string) func(ctx *cli.Context) error {
		return func(ctx *cli.Context) error {
			var opts []string
			for _, k := range []string{"v", "o", "x", "y", "r", "w"} {
				if ctx.Flag(k) {
					opts = append(opts, k+"=true")
				} else if v, ok := ctx.Options[k]; ok {
					opts = append(opts, k+"="+v)
				}
			}
			s := fmt.Sprintf("%s [%s] [%s]", path, strings.Join(opts, ","), strings.Join(ctx.Args, ","))
			seen = &s
			for _, a := range ctx.Args {
				if a == "boom" {
					return errors.New("boom")
				}
			}
			return nil
		}
	}
	c := cli.New("t", "1")
	c.Stdout, c.Stderr = &bytes.Buffer{}, &bytes.Buffer{}
	c.AddGlobalOption(cli.Option{Name: "v", Short: "v", IsFlag: true})
	c.AddGlobalOption(cli.Option{Name: "o", Short: "o"})
	cc := &cli.Command{Name: "c", Run: handler("a.b.c")}
	b := &cli.Command{Name: "b", Run: handler("a.b"), Options: []cli.Option{{Name: "y", Short: "y"}, {Name: "w", Short: "w", Required: true}}, Subcommands: []*cli.Command{cc}}
	a := &cli.Command{Name: "a", Run: handler("a"), Options: []cli.Option{{Name: "x", Short: "x", IsFlag: true}}, Subcommands: []*cli.Command{b}}
	d := &cli.Command{Name: "d", Run: handler("d"), Options: []cli.Option{{Name: "r", Short: "r", Required: true}}}
	c.AddCommand(a)
	c.AddCommand(d)
	out := []string{}
	for _, argv := range lines {
		seen = nil
		if len(argv) == 0 {
			argv = []string{} // Run reads os.Args for an empty line: give it nothing to read
		}
		code, _ := c.Run(append([]string{}, argv...))
		switch {
		case seen != nil:
			out = append(out, fmt.Sprintf("%d %s", code, *seen))
		case code == 0:
			out = append(out, "help")
		case code == 2:
			out = append(out, "usage")
		default:
			out = append(out, fmt.Sprintf("? %d", code))
		}
	}
	json.NewEncoder(os.Stdout).Encode(out)
}
