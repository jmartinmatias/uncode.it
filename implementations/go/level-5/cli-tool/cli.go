// Package clitool provides a complete command-line application organism with
// argument parsing, command routing, middleware hooks, nested subcommands,
// help generation, output formatting, and configuration file support.
//
// This is Level 5: pure composition, zero new primitives. Every capability is
// built from the patterns established in Levels 0-4, using only the standard
// library (flag package, os.Args, io).
package clitool

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"runtime/debug"
	"slices"
	"sort"
	"strings"
	"text/tabwriter"
)

// ExitCode constants.
const (
	ExitSuccess    = 0
	ExitError      = 1
	ExitUsageError = 2
)

// OutputFormat for result rendering.
type OutputFormat string

const (
	FormatPlain OutputFormat = "plain"
	FormatJSON  OutputFormat = "json"
	FormatTable OutputFormat = "table"
)

// Option configures a command.
type Option struct {
	Name        string
	Short       string // single char alias
	Description string
	Default     string
	Required    bool
	IsFlag      bool // boolean flag (no value)
}

// Command defines a CLI command.
type Command struct {
	Name        string
	Description string
	Usage       string
	Options     []Option
	Subcommands []*Command
	Run         func(ctx *Context) error
	Middleware  []MiddlewareFunc
}

// MiddlewareFunc is a command middleware.
type MiddlewareFunc func(ctx *Context, next func() error) error

// Context carries parsed arguments and options through command execution.
type Context struct {
	Command    *Command
	Args       []string          // positional arguments
	Options    map[string]string // parsed option values
	Flags      map[string]bool   // parsed boolean flags
	Parent     *Context
	Stdout     io.Writer
	Stderr     io.Writer
	Stdin      io.Reader
	Format     OutputFormat
	context    context.Context
	cancelFunc context.CancelFunc
	// internal
	globalOpts  map[string]string
	globalFlags map[string]bool
}

// Context returns the Go context.
func (c *Context) Ctx() context.Context {
	return c.context
}

// String returns a named option value.
func (c *Context) String(name string) string {
	if v, ok := c.Options[name]; ok {
		return v
	}
	if v, ok := c.globalOpts[name]; ok {
		return v
	}
	// Check defaults from command options.
	if c.Command != nil {
		for _, opt := range c.Command.Options {
			if opt.Name == name && opt.Default != "" {
				return opt.Default
			}
		}
	}
	return ""
}

// Flag returns a named boolean flag value.
func (c *Context) Flag(name string) bool {
	if v, ok := c.Flags[name]; ok {
		return v
	}
	if v, ok := c.globalFlags[name]; ok {
		return v
	}
	return false
}

// WriteResult writes output in the configured format.
func (c *Context) WriteResult(data any) error {
	switch c.Format {
	case FormatJSON:
		enc := json.NewEncoder(c.Stdout)
		enc.SetIndent("", "  ")
		return enc.Encode(data)
	case FormatTable:
		return c.writeTable(data)
	default:
		_, err := fmt.Fprintln(c.Stdout, data)
		return err
	}
}

func (c *Context) writeTable(data any) error {
	tw := tabwriter.NewWriter(c.Stdout, 0, 4, 2, ' ', 0)
	switch v := data.(type) {
	case []map[string]string:
		if len(v) == 0 {
			return nil
		}
		// Collect headers.
		var headers []string
		for k := range v[0] {
			headers = append(headers, k)
		}
		sort.Strings(headers)
		fmt.Fprintln(tw, strings.Join(headers, "\t"))
		for _, row := range v {
			var vals []string
			for _, h := range headers {
				vals = append(vals, row[h])
			}
			fmt.Fprintln(tw, strings.Join(vals, "\t"))
		}
	default:
		fmt.Fprintln(tw, data)
	}
	return tw.Flush()
}

// CLI is the top-level command-line application.
type CLI struct {
	Name          string
	Version       string
	Description   string
	Commands      []*Command
	GlobalOptions []Option
	Middleware    []MiddlewareFunc
	Stdout        io.Writer
	Stderr        io.Writer
	Stdin         io.Reader
	// Event hooks
	beforeAll func(ctx *Context)
	afterAll  func(ctx *Context, err error)
}

// New creates a CLI application.
func New(name, version string) *CLI {
	return &CLI{
		Name:    name,
		Version: version,
		Stdout:  os.Stdout,
		Stderr:  os.Stderr,
		Stdin:   os.Stdin,
	}
}

// AddCommand registers a top-level command.
func (c *CLI) AddCommand(cmd *Command) {
	c.Commands = append(c.Commands, cmd)
}

// AddGlobalOption registers a global option available to all commands.
func (c *CLI) AddGlobalOption(opt Option) {
	c.GlobalOptions = append(c.GlobalOptions, opt)
}

// Use adds global middleware that runs on every command.
func (c *CLI) Use(mw MiddlewareFunc) {
	c.Middleware = append(c.Middleware, mw)
}

// BeforeAll sets a hook that runs before any command.
func (c *CLI) BeforeAll(fn func(ctx *Context)) {
	c.beforeAll = fn
}

// AfterAll sets a hook that runs after any command.
func (c *CLI) AfterAll(fn func(ctx *Context, err error)) {
	c.afterAll = fn
}

// RunOS runs the process's own command line: Run(os.Args[1:]).
func (c *CLI) RunOS() (int, error) {
	return c.Run(os.Args[1:])
}

// Run parses argv and executes the matched command. It never reads the process's own arguments;
// RunOS does. (Until 29 Nov 2026 an empty list read them, and until 6 Dec 2026 a nil list still
// did. A nil list is what a caller holds after appending nothing to a new slice, so a caller that
// meant "no arguments" ran the program's own command line.)
func (c *CLI) Run(argv []string) (int, error) {

	usage := func(err error) (int, error) {
		fmt.Fprintf(c.Stderr, "Error: %v\n", err)
		return ExitUsageError, err
	}
	known := c.knownOptions()
	words, given, verdict, err := parseLine(argv, c.Commands, known)
	switch verdict {
	case "help":
		// The help of the command named so far, or of the whole tool.
		if path, _ := resolve(c.Commands, words); len(path) > 0 {
			fmt.Fprint(c.Stdout, CommandHelp(path[len(path)-1]))
		} else {
			fmt.Fprint(c.Stdout, c.Help())
		}
		return ExitSuccess, nil
	case "version":
		fmt.Fprintln(c.Stdout, c.VersionString())
		return ExitSuccess, nil
	case "usage":
		return usage(err)
	}
	if len(words) > 0 && words[0] == "help" {
		fmt.Fprint(c.Stdout, c.Help())
		return ExitSuccess, nil
	}
	if len(words) > 0 && words[0] == "version" {
		fmt.Fprintln(c.Stdout, c.VersionString())
		return ExitSuccess, nil
	}
	if len(words) == 0 {
		fmt.Fprint(c.Stdout, c.Help())
		return ExitUsageError, fmt.Errorf("no command specified")
	}

	path, positional := resolve(c.Commands, words)
	if len(path) == 0 {
		err := fmt.Errorf("unknown command: %s", words[0])
		fmt.Fprintf(c.Stderr, "Error: %v\n\n", err)
		fmt.Fprint(c.Stderr, c.Help())
		return ExitUsageError, err
	}
	cmd := path[len(path)-1]

	// An option belongs to every command or to one on the path; a required one must be given.
	// Until 29 Nov 2026 a global option after the command name was an unknown option, a command's
	// option was not taken by its subcommand, and a required option given empty was missing.
	// Of two on the path with one name, the innermost command's is meant. Until 25 Dec 2026 a name was
	// that of the first command to have it, and every other command's was refused; `-f` was always
	// the format, so a command could have no `-f` of its own.
	own := map[string]knownOption{}
	for _, k := range known {
		if k.isOn(path) {
			own[k.opt.Name] = k // a command comes after its parent, and after the global options
		}
	}
	opts, flags := map[string]string{}, map[string]bool{}
	globalOpts, globalFlags := map[string]string{}, map[string]bool{}
	for _, k := range own {
		if k.opt.Default != "" {
			opts[k.opt.Name] = k.opt.Default
			if k.scope == nil {
				globalOpts[k.opt.Name] = k.opt.Default
			}
		}
	}
	isGiven := map[*Option]bool{}
	for _, g := range given {
		meant := false
		for _, k := range g.named {
			if own[k.opt.Name] == k && k.opt.IsFlag == g.opt.IsFlag {
				g.knownOption, meant = k, true
			}
		}
		if !meant {
			return usage(fmt.Errorf("option --%s is not for %s", g.opt.Name, cmd.Name))
		}
		isGiven[g.opt] = true
		if g.opt.IsFlag {
			flags[g.opt.Name] = true
			if g.scope == nil {
				globalFlags[g.opt.Name] = true
			}
		} else {
			opts[g.opt.Name] = g.value
			if g.scope == nil || g.opt.Name == formatOption.Name { // a command's own --format sets the format too
				globalOpts[g.opt.Name] = g.value
			}
		}
	}
	for _, k := range known {
		if own[k.opt.Name] == k && k.opt.Required && !isGiven[k.opt] {
			return usage(fmt.Errorf("required option --%s is missing", k.opt.Name))
		}
	}

	// Determine output format.
	format := FormatPlain
	if f, ok := globalOpts["format"]; ok {
		format = OutputFormat(f)
	}

	// Build context.
	goCtx, cancel := context.WithCancel(context.Background())
	ctx := &Context{
		Command:     cmd,
		Args:        positional,
		Options:     opts,
		Flags:       flags,
		Stdout:      c.Stdout,
		Stderr:      c.Stderr,
		Stdin:       c.Stdin,
		Format:      format,
		context:     goCtx,
		cancelFunc:  cancel,
		globalOpts:  globalOpts,
		globalFlags: globalFlags,
	}
	defer cancel()

	execErr := c.guarded(func() error {
		if c.beforeAll != nil {
			c.beforeAll(ctx)
		}
		// Build middleware chain: global middleware + command middleware + handler.
		return c.executeWithMiddleware(ctx, cmd)
	})

	if c.afterAll != nil {
		afterErr := c.guarded(func() error { c.afterAll(ctx, execErr); return nil })
		if execErr == nil {
			execErr = afterErr
		}
	}

	if execErr != nil {
		fmt.Fprintf(c.Stderr, "Error: %v\n", execErr)
		return ExitError, execErr
	}
	return ExitSuccess, nil
}

// Help generates the help text.
func (c *CLI) Help() string {
	var sb strings.Builder
	sb.WriteString(fmt.Sprintf("%s", c.Name))
	if c.Version != "" {
		sb.WriteString(fmt.Sprintf(" v%s", c.Version))
	}
	sb.WriteString("\n")
	if c.Description != "" {
		sb.WriteString(c.Description + "\n")
	}
	sb.WriteString("\nUsage:\n")
	sb.WriteString(fmt.Sprintf("  %s [options] <command> [arguments]\n", c.Name))

	if len(c.Commands) > 0 {
		sb.WriteString("\nCommands:\n")
		maxLen := 0
		for _, cmd := range c.Commands {
			if len(cmd.Name) > maxLen {
				maxLen = len(cmd.Name)
			}
		}
		for _, cmd := range c.Commands {
			sb.WriteString(fmt.Sprintf("  %-*s  %s\n", maxLen, cmd.Name, cmd.Description))
		}
	}

	if len(c.GlobalOptions) > 0 {
		sb.WriteString("\nGlobal Options:\n")
		for _, opt := range c.GlobalOptions {
			flag := "--" + opt.Name
			if opt.Short != "" {
				flag = "-" + opt.Short + ", " + flag
			}
			sb.WriteString(fmt.Sprintf("  %-20s %s\n", flag, opt.Description))
		}
	}

	sb.WriteString("\n  --help               Show help\n")
	sb.WriteString("  --version            Show version\n")

	return sb.String()
}

// CommandHelp generates help for a specific command.
func CommandHelp(cmd *Command) string {
	var sb strings.Builder
	sb.WriteString(fmt.Sprintf("%s - %s\n", cmd.Name, cmd.Description))
	if cmd.Usage != "" {
		sb.WriteString(fmt.Sprintf("\nUsage:\n  %s\n", cmd.Usage))
	}

	if len(cmd.Options) > 0 {
		sb.WriteString("\nOptions:\n")
		for _, opt := range cmd.Options {
			flag := "--" + opt.Name
			if opt.Short != "" {
				flag = "-" + opt.Short + ", " + flag
			}
			desc := opt.Description
			if opt.Default != "" {
				desc += fmt.Sprintf(" (default: %s)", opt.Default)
			}
			if opt.Required {
				desc += " [required]"
			}
			sb.WriteString(fmt.Sprintf("  %-20s %s\n", flag, desc))
		}
	}

	if len(cmd.Subcommands) > 0 {
		sb.WriteString("\nSubcommands:\n")
		for _, sub := range cmd.Subcommands {
			sb.WriteString(fmt.Sprintf("  %-20s %s\n", sub.Name, sub.Description))
		}
	}

	return sb.String()
}

// VersionString returns the version string.
func (c *CLI) VersionString() string {
	return fmt.Sprintf("%s v%s", c.Name, c.Version)
}

// --- Internal ---

type knownOption struct {
	opt   *Option
	scope *Command // nil: every command
}

// isOn tells whether the option is for every command or for one of the path.
func (k knownOption) isOn(path []*Command) bool {
	return k.scope == nil || slices.Contains(path, k.scope)
}

var formatOption = Option{Name: "format", Short: "f", Description: "Output format: plain, json, table"}

// knownOptions lists every option with the command it belongs to.
func (c *CLI) knownOptions() []knownOption {
	var out []knownOption
	for i := range c.GlobalOptions {
		out = append(out, knownOption{&c.GlobalOptions[i], nil})
	}
	out = append(out, knownOption{&formatOption, nil})
	var walk func(cmds []*Command)
	walk = func(cmds []*Command) {
		for _, cmd := range cmds {
			for i := range cmd.Options {
				out = append(out, knownOption{&cmd.Options[i], cmd})
			}
			walk(cmd.Subcommands)
		}
	}
	walk(c.Commands)
	return out
}

type givenOption struct {
	knownOption               // how it was read
	named       []knownOption // all options of that name: several commands may have one
	value       string
}

// parseLine reads a command line left to right: the rules proved in Lean (Level5.lean, `cli_*`).
// `--` ends the options; `--name=value` and `--name value`, `-x` the short name; a flag takes no
// value. An unknown option, a flag given a value or a missing value is a usage error. Until 29 Nov
// 2026 `--` was read as an option with no name (an error), any number of dashes was accepted
// (`---name`, `-name`), and a long name matched a short one (`--v` for `-v`).
//
// Several commands may have an option of the same name. The one of the command the words name so far
// says whether a value follows; whose it is in the end, Run decides.
func parseLine(argv []string, commands []*Command, known []knownOption) (words []string, given []givenOption, verdict string, err error) {
	after := false
	for i := 0; i < len(argv); i++ {
		tok := argv[i]
		switch {
		case after:
			words = append(words, tok)
		case tok == "--":
			after = true
		case tok == "--help" || tok == "-h":
			return words, nil, "help", nil
		case tok == "--version" || tok == "-V":
			return nil, nil, "version", nil
		case strings.HasPrefix(tok, "-") && tok != "-":
			long := strings.HasPrefix(tok, "--")
			name, value, hasValue := strings.TrimPrefix(tok, "-"), "", false
			if long {
				name, value, hasValue = strings.Cut(tok[2:], "=")
			}
			path, _ := resolve(commands, words)
			var named []knownOption
			var found knownOption
			for _, k := range known {
				if (long && k.opt.Name == name) || (!long && k.opt.Short != "" && k.opt.Short == name) {
					named = append(named, k)
					if len(named) == 1 || k.isOn(path) {
						found = k
					}
				}
			}
			if len(named) == 0 {
				return nil, nil, "usage", fmt.Errorf("unknown option: %s", strings.SplitN(tok, "=", 2)[0])
			}
			switch {
			case hasValue && found.opt.IsFlag:
				return nil, nil, "usage", fmt.Errorf("option --%s takes no value", found.opt.Name)
			case hasValue:
				given = append(given, givenOption{found, named, value})
			case found.opt.IsFlag:
				given = append(given, givenOption{found, named, "true"})
			case i+1 < len(argv):
				i++
				given = append(given, givenOption{found, named, argv[i]})
			default:
				return nil, nil, "usage", fmt.Errorf("option --%s requires a value", found.opt.Name)
			}
		default:
			words = append(words, tok)
		}
	}
	return words, given, "ok", nil
}

// resolve finds the longest command path the words give, and the arguments after it.
func resolve(commands []*Command, words []string) (path []*Command, rest []string) {
	cmds := commands
	for i, w := range words {
		var next *Command
		for _, cmd := range cmds {
			if cmd.Name == w {
				next = cmd
				break
			}
		}
		if next == nil {
			return path, words[i:]
		}
		path = append(path, next)
		cmds = next.Subcommands
	}
	return path, nil
}

// guarded runs a handler or a hook. One that panics has failed: exit 1. Until 25 Dec 2026 it ended the
// program with exit 2, which stands for a usage error, and AfterAll was not called.
func (c *CLI) guarded(run func() error) (err error) {
	defer func() {
		if r := recover(); r != nil {
			err = fmt.Errorf("panic: %v", r)
			fmt.Fprintf(c.Stderr, "%s", debug.Stack())
		}
	}()
	return run()
}

func (c *CLI) executeWithMiddleware(ctx *Context, cmd *Command) error {
	// Combine global + command middleware.
	var allMW []MiddlewareFunc
	allMW = append(allMW, c.Middleware...)
	allMW = append(allMW, cmd.Middleware...)

	// Check help flag.
	if ctx.Flags["help"] {
		fmt.Fprint(ctx.Stdout, CommandHelp(cmd))
		return nil
	}

	if cmd.Run == nil {
		fmt.Fprint(ctx.Stdout, CommandHelp(cmd))
		return fmt.Errorf("command %q has no handler", cmd.Name)
	}

	// Build the chain from inside out.
	handler := cmd.Run
	for i := len(allMW) - 1; i >= 0; i-- {
		mw := allMW[i]
		next := handler
		handler = func(c *Context) error {
			return mw(c, func() error { return next(c) })
		}
	}

	return handler(ctx)
}
