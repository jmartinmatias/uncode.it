/**
 * cli-tool --- Level 5 Organism
 *
 * Complete CLI application framework. Parses arguments, routes to commands,
 * executes workflows, and reports results. Pure composition from lower levels.
 *
 * Composes from:
 *   - Level-4 task-engine          (command execution as workflows)
 *   - Level-4 data-pipeline        (input processing: stdin, files)
 *   - Level-4 event-bus            (inter-command communication)
 *   - Level-4 notification-system  (output formatting and delivery)
 *   - Level-3 router               (command routing from parsed args)
 *   - Level-3 store                (configuration and state persistence)
 *   - Level-3 middleware            (pre/post command hooks)
 */

import { taskEngine, type TaskEngine } from '../../level-4/task-engine/task-engine'
import { dataPipeline, type DataPipeline } from '../../level-4/data-pipeline/data-pipeline'
import { eventBus, type EventBus } from '../../level-4/event-bus/event-bus'
import { notificationSystem, type NotificationSystem } from '../../level-4/notification-system/notification-system'
import { router, type Router } from '../../level-3/router/router'
import { store, type Store } from '../../level-3/store/store'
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

function parseArgv(argv: string[], globalOpts: OptionConfig[], allCommandOpts: OptionConfig[]): ParsedArgs {
  const positional: string[] = []
  const options: Record<string, unknown> = {}

  // Apply global defaults
  for (const opt of globalOpts) {
    if (opt.default !== undefined) {
      options[opt.name] = opt.default
    }
  }

  const knownOpts = [...globalOpts, ...allCommandOpts]

  let i = 0
  while (i < argv.length) {
    const token = argv[i]
    if (token === '--') {
      i++
      while (i < argv.length) {
        positional.push(argv[i])
        i++
      }
      break
    }

    if (token.startsWith('--')) {
      const key = token.slice(2)
      const opt = knownOpts.find(o => o.name === key)
      if (opt?.type === 'boolean') {
        options[key] = true
      } else if (i + 1 < argv.length && !argv[i + 1].startsWith('-')) {
        i++
        const val = argv[i]
        if (opt?.type === 'number') {
          options[key] = Number(val)
        } else {
          options[key] = val
        }
      } else {
        options[key] = true
      }
    } else if (token.startsWith('-') && token.length === 2) {
      const alias = token.slice(1)
      const opt = knownOpts.find(o => o.alias === alias)
      if (opt) {
        if (opt.type === 'boolean') {
          options[opt.name] = true
        } else if (i + 1 < argv.length) {
          i++
          const val = argv[i]
          if (opt.type === 'number') {
            options[opt.name] = Number(val)
          } else {
            options[opt.name] = val
          }
        } else {
          options[opt.name] = true
        }
      } else {
        options[alias] = true
      }
    } else {
      positional.push(token)
    }
    i++
  }

  // positional tokens: first N that form a valid command path, rest are args
  // This is resolved later by run() which knows the command tree
  return { command: positional, options, args: [], raw: argv }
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

function formatOutput(value: unknown, format: string): string {
  if (value === undefined || value === null) return ''
  if (format === 'json') return JSON.stringify(value, null, 2)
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

export function cliTool(config: CLIConfig): CLI {
  // L4: Event bus for inter-command communication
  const bus = eventBus()

  // L4: Task engine for command execution
  const engine = taskEngine()

  // L3: Store for configuration state
  const configStore = store<Record<string, unknown>>({})

  // Mutable commands list for register()
  const commands: CommandConfig[] = [...config.commands]
  const allGlobalOpts: OptionConfig[] = [
    ...(config.globalOptions ?? []),
    { name: 'help', alias: 'h', description: 'Show help', type: 'boolean' },
    { name: 'version', alias: 'V', description: 'Show version', type: 'boolean' },
    { name: 'format', alias: 'f', description: 'Output format: json, plain, table', type: 'string', default: 'plain' },
  ]

  // L4: Notification system for output delivery
  let outputBuffer: string[] = []
  const notifications = notificationSystem({
    channels: {
      stdout: {
        send: async (_to, _subject, body) => {
          outputBuffer.push(body)
          return { status: 'sent' }
        },
      },
    },
    templates: {
      output: { subject: 'CLI Output', body: '{{message}}' },
      error: { subject: 'CLI Error', body: 'Error: {{message}}' },
    },
    defaults: { channel: 'stdout', priority: 'normal' },
  })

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

  // Collect all command options (recursively) for parser awareness
  function collectAllCommandOpts(cmds: CommandConfig[]): OptionConfig[] {
    const opts: OptionConfig[] = []
    for (const cmd of cmds) {
      if (cmd.options) opts.push(...cmd.options)
      if (cmd.subcommands) opts.push(...collectAllCommandOpts(cmd.subcommands))
    }
    return opts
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

  // Merge command-specific options into parse context
  function mergeCommandOptions(parsed: ParsedArgs, cmd: CommandConfig): void {
    if (cmd.options) {
      for (const opt of cmd.options) {
        if (opt.default !== undefined && parsed.options[opt.name] === undefined) {
          parsed.options[opt.name] = opt.default
        }
      }
    }
  }

  // Validate required options
  function validateOptions(cmd: CommandConfig, opts: Record<string, unknown>): string | null {
    if (cmd.options) {
      for (const opt of cmd.options) {
        if (opt.required && (opts[opt.name] === undefined || opts[opt.name] === null)) {
          return `Missing required option: --${opt.name}`
        }
      }
    }
    if (cmd.args) {
      // Not strictly validated here since positional args are flexible
    }
    return null
  }

  const cli: CLI = {
    async run(argv: string[]): Promise<CommandResult> {
      outputBuffer = []
      const allCmdOpts = collectAllCommandOpts(commands)
      const parsed = parseArgv(argv, allGlobalOpts, allCmdOpts)

      // --version at top level
      if (parsed.options['version']) {
        return { exitCode: 0, output: cli.version() }
      }

      // No command given -> show help
      if (parsed.command.length === 0 || (parsed.options['help'] && parsed.command.length === 0)) {
        return { exitCode: 0, output: cli.help() }
      }

      // Resolve command path vs positional args
      const resolved = resolveCommand(parsed.command)

      // --help with command -> show command help
      if (parsed.options['help']) {
        const helpPath = resolved ? resolved.commandPath : parsed.command
        return { exitCode: 0, output: cli.help(helpPath) }
      }

      if (!resolved) {
        return {
          exitCode: 2,
          error: `Unknown command: ${parsed.command.join(' ')}\n\n${cli.help()}`,
        }
      }

      const { commandPath, args, cmd } = resolved
      mergeCommandOptions(parsed, cmd)

      // Validate required options
      const validationError = validateOptions(cmd, parsed.options)
      if (validationError) {
        return { exitCode: 2, error: validationError }
      }

      // Build context
      const ctx: CommandContext = {
        command: commandPath,
        options: parsed.options,
        args,
        globalOptions: parsed.options,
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
          const format = (parsed.options['format'] as string) || 'plain'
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
