/**
 * cli-tool --- Level 5 test suite
 */

import { cliTool, type CLI, type CLIConfig, type CommandContext, type CommandResult } from './cli-tool'

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) {
      console.log(`  \u2713 ${name}`)
      passed++
    } else {
      console.error(`  \u2717 ${name} --- returned false`)
      failed++
    }
  } catch (e) {
    console.error(`  \u2717 ${name} --- threw: ${e}`)
    failed++
  }
}

function minimalConfig(overrides: Partial<CLIConfig> = {}): CLIConfig {
  return {
    name: 'testcli',
    version: '1.0.0',
    commands: [
      {
        name: 'greet',
        description: 'Say hello',
        handler: (ctx) => `Hello, ${ctx.args[0] || 'World'}!`,
      },
      {
        name: 'echo',
        description: 'Echo input',
        options: [
          { name: 'upper', alias: 'u', description: 'Uppercase', type: 'boolean' },
        ],
        handler: (ctx) => {
          const msg = ctx.args.join(' ')
          return ctx.options['upper'] ? msg.toUpperCase() : msg
        },
      },
    ],
    ...overrides,
  }
}

async function run() {
  console.log('\ncli-tool --- Level 5\n')

  // ---- Command registration and routing ----

  await test('routes to registered command', async () => {
    const cli = cliTool(minimalConfig())
    const result = await cli.run(['greet', 'Alice'])
    return result.exitCode === 0 && String(result.output).includes('Hello, Alice!')
  })

  await test('returns exit code 2 for unknown command', async () => {
    const cli = cliTool(minimalConfig())
    const result = await cli.run(['unknown'])
    return result.exitCode === 2 && result.error !== undefined
  })

  await test('dynamic command registration', async () => {
    const cli = cliTool(minimalConfig())
    cli.register({
      name: 'ping',
      description: 'Ping command',
      handler: () => 'pong',
    })
    const result = await cli.run(['ping'])
    return result.exitCode === 0 && String(result.output).includes('pong')
  })

  // ---- Argument parsing ----

  await test('parses positional args', async () => {
    const cli = cliTool(minimalConfig())
    const result = await cli.run(['greet', 'Bob'])
    return result.exitCode === 0 && String(result.output).includes('Bob')
  })

  await test('parses long options', async () => {
    const cli = cliTool(minimalConfig())
    const result = await cli.run(['echo', '--upper', 'hello', 'world'])
    return result.exitCode === 0 && String(result.output) === 'HELLO WORLD'
  })

  await test('parses short alias options', async () => {
    const cli = cliTool(minimalConfig())
    const result = await cli.run(['echo', '-u', 'test'])
    return result.exitCode === 0 && String(result.output) === 'TEST'
  })

  await test('default option values apply', async () => {
    const cli = cliTool(minimalConfig({
      commands: [
        {
          name: 'count',
          description: 'Count',
          options: [
            { name: 'limit', description: 'Max count', type: 'number', default: 10 },
          ],
          handler: (ctx) => ctx.options['limit'],
        },
      ],
    }))
    const result = await cli.run(['count'])
    return result.exitCode === 0 && String(result.output).includes('10')
  })

  // ---- Nested commands ----

  await test('routes nested subcommands', async () => {
    const cli = cliTool(minimalConfig({
      commands: [
        {
          name: 'users',
          description: 'User management',
          handler: () => 'users root',
          subcommands: [
            {
              name: 'list',
              description: 'List users',
              handler: () => 'user list output',
            },
          ],
        },
      ],
    }))
    const result = await cli.run(['users', 'list'])
    return result.exitCode === 0 && String(result.output).includes('user list output')
  })

  // ---- Middleware ----

  await test('middleware runs before command handler', async () => {
    const log: string[] = []
    const cli = cliTool(minimalConfig({
      middleware: [
        {
          name: 'logger',
          fn: async (input, next) => {
            log.push('before')
            const result = await next(input)
            log.push('after')
            return result
          },
        },
      ],
    }))
    await cli.run(['greet', 'Test'])
    return log[0] === 'before' && log[1] === 'after'
  })

  await test('middleware can short-circuit', async () => {
    const cli = cliTool(minimalConfig({
      middleware: [
        {
          name: 'blocker',
          fn: async (_input, _next) => {
            return { exitCode: 1, error: 'Blocked by middleware' }
          },
        },
      ],
    }))
    const result = await cli.run(['greet'])
    return result.exitCode === 1 && result.error === 'Blocked by middleware'
  })

  // ---- Help and version ----

  await test('--help returns help text', async () => {
    const cli = cliTool(minimalConfig())
    const result = await cli.run(['--help'])
    return result.exitCode === 0 && String(result.output).includes('testcli')
  })

  await test('--version returns version string', async () => {
    const cli = cliTool(minimalConfig())
    const result = await cli.run(['--version'])
    return result.exitCode === 0 && String(result.output).includes('1.0.0')
  })

  await test('version() returns formatted version', () => {
    const cli = cliTool(minimalConfig())
    return cli.version() === 'testcli v1.0.0'
  })

  await test('help() includes command list', () => {
    const cli = cliTool(minimalConfig())
    const h = cli.help()
    return h.includes('greet') && h.includes('echo')
  })

  await test('help(command) shows command-specific help', () => {
    const cli = cliTool(minimalConfig())
    const h = cli.help(['echo'])
    return h.includes('echo') && h.includes('Echo input')
  })

  // Changed 29 Nov 2026: no command is a usage error (exit 2), as in Python and Go; the help
  // comes with the error. It was exit 0 with the help as output.
  await test('no args shows help', async () => {
    const cli = cliTool(minimalConfig())
    const result = await cli.run([])
    return result.exitCode === 2 && String(result.error).includes('testcli')
  })

  // ---- Error handling ----

  await test('handler errors return exit code 1', async () => {
    const cli = cliTool(minimalConfig({
      commands: [
        {
          name: 'fail',
          description: 'Always fails',
          handler: () => { throw new Error('Boom') },
        },
      ],
    }))
    const result = await cli.run(['fail'])
    return result.exitCode === 1 && result.error !== undefined && result.error.includes('Boom')
  })

  await test('required option missing returns exit code 2', async () => {
    const cli = cliTool(minimalConfig({
      commands: [
        {
          name: 'req',
          description: 'Requires option',
          options: [
            { name: 'token', description: 'API token', type: 'string', required: true },
          ],
          handler: () => 'ok',
        },
      ],
    }))
    const result = await cli.run(['req'])
    return result.exitCode === 2
  })

  // ---- Output formatting ----

  await test('--format json produces JSON output', async () => {
    const cli = cliTool(minimalConfig({
      commands: [
        {
          name: 'data',
          description: 'Return data',
          handler: () => ({ key: 'value' }),
        },
      ],
    }))
    const result = await cli.run(['data', '--format', 'json'])
    return result.exitCode === 0 && String(result.output).includes('"key"')
  })

  // ---- Found while writing the command line's rules (29 Nov 2026) ----

  function tree() {
    const seen: any[] = []
    const cli = cliTool({
      name: 't', version: '1',
      globalOptions: [{ name: 'out', alias: 'o', description: '', type: 'string' }],
      commands: [
        { name: 'a', description: '', options: [{ name: 'x', description: '', type: 'boolean' }], handler: (ctx) => { seen.push(ctx); return 'a' } },
        { name: 'd', description: '', handler: (ctx) => { seen.push(ctx); return 'd' } },
      ],
    })
    return { cli, seen }
  }

  await test('an unknown option is a usage error', async () => {
    const { cli, seen } = tree()
    const r = await cli.run(['a', '--nope'])
    return r.exitCode === 2 && seen.length === 0
  })

  await test('--name=value gives the option its value', async () => {
    const { cli, seen } = tree()
    const r = await cli.run(['a', '--out=file.txt'])
    return r.exitCode === 0 && seen[0].options.out === 'file.txt'
  })

  await test("a command's option is not taken by another command", async () => {
    const { cli, seen } = tree()
    const r = await cli.run(['d', '--x'])
    return r.exitCode === 2 && seen.length === 0
  })

  // Added 25 Dec 2026: a name was that of the first command to have it, and every other command's was refused.
  // Until 25 Dec 2026 run rejected, after the handler had done its work.
  await test('a result that cannot be written in the format is still shown', async () => {
    const loop: Record<string, unknown> = { name: 'ann' }
    loop.self = loop
    const results: Record<string, unknown> = { big: { id: 12345678901234567890n }, loop, bare: Object.assign(Object.create(null), { a: 1 }) }
    const cli = cliTool({ name: 't', version: '1', commands: Object.keys(results).map((name) => ({ name, description: '', handler: () => results[name] })) })
    const run = async (line: string) => { const r = await cli.run(line.split(' ')); return r.exitCode === 0 ? String(r.output) : `exit ${r.exitCode}` }
    return JSON.parse(await run('big --format json')).id === '12345678901234567890'
      && (await run('loop --format json')).includes("name: 'ann'") && (await run('bare --format plain')).includes('a: 1')
  })

  await test('several commands may have an option of the same name', async () => {
    const opt = (name: string, alias: string, type: 'string' | 'boolean', more = {}) => ({ name, alias, type, description: '', ...more })
    const show = async (ctx: any) => JSON.stringify([ctx.command.join(' '), { ...ctx.options, format: undefined }, ctx.args])
    const cli = cliTool({
      name: 't', version: '1', globalOptions: [opt('level', 'l', 'string', { default: 'low' })],
      commands: [
        { name: 'add', description: '', options: [opt('user', 'u', 'string', { required: true }), opt('force', 'f', 'boolean')], handler: show },
        { name: 'remove', description: '', options: [opt('user', 'u', 'string', { required: true }), opt('file', 'f', 'string')], handler: show,
          subcommands: [{ name: 'all', description: '', options: [opt('user', 'u', 'string', { default: 'everyone' }), opt('level', 'l', 'string')], handler: show }] },
      ],
    })
    const lines: [string, string][] = [
      ['add --user ann', '["add",{"level":"low","user":"ann"},[]]'],
      ['remove --user ann', '["remove",{"level":"low","user":"ann"},[]]'],
      ['--user ann remove', '["remove",{"level":"low","user":"ann"},[]]'],
      ['remove -u ann -f x', '["remove",{"level":"low","user":"ann","file":"x"},[]]'],
      ['add -u ann -f x', '["add",{"level":"low","user":"ann","force":true},["x"]]'],
      ['remove all -l high', '["remove all",{"user":"everyone","level":"high"},[]]'],
      ['remove', 'Missing required option: --user'],
      ['-f plain add -u ann', '["add",{"level":"low","user":"ann"},[]]'],
      ['remove -u ann --force', 'Option --force is not for remove'],
    ]
    for (const [line, want] of lines) {
      const r = await cli.run(line.split(' '))
      if ((r.output ?? r.error) !== want) { console.log(`    ${line} -> ${r.output ?? r.error}`); return false }
    }
    return true
  })

  // ---- Summary ----
  console.log(`\n  ${passed} passed, ${failed} failed\n`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 }).catch(e => {
  console.error(e)
  process.exit(1)
})
