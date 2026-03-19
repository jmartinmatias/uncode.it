"""
middleware — Level 3 Primitive
Composable request/response interceptor chain. "Onion" pattern.

Each middleware wraps the next: the first is outermost, last is innermost.
Calling next() delegates to the subsequent middleware.
Not calling next() short-circuits the chain.

Composes from L2:
  - result (Ok/Err) for run() return type
  - emitter for optional event hooks (not used directly here; kept composable)
"""

from __future__ import annotations

import importlib.util
import os
import sys
import asyncio
from typing import Any, Callable, Coroutine, List, Optional, Tuple, TypeVar

# ─── Load L2 result — add result dir to sys.path ─────────────────────────────

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
_RESULT_DIR = os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'result')
if _RESULT_DIR not in sys.path:
    sys.path.insert(0, _RESULT_DIR)

# Import from the result module's __init__ by using importlib with proper name
def _load_module(module_name: str, path: str):
    """Load a module from a file path, registering it under module_name."""
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod  # register BEFORE exec to handle self-referencing
    spec.loader.exec_module(mod)
    return mod

_result = _load_module(
    'result_l2',
    os.path.join(_RESULT_DIR, '__init__.py'),
)
Ok = _result.Ok
Err = _result.Err
ok = _result.ok
err = _result.err
is_ok = _result.is_ok
Result = _result.Result

# ─── Types ─────────────────────────────────────────────────────────────────────

# A middleware function signature:
#   async fn(input: Any, next: NextFn) -> Any
# next() accepts an optional replacement input
NextFn = Callable[..., Coroutine[Any, Any, Any]]
MiddlewareFn = Callable[..., Coroutine[Any, Any, Any]]


# ─── Dispatch helper ───────────────────────────────────────────────────────────

async def _dispatch(handlers: List[MiddlewareFn], input_val: Any, index: int) -> Any:
    """Recursively dispatch through the handler chain.

    Each handler receives ``(input, next)`` where ``next`` delegates to
    the subsequent handler in the chain.  The terminal case returns the
    input as-is.
    """
    if index >= len(handlers):
        return input_val

    handler = handlers[index]

    async def next_fn(next_input: Any = None) -> Any:
        return await _dispatch(
            handlers,
            next_input if next_input is not None else input_val,
            index + 1,
        )

    result = handler(input_val, next_fn)
    if asyncio.iscoroutine(result):
        return await result
    return result


# ─── Middleware class ──────────────────────────────────────────────────────────

class Middleware:
    """
    Immutable composable middleware chain.

    Example:
        async def logger(input, next):
            print(f"before: {input}")
            out = await next()
            print(f"after: {out}")
            return out

        m = Middleware.of(logger)
        result = await m.run("hello")
        # result: Ok("hello")
    """

    __slots__ = ('_handlers',)

    def __init__(self, handlers: Tuple[MiddlewareFn, ...]) -> None:
        self._handlers: Tuple[MiddlewareFn, ...] = handlers

    def use(self, fn: MiddlewareFn) -> 'Middleware':
        """
        Append a handler, returning a NEW Middleware chain (immutable).

        Args:
            fn: async function (input, next) -> output

        Returns:
            New Middleware with fn appended
        """
        return Middleware(self._handlers + (fn,))

    def compose(self, *others: 'Middleware') -> 'Middleware':
        """
        Compose with additional middlewares (self is outermost).

        Args:
            others: Additional Middleware instances to append

        Returns:
            New Middleware combining all handlers
        """
        combined = self._handlers
        for other in others:
            combined = combined + other._handlers
        return Middleware(combined)

    async def run(self, input_val: Any) -> Result:
        """
        Run the middleware chain with input. Errors are captured as Err.

        Args:
            input_val: The initial input to pass through the chain

        Returns:
            Ok(output) on success, Err(exception) on error
        """
        try:
            output = await _dispatch(list(self._handlers), input_val, 0)
            return ok(output)
        except Exception as e:
            return err(e)

    @classmethod
    def of(cls, fn: MiddlewareFn) -> 'Middleware':
        """Create a single-handler Middleware."""
        return cls((fn,))


# ─── Factory function ──────────────────────────────────────────────────────────

def middleware(fn: MiddlewareFn) -> Middleware:
    """
    Create a Middleware from a single handler function.

    Args:
        fn: async function (input, next) -> output

    Returns:
        Middleware instance

    Example:
        async def add_header(req, next):
            req['x-custom'] = 'yes'
            return await next(req)

        m = middleware(add_header)
        result = await m.run({'path': '/api'})
    """
    return Middleware.of(fn)


def compose_middleware(*middlewares: Middleware) -> Middleware:
    """
    Compose multiple Middleware instances (first is outermost).

    Args:
        middlewares: Middleware instances to compose

    Returns:
        Combined Middleware chain
    """
    if not middlewares:
        raise ValueError("compose_middleware requires at least one Middleware")
    result_mw = middlewares[0]
    for other in middlewares[1:]:
        result_mw = result_mw.compose(other)
    return result_mw


__all__ = [
    'Middleware',
    'middleware',
    'compose_middleware',
    'Ok',
    'Err',
    'ok',
    'err',
    'is_ok',
]
