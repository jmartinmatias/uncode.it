# SPEC: cli-tool

## Purpose
A complete command-line application. Parses arguments, routes to commands, executes workflows, and reports results. Composed entirely from lower levels.

## Composed From (Level 4)
- `task-engine` — command execution as workflows
- `data-pipeline` — input processing (stdin, files)
- `event-bus` — inter-command communication
- `notification-system` — output formatting and delivery (stdout, files, webhooks)

## Composed From (Level 3)
- `router` — command routing from parsed args
- `store` — configuration and state persistence
- `middleware` — pre/post command hooks (logging, auth)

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
- This is Level 5: the organism. Pure composition, zero new primitives.
