"""Tests for cli-tool -- Level 5 Organism."""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys

import pytest

# -- Load module under test --------------------------------------------------

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_mod = _load_module('test_l5_cli', os.path.join(_here, '__init__.py'))

CLI = _mod.CLI
CLIConfig = _mod.CLIConfig
CommandConfig = _mod.CommandConfig
OptionConfig = _mod.OptionConfig
MiddlewareConfig = _mod.MiddlewareConfig
CLIContext = _mod.CLIContext
cli_tool = _mod.cli_tool
EXIT_SUCCESS = _mod.EXIT_SUCCESS
EXIT_ERROR = _mod.EXIT_ERROR
EXIT_USAGE = _mod.EXIT_USAGE


# -- Tests -------------------------------------------------------------------

class TestCLIBasic:
    """Basic CLI creation and metadata."""

    def test_factory(self):
        cli = cli_tool(CLIConfig(name='test', version='1.0.0'))
        assert cli.version() == 'test 1.0.0'

    def test_help(self):
        cli = cli_tool(CLIConfig(name='myapp', description='My cool app'))
        h = cli.help()
        assert 'myapp' in h
        assert 'My cool app' in h

    @pytest.mark.asyncio
    async def test_no_command_returns_usage(self):
        cli = cli_tool(CLIConfig(name='app'))
        result = await cli.run([])
        assert result['exit_code'] == EXIT_USAGE


class TestCLICommands:
    """Command registration and routing."""

    @pytest.mark.asyncio
    async def test_simple_command(self):
        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(
                name='greet',
                handler=lambda args, ctx: 'Hello!',
                help='Greet the user',
            )],
        ))
        result = await cli.run(['greet'])
        assert result['exit_code'] == EXIT_SUCCESS
        assert result['data'] == 'Hello!'

    @pytest.mark.asyncio
    async def test_command_with_options(self):
        def greet_handler(args, ctx):
            name = getattr(args, 'name', 'World')
            return f'Hello, {name}!'

        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(
                name='greet',
                handler=greet_handler,
                options=[OptionConfig(
                    name='--name', short='-n',
                    help='Name to greet', default='World',
                )],
            )],
        ))
        result = await cli.run(['greet', '--name', 'Alice'])
        assert result['data'] == 'Hello, Alice!'

    @pytest.mark.asyncio
    async def test_async_command(self):
        async def async_handler(args, ctx):
            await asyncio.sleep(0)
            return {'status': 'done'}

        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(
                name='work', handler=async_handler,
            )],
        ))
        result = await cli.run(['work'])
        assert result['exit_code'] == EXIT_SUCCESS
        assert result['data'] == {'status': 'done'}

    @pytest.mark.asyncio
    async def test_command_error(self):
        def bad_handler(args, ctx):
            raise ValueError('something broke')

        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(name='fail', handler=bad_handler)],
        ))
        result = await cli.run(['fail'])
        assert result['exit_code'] == EXIT_ERROR
        assert 'something broke' in result['output']


class TestCLIDecorator:
    """Decorator-based command registration."""

    @pytest.mark.asyncio
    async def test_command_decorator(self):
        cli = cli_tool(CLIConfig(name='app'))

        @cli.command('hello', help='Say hello')
        def hello(args, ctx):
            return 'hi there'

        result = await cli.run(['hello'])
        assert result['data'] == 'hi there'


class TestCLISubcommands:
    """Nested subcommand support."""

    @pytest.mark.asyncio
    async def test_nested_subcommand(self):
        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(
                name='users',
                handler=lambda args, ctx: 'users root',
                subcommands=[CommandConfig(
                    name='list',
                    handler=lambda args, ctx: [
                        {'name': 'Alice'}, {'name': 'Bob'},
                    ],
                    help='List users',
                )],
            )],
        ))
        result = await cli.run(['users', 'list'])
        assert result['exit_code'] == EXIT_SUCCESS
        assert len(result['data']) == 2


class TestCLIMiddleware:
    """Middleware hook execution."""

    @pytest.mark.asyncio
    async def test_middleware_runs_before_command(self):
        calls = []

        def log_mw(args, ctx, next_fn):
            calls.append('before')
            result = asyncio.get_event_loop().run_until_complete(next_fn(args, ctx))
            calls.append('after')
            return result

        # Use async middleware to avoid nested event loops
        async def async_log_mw(args, ctx, next_fn):
            calls.append('before')
            result = await next_fn(args, ctx)
            calls.append('after')
            return result

        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(
                name='work', handler=lambda args, ctx: 'done',
            )],
            middleware=[MiddlewareConfig(name='logger', fn=async_log_mw)],
        ))
        result = await cli.run(['work'])
        assert result['exit_code'] == EXIT_SUCCESS
        assert calls == ['before', 'after']

    @pytest.mark.asyncio
    async def test_middleware_can_modify_context(self):
        async def timing_mw(args, ctx, next_fn):
            ctx.data['start'] = 'now'
            result = await next_fn(args, ctx)
            ctx.data['end'] = 'later'
            return result

        def handler(args, ctx):
            return {'started': ctx.data.get('start')}

        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(name='timed', handler=handler)],
            middleware=[MiddlewareConfig(name='timing', fn=timing_mw)],
        ))
        result = await cli.run(['timed'])
        assert result['data'] == {'started': 'now'}

    @pytest.mark.asyncio
    async def test_use_adds_middleware(self):
        calls = []

        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(
                name='go', handler=lambda a, c: 'ok',
            )],
        ))

        async def mw(args, ctx, next_fn):
            calls.append('mw')
            return await next_fn(args, ctx)

        cli.use('tracker', mw)
        await cli.run(['go'])
        assert 'mw' in calls


class TestCLIOutputFormats:
    """Output formatting (plain, json, table)."""

    @pytest.mark.asyncio
    async def test_json_format(self):
        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(
                name='data',
                handler=lambda a, c: {'key': 'value'},
            )],
        ))
        result = await cli.run(['--format', 'json', 'data'])
        assert '"key"' in result['output']
        assert '"value"' in result['output']

    @pytest.mark.asyncio
    async def test_table_format(self):
        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(
                name='list',
                handler=lambda a, c: [
                    {'name': 'Alice', 'age': '30'},
                    {'name': 'Bob', 'age': '25'},
                ],
            )],
        ))
        result = await cli.run(['--format', 'table', 'list'])
        assert 'name' in result['output']
        assert 'Alice' in result['output']
        assert 'Bob' in result['output']

    @pytest.mark.asyncio
    async def test_plain_format(self):
        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(
                name='info',
                handler=lambda a, c: {'status': 'ok'},
            )],
        ))
        result = await cli.run(['--format', 'plain', 'info'])
        assert 'status: ok' in result['output']


class TestCLIEventBus:
    """Event bus integration."""

    @pytest.mark.asyncio
    async def test_events_emitted(self):
        events = []
        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(
                name='ping', handler=lambda a, c: 'pong',
            )],
        ))
        cli.bus.subscribe('cli.run', lambda e: events.append('run'))
        cli.bus.subscribe('cli.complete', lambda e: events.append('complete'))
        await cli.run(['ping'])
        assert 'run' in events
        assert 'complete' in events


class TestCLIGlobalOptions:
    """Global option handling."""

    @pytest.mark.asyncio
    async def test_global_option_available(self):
        def handler(args, ctx):
            return {'verbose': getattr(args, 'verbose', False)}

        cli = cli_tool(CLIConfig(
            name='app',
            commands=[CommandConfig(name='run', handler=handler)],
            global_options=[OptionConfig(
                name='--verbose', short='-v',
                help='Verbose output', action='store_true',
                default=False,
            )],
        ))
        result = await cli.run(['-v', 'run'])
        assert result['data'] == {'verbose': True}


# ─── Found while writing the command line's rules (29 Nov 2026) ───

def _tree(seen):
    def h(name):
        def run(args, ctx):
            seen.append((name, list(ctx.arguments), getattr(args, 'verbose', None)))
            return name
        return run
    c = CommandConfig(name='c', handler=h('c'))
    b = CommandConfig(name='b', handler=h('b'), subcommands=[c])
    a = CommandConfig(name='a', handler=h('a'), subcommands=[b])
    return cli_tool(CLIConfig(name='t', commands=[a], global_options=[
        OptionConfig(name='--verbose', short='-v', action='store_true', default=False)]))


@pytest.mark.asyncio
async def test_arguments_reach_the_handler():
    seen = []
    r = await _tree(seen).run(['a', 'file.txt', '--', '-x'])
    assert r['exit_code'] == 0 and seen == [('a', ['file.txt', '-x'], False)]


@pytest.mark.asyncio
async def test_three_levels_of_commands():
    seen = []
    r = await _tree(seen).run(['a', 'b', 'c', '-v'])
    assert r['exit_code'] == 0 and seen == [('c', [], True)]


@pytest.mark.asyncio
async def test_an_abbreviated_option_is_a_usage_error():
    seen = []
    r = await _tree(seen).run(['--verb', 'a'])
    assert r['exit_code'] == 2 and seen == []


@pytest.mark.asyncio
async def test_the_help_is_in_the_result():
    r = await _tree([]).run(['--help'])
    assert r['exit_code'] == 0 and 'Commands:' in r['output']


@pytest.mark.asyncio
async def test_several_commands_may_have_an_option_of_the_same_name():
    """Added 25 Dec 2026: a name was that of the last command to have it, and every other command's was refused."""
    def show(name):
        return lambda args, ctx: ' '.join([name, *(f'{k}={v}' for k, v in sorted(vars(args).items()) if k in ('user', 'force', 'file', 'level')), *ctx.arguments])

    def user(**more):
        return OptionConfig(name='--user', short='-u', **more)

    cli = cli_tool(CLIConfig(name='t', global_options=[OptionConfig(name='--level', short='-l', default='low')], commands=[
        CommandConfig(name='add', handler=show('add'), options=[
            user(required=True), OptionConfig(name='--force', short='-f', action='store_true')]),
        CommandConfig(name='remove', handler=show('remove'), options=[user(required=True), OptionConfig(name='--file', short='-f')],
                      subcommands=[CommandConfig(name='all', handler=show('all'), options=[
                          user(default='everyone'), OptionConfig(name='--level', short='-l')])]),
        CommandConfig(name='list', handler=show('list')),
    ]))
    for line, want in [
        ('add --user ann', 'add force=False level=low user=ann'),
        ('remove --user ann', 'remove file=None level=low user=ann'),
        ('--user ann add', 'add force=False level=low user=ann'),
        ('remove -u ann -f x', 'remove file=x level=low user=ann'),
        ('add -u ann -f x', 'add force=True level=low user=ann x'),
        ('remove all -l high', 'all file=None level=high user=everyone'),
        ('add', 'Error: missing required option --user'),
        ('-f add -u ann', 'add force=True level=low user=ann'),
        ('remove -u ann --force', 'Error: option --force is not for remove'),
        ('list --user ann', 'Error: option --user is not for list'),
    ]:
        assert (await cli.run(line.split()))['output'] == want, line


@pytest.mark.asyncio
async def test_a_bad_value_is_a_usage_error_whatever_the_type_raises():
    """Added 25 Dec 2026: Decimal raises an ArithmeticError, which left run."""
    from decimal import Decimal
    cli = cli_tool(CLIConfig(name='t', commands=[CommandConfig(
        name='pay', handler=lambda args, ctx: str(args.amount), options=[OptionConfig(name='--amount', type=Decimal)])]))
    assert (await cli.run(['pay', '--amount', '2.50']))['output'] == '2.50'
    result = await cli.run(['pay', '--amount', 'two'])
    assert (result['exit_code'], result['output']) == (2, "Error: bad value for --amount: 'two'")
