"""
cli-tool -- Level 5 Organism

A complete command-line application composing L4 organs. Parses arguments,
routes to commands, executes workflows, and reports results.
Zero new primitives -- pure composition.

Composes from L4: task-engine, data-pipeline, event-bus, notification-system
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import io
import json
import os
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Union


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

_dp_mod = _load_module('l5_cli_dp', os.path.join(_l4, 'data-pipeline', '__init__.py'))
DataPipeline = _dp_mod.DataPipeline
DataPipelineConfig = _dp_mod.DataPipelineConfig
data_pipeline = _dp_mod.data_pipeline

_eb_mod = _load_module('l5_cli_eb', os.path.join(_l4, 'event-bus', '__init__.py'))
EventBus = _eb_mod.EventBus
EventBusOptions = _eb_mod.EventBusOptions
event_bus = _eb_mod.event_bus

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
        self._commands: Dict[str, CommandConfig] = {}
        self._middleware: List[MiddlewareConfig] = list(self._config.middleware)
        self._output_format = self._config.output_format

        # Compose L4 organs
        self._event_bus = event_bus(EventBusOptions(persistent=True))
        self._task_engine = task_engine(TaskEngineConfig())
        self._notifications = notification_system(NotificationConfig())

        # Build parser
        self._parser = argparse.ArgumentParser(
            prog=self._config.name,
            description=self._config.description,
        )
        self._parser.add_argument(
            '--version', action='version',
            version=f'{self._config.name} {self._config.version}',
        )

        # Add global options
        for opt in self._config.global_options:
            names = [opt.name]
            if opt.short:
                names.insert(0, opt.short)
            kwargs: Dict[str, Any] = {'help': opt.help, 'default': opt.default}
            if opt.action:
                kwargs['action'] = opt.action
            else:
                kwargs['type'] = opt.type
            if opt.required:
                kwargs['required'] = True
            self._parser.add_argument(*names, **kwargs)

        # Common global options
        self._parser.add_argument('--format', choices=['plain', 'json', 'table'],
                                  default=self._config.output_format,
                                  help='Output format')

        # Register commands
        if self._config.commands:
            self._subparsers = self._parser.add_subparsers(dest='command')
            for cmd_config in self._config.commands:
                self._register_command(cmd_config, self._subparsers)

    # -- Command registration -----------------------------------------------

    def command(self, name: str, help: str = '',
                options: Optional[List[OptionConfig]] = None) -> Callable:
        """Decorator for registering commands (click-like pattern)."""
        def decorator(fn: Callable) -> Callable:
            cmd_config = CommandConfig(
                name=name, handler=fn, help=help,
                options=options or [],
            )
            self._commands[name] = cmd_config

            if not hasattr(self, '_subparsers'):
                self._subparsers = self._parser.add_subparsers(dest='command')
            self._register_command(cmd_config, self._subparsers)
            return fn
        return decorator

    def use(self, name: str, fn: Callable) -> None:
        """Add middleware that runs on every command."""
        self._middleware.append(MiddlewareConfig(name=name, fn=fn))

    def _register_command(self, cmd_config: CommandConfig,
                          subparsers: argparse._SubParsersAction,
                          parent_name: str = '') -> None:
        full_name = f'{parent_name}.{cmd_config.name}' if parent_name else cmd_config.name
        self._commands[full_name] = cmd_config

        sub = subparsers.add_parser(cmd_config.name, help=cmd_config.help)
        for opt in cmd_config.options:
            names = [opt.name]
            if opt.short:
                names.insert(0, opt.short)
            kwargs: Dict[str, Any] = {'help': opt.help, 'default': opt.default}
            if opt.action:
                kwargs['action'] = opt.action
            else:
                kwargs['type'] = opt.type
            if opt.required:
                kwargs['required'] = True
            sub.add_argument(*names, **kwargs)

        # Nested subcommands
        if cmd_config.subcommands:
            nested = sub.add_subparsers(dest=f'{full_name}_subcommand')
            for sub_cmd in cmd_config.subcommands:
                self._register_command(sub_cmd, nested, full_name)

    # -- Execution -----------------------------------------------------------

    async def run(self, argv: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Parse argv and execute the matching command.
        Returns {'exit_code': int, 'output': str, 'data': Any}.
        """
        self._event_bus.publish('cli.run', {'argv': argv})

        try:
            args = self._parser.parse_args(argv)
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else EXIT_USAGE
            return {'exit_code': code, 'output': '', 'data': None}

        # Resolve output format
        fmt = getattr(args, 'format', self._output_format) or self._output_format

        # Find command
        command_name = getattr(args, 'command', None)
        if command_name is None:
            return {
                'exit_code': EXIT_USAGE,
                'output': self._parser.format_help(),
                'data': None,
            }

        # Check for nested subcommand
        cmd_config = self._commands.get(command_name)

        # Look for nested subcommand
        if cmd_config and cmd_config.subcommands:
            sub_attr = f'{command_name}_subcommand'
            sub_name = getattr(args, sub_attr, None)
            if sub_name:
                nested_key = f'{command_name}.{sub_name}'
                nested_cmd = self._commands.get(nested_key)
                if nested_cmd:
                    cmd_config = nested_cmd
                    command_name = nested_key

        if cmd_config is None:
            return {
                'exit_code': EXIT_USAGE,
                'output': f'Unknown command: {command_name}',
                'data': None,
            }

        # Build context
        ctx = CLIContext(cli=self, args=args)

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
            result = await chain(args, ctx)
            self._event_bus.publish('cli.complete', {
                'command': command_name,
                'exit_code': ctx.exit_code,
            })

            # Format output
            if result is not None:
                formatter = _FORMATTERS.get(fmt, _format_plain)
                output = formatter(result)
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
        return self._parser.format_help()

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
