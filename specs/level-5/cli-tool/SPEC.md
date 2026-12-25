# SPEC: cli-tool

## Purpose
A complete command-line application. Parses arguments, routes to commands, executes workflows, and reports results.

## Composed From
What the code imports. The Go version stands alone.
- `event-bus`: events of a run (Python and TypeScript)
- `middleware`: hooks around a command (TypeScript)
- `store`: configuration and state (TypeScript)
- `task-engine`: a command as a workflow (Python)
- `notification-system`: reporting the result (Python)

## Interface (pseudocode)
```
cliTool(config) → CLI

Config:
  name: string
  version: string
  commands: CommandConfig[]
  globalOptions: OptionConfig[]
  middleware: MiddlewareConfig[]

cli.run(argv)       → Promise<Result<output, Error>>
cli.help()          → string
cli.version()       → string
```

## Behavior
- Parses argv into command + options + arguments
- Routes to matching command handler
- Global middleware runs on every command (e.g., --verbose, --config)
- Commands can be nested: `cli users list --active`
- Help auto-generated from command configs
- Exit codes: 0 on success, 1 on error, 2 on usage error
- Stdin support: pipe data into commands
- Output formatters: json, table, plain (configurable)
- Config file support: load defaults from ~/.toolrc or similar

## Rules proved (29 Nov 2026)
Proved in Lean (`cli_*` in `proofs/lean/Uncode/Level5.lean`) on a model of the command line, read
left to right: `--` ends the options, and every token after it is an argument; `--help` or `-h`
asks for the help; `--name=value` and `--name value` give an option its value, `-x` is its short
name, and a flag takes no value; any other token that starts with `-` (but `-` alone) is an unknown
option. The first help or usage error decides. The words are the command path, as long as each is
a subcommand of the one before, then the arguments. An option belongs to every command or to one;
it is a usage error unless its command is on the path, and a required option of the path must be
given. Help text, output formats, middleware, stdin and config files are outside the model. The
code is tested against these rules.
- **After `--`, every token is an argument,** whatever it looks like.
- **An unknown option is a usage error,** and so is a flag given a value or a missing value.
- **`--name=value` is `--name value`** for an option that takes a value.
- **The command is the longest path:** the first argument is not a subcommand of the last command.
- **The handler runs only with options that belong to the path, and with every required one.**
- **Exit 2 is a usage error and nothing else;** 1 is a handler that failed, 0 one that succeeded, or the help.

Choices made where the spec was silent or the three languages differed (29 Nov 2026): no command
is a usage error; options, global or of a command on the path, go anywhere on the line; an option
is its whole name (no abbreviations); a value can start with `-`; the last of a repeated option wins.
Several commands may each have an option of the same long or short name (25 Dec 2026; the model has each
name once): the innermost command of the path that has it is meant. Whether a value follows is read from
the words so far, so where one command's `-f` is a flag and another's takes a value (as the built-in
`-f`, the format, does in TypeScript and Go), write it after the command.

### The code against the definition itself (29 Nov 2026)
`scripts/cli_diff.py` runs the definition, through Lean's interpreter (`proofs/lean/diff/CliDiff.lean`),
beside the cli-tool in Python, TypeScript and Go, with the same tree (`a`, `a b`, `a b c`, `d`), a
flag and a valued option for every command, a flag of `a`, a valued option of `b`, a required one of
`b` and a required one of `d`, on random command lines with `--`, `=`, short names, unknown options
and the help. The outcome must agree: the help, a usage error, or the command that ran, with its
options and arguments and its exit code. In the test suite: 800 lines (257 exit 0, 23 exit 1, 35
help, 485 usage errors), all three agree, and on two more seeds. The old code could not be run this
way; its faults were shown by tests that fail on it. Ten planted faults were caught on 400 lines: in
Python `--` not honoured (4 disagreed), an unknown option ignored (12), a flag given a value (9), the
option's command not checked (5), required options not checked (24), one level of subcommands only
(29); in TypeScript a value starting with `-` refused (26) and the option's command not checked (5);
in Go `--` not honoured (2) and required options checked on the last command only (11, once the
check had a required option on a command with a subcommand).

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **Python: a command could not take arguments; a third level of subcommands was a usage error.**
- **Python: `--verb` was taken for `--verbose`; the help and the errors were not in the result.**
- **TypeScript: an unknown option ran the command; `--name=value` was not understood; any command's option was taken by every command.**
- **TypeScript: no command was exit 0.** One existing test changed.
- **Go: `--` was an error; a global option after the command, or a parent's option after the subcommand, was refused; an empty value was missing; an empty list ran the process's own command line.**

### Fixed (25 Dec 2026, shown by a test that fails on the old code)
- **All three: of two commands with an option of the same name, only one could use it.** For the first (in Python the last) it worked; every other was told "option --user is not for remove". In TypeScript and Go a command's own `-f` was always read as `--format`.
- **Go: a handler, a middleware or a `BeforeAll` or `AfterAll` hook that panicked ended the program with exit 2,** which stands for a usage error, and `AfterAll` was not called. It is a failure now, exit 1, and the trace goes to stderr.
- **Python: a value its type cannot read is a usage error whatever the type raises.** `Decimal` raises an ArithmeticError, which left `run`.
- **TypeScript: a result that cannot be written in the format asked for is shown as Node shows it.** With `--format json` a BigInt, or a result that holds itself, made `run` reject after the handler had done its work. A BigInt is written as text.

### Changed 6 Dec 2026
- **Go: `Run(args)` never reads the process's own arguments; `RunOS()` does** (it is
  `Run(os.Args[1:])`). The rule of 29 Nov was "only nil reads the process's arguments", but nil is
  what Go code holds after `append` with nothing appended, so a caller that filtered its arguments
  down to none ran the program's own command line. A nil list is now an empty line: a usage error.
