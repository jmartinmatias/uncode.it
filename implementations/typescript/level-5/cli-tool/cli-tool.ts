/**
 * cli-tool --- Level 5 Organism
 *
 * Complete CLI application framework. Parses arguments, routes to commands,
 * executes workflows, and reports results.
 *
 * Imports event-bus (level 4), store and middleware (level 3).
 */

import { inspect } from 'node:util'
import { eventBus } from '../../level-4/event-bus/event-bus'
import { store } from '../../level-3/store/store'
import { middleware as createMiddleware, type Middleware, type MiddlewareFn } from '../../level-3/middleware/middleware'

// ---- Types ----

export interface OptionConfig {
  name: string
  alias?: string
  description: string
  type: 'string' | 'boolean' | 'number'
  default?: unknown
  required?: boolean
}

export interface CommandConfig {
  name: string
  description: string
  options?: OptionConfig[]
  args?: { name: string; description: string; required?: boolean }[]
  handler: (ctx: CommandContext) => unknown | Promise<unknown>
  subcommands?: CommandConfig[]
}

export interface MiddlewareHook {
  name: string
  fn: MiddlewareFn<CommandContext, CommandResult>
}

export interface CLIConfig {
  name: string
  version: string
  description?: string
  commands: CommandConfig[]
  globalOptions?: OptionConfig[]
  middleware?: MiddlewareHook[]
}

export interface ParsedArgs {
  command: string[]
  options: Record<string, unknown>
  args: string[]
  raw: string[]
}

export interface CommandContext {
  command: string[]
  options: Record<string, unknown>
  args: string[]
  globalOptions: Record<string, unknown>
  config: Record<string, unknown>
  stdin?: string
}

export interface CommandResult {
  exitCode: number
  output?: unknown
  error?: string
}

export interface CLI {
  run(argv: string[]): Promise<CommandResult>
  help(command?: string[]): string
  version(): string
  register(command: CommandConfig): void
}

// ---- Argument parser ----

/** What a command line is, read left to right (the rules proved in Lean, Level5.lean, `cli_*`). */
type Parsed =
  | { kind: 'help' }
  | { kind: 'version' }
  | { kind: 'usage'; error: string }
  | { kind: 'ok'; words: string[]; given: { named: Known[]; flag: boolean; value: unknown }[] }

/** An option and the command it belongs to, by the command's path (null: every command). */
type Known = { opt: OptionConfig; scope: string | null }

const isFlag = (k: Known) => k.opt.type === 'boolean'

/**
 * Read a command line. `--` ends the options; `--name=value` and `--name value`, `-x` the short
 * name; a flag takes no value. An unknown option, a flag given a value or a missing value is a
 * usage error. Until 29 Nov 2026 an unknown option was taken as a flag set to true, `--name=value`
 * was an option called `name=value`, and a value that started with `-` was not taken.
 *
 * Several commands may have an option of the same name. `ofPath` picks the one of the command the
 * words name so far, which says whether a value follows; whose it is in the end, run decides.
 */
function parseLine(argv: string[], known: Known[], ofPath: (named: Known[], words: string[]) => Known | undefined): Parsed {
  const words: string[] = []
  const given: { named: Known[]; flag: boolean; value: unknown }[] = []
  let i = 0
  let after = false
  while (i < argv.length) {
    const token = argv[i]!
    i++
    if (after) { words.push(token); continue }
    if (token === '--') { after = true; continue }
    if (token === '--help' || token === '-h') return { kind: 'help' }
    if (token === '--version' || token === '-V') return { kind: 'version' }
    if (token.startsWith('-') && token !== '-') {
      const long = token.startsWith('--')
      const eq = long ? token.indexOf('=') : -1
      const name = long ? token.slice(2, eq < 0 ? undefined : eq) : token.slice(1)
      const named = known.filter((k) => (long ? k.opt.name === name : k.opt.alias === name))
      const first = named[0]
      if (!first) return { kind: 'usage', error: `Unknown option: ${long ? '--' + name : token}` }
      const flag = isFlag(ofPath(named, words) ?? first)
      if (eq >= 0) {
        if (flag) return { kind: 'usage', error: `Option --${name} takes no value` }
        given.push({ named, flag, value: token.slice(eq + 1) })
      } else if (flag) {
        given.push({ named, flag, value: true })
      } else if (i < argv.length) {
        given.push({ named, flag, value: argv[i] })
        i++
      } else {
        return { kind: 'usage', error: `Option --${name} needs a value` }
      }
      continue
    }
    words.push(token)
  }
  return { kind: 'ok', words, given }
}

// ---- Help generator ----

function generateHelp(config: CLIConfig, commandPath?: string[]): string {
  const lines: string[] = []

  if (!commandPath || commandPath.length === 0) {
    // Top-level help
    lines.push(`${config.name} v${config.version}`)
    if (config.description) lines.push(`  ${config.description}`)
    lines.push('')
    lines.push('Commands:')
    for (const cmd of config.commands) {
      lines.push(`  ${cmd.name.padEnd(20)} ${cmd.description}`)
    }
    if (config.globalOptions && config.globalOptions.length > 0) {
      lines.push('')
      lines.push('Global Options:')
      for (const opt of config.globalOptions) {
        const alias = opt.alias ? `-${opt.alias}, ` : '    '
        const def = opt.default !== undefined ? ` (default: ${opt.default})` : ''
        lines.push(`  ${alias}--${opt.name.padEnd(16)} ${opt.description}${def}`)
      }
    }
    lines.push('')
    lines.push(`Run "${config.name} <command> --help" for more information.`)
  } else {
    // Command-specific help
    let cmds = config.commands
    let target: CommandConfig | undefined
    for (const segment of commandPath) {
      target = cmds.find(c => c.name === segment)
      if (!target) break
      cmds = target.subcommands ?? []
    }
    if (target) {
      lines.push(`${config.name} ${commandPath.join(' ')}`)
      lines.push(`  ${target.description}`)
      if (target.args && target.args.length > 0) {
        lines.push('')
        lines.push('Arguments:')
        for (const arg of target.args) {
          const req = arg.required ? ' (required)' : ''
          lines.push(`  ${arg.name.padEnd(20)} ${arg.description}${req}`)
        }
      }
      if (target.options && target.options.length > 0) {
        lines.push('')
        lines.push('Options:')
        for (const opt of target.options) {
          const alias = opt.alias ? `-${opt.alias}, ` : '    '
          lines.push(`  ${alias}--${opt.name.padEnd(16)} ${opt.description}`)
        }
      }
      if (target.subcommands && target.subcommands.length > 0) {
        lines.push('')
        lines.push('Subcommands:')
        for (const sub of target.subcommands) {
          lines.push(`  ${sub.name.padEnd(20)} ${sub.description}`)
        }
      }
    } else {
      lines.push(`Unknown command: ${commandPath.join(' ')}`)
    }
  }

  return lines.join('\n')
}

// ---- Output formatters ----

/** The result as text. One that cannot be written so (it holds itself, or a BigInt in JSON) is shown as
 *  Node shows it: the command has succeeded. Until 25 Dec 2026 run rejected after the handler had run. */
function formatOutput(value: unknown, format: string): string {
  try {
    return formatted(value, format)
  } catch {
    return inspect(value, { depth: null })
  }
}

function formatted(value: unknown, format: string): string {
  if (value === undefined || value === null) return ''
  if (format === 'json') return JSON.stringify(value, (_key, v) => typeof v === 'bigint' ? String(v) : v, 2)
  if (format === 'plain') return String(value)
  if (format === 'table' && Array.isArray(value) && value.length > 0 && typeof value[0] === 'object') {
    const keys = Object.keys(value[0] as object)
    const header = keys.map(k => k.padEnd(15)).join(' ')
    const rows = value.map((row: Record<string, unknown>) =>
      keys.map(k => String(row[k] ?? '').padEnd(15)).join(' ')
    )
    return [header, '-'.repeat(header.length), ...rows].join('\n')
  }
  return String(value)
}

// ---- Factory ----

/** Create a CLI application with commands, options, middleware, and output formatting. */
export function cliTool(config: CLIConfig): CLI {
  // L4: Event bus for inter-command communication
  const bus = eventBus()

  // L3: Store for configuration state
  // One state, no undo history (29 Nov 2026): the store kept every past state by default, and each change copied the whole value, so memory grew with the square of the changes (4,000 events took 98 MB).
  const configStore = store<Record<string, unknown>>({}, { maxHistory: 1 })

  // Mutable commands list for register()
  const commands: CommandConfig[] = [...config.commands]
  const allGlobalOpts: OptionConfig[] = [
    ...(config.globalOptions ?? []),
    { name: 'help', alias: 'h', description: 'Show help', type: 'boolean' },
    { name: 'version', alias: 'V', description: 'Show version', type: 'boolean' },
    { name: 'format', alias: 'f', description: 'Output format: json, plain, table', type: 'string', default: 'plain' },
  ]

  // Build middleware chain from config
  function buildMiddleware(): Middleware<CommandContext, CommandResult> {
    let chain = createMiddleware<CommandContext, CommandResult>(
      async (input, next) => next(input),
    )
    if (config.middleware) {
      for (const mw of config.middleware) {
        chain = chain.use(mw.fn)
      }
    }
    return chain
  }

  // Every option with the command it belongs to: those of every command first, a command's before
  // its subcommands'.
  function knownOptions(): Known[] {
    const out: Known[] = allGlobalOpts
      .filter((o) => o.name !== 'help' && o.name !== 'version')
      .map((opt) => ({ opt, scope: null }))
    const walk = (cmds: CommandConfig[], parent: string) => {
      for (const cmd of cmds) {
        const path = parent ? `${parent} ${cmd.name}` : cmd.name
        for (const opt of cmd.options ?? []) out.push({ opt, scope: path })
        walk(cmd.subcommands ?? [], path)
      }
    }
    walk(commands, '')
    return out
  }

  // Resolve positional tokens into command path and args by walking the command tree.
  // Returns { commandPath, args, cmd } or null if no command found.
  function resolveCommand(positional: string[]): { commandPath: string[]; args: string[]; cmd: CommandConfig } | null {
    let cmds = commands
    let target: CommandConfig | undefined
    const commandPath: string[] = []

    for (let i = 0; i < positional.length; i++) {
      const candidate = cmds.find(c => c.name === positional[i])
      if (!candidate) {
        // Remaining tokens are args
        if (target) {
          return { commandPath, args: positional.slice(i), cmd: target }
        }
        return null
      }
      target = candidate
      commandPath.push(positional[i])
      cmds = target.subcommands ?? []
    }

    if (target) {
      return { commandPath, args: [], cmd: target }
    }
    return null
  }

  const isOn = (k: Known, path: string[]) =>
    k.scope === null || path.some((_, i) => path.slice(0, i + 1).join(' ') === k.scope)

  const cli: CLI = {
    async run(argv: string[]): Promise<CommandResult> {
      const known = knownOptions()
      const parsed = parseLine(argv, known, (named, words) =>
        named.filter((k) => isOn(k, resolveCommand(words)?.commandPath ?? [])).pop())
      if (parsed.kind === 'help') return { exitCode: 0, output: cli.help() }
      if (parsed.kind === 'version') return { exitCode: 0, output: cli.version() }
      if (parsed.kind === 'usage') return { exitCode: 2, error: parsed.error }

      // No command is a usage error, as in Python and Go (until 29 Nov 2026 it was exit 0 here).
      if (parsed.words.length === 0) return { exitCode: 2, error: `No command given\n\n${cli.help()}` }

      // The longest command path the words give, then the arguments
      const resolved = resolveCommand(parsed.words)
      if (!resolved) {
        return { exitCode: 2, error: `Unknown command: ${parsed.words[0]}\n\n${cli.help()}` }
      }
      const { commandPath, args, cmd } = resolved
      // An option belongs to every command or to one on the path; a required one must be given.
      // Until 29 Nov 2026 any command's option was taken by every command.
      // Of two on the path with one name, the innermost command's is meant. Until 25 Dec 2026 a name
      // was that of the first command to have it, and every other command's was refused.
      const onPath = known.filter((k) => isOn(k, commandPath))
      const own = onPath.filter((k, i) => !onPath.slice(i + 1).some((later) => later.opt.name === k.opt.name))
      const options: Record<string, unknown> = {}
      for (const k of own) {
        if (k.opt.default !== undefined) options[k.opt.name] = k.opt.default
      }
      const seen = new Set<Known>()
      for (const g of parsed.given) {
        const k = own.filter((o) => g.named.includes(o) && isFlag(o) === g.flag).pop()
        if (!k) return { exitCode: 2, error: `Option --${g.named[0]!.opt.name} is not for ${commandPath.join(' ')}` }
        let value = g.value
        if (k.opt.type === 'number') {
          value = Number(value)
          if (Number.isNaN(value)) return { exitCode: 2, error: `Option --${k.opt.name} needs a number` }
        }
        options[k.opt.name] = value
        seen.add(k)
      }
      for (const k of own) {
        if (k.opt.required && !seen.has(k)) {
          return { exitCode: 2, error: `Missing required option: --${k.opt.name}` }
        }
      }
      const parsedOptions = options

      // Build context
      const ctx: CommandContext = {
        command: commandPath,
        options: parsedOptions,
        args,
        globalOptions: parsedOptions,
        config: configStore.get(),
      }

      // Publish event
      bus.publish('command:start', { command: commandPath })

      // Run through middleware chain + handler
      const chain = buildMiddleware()
      const chainWithHandler = chain.use(async (input, _next) => {
        try {
          const result = await cmd.handler(input)
          return {
            exitCode: 0,
            output: result,
          }
        } catch (e) {
          const msg = e instanceof Error ? e.message : String(e)
          return {
            exitCode: 1,
            error: msg,
          }
        }
      })

      const result = await chainWithHandler.run(ctx)

      if (result.kind === 'ok') {
        const cmdResult = result.value
        bus.publish('command:complete', { command: commandPath, exitCode: cmdResult.exitCode })

        // Format output
        if (cmdResult.output !== undefined) {
          const format = (parsedOptions['format'] as string) || 'plain'
          cmdResult.output = formatOutput(cmdResult.output, format)
        }

        return cmdResult
      } else {
        bus.publish('command:error', { command: commandPath, error: result.error.message })
        return {
          exitCode: 1,
          error: result.error.message,
        }
      }
    },

    help(command?: string[]): string {
      // Rebuild config with current commands for dynamic help
      const currentConfig = { ...config, commands }
      return generateHelp(currentConfig, command)
    },

    version(): string {
      return `${config.name} v${config.version}`
    },

    register(command: CommandConfig): void {
      commands.push(command)
    },
  }

  return cli
}

export default { cliTool }
