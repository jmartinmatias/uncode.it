"""
cache — Level 3 Primitive

LRU cache with TTL, events, and idiomatic Python patterns.

Features:
  - .get() returns Optional[V] (None for miss) — Python's native pattern
  - .get_option() returns Some/Nothing for users who want it
  - @cache.wrap decorator support
  - Pythonic event system

Imports:
  - Some / Nothing / NOTHING  from L2 option  (via importlib)
  - Emitter                   from L2 emitter  (via importlib)
"""

from __future__ import annotations

import functools
import inspect
import importlib.util
import os
import sys
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple, TypeVar, Union

# ─── Module loader helper ─────────────────────────────────────────────────────

def _load_module(module_name: str, path: str):
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))

# ─── Load L2 option ───────────────────────────────────────────────────────────

_option_mod = _load_module(
    'option_l2',
    os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'option', '__init__.py'),
)
Some = _option_mod.Some
Nothing = _option_mod.Nothing
NOTHING = _option_mod.NOTHING
some = _option_mod.some
is_some = _option_mod.is_some
is_nothing = _option_mod.is_nothing

Option = Union[Some, Nothing]

# ─── Load L2 emitter ──────────────────────────────────────────────────────────

_emitter_mod = _load_module(
    'emitter_l2',
    os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'emitter', '__init__.py'),
)
Emitter = _emitter_mod.Emitter

# ─── Sentinel for cache miss ─────────────────────────────────────────────────

_MISSING = object()

# ─── LRU node (doubly-linked list) ────────────────────────────────────────────

class _Node:
    """Doubly-linked list node for LRU ordering."""
    __slots__ = ('key', 'value', 'expires_at', 'prev', 'next')

    def __init__(self, key: Any, value: Any, expires_at: Optional[float]) -> None:
        self.key = key
        self.value = value
        self.expires_at = expires_at  # monotonic time, None = no TTL
        self.prev: Optional[_Node] = None
        self.next: Optional[_Node] = None

# ─── Cache class ──────────────────────────────────────────────────────────────

CacheEventType = str   # 'hit' | 'miss' | 'set' | 'evict' | 'expire'

F = TypeVar('F', bound=Callable)


def _locked(method):
    """Runs the method holding the cache's lock (reentrant, so a listener may use the cache).
    Added 29 Nov 2026 (SPEC: "Thread-safe: concurrent get/set handled correctly"): with no lock,
    two threads moving entries in the LRU list at once left it disagreeing with the map (a key
    twice in the list, entries the list had lost), so eviction removed the wrong entry and
    removed entries could stay referenced."""
    @functools.wraps(method)
    def run(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return run


_NO_KEY = object()  # the first argument cannot be a key: the call is not cached


def _first_argument(fn: Callable, /, *args, **kwargs):
    """wrap's key when no key_fn is given: the first argument itself, by place or by name. Until
    25 Dec 2026 it was str(args[0]), and one fixed word when every argument was given by name, so
    f(user_id=2) was answered with what f(user_id=1) had got, and so were two objects whose text is
    the same."""
    key = args[0] if args else '__default__'
    if not args:
        try:
            signature = inspect.signature(fn)
            bound = signature.bind(**kwargs)
            bound.apply_defaults()
            first = next(iter(signature.parameters.values()), None)
            if first and first.kind in (first.POSITIONAL_ONLY, first.POSITIONAL_OR_KEYWORD):
                key = bound.arguments[first.name]
            elif kwargs:  # no first by place (a decorator's *args, **kwargs, or names only): all of them
                key = tuple(sorted(kwargs.items()))
        except (TypeError, ValueError):  # a wrong call (fn says so itself), or a function with no signature
            return _NO_KEY if kwargs else key
    try:
        hash(key)
    except TypeError:
        return _NO_KEY
    return key


class Cache:
    """
    LRU cache with optional TTL and event emission.

    Options:
        max_size  — maximum number of entries (LRU eviction when exceeded)
        ttl_ms    — default TTL in milliseconds (0 / None = no expiry)

    ``.get(key)`` returns ``Some(value)`` on hit, ``NOTHING`` on miss.
    ``.get(key, default)`` returns the raw value on hit or *default* on miss.
    """

    __slots__ = ('_max_size', '_default_ttl_s', '_map', '_head', '_tail', '_emitter', '_lock')

    def __init__(self, max_size: Optional[int] = None, ttl_ms: Optional[float] = None,
                 on_evict: Optional[Callable[[Any, Any], Any]] = None) -> None:
        self._max_size: float = max_size if max_size is not None else float('inf')
        self._default_ttl_s: Optional[float] = (ttl_ms / 1000.0) if ttl_ms and ttl_ms > 0 else None
        self._map: Dict[Any, _Node] = {}
        self._head: Optional[_Node] = None   # MRU end
        self._tail: Optional[_Node] = None   # LRU end
        self._emitter = Emitter()
        self._lock = threading.RLock()
        if on_evict is not None:
            # The spec's onEvict (added 29 Nov 2026, as TypeScript and Go have it): called with each
            # entry pushed out by the size limit.
            self._emitter.on('evict', lambda e: on_evict(e['key'], e['value']))

    # ─── Public API ──────────────────────────────────────────────────────────

    @_locked
    def get(self, key, default=_MISSING):
        """Return Some(value) on hit, NOTHING on miss or expiry.

        If a default is provided, returns the raw value on hit
        or default on miss (Python dict-like pattern).
        """
        node = self._map.get(key)
        if node is None:
            self._emitter.emit('miss', {'key': key})
            if default is not _MISSING:
                return default
            return NOTHING

        # Lazy TTL check
        if node.expires_at is not None and time.monotonic() > node.expires_at:
            self._delete_node(node)
            self._emitter.emit('expire', {'key': key})
            self._emitter.emit('miss', {'key': key})
            if default is not _MISSING:
                return default
            return NOTHING

        self._move_to_head(node)
        self._emitter.emit('hit', {'key': key, 'value': node.value})
        if default is not _MISSING:
            return node.value
        return some(node.value)

    @_locked
    def set(self, key, value, ttl_ms: Optional[float] = None) -> 'Cache':
        """Store a value with optional per-entry TTL override."""
        if ttl_ms is not None and ttl_ms > 0:
            ttl_s = ttl_ms / 1000.0
        else:
            ttl_s = self._default_ttl_s
        expires_at = (time.monotonic() + ttl_s) if ttl_s is not None else None

        existing = self._map.get(key)
        if existing is not None:
            existing.value = value
            existing.expires_at = expires_at
            self._move_to_head(existing)
        else:
            node = _Node(key, value, expires_at)
            self._map[key] = node
            self._add_to_head(node)

            # Evict LRU entry if over capacity
            if len(self._map) > self._max_size and self._tail is not None:
                evicted = self._tail
                self._delete_node(evicted)
                self._emitter.emit('evict', {'key': evicted.key, 'value': evicted.value})

        self._emitter.emit('set', {'key': key, 'value': value})
        return self

    @_locked
    def has(self, key) -> bool:
        """Return True if key exists and has not expired."""
        node = self._map.get(key)
        if node is None:
            return False
        if node.expires_at is not None and time.monotonic() > node.expires_at:
            self._delete_node(node)
            self._emitter.emit('expire', {'key': key})
            return False
        return True

    @_locked
    def delete(self, key) -> bool:
        """Remove key. Returns True if it was present."""
        node = self._map.get(key)
        if node is None:
            return False
        self._delete_node(node)
        return True

    @_locked
    def clear(self) -> 'Cache':
        """Remove all entries."""
        self._map.clear()
        self._head = None
        self._tail = None
        return self

    @_locked
    def size(self) -> int:
        """Number of entries (may include not-yet-expired entries)."""
        return len(self._map)

    @_locked
    def keys(self) -> List:
        """All keys (includes potentially stale but not yet accessed)."""
        return list(self._map.keys())

    @_locked
    def entries(self) -> List[Tuple]:
        """All non-expired [key, value] pairs."""
        now = time.monotonic()
        return [
            (k, n.value)
            for k, n in self._map.items()
            if n.expires_at is None or now <= n.expires_at
        ]

    def wrap(self, fn: Optional[Callable] = None, *, key_fn: Optional[Callable] = None) -> Callable:
        """
        Return a cached version of fn. Can be used as a decorator or direct call.

        As a decorator:
            @cache.wrap
            def compute(x):
                return x * 2

            @cache.wrap(key_fn=lambda x, y: f'{x}+{y}')
            async def add(x, y):
                return x + y

        As a direct call:
            wrapped = cache.wrap(compute)
            wrapped = cache.wrap(compute, key_fn=my_key_fn)

        key_fn(*args, **kwargs) -> key. The default is the first argument itself, given by place or by
        name. One that cannot be a key (a list, a dict) is not cached: give a key_fn for those. Two
        that are equal are one key, as in a dict: 1, 1.0 and True. A function that takes nothing by
        place (`*args, **kwargs` included) and is called by name has all the names as its key.
        Works with both sync and async functions, and with a plain one that gives a coroutine.
        Two functions wrapped by one cache share its keys: give each its own cache, or a key_fn.
        """
        # Called as @cache.wrap (no arguments, fn is the decorated function)
        if fn is not None and callable(fn):
            return self._make_wrapper(fn, key_fn)

        # Called as @cache.wrap(...) or @cache.wrap(key_fn=...)
        # fn is None, return a decorator
        def decorator(f: Callable) -> Callable:
            return self._make_wrapper(f, key_fn)
        return decorator

    def _make_wrapper(self, fn: Callable, key_fn: Optional[Callable] = None) -> Callable:
        """Create a cached wrapper for fn."""
        cache_self = self
        if key_fn is None:
            key_fn = functools.partial(_first_argument, fn)

        if inspect.iscoroutinefunction(fn):
            @functools.wraps(fn)
            async def _async_wrapper(*args, **kwargs):
                key = key_fn(*args, **kwargs)
                if key is _NO_KEY:
                    return await fn(*args, **kwargs)
                cached = cache_self.get(key)
                if is_some(cached):
                    return cached.value
                value = await fn(*args, **kwargs)
                cache_self.set(key, value)
                return value
            return _async_wrapper
        else:
            gives_awaitable = [False]

            async def _later(value):
                return value

            async def _settle(key, value):
                value = await value
                cache_self.set(key, value)
                return value

            @functools.wraps(fn)
            def _sync_wrapper(*args, **kwargs):
                key = key_fn(*args, **kwargs)
                if key is _NO_KEY:
                    return fn(*args, **kwargs)
                cached = cache_self.get(key)
                if is_some(cached):
                    return _later(cached.value) if gives_awaitable[0] else cached.value
                value = fn(*args, **kwargs)
                if inspect.isawaitable(value):
                    # A plain function that gives a coroutine (a lambda round an async one). Until
                    # 25 Dec 2026 the coroutine itself was kept, and a second caller could not await it.
                    gives_awaitable[0] = True
                    return _settle(key, value)
                cache_self.set(key, value)
                return value
            return _sync_wrapper

    def on(self, event: CacheEventType, handler: Callable) -> Callable:
        """Subscribe to a cache event. Returns an unsubscribe function."""
        return self._emitter.on(event, handler)

    # ─── Dict-like access ────────────────────────────────────────────────────

    def __contains__(self, key) -> bool:
        """Support `key in cache` syntax."""
        return self.has(key)

    def __len__(self) -> int:
        """Support `len(cache)` syntax."""
        return self.size()

    # ─── LRU internals ───────────────────────────────────────────────────────

    def _add_to_head(self, node: _Node) -> None:
        node.prev = None
        node.next = self._head
        if self._head is not None:
            self._head.prev = node
        self._head = node
        if self._tail is None:
            self._tail = node

    def _remove_from_list(self, node: _Node) -> None:
        if node.prev is not None:
            node.prev.next = node.next
        else:
            self._head = node.next
        if node.next is not None:
            node.next.prev = node.prev
        else:
            self._tail = node.prev
        node.prev = None
        node.next = None

    def _move_to_head(self, node: _Node) -> None:
        if self._head is node:
            return
        self._remove_from_list(node)
        self._add_to_head(node)

    def _delete_node(self, node: _Node) -> None:
        self._map.pop(node.key, None)
        self._remove_from_list(node)


# ─── Factory ─────────────────────────────────────────────────────────────────

def create_cache(max_size: Optional[int] = None, ttl_ms: Optional[float] = None,
                 on_evict: Optional[Callable[[Any, Any], Any]] = None) -> Cache:
    return Cache(max_size=max_size, ttl_ms=ttl_ms, on_evict=on_evict)


__all__ = [
    'Cache', 'create_cache',
    'Some', 'Nothing', 'NOTHING', 'some', 'is_some', 'is_nothing',
    'CacheEventType',
]
