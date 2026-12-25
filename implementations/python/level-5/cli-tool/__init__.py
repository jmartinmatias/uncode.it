"""
cli-tool -- Level 5 Organism

A complete command-line application composing L4 organs. Parses arguments,
routes to commands, executes workflows, and reports results.
Zero new primitives -- pure composition.

Composes from L4: task-engine, event-bus, notification-system
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import io
import json
import os
import sys
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


# -- Module loader -----------------------------------------------------------

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_here = os.path.dirname(os.path.abspath(__file__))
_l4 = os.path.normpath(os.path.join(_here, '..', '..', 'level-4'))

# -- L4 imports --------------------------------------------------------------

_te_mod = _load_module('l5_cli_te', os.path.join(_l4, 'task-engine', '__init__.py'))
TaskEngine = _te_mod.TaskEngine
TaskEngineConfig = _te_mod.TaskEngineConfig
task_engine = _te_mod.task_engine
Step = _te_mod.Step

_eb_mod = _load_module('l5_cli_eb', os.path.join(_l4, 'event-bus', '__init__.py'))
EventBus = _eb_mod.EventBus
EventBusOptions = _eb_mod.EventBusOptions
event_bus = _eb_mod.event_bus
_settled = _eb_mod.settled  # an async operation ends with its plain listeners told (30 Nov 2026)

_ns_mod = _load_module('l5_cli_ns', os.path.join(_l4, 'notification-system', '__init__.py'))
NotificationSystem = _ns_mod.NotificationSystem
NotificationConfig = _ns_mod.NotificationConfig
notification_system = _ns_mod.notification_system


def _is_ok(x: Any) -> bool:
    return type(x).__name__ == 'Ok'


def _is_err(x: Any) -> bool:
    return type(x).__name__ == 'Err'


# -- Config ------------------------------------------------------------------

@dataclass
class OptionConfig:
    name: str                         # e.g. '--verbose'
    short: Optional[str] = None       # e.g. '-v'
    help: str = ''
    default: Any = None
    type: type = str
    action: Optional[str] = None      # 'store_true', etc.
    required: bool = False


@dataclass
class CommandConfig:
    name: str
    handler: Callable                  # (args, ctx) -> result
    help: str = ''
    options: List[OptionConfig] = field(default_factory=list)
    subcommands: List['CommandConfig'] = field(default_factory=list)


@dataclass
class MiddlewareConfig:
    name: str
    fn: Callable                       # (args, ctx, next_fn) -> result


@dataclass
class CLIConfig:
    name: str = 'cli'
    version: str = '0.0.1'
    description: str = ''
    commands: List[CommandConfig] = field(default_factory=list)
    global_options: List[OptionConfig] = field(default_factory=list)
    middleware: List[MiddlewareConfig] = field(default_factory=list)
    output_format: str = 'plain'       # 'plain', 'json', 'table'


# -- Exit codes --------------------------------------------------------------

EXIT_SUCCESS = 0
EXIT_ERROR = 1
EXIT_USAGE = 2


# -- Output formatters -------------------------------------------------------

def _format_plain(data: Any) -> str:
    if isinstance(data, dict):
        lines = []
        for k, v in data.items():
            lines.append(f'{k}: {v}')
        return '\n'.join(lines)
    if isinstance(data, list):
        return '\n'.join(str(item) for item in data)
    return str(data)


def _format_json(data: Any) -> str:
    try:
        return json.dumps(data, indent=2, default=str)
    except (TypeError, ValueError):
        return str(data)


def _format_table(data: Any) -> str:
    if isinstance(data, list) and data and isinstance(data[0], dict):
        keys = list(data[0].keys())
        widths = {k: max(len(k), max(len(str(row.get(k, ''))) for row in data))
                  for k in keys}
        header = '  '.join(k.ljust(widths[k]) for k in keys)
        sep = '  '.join('-' * widths[k] for k in keys)
        rows = []
        for row in data:
            rows.append('  '.join(str(row.get(k, '')).ljust(widths[k]) for k in keys))
        return '\n'.join([header, sep] + rows)
    return _format_plain(data)


_FORMATTERS = {
    'plain': _format_plain,
    'json': _format_json,
    'table': _format_table,
}


# -- Context -----------------------------------------------------------------

@dataclass
class CLIContext:
    """Execution context passed through middleware and handlers."""
    cli: 'CLI'
    args: argparse.Namespace
    output: io.StringIO = field(default_factory=io.StringIO)
    arguments: List[str] = field(default_factory=list)  # the words after the command path
    exit_code: int = EXIT_SUCCESS
    data: Dict[str, Any] = field(default_factory=dict)


# -- CLI ---------------------------------------------------------------------

class CLI:
    """
    Level 5 organism: a complete CLI application composing L4 organs.

    Usage:
        cli = cli_tool(CLIConfig(
            name='myapp',
            version='1.0.0',
            commands=[
                CommandConfig(name='greet', handler=greet_fn, help='Say hello'),
            ],
        ))
        result = await cli.run(['greet', '--name', 'Alice'])
    """

    def __init__(self, config: Optional[CLIConfig] = None):
        self._config = config or CLIConfig()
        self._top: List[CommandConfig] = list(self._config.commands)
        self._middleware: List[MiddlewareConfig] = list(self._config.middleware)
        self._output_format = self._config.output_format

        # Compose L4 organs
        self._event_bus = event_bus(EventBusOptions(persistent=True))
        self._task_engine = task_engine(TaskEngineConfig())
        self._notifications = notification_system(NotificationConfig())

    # -- Command registration -----------------------------------------------

    def command(self, name: str, help: str = '',
                options: Optional[List[OptionConfig]] = None) -> Callable:
        """Decorator for registering commands (click-like pattern)."""
        def decorator(fn: Callable) -> Callable:
            self._top.append(CommandConfig(name=name, handler=fn, help=help, options=options or []))
            return fn
        return decorator

    def use(self, name: str, fn: Callable) -> None:
        """Add middleware that runs on every command."""
        self._middleware.append(MiddlewareConfig(name=name, fn=fn))

    # -- Parsing -------------------------------------------------------------
    #
    # The rules proved in Lean (Level5.lean, `cli_*`). Until 29 Nov 2026 this was argparse, which
    # took `--verb` for `--verbose` (any unambiguous prefix), printed `--help`, `--version` and its
    # errors to the real stdout and stderr (the result's output was empty), had no way to give a
    # command arguments (any word after the command was an error), and resolved one level of
    # subcommands only.

    def _options(self) -> List[Any]:
        """Every option with the command it belongs to (None: every command)."""
        fmt = OptionConfig(name='--format', help='Output format: plain, json or table')
        out = [(o, None) for o in self._config.global_options] + [(fmt, None)]

        def walk(cmds: List[CommandConfig], parent: str) -> None:
            for c in cmds:
                full = f'{parent}.{c.name}' if parent else c.name
                out.extend((o, full) for o in c.options)
                walk(c.subcommands, full)
        walk(self._top, '')
        return out

    @staticmethod
    def _flag(o: OptionConfig) -> bool:
        return o.action in ('store_true', 'store_false')

    def _parse(self, argv: List[str]) -> Any:
        """('help',) or ('usage', message) or ('ok', words, given). What is given has all the options
        of that name, for several commands may have one, whether it is a flag, and the value."""
        long: Dict[str, List[Any]] = {}
        short: Dict[str, List[Any]] = {}
        for o, s in self._options():
            long.setdefault(o.name, []).append((o, s))
            if o.short:
                short.setdefault(o.short, []).append((o, s))
        words: List[str] = []
        given: List[Any] = []
        i, after = 0, False
        while i < len(argv):
            tok = argv[i]
            i += 1
            if after:
                words.append(tok)
            elif tok == '--':
                after = True
            elif tok in ('--help', '-h'):
                return ('help',)
            elif tok == '--version':
                return ('version',)
            elif tok.startswith('-') and tok != '-':
                name, eq, val = tok.partition('=') if tok.startswith('--') else (tok, '', '')
                named = (long if tok.startswith('--') else short).get(name)
                if named is None:
                    return ('usage', f'unknown option: {name}')
                # The one of the command the words name so far says whether a value follows.
                path = (self._resolve(words) or ([],))[0]
                flag = self._flag(([o for o, s in named if s is None or s in path] or [named[0][0]])[-1])
                if eq:
                    if flag:
                        return ('usage', f'option {name} takes no value')
                    given.append((named, flag, val))
                elif flag:
                    given.append((named, flag, None))
                elif i < len(argv):
                    given.append((named, flag, argv[i]))
                    i += 1
                else:
                    return ('usage', f'option {name} needs a value')
            else:
                words.append(tok)
        return ('ok', words, given)

    def _resolve(self, words: List[str]) -> Any:
        """The longest command path the words give: (path of full names, command, arguments)."""
        cmds, path, cmd, j = self._top, [], None, 0
        while j < len(words):
            nxt = next((c for c in cmds if c.name == words[j]), None)
            if nxt is None:
                break
            cmd = nxt
            path.append(f'{path[-1]}.{nxt.name}' if path else nxt.name)
            cmds = nxt.subcommands
            j += 1
        return (path, cmd, words[j:]) if cmd is not None else None

    # -- Execution -----------------------------------------------------------

    @_settled
    async def run(self, argv: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Parse argv and execute the matching command.
        Returns {'exit_code': int, 'output': str, 'data': Any}.
        """
        argv = list(sys.argv[1:] if argv is None else argv)
        self._event_bus.publish('cli.run', {'argv': argv})

        parsed = self._parse(argv)
        if parsed[0] == 'help':
            return {'exit_code': EXIT_SUCCESS, 'output': self.help(), 'data': None}
        if parsed[0] == 'version':
            return {'exit_code': EXIT_SUCCESS, 'output': self.version(), 'data': None}
        if parsed[0] == 'usage':
            return {'exit_code': EXIT_USAGE, 'output': f'Error: {parsed[1]}', 'data': None}
        _, words, given = parsed
        if not words:
            return {'exit_code': EXIT_USAGE, 'output': self.help(), 'data': None}
        resolved = self._resolve(words)
        if resolved is None:
            return {'exit_code': EXIT_USAGE, 'output': f'Unknown command: {words[0]}', 'data': None}
        path, cmd_config, arguments = resolved
        command_name = path[-1]

        # Of two on the path with one name, the innermost command's is meant. Until 25 Dec 2026 a name was
        # that of the last command to have it, and every other command's was refused.
        own = {o.name: (o, s) for o, s in self._options() if s is None or s in path}
        values = []
        for named, flag, value in given:
            mine = [(o, s) for o, s in named if own.get(o.name) == (o, s) and self._flag(o) == flag]
            if not mine:
                return {'exit_code': EXIT_USAGE, 'output': f'Error: option {named[0][0].name} is not for {command_name}', 'data': None}
            o = mine[-1][0]
            values.append((o, o.action == 'store_true' if flag else value))
        names = {o.name for o, _ in values}
        for o, _ in own.values():
            if o.required and o.name not in names:
                return {'exit_code': EXIT_USAGE, 'output': f'Error: missing required option {o.name}', 'data': None}

        ns = argparse.Namespace(command=path[0])
        for o, _ in own.values():
            dest = o.name.lstrip('-').replace('-', '_')
            default = o.default
            if default is None and o.action == 'store_true':
                default = False
            if default is None and o.name == '--format':
                default = self._output_format
            setattr(ns, dest, default)
        for o, value in values:
            if not self._flag(o) and o.type is not str:
                try:
                    value = o.type(value)
                except Exception:  # Decimal raises an ArithmeticError; until 25 Dec 2026 that left run
                    return {'exit_code': EXIT_USAGE, 'output': f'Error: bad value for {o.name}: {value!r}', 'data': None}
            setattr(ns, o.name.lstrip('-').replace('-', '_'), value)
        fmt = ns.format if ns.format in _FORMATTERS else None
        if fmt is None:
            return {'exit_code': EXIT_USAGE, 'output': f'Error: unknown format {ns.format!r}', 'data': None}

        # Build context
        ctx = CLIContext(cli=self, args=ns, arguments=arguments)

        try:
            # Build middleware chain
            handler = cmd_config.handler

            async def invoke_handler(a, c):
                result = handler(a, c)
                if asyncio.iscoroutine(result):
                    result = await result
                return result

            chain = invoke_handler
            for mw in reversed(self._middleware):
                prev = chain
                mw_fn = mw.fn

                async def make_chain(a, c, _prev=prev, _mw=mw_fn):
                    async def next_fn(a2, c2):
                        return await _prev(a2, c2)
                    result = _mw(a, c, next_fn)
                    if asyncio.iscoroutine(result):
                        result = await result
                    return result

                chain = make_chain

            # Execute
            result = await chain(ns, ctx)
            self._event_bus.publish('cli.complete', {
                'command': command_name,
                'exit_code': ctx.exit_code,
            })

            # Format output
            if result is not None:
                output = _FORMATTERS[fmt](result)
            else:
                output = ctx.output.getvalue()

            return {
                'exit_code': ctx.exit_code,
                'output': output,
                'data': result,
            }

        except Exception as e:
            self._event_bus.publish('cli.error', {
                'command': command_name,
                'error': str(e),
            })
            return {
                'exit_code': EXIT_ERROR,
                'output': f'Error: {e}',
                'data': None,
            }

    def help(self) -> str:
        """Return help text."""
        lines = [f'Usage: {self._config.name} [options] <command> [arguments]', '']
        if self._config.description:
            lines += [self._config.description, '']

        def opts(options: List[OptionConfig], indent: str) -> None:
            for o in options:
                names = f'{o.short}, {o.name}' if o.short else o.name
                lines.append(f'{indent}{names}  {o.help}'.rstrip())

        lines.append('Options:')
        lines.append('  -h, --help  Show this help')
        lines.append('  --version  Show the version')
        opts(self._config.global_options, '  ')
        lines.append('  --format  Output format: plain, json or table')

        def cmds(commands: List[CommandConfig], indent: str) -> None:
            for c in commands:
                lines.append(f'{indent}{c.name}  {c.help}'.rstrip())
                opts(c.options, indent + '    ')
                cmds(c.subcommands, indent + '  ')
        if self._top:
            lines += ['', 'Commands:']
            cmds(self._top, '  ')
        return '\n'.join(lines) + '\n'

    def version(self) -> str:
        """Return version string."""
        return f'{self._config.name} {self._config.version}'

    # -- Organ accessors -----------------------------------------------------

    @property
    def bus(self) -> EventBus:
        return self._event_bus

    @property
    def engine(self) -> TaskEngine:
        return self._task_engine

    @property
    def notifications(self) -> NotificationSystem:
        return self._notifications


# -- Factory -----------------------------------------------------------------

def cli_tool(config: Optional[CLIConfig] = None) -> CLI:
    """Create a CLI tool instance."""
    return CLI(config)


__all__ = [
    'cli_tool',
    'CLI',
    'CLIConfig',
    'CommandConfig',
    'OptionConfig',
    'MiddlewareConfig',
    'CLIContext',
    'EXIT_SUCCESS',
    'EXIT_ERROR',
    'EXIT_USAGE',
]
