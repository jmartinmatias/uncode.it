# 072 · cli-tool

Level 5 (Organisms) · family: Programs · introduced 2026-03-03

## What it is

A complete command-line application. Parses arguments, routes to commands, executes workflows, and reports results. Composed entirely from lower levels.

## Interface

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

## Built from

Imports, in the TypeScript code: [middleware](056-middleware.md) (level 3), [store](062-store.md) (level 3), [event-bus](068-event-bus.md) (level 4).

## Used by

No other brick imports it.

## Rules proved

8 theorems in `proofs/lean/Uncode/Level5.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `cli_after_dashdash_all_words`: After `--`, every token is an argument, whatever it looks like.
- `cli_unknown_is_usage`: An unknown option is a usage error.
- `cli_eq_is_space`: `--name=value` is `--name value`, for an option that takes a value.
- `cli_route_longest`: The command is the longest path: the first argument is not a subcommand of the last command.
- `cli_ran_is_valid`: The handler runs only with options that belong to the path and with every required one.
- `cli_exit_codes`: Exit codes: 2 for a usage error and nothing else; 0 or 1 from the handler, which ran only on a valid command line; 0 for the help.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-5/cli-tool` |
| Python | `implementations/python/level-5/cli-tool` |
| Go | `implementations/go/level-5/cli-tool` |
| Rust | `implementations/rust/level-5/src/cli_tool.rs` |
| lunna | `implementations/lunna/level-5/cli_tool.lunna` |
| Reasoning pattern | `implementations/reasoning/level-5/cli-tool` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/cli_diff.py`, 800 cases.

## Faults found

14 rows in `BUGS.md`: 4 failed the spec as it stood, 10 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 316 to 327, 465, 530.

## Spec

`specs/level-5/cli-tool/SPEC.md`, `specs/level-5/cli-tool/SCENARIOS.md`
