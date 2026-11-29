"""
router — Level 3 Primitive

Routes inputs to handlers based on patterns (exact string, path params,
regex, predicate function). Immutable builder. First match wins.

Composes from:
  - Level-2 matcher (pattern matching utilities)
  - Level-2 result (Ok, Err)
"""

from __future__ import annotations

import re
import sys
import os
import importlib.util
from typing import (
    Any, Callable, Dict, Generic, List, Optional, Tuple, TypeVar, Union
)

# ─── Level-2 imports ──────────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    """Load a module from an absolute file path under the given name."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)  # type: ignore
    return mod

_here = os.path.dirname(__file__)
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

# Load result module
_result_mod = _load_module(
    'l2_result',
    os.path.join(_l2, 'result', '__init__.py'),
)
Ok = _result_mod.Ok
Err = _result_mod.Err
ok = _result_mod.ok
err = _result_mod.err

# ─── Types ────────────────────────────────────────────────────────────────────

I = TypeVar('I')
O = TypeVar('O')

Params = Dict[str, str]
Handler = Callable[..., Any]   # (input, params) -> output (sync or async)
Pattern = Union[str, re.Pattern, Callable[[Any], bool]]  # type: ignore

Result = Union[Ok, Err]

class NoMatch:
    """Sentinel returned when no route matches."""
    def __init__(self, input: Any):
        self.reason = 'NO_MATCH'
        self.input = input

    def __repr__(self) -> str:
        return f'NoMatch(input={self.input!r})'


# ─── Path-param helpers ───────────────────────────────────────────────────────

_PARAM_RE = re.compile(r':([a-zA-Z_][a-zA-Z0-9_]*)')


def _path_to_regex(template: str) -> re.Pattern:
    """Convert '/users/:id' to a regex with named groups."""
    escaped = re.escape(template)
    # re.escape turns ':' into r'\:', we need to un-escape the colons that
    # precede param names after the escape.
    # Easier: escape everything EXCEPT the :param parts.
    # Strategy: replace :param with a placeholder, escape, then substitute back.
    parts = _PARAM_RE.split(template)
    # parts alternates between literal segments and param names
    # e.g. '/users/:id/posts/:postId'  → ['/users/', 'id', '/posts/', 'postId', '']
    rx = ''
    for i, part in enumerate(parts):
        if i % 2 == 0:
            rx += re.escape(part)
        else:
            rx += f'(?P<{part}>[^/]+)'
    return re.compile(f'^{rx}$')


def _has_path_params(template: str) -> bool:
    return bool(_PARAM_RE.search(template))


# ─── Route entry ──────────────────────────────────────────────────────────────

class RouteEntry:
    """A compiled route: pattern matcher + handler."""

    __slots__ = ('_handler', '_matcher', '_checks')

    def __init__(self, pattern: Pattern, handler: Handler, checks: Optional[Dict[str, Callable[[str], bool]]] = None) -> None:
        self._handler = handler
        self._matcher = self._compile(pattern)
        self._checks = dict(checks or {})

    def _compile(self, pattern: Pattern) -> Callable[[Any], Optional[Params]]:
        if isinstance(pattern, str):
            if _has_path_params(pattern):
                rx = _path_to_regex(pattern)
                def match_path(input: Any) -> Optional[Params]:
                    if not isinstance(input, str):
                        return None
                    m = rx.match(input)
                    if not m:
                        return None
                    return dict(m.groupdict())
                return match_path
            else:
                # Exact string match
                def match_exact(input: Any) -> Optional[Params]:
                    return {} if input == pattern else None
                return match_exact

        if hasattr(pattern, 'match'):
            # Compiled regex
            rx = pattern
            def match_regex(input: Any) -> Optional[Params]:
                if not isinstance(input, str):
                    return None
                m = rx.search(input)  # type: ignore
                if not m:
                    return None
                # Named groups by name, the others as _<position> (until 29 Nov 2026 a named
                # group was given twice, also as _<position>; Go gave only the named ones).
                params: Params = {k: v for k, v in m.groupdict().items() if v is not None}
                named = set(rx.groupindex.values())  # type: ignore
                for i, g in enumerate(m.groups()):
                    if g is not None and (i + 1) not in named:
                        params[f'_{i}'] = g
                return params
            return match_regex

        if callable(pattern):
            def match_pred(input: Any) -> Optional[Params]:
                try:
                    return {} if pattern(input) else None  # type: ignore
                except Exception:
                    return None
            return match_pred

        raise ValueError(f'Unsupported pattern type: {type(pattern)}')

    def match(self, input: Any) -> Optional[Params]:
        params = self._matcher(input)
        if params is None:
            return None
        # A parameter that fails its check, or whose check raises, means the route does not fit;
        # the next one is tried.
        for name, check in self._checks.items():
            try:
                if name not in params or check(params[name]) is not True:
                    return None
            except Exception:
                return None
        return params

    @property
    def handler(self) -> Handler:
        return self._handler


class _MountEntry:
    """A router mounted at a prefix (added 29 Nov 2026; the spec lists it)."""

    def __init__(self, prefix: str, sub: 'Router') -> None:
        self._prefix = prefix.rstrip('/')
        self._sub = sub

    def find(self, input: Any) -> Optional[Tuple[Handler, Params]]:
        if not isinstance(input, str):
            return None
        p = self._prefix
        if input != p and not input.startswith(p + '/'):
            return None
        rest = input[len(p):] or '/'
        r = self._sub.match(rest)
        return None if isinstance(r, Err) else (r.value['handler'], r.value['params'])


# ─── Router ───────────────────────────────────────────────────────────────────

class Router:
    """Compiled router. Created via RouterBuilder.build()."""

    def __init__(
        self,
        routes: List[RouteEntry],
        fallback: Optional[Handler],
    ):
        self._routes = routes
        self._fallback = fallback

    def match(self, input: Any) -> Result:
        """
        Find the first matching route.

        Returns Ok({'handler': ..., 'params': {...}}) or Err(NoMatch).
        """
        for entry in self._routes:
            if isinstance(entry, _MountEntry):
                found = entry.find(input)
                if found is not None:
                    return ok({'handler': found[0], 'params': found[1]})
                continue
            params = entry.match(input)
            if params is not None:
                return ok({'handler': entry.handler, 'params': params})
        if self._fallback is not None:
            return ok({'handler': self._fallback, 'params': {}})
        return err(NoMatch(input))

    def handle(self, input: Any) -> Result:
        """
        Find the first matching route and call the handler.

        Returns Ok(output) or Err(Exception).
        Supports async handlers when awaited in an async context — but this
        synchronous variant returns the coroutine as the value when the
        handler is async; callers should use handle_async for full async support.
        """
        match_result = self.match(input)
        if isinstance(match_result, Err):
            return err(Exception(f'No route matched: {input!r}'))
        info = match_result.value
        handler = info['handler']
        params = info['params']
        try:
            output = handler(input, params)
            return ok(output)
        except Exception as e:
            return err(e)

    async def handle_async(self, input: Any) -> Result:
        """Async-aware handle: awaits coroutines returned by handlers."""
        import asyncio
        import inspect

        match_result = self.match(input)
        if isinstance(match_result, Err):
            return err(Exception(f'No route matched: {input!r}'))
        info = match_result.value
        handler = info['handler']
        params = info['params']
        try:
            output = handler(input, params)
            if inspect.isawaitable(output):
                output = await output
            return ok(output)
        except Exception as e:
            return err(e)


# ─── Builder ──────────────────────────────────────────────────────────────────

class RouterBuilder:
    """
    Immutable builder for a Router.

    Each call to .route() or .fallback() returns a NEW builder instance.
    """

    def __init__(
        self,
        routes: Tuple[RouteEntry, ...],
        fallback: Optional[Handler],
    ):
        self._routes: Tuple[RouteEntry, ...] = routes
        self._fallback: Optional[Handler] = fallback

    def route(self, pattern: Pattern, handler: Handler, params: Optional[Dict[str, Callable[[str], bool]]] = None) -> 'RouterBuilder':
        """Add a route. ``params`` maps a parameter's name to a check it must pass, e.g.
        ``{'id': str.isdigit}``; when one fails the route does not fit. Returns a new builder."""
        entry = RouteEntry(pattern, handler, params)
        return RouterBuilder(self._routes + (entry,), self._fallback)

    def mount(self, prefix: str, sub: Union['Router', 'RouterBuilder']) -> 'RouterBuilder':
        """Mount a router at a prefix: an input under the prefix is given to it with the prefix
        taken off (the prefix itself as '/'). What it answers, its fallback included, is the
        answer; when it answers nothing the routes after it are tried. Returns a new builder."""
        entry = _MountEntry(prefix, sub.build() if isinstance(sub, RouterBuilder) else sub)
        return RouterBuilder(self._routes + (entry,), self._fallback)

    def fallback(self, handler: Handler) -> 'RouterBuilder':
        """Set fallback handler. Returns a new immutable builder."""
        return RouterBuilder(self._routes, handler)

    def build(self) -> Router:
        """Finalise and return a Router."""
        return Router(list(self._routes), self._fallback)


def router() -> RouterBuilder:
    """
    Start building a router.

    Example::

        r = (router()
             .route('/users', lambda inp, p: 'users list')
             .route('/users/:id', lambda inp, p: f"user {p['id']}")
             .fallback(lambda inp, p: 'not found')
             .build())

        result = r.handle('/users/42')   # Ok('user 42')
    """
    return RouterBuilder((), None)


__all__ = [
    'router',
    'Router',
    'RouterBuilder',
    'RouteEntry',
    'NoMatch',
    'Params',
    'Handler',
    'Pattern',
]
