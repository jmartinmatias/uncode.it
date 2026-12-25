package clitool

import (
	"bytes"
	"fmt"
	"os"
	"strings"
	"testing"
)

func newTestCLI() *CLI {
	cli := New("testcli", "1.0.0")
	cli.Description = "A test CLI tool"
	cli.Stdout = &bytes.Buffer{}
	cli.Stderr = &bytes.Buffer{}
	return cli
}

func TestNewCLI(t *testing.T) {
	cli := New("myapp", "2.0.0")
	if cli.Name != "myapp" {
		t.Errorf("expected name 'myapp', got %q", cli.Name)
	}
	if cli.Version != "2.0.0" {
		t.Errorf("expected version '2.0.0', got %q", cli.Version)
	}
}

func TestHelpFlag(t *testing.T) {
	cli := newTestCLI()
	cli.AddCommand(&Command{
		Name:        "greet",
		Description: "Say hello",
		Run: func(ctx *Context) error {
			return nil
		},
	})

	code, _ := cli.Run([]string{"--help"})
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}

	output := cli.Stdout.(*bytes.Buffer).String()
	if !strings.Contains(output, "testcli") {
		t.Error("help output should contain app name")
	}
	if !strings.Contains(output, "greet") {
		t.Error("help output should list commands")
	}
}

func TestVersionFlag(t *testing.T) {
	cli := newTestCLI()

	code, _ := cli.Run([]string{"--version"})
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}

	output := cli.Stdout.(*bytes.Buffer).String()
	if !strings.Contains(output, "1.0.0") {
		t.Errorf("version output should contain version: %q", output)
	}
}

func TestBasicCommand(t *testing.T) {
	cli := newTestCLI()

	var called bool
	cli.AddCommand(&Command{
		Name:        "hello",
		Description: "Say hello",
		Run: func(ctx *Context) error {
			called = true
			ctx.WriteResult("hello world")
			return nil
		},
	})

	code, err := cli.Run([]string{"hello"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}
	if !called {
		t.Error("command handler not called")
	}

	output := cli.Stdout.(*bytes.Buffer).String()
	if !strings.Contains(output, "hello world") {
		t.Errorf("expected 'hello world' in output, got %q", output)
	}
}

func TestCommandOptions(t *testing.T) {
	cli := newTestCLI()

	var gotName, gotAge string
	cli.AddCommand(&Command{
		Name:        "greet",
		Description: "Greet someone",
		Options: []Option{
			{Name: "name", Short: "n", Description: "Name to greet", Required: true},
			{Name: "age", Short: "a", Description: "Age", Default: "25"},
		},
		Run: func(ctx *Context) error {
			gotName = ctx.String("name")
			gotAge = ctx.String("age")
			return nil
		},
	})

	code, err := cli.Run([]string{"greet", "--name", "Alice", "--age", "30"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}
	if gotName != "Alice" {
		t.Errorf("expected name 'Alice', got %q", gotName)
	}
	if gotAge != "30" {
		t.Errorf("expected age '30', got %q", gotAge)
	}
}

func TestCommandOptionDefaults(t *testing.T) {
	cli := newTestCLI()

	var gotFormat string
	cli.AddCommand(&Command{
		Name:        "list",
		Description: "List items",
		Options: []Option{
			{Name: "format", Short: "f", Description: "Output format", Default: "table"},
		},
		Run: func(ctx *Context) error {
			gotFormat = ctx.String("format")
			return nil
		},
	})

	code, err := cli.Run([]string{"list"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}
	if gotFormat != "table" {
		t.Errorf("expected default format 'table', got %q", gotFormat)
	}
}

func TestRequiredOption(t *testing.T) {
	cli := newTestCLI()

	cli.AddCommand(&Command{
		Name:        "deploy",
		Description: "Deploy app",
		Options: []Option{
			{Name: "target", Description: "Deploy target", Required: true},
		},
		Run: func(ctx *Context) error {
			return nil
		},
	})

	code, err := cli.Run([]string{"deploy"})
	if code != ExitUsageError {
		t.Errorf("expected exit %d for missing required option, got %d", ExitUsageError, code)
	}
	if err == nil {
		t.Error("expected error for missing required option")
	}
}

func TestBooleanFlags(t *testing.T) {
	cli := newTestCLI()

	var verbose, dryRun bool
	cli.AddCommand(&Command{
		Name:        "run",
		Description: "Run task",
		Options: []Option{
			{Name: "verbose", Short: "v", Description: "Verbose output", IsFlag: true},
			{Name: "dry-run", Description: "Dry run mode", IsFlag: true},
		},
		Run: func(ctx *Context) error {
			verbose = ctx.Flag("verbose")
			dryRun = ctx.Flag("dry-run")
			return nil
		},
	})

	code, err := cli.Run([]string{"run", "--verbose", "--dry-run"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}
	if !verbose {
		t.Error("expected verbose flag to be true")
	}
	if !dryRun {
		t.Error("expected dry-run flag to be true")
	}
}

func TestPositionalArguments(t *testing.T) {
	cli := newTestCLI()

	var gotArgs []string
	cli.AddCommand(&Command{
		Name:        "copy",
		Description: "Copy files",
		Run: func(ctx *Context) error {
			gotArgs = ctx.Args
			return nil
		},
	})

	code, err := cli.Run([]string{"copy", "file1.txt", "file2.txt"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}
	if len(gotArgs) != 2 || gotArgs[0] != "file1.txt" || gotArgs[1] != "file2.txt" {
		t.Errorf("expected [file1.txt file2.txt], got %v", gotArgs)
	}
}

func TestNestedSubcommands(t *testing.T) {
	cli := newTestCLI()

	var gotAction string
	cli.AddCommand(&Command{
		Name:        "users",
		Description: "User management",
		Subcommands: []*Command{
			{
				Name:        "list",
				Description: "List users",
				Options: []Option{
					{Name: "active", Description: "Active only", IsFlag: true},
				},
				Run: func(ctx *Context) error {
					gotAction = "list"
					if ctx.Flag("active") {
						gotAction = "list-active"
					}
					return nil
				},
			},
			{
				Name:        "create",
				Description: "Create user",
				Run: func(ctx *Context) error {
					gotAction = "create"
					return nil
				},
			},
		},
	})

	code, err := cli.Run([]string{"users", "list", "--active"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}
	if gotAction != "list-active" {
		t.Errorf("expected 'list-active', got %q", gotAction)
	}
}

func TestGlobalOptions(t *testing.T) {
	cli := newTestCLI()

	cli.AddGlobalOption(Option{
		Name:        "format",
		Short:       "f",
		Description: "Output format",
		Default:     "plain",
	})

	var gotFormat OutputFormat
	cli.AddCommand(&Command{
		Name:        "show",
		Description: "Show items",
		Run: func(ctx *Context) error {
			gotFormat = ctx.Format
			return nil
		},
	})

	code, err := cli.Run([]string{"--format", "json", "show"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}
	if gotFormat != FormatJSON {
		t.Errorf("expected json format, got %q", gotFormat)
	}
}

func TestGlobalMiddleware(t *testing.T) {
	cli := newTestCLI()

	var middlewareOrder []string

	cli.Use(func(ctx *Context, next func() error) error {
		middlewareOrder = append(middlewareOrder, "global-before")
		err := next()
		middlewareOrder = append(middlewareOrder, "global-after")
		return err
	})

	cli.AddCommand(&Command{
		Name:        "test",
		Description: "Test command",
		Middleware: []MiddlewareFunc{
			func(ctx *Context, next func() error) error {
				middlewareOrder = append(middlewareOrder, "cmd-before")
				err := next()
				middlewareOrder = append(middlewareOrder, "cmd-after")
				return err
			},
		},
		Run: func(ctx *Context) error {
			middlewareOrder = append(middlewareOrder, "handler")
			return nil
		},
	})

	code, err := cli.Run([]string{"test"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}

	expected := []string{"global-before", "cmd-before", "handler", "cmd-after", "global-after"}
	if len(middlewareOrder) != len(expected) {
		t.Fatalf("expected %d middleware calls, got %d: %v", len(expected), len(middlewareOrder), middlewareOrder)
	}
	for i, e := range expected {
		if middlewareOrder[i] != e {
			t.Errorf("middleware order[%d]: expected %q, got %q", i, e, middlewareOrder[i])
		}
	}
}

func TestUnknownCommand(t *testing.T) {
	cli := newTestCLI()

	code, err := cli.Run([]string{"nonexistent"})
	if code != ExitUsageError {
		t.Errorf("expected exit %d, got %d", ExitUsageError, code)
	}
	if err == nil {
		t.Error("expected error for unknown command")
	}
}

func TestNoCommand(t *testing.T) {
	cli := newTestCLI()

	code, _ := cli.Run([]string{})
	if code != ExitUsageError {
		t.Errorf("expected exit %d for no command, got %d", ExitUsageError, code)
	}
}

func TestCommandError(t *testing.T) {
	cli := newTestCLI()

	cli.AddCommand(&Command{
		Name:        "fail",
		Description: "Always fails",
		Run: func(ctx *Context) error {
			return &TestError{"something went wrong"}
		},
	})

	code, err := cli.Run([]string{"fail"})
	if code != ExitError {
		t.Errorf("expected exit %d, got %d", ExitError, code)
	}
	if err == nil {
		t.Error("expected error from failing command")
	}
}

type TestError struct {
	msg string
}

func (e *TestError) Error() string { return e.msg }

func TestJSONOutput(t *testing.T) {
	cli := newTestCLI()

	cli.AddGlobalOption(Option{Name: "format", Short: "f", Description: "Output format"})

	cli.AddCommand(&Command{
		Name:        "data",
		Description: "Show data",
		Run: func(ctx *Context) error {
			return ctx.WriteResult(map[string]string{"key": "value"})
		},
	})

	code, err := cli.Run([]string{"--format", "json", "data"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}

	output := cli.Stdout.(*bytes.Buffer).String()
	if !strings.Contains(output, `"key"`) || !strings.Contains(output, `"value"`) {
		t.Errorf("expected JSON output with key/value, got %q", output)
	}
}

func TestBeforeAfterHooks(t *testing.T) {
	cli := newTestCLI()

	var hookOrder []string

	cli.BeforeAll(func(ctx *Context) {
		hookOrder = append(hookOrder, "before")
	})
	cli.AfterAll(func(ctx *Context, err error) {
		hookOrder = append(hookOrder, "after")
	})

	cli.AddCommand(&Command{
		Name:        "test",
		Description: "Test",
		Run: func(ctx *Context) error {
			hookOrder = append(hookOrder, "run")
			return nil
		},
	})

	cli.Run([]string{"test"})

	expected := []string{"before", "run", "after"}
	if len(hookOrder) != len(expected) {
		t.Fatalf("expected %d hooks, got %d: %v", len(expected), len(hookOrder), hookOrder)
	}
	for i, e := range expected {
		if hookOrder[i] != e {
			t.Errorf("hook order[%d]: expected %q, got %q", i, e, hookOrder[i])
		}
	}
}

func TestKeyValueOptionSyntax(t *testing.T) {
	cli := newTestCLI()

	var gotVal string
	cli.AddCommand(&Command{
		Name:        "test",
		Description: "Test",
		Options: []Option{
			{Name: "key", Description: "A key"},
		},
		Run: func(ctx *Context) error {
			gotVal = ctx.String("key")
			return nil
		},
	})

	code, err := cli.Run([]string{"test", "--key=myvalue"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}
	if gotVal != "myvalue" {
		t.Errorf("expected 'myvalue', got %q", gotVal)
	}
}

func TestCommandHelp(t *testing.T) {
	cli := newTestCLI()

	cli.AddCommand(&Command{
		Name:        "deploy",
		Description: "Deploy application",
		Usage:       "deploy [options] <target>",
		Options: []Option{
			{Name: "env", Description: "Environment", Default: "staging"},
			{Name: "force", Description: "Force deploy", IsFlag: true},
		},
		Run: func(ctx *Context) error {
			return nil
		},
	})

	code, err := cli.Run([]string{"deploy", "--help"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}

	output := cli.Stdout.(*bytes.Buffer).String()
	if !strings.Contains(output, "deploy") {
		t.Error("command help should contain command name")
	}
	if !strings.Contains(output, "env") {
		t.Error("command help should list options")
	}
}

func TestShortOptionAlias(t *testing.T) {
	cli := newTestCLI()

	var gotVal string
	cli.AddCommand(&Command{
		Name:        "test",
		Description: "Test",
		Options: []Option{
			{Name: "output", Short: "o", Description: "Output file"},
		},
		Run: func(ctx *Context) error {
			gotVal = ctx.String("output")
			return nil
		},
	})

	code, err := cli.Run([]string{"test", "-o", "result.txt"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}
	if gotVal != "result.txt" {
		t.Errorf("expected 'result.txt', got %q", gotVal)
	}
}

func TestGlobalBooleanFlag(t *testing.T) {
	cli := newTestCLI()

	cli.AddGlobalOption(Option{
		Name:        "verbose",
		Short:       "v",
		Description: "Verbose output",
		IsFlag:      true,
	})

	var gotVerbose bool
	cli.AddCommand(&Command{
		Name:        "test",
		Description: "Test",
		Run: func(ctx *Context) error {
			gotVerbose = ctx.Flag("verbose")
			return nil
		},
	})

	code, err := cli.Run([]string{"--verbose", "test"})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if code != ExitSuccess {
		t.Errorf("expected exit 0, got %d", code)
	}
	if !gotVerbose {
		t.Error("expected verbose flag to be true")
	}
}

// ─── Found while writing the command line's rules (29 Nov 2026) ───

func treeCLI(seen *[]*Context) *CLI {
	c := newTestCLI()
	c.AddGlobalOption(Option{Name: "out", Short: "o"})
	run := func(ctx *Context) error { *seen = append(*seen, ctx); return nil }
	sub := &Command{Name: "b", Run: run}
	c.AddCommand(&Command{Name: "a", Run: run, Options: []Option{{Name: "x", IsFlag: true}}, Subcommands: []*Command{sub}})
	return c
}

func TestDoubleDashEndsTheOptions(t *testing.T) {
	var seen []*Context
	code, err := treeCLI(&seen).Run([]string{"a", "--", "-x", "--out"})
	if code != ExitSuccess || err != nil || len(seen) != 1 || strings.Join(seen[0].Args, " ") != "-x --out" {
		t.Fatalf("code %d, err %v, seen %d", code, err, len(seen))
	}
}

func TestAGlobalOptionAfterTheCommand(t *testing.T) {
	var seen []*Context
	code, err := treeCLI(&seen).Run([]string{"a", "--out", "f"})
	if code != ExitSuccess || err != nil || len(seen) != 1 || seen[0].String("out") != "f" {
		t.Fatalf("code %d, err %v", code, err)
	}
}

func TestAParentOptionAfterTheSubcommand(t *testing.T) {
	var seen []*Context
	code, err := treeCLI(&seen).Run([]string{"a", "b", "--x"})
	if code != ExitSuccess || err != nil || len(seen) != 1 || !seen[0].Flag("x") {
		t.Fatalf("code %d, err %v", code, err)
	}
}

func TestAnEmptyLineIsNotTheProcessLine(t *testing.T) {
	var seen []*Context
	saved := os.Args
	os.Args = []string{"prog", "a"} // the process's own line names a command
	defer func() { os.Args = saved }()
	code, _ := treeCLI(&seen).Run([]string{})
	if code != ExitUsageError || len(seen) != 0 {
		t.Fatalf("code %d", code)
	}
}

// 6 Dec 2026: Run(nil) read the process's own arguments, and a list built with append to which
// nothing was appended is nil.
func TestANilLineIsNotTheProcessLine(t *testing.T) {
	var seen []*Context
	saved := os.Args
	os.Args = []string{"prog", "a"} // the process's own line names a command
	defer func() { os.Args = saved }()
	var built []string
	for _, word := range []string{} {
		built = append(built, word)
	}
	if code, _ := treeCLI(&seen).Run(built); code != ExitUsageError || len(seen) != 0 {
		t.Fatalf("a nil list built with append: code %d, %d commands ran", code, len(seen))
	}
	if code, _ := treeCLI(&seen).Run(nil); code != ExitUsageError || len(seen) != 0 {
		t.Fatalf("nil: code %d, %d commands ran", code, len(seen))
	}
}

func TestRunOSRunsTheProcessLine(t *testing.T) {
	var seen []*Context
	saved := os.Args
	os.Args = []string{"prog", "a"}
	defer func() { os.Args = saved }()
	if code, err := treeCLI(&seen).RunOS(); code != ExitSuccess || err != nil || len(seen) != 1 {
		t.Fatalf("code %d, err %v, %d commands ran", code, err, len(seen))
	}
}

// 25 Dec 2026: a name was that of the first command to have it, and every other command's was refused;
// a command's own -f was read as the format.
func TestSeveralCommandsMayHaveAnOptionOfTheSameName(t *testing.T) {
	var got string
	show := func(ctx *Context) error {
		got = strings.TrimSpace(fmt.Sprintf("%s user=%s file=%s level=%s force=%v %v", ctx.Command.Name,
			ctx.String("user"), ctx.String("file"), ctx.String("level"), ctx.Flag("force"), ctx.Args))
		return nil
	}
	user := Option{Name: "user", Short: "u", Required: true}
	cli := newTestCLI()
	cli.AddGlobalOption(Option{Name: "level", Short: "l", Default: "low"})
	cli.AddCommand(&Command{Name: "add", Options: []Option{user, {Name: "force", Short: "f", IsFlag: true}}, Run: show})
	cli.AddCommand(&Command{Name: "remove", Options: []Option{user, {Name: "file", Short: "f"}}, Run: show,
		Subcommands: []*Command{{Name: "all", Options: []Option{{Name: "user", Short: "u", Default: "everyone"}, {Name: "level", Short: "l"}}, Run: show}}})
	for _, c := range [][2]string{
		{"add --user ann", "add user=ann file= level=low force=false []"},
		{"remove --user ann", "remove user=ann file= level=low force=false []"},
		{"--user ann remove", "remove user=ann file= level=low force=false []"},
		{"remove -u ann -f x", "remove user=ann file=x level=low force=false []"},
		{"add -u ann -f x", "add user=ann file= level=low force=true [x]"},
		{"remove all -l high", "all user=everyone file= level=high force=false []"},
		{"remove", "required option --user is missing"},
		{"remove -u ann --force", "option --force is not for remove"},
	} {
		got = ""
		if _, err := cli.Run(strings.Fields(c[0])); err != nil {
			got = err.Error()
		}
		if got != c[1] {
			t.Errorf("%s: %s, not %s", c[0], got, c[1])
		}
	}
}

// A command that lists --format among its own options, for its help, still sets the output format, as in
// TypeScript and Python.
func TestACommandsOwnFormatOptionSetsTheFormat(t *testing.T) {
	var got OutputFormat
	cli := newTestCLI()
	cli.AddCommand(&Command{Name: "export", Options: []Option{{Name: "format", Short: "f"}},
		Run: func(ctx *Context) error { got = ctx.Format; return nil }})
	for line, want := range map[string]OutputFormat{"export": FormatPlain, "export --format json": FormatJSON, "-f table export": FormatTable} {
		if _, err := cli.Run(strings.Fields(line)); err != nil || got != want {
			t.Errorf("%s: %s, not %s (%v)", line, got, want, err)
		}
	}
}

// Until 25 Dec 2026 a panic ended the program with exit 2, which stands for a usage error.
func TestAHandlerOrMiddlewareThatPanicsHasFailed(t *testing.T) {
	cli := newTestCLI()
	var after []string
	cli.AfterAll(func(ctx *Context, err error) { after = append(after, err.Error()) })
	cli.AddCommand(&Command{Name: "pay", Run: func(ctx *Context) error { panic("no db") }})
	cli.AddCommand(&Command{Name: "list", Run: func(ctx *Context) error { return nil },
		Middleware: []MiddlewareFunc{func(ctx *Context, next func() error) error { panic("no log") }}})
	for name, want := range map[string]string{"pay": "panic: no db", "list": "panic: no log"} {
		after = nil
		code, err := cli.Run([]string{name})
		if code != ExitError || err == nil || err.Error() != want || len(after) != 1 || after[0] != want {
			t.Errorf("%s: exit %d, %v, AfterAll heard %q", name, code, err, after)
		}
	}
	if told := cli.Stderr.(*bytes.Buffer).String(); !strings.Contains(told, "cli_test.go") {
		t.Errorf("where it panicked is not told: %s", told)
	}
}

func TestAHookThatPanicsHasFailed(t *testing.T) {
	ran, heard := 0, error(nil)
	cli := newTestCLI()
	cli.AddCommand(&Command{Name: "pay", Run: func(ctx *Context) error { ran++; return nil }})
	cli.BeforeAll(func(ctx *Context) { panic("no config") })
	cli.AfterAll(func(ctx *Context, err error) { heard = err })
	if code, err := cli.Run([]string{"pay"}); code != ExitError || err == nil || ran != 0 || heard != err {
		t.Errorf("before: exit %d, %v, the handler ran %d times, AfterAll heard %v", code, err, ran, heard)
	}
	cli.BeforeAll(nil)
	cli.AfterAll(func(ctx *Context, err error) { panic("no log") })
	if code, err := cli.Run([]string{"pay"}); code != ExitError || err == nil || err.Error() != "panic: no log" || ran != 1 {
		t.Errorf("after: exit %d, %v, the handler ran %d times", code, err, ran)
	}
}
