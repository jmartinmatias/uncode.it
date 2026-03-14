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
	Args       []string            // positional arguments
	Options    map[string]string   // parsed option values
	Flags      map[string]bool     // parsed boolean flags
	Parent     *Context
	Stdout     io.Writer
	Stderr     io.Writer
	Stdin      io.Reader
	Format     OutputFormat
	context    context.Context
	cancelFunc context.CancelFunc
	// internal
	globalOpts map[string]string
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

// Run parses argv and executes the matched command.
func (c *CLI) Run(argv []string) (int, error) {
	if len(argv) == 0 {
		argv = os.Args[1:]
	}

	// Parse global options and find the command.
	globalOpts, globalFlags, remaining := c.parseGlobalOptions(argv)

	// Check built-in flags.
	if globalFlags["help"] || (len(remaining) > 0 && remaining[0] == "help") {
		fmt.Fprint(c.Stdout, c.Help())
		return ExitSuccess, nil
	}
	if globalFlags["version"] || (len(remaining) > 0 && remaining[0] == "version") {
		fmt.Fprintln(c.Stdout, c.VersionString())
		return ExitSuccess, nil
	}

	if len(remaining) == 0 {
		fmt.Fprint(c.Stdout, c.Help())
		return ExitUsageError, fmt.Errorf("no command specified")
	}

	// Route to command (supports nesting).
	cmd, cmdArgs, err := c.findCommand(c.Commands, remaining)
	if err != nil {
		fmt.Fprintf(c.Stderr, "Error: %v\n\n", err)
		fmt.Fprint(c.Stderr, c.Help())
		return ExitUsageError, err
	}

	// Parse command-specific options.
	opts, flags, positional, err := parseCommandOptions(cmd, cmdArgs)
	if err != nil {
		fmt.Fprintf(c.Stderr, "Error: %v\n", err)
		return ExitUsageError, err
	}

	// Check required options.
	for _, o := range cmd.Options {
		if o.Required && opts[o.Name] == "" && !o.IsFlag {
			err := fmt.Errorf("required option --%s is missing", o.Name)
			fmt.Fprintf(c.Stderr, "Error: %v\n", err)
			return ExitUsageError, err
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

	if c.beforeAll != nil {
		c.beforeAll(ctx)
	}

	// Build middleware chain: global middleware + command middleware + handler.
	execErr := c.executeWithMiddleware(ctx, cmd)

	if c.afterAll != nil {
		c.afterAll(ctx, execErr)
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

func (c *CLI) parseGlobalOptions(argv []string) (opts map[string]string, flags map[string]bool, remaining []string) {
	opts = make(map[string]string)
	flags = make(map[string]bool)

	i := 0
	for i < len(argv) {
		arg := argv[i]
		if !strings.HasPrefix(arg, "-") {
			remaining = append(remaining, argv[i:]...)
			break
		}

		name := strings.TrimLeft(arg, "-")

		// Check built-in flags.
		if name == "help" || name == "h" {
			flags["help"] = true
			i++
			continue
		}
		if name == "version" || name == "V" {
			flags["version"] = true
			i++
			continue
		}

		// Match against global options.
		matched := false
		for _, opt := range c.GlobalOptions {
			if name == opt.Name || name == opt.Short {
				if opt.IsFlag {
					flags[opt.Name] = true
				} else if i+1 < len(argv) {
					i++
					opts[opt.Name] = argv[i]
				}
				matched = true
				break
			}
		}
		if !matched {
			// Unknown global option: pass to command.
			remaining = append(remaining, argv[i:]...)
			break
		}
		i++
	}
	return
}

func (c *CLI) findCommand(commands []*Command, args []string) (*Command, []string, error) {
	if len(args) == 0 {
		return nil, nil, fmt.Errorf("no command specified")
	}

	name := args[0]
	for _, cmd := range commands {
		if cmd.Name == name {
			// Check for subcommand.
			if len(cmd.Subcommands) > 0 && len(args) > 1 && !strings.HasPrefix(args[1], "-") {
				sub, subArgs, err := c.findCommand(cmd.Subcommands, args[1:])
				if err == nil {
					return sub, subArgs, nil
				}
			}
			return cmd, args[1:], nil
		}
	}
	return nil, nil, fmt.Errorf("unknown command: %s", name)
}

func parseCommandOptions(cmd *Command, args []string) (opts map[string]string, flags map[string]bool, positional []string, err error) {
	opts = make(map[string]string)
	flags = make(map[string]bool)

	// Apply defaults.
	for _, opt := range cmd.Options {
		if opt.Default != "" {
			opts[opt.Name] = opt.Default
		}
	}

	i := 0
	for i < len(args) {
		arg := args[i]
		if !strings.HasPrefix(arg, "-") {
			positional = append(positional, arg)
			i++
			continue
		}

		// Handle --key=value syntax.
		name := strings.TrimLeft(arg, "-")
		var value string
		hasValue := false
		if eqIdx := strings.IndexByte(name, '='); eqIdx >= 0 {
			value = name[eqIdx+1:]
			name = name[:eqIdx]
			hasValue = true
		}

		// Find matching option.
		found := false
		for _, opt := range cmd.Options {
			if name == opt.Name || name == opt.Short {
				found = true
				if opt.IsFlag {
					flags[opt.Name] = true
				} else if hasValue {
					opts[opt.Name] = value
				} else if i+1 < len(args) {
					i++
					opts[opt.Name] = args[i]
				} else {
					return nil, nil, nil, fmt.Errorf("option --%s requires a value", opt.Name)
				}
				break
			}
		}

		if !found {
			// Help for this command.
			if name == "help" || name == "h" {
				flags["help"] = true
			} else {
				return nil, nil, nil, fmt.Errorf("unknown option: --%s", name)
			}
		}
		i++
	}
	return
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
