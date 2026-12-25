"""
pool — Resource Pooling

Provides resource pooling for managing and reusing expensive resources
like database connections, file handles, or network connections.

Eager initialisation:
    On construction the ``Pool`` eagerly creates ``min_size`` resources via
    ``_ensure_min_resources()``.  Set ``min_size=0`` to defer all creation
    to the first ``acquire()``.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import threading
import time
import uuid
from collections import deque
from concurrent.futures import Future as ThreadFuture
from concurrent.futures import TimeoutError as FutureTimeoutError
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Generic, Optional, TypeVar, Union

logger = logging.getLogger(__name__)

T = TypeVar('T')


@dataclass
class PoolOptions:
    """Configuration options for a resource pool.

    Args:
        size: Maximum pool size.
        timeout: Acquisition timeout in seconds.
        max_idle_time: Destroy resources idle longer than this (seconds).
        min_size: Minimum number of resources to maintain.
        on_create: Called when a resource is created.
        on_destroy: Called when a resource is destroyed.
        on_acquire: Called when a resource is acquired.
        on_release: Called when a resource is released.
    """
    size: int = 10
    timeout: float = 30.0
    max_idle_time: float = 300.0
    min_size: int = 1
    on_create: Optional[Callable[[Any], None]] = None
    on_destroy: Optional[Callable[[Any], None]] = None
    on_acquire: Optional[Callable[[Any], None]] = None
    on_release: Optional[Callable[[Any], None]] = None


# ── Exceptions ───────────────────────────────────────────────────────────

class PoolError(Exception):
    """Base exception for pool-related errors."""


class PoolTimeoutError(PoolError):
    """Raised when resource acquisition times out."""


class PoolExhaustedError(PoolError):
    """Raised when the pool cannot create more resources."""


# ── Pooled resource wrapper ──────────────────────────────────────────────

class PooledResource(Generic[T]):
    """Metadata wrapper around a pooled resource."""

    __slots__ = ('resource', 'created_at', 'last_used', 'use_count', 'id', 'in_use')

    def __init__(self, resource: T) -> None:
        self.resource = resource
        self.created_at = time.monotonic()
        self.last_used = time.monotonic()
        self.use_count = 0
        self.id = str(uuid.uuid4())
        self.in_use = False

    def mark_used(self) -> None:
        """Update last-used timestamp and increment use counter."""
        self.last_used = time.monotonic()
        self.use_count += 1


# ── What both pools share ────────────────────────────────────────────────

# What a turn in the line can bring instead of a resource.
_ROOM: Any = object()  # there is room to make one
_CLOSED: Any = object()  # the pool was closed


class _Books(Generic[T]):
    """Who holds what, and the line of those waiting.

    Every method is one step: ``Pool`` calls them with its lock held, ``AsyncPool`` between two
    awaits. A turn in the line is a future; it is given its resource directly. Until 25 Dec 2026
    a resource given back was put down and the first in line was woken to look for it. Whoever
    asked in between took it, so a caller that gave its resource back and asked again at once
    could keep everyone else waiting until their time was up.
    """

    options: PoolOptions

    def _open_books(self) -> None:
        self._available: deque[PooledResource[T]] = deque()
        self._in_use: set[PooledResource[T]] = set()
        self._line: deque[Any] = deque()
        self._making = 0  # resources being made: room taken, nothing to hand over yet
        self._closed = False
        self._total_created = 0
        self._total_destroyed = 0

    def _ask(self) -> Any:
        """An idle resource, ``_ROOM`` to make one, or None: the asker has to wait."""
        if self._closed:
            raise PoolError("Pool is closed")
        if self._available:
            return self._take(self._available.popleft())
        if len(self._in_use) + self._making < self.options.size:
            self._making += 1
            return _ROOM
        return None

    def _take(self, pooled: PooledResource[T]) -> PooledResource[T]:
        pooled.in_use = True
        pooled.mark_used()
        self._in_use.add(pooled)
        return pooled

    def _hand_on(self, pooled: PooledResource[T]) -> None:
        """To the first in line, or down where the next asker finds it."""
        if self._line:
            self._line.popleft().set_result(self._take(pooled))
        else:
            self._available.append(pooled)

    def _room_again(self) -> None:
        """There is room for one more: the first in line may make it."""
        if self._line:
            self._making += 1
            self._line.popleft().set_result(_ROOM)

    def _made(self, pooled: PooledResource[T]) -> bool:
        """A new resource is there. False if the pool was closed meanwhile."""
        self._making -= 1
        self._total_created += 1
        if self._closed:
            self._destroy_resource(pooled)
            return False
        self._take(pooled)
        return True

    def _give_up(self, turn: Any) -> None:
        """Leave the line. What this turn was given all the same goes on to the next."""
        if not turn.done():
            self._line.remove(turn)
            return
        got = turn.result()
        if got is _ROOM:
            self._making -= 1
            self._room_again()
        elif got is not _CLOSED:
            self._in_use.discard(got)
            got.in_use = False
            if self._closed:
                self._destroy_resource(got)
            else:
                self._hand_on(got)

    def _held(self, resource: T) -> Optional[PooledResource[T]]:
        return next((pr for pr in self._in_use if pr.resource is resource), None)

    def _close_books(self) -> None:
        self._closed = True
        while self._line:
            self._line.popleft().set_result(_CLOSED)
        while self._available:
            self._destroy_resource(self._available.popleft())

    def _destroy_resource(self, pooled: PooledResource[T]) -> None:
        try:
            if self.options.on_destroy is not None:
                self.options.on_destroy(pooled.resource)
            self._total_destroyed += 1
        except Exception as exc:
            logger.warning("Error destroying resource: %s", exc)


# ── Pool ─────────────────────────────────────────────────────────────────

class Pool(_Books[T]):
    """Thread-safe resource pool.

    Example::

        pool = Pool(create_connection, PoolOptions(size=5))
        with pool.acquire_context() as conn:
            conn.execute("SELECT 1")
    """

    def __init__(self, create_fn: Callable[[], T], options: Optional[PoolOptions] = None) -> None:
        self.create_fn = create_fn
        self.options = options or PoolOptions()

        self._open_books()
        self._lock = threading.RLock()

        self._ensure_min_resources()

    # ── Internal ─────────────────────────────────────────────────────────

    def _ensure_min_resources(self) -> None:
        with self._lock:
            current = len(self._available) + len(self._in_use)
            for _ in range(max(0, self.options.min_size - current)):
                if self._total_created < self.options.size:
                    self._available.append(self._create_resource())
                    self._total_created += 1

    def _create_resource(self) -> PooledResource[T]:
        try:
            raw = self.create_fn()
            pooled = PooledResource(raw)
            if self.options.on_create is not None:
                self.options.on_create(raw)
            return pooled
        except Exception as exc:
            raise PoolError(f"Failed to create resource: {exc}") from exc

    def _should_destroy(self, pooled: PooledResource[T]) -> bool:
        idle = time.monotonic() - pooled.last_used
        if idle > self.options.max_idle_time:
            return True
        return False

    # ── Public API ───────────────────────────────────────────────────────

    def acquire(self, timeout: Optional[float] = None) -> T:
        """Acquire a resource from the pool.

        Raises:
            PoolTimeoutError: If the timeout is reached.
            PoolError: If the pool is closed.
        """
        limit = self.options.timeout if timeout is None else timeout  # 0 is a limit: do not wait
        turn: Optional[ThreadFuture] = None
        with self._lock:
            got = self._ask()
            if got is None:
                turn = ThreadFuture()
                self._line.append(turn)
        if turn is not None:
            got = self._wait_in_line(turn, limit)
        if got is _CLOSED:
            raise PoolError("Pool is closed")
        if got is _ROOM:
            got = self._make()
        if self.options.on_acquire is not None:
            self.options.on_acquire(got.resource)
        return got.resource

    def _wait_in_line(self, turn: ThreadFuture, limit: float) -> Any:
        try:
            return turn.result(min(max(limit, 0.0), threading.TIMEOUT_MAX))
        except FutureTimeoutError:
            with self._lock:
                if turn.done():
                    return turn.result()  # served at the last moment
                self._give_up(turn)
            raise PoolTimeoutError("Timeout waiting for resource") from None
        except BaseException:  # an interrupt while waiting
            with self._lock:
                self._give_up(turn)
            raise

    def _make(self) -> PooledResource[T]:
        """Make a resource in the room that was taken for it. Not under the lock: making one can
        take long, and meanwhile the others can still take, give back and run out of time."""
        try:
            pooled = self._create_resource()
        except BaseException:
            with self._lock:
                self._making -= 1
                self._room_again()
            raise
        with self._lock:
            if self._made(pooled):
                return pooled
        raise PoolError("Pool is closed")

    def release(self, resource: T) -> None:
        """Return a resource to the pool. After close it is destroyed instead of kept."""
        with self._lock:
            pooled = self._held(resource)
            if pooled is None:
                if self._closed:
                    return
                raise PoolError("Resource not found in pool")

            self._in_use.discard(pooled)
            pooled.in_use = False
            if self._closed:
                # Until 24 Nov 2026 a resource given back after close was dropped without
                # on_destroy ever being called for it.
                self._destroy_resource(pooled)
                return

            if not self._line and not self._should_destroy(pooled):
                # Down before on_release is told, which may itself ask for one or close the pool.
                self._available.append(pooled)
                if self.options.on_release is not None:
                    self.options.on_release(resource)
                return

            # Somebody waits for it, or it goes. on_release is told first, while nobody else can
            # use it, and until then its room is taken.
            self._making += 1
            try:
                if self.options.on_release is not None:
                    self.options.on_release(resource)
            finally:
                self._making -= 1
                if self._closed:
                    self._destroy_resource(pooled)
                elif not self._should_destroy(pooled):
                    self._hand_on(pooled)
                else:
                    self._destroy_resource(pooled)
                    if self._line:
                        self._room_again()
                    elif len(self._available) + len(self._in_use) < self.options.min_size:
                        self._available.append(self._create_resource())
                        self._total_created += 1

    def acquire_context(self, timeout: Optional[float] = None) -> _PoolContextManager[T]:
        """Get a resource as a context manager for automatic release."""
        return _PoolContextManager(self, timeout)

    def close(self) -> None:
        """Close the pool, tell those waiting, and destroy all available resources."""
        with self._lock:
            self._close_books()

    def get_stats(self) -> dict:
        """Return pool statistics."""
        with self._lock:
            return {
                'size': self.options.size,
                'available': len(self._available),
                'in_use': len(self._in_use),
                'total_created': self._total_created,
                'total_destroyed': self._total_destroyed,
                'min_size': self.options.min_size,
                'closed': self._closed,
            }

    def __enter__(self) -> Pool[T]:
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()


class _PoolContextManager(Generic[T]):
    """Context manager for automatic resource release."""

    __slots__ = ('_pool', '_timeout', '_resource')

    def __init__(self, pool: Pool[T], timeout: Optional[float]) -> None:
        self._pool = pool
        self._timeout = timeout
        self._resource: Optional[T] = None

    def __enter__(self) -> T:
        self._resource = self._pool.acquire(self._timeout)
        return self._resource

    def __exit__(self, *_: Any) -> None:
        if self._resource is not None:
            self._pool.release(self._resource)


# ── Async pool ───────────────────────────────────────────────────────────

class AsyncPool(_Books[T]):
    """Async version of the resource pool using ``asyncio``."""

    def __init__(
        self,
        create_fn: Callable[[], Union[T, Awaitable[T]]],
        options: Optional[PoolOptions] = None,
    ) -> None:
        self.create_fn = create_fn
        self.options = options or PoolOptions()

        self._open_books()

    async def _create_resource(self) -> PooledResource[T]:
        raw = self.create_fn()
        if inspect.isawaitable(raw):
            # Also a plain function that hands back something to wait for.
            raw = await raw
        pooled = PooledResource(raw)
        if self.options.on_create is not None:
            self.options.on_create(raw)
        return pooled

    async def acquire(self, timeout: Optional[float] = None) -> T:
        """Acquire a resource asynchronously.

        An idle resource is handed over at once; with none idle and room left a new one is
        made at once; otherwise the caller waits for a release, at most *timeout* seconds.
        Until 24 Nov 2026 every acquire that had to make a resource first waited 0.1 s for
        an idle one, and the limit was 0.1 s longer than asked.
        """
        limit = self.options.timeout if timeout is None else timeout
        got = self._ask()
        if got is None:
            turn = asyncio.get_running_loop().create_future()
            self._line.append(turn)
            try:
                await asyncio.wait({turn}, timeout=max(limit, 0.0))
            except BaseException:  # cancelled while waiting
                self._give_up(turn)
                raise
            if not turn.done():
                self._give_up(turn)
                raise PoolTimeoutError("Timeout waiting for resource")
            got = turn.result()
        if got is _CLOSED:
            raise PoolError("Pool is closed")
        if got is _ROOM:
            got = await self._make()
        if self.options.on_acquire is not None:
            self.options.on_acquire(got.resource)
        return got.resource

    async def _make(self) -> PooledResource[T]:
        """Make a resource in the room that was taken for it; meanwhile the others can go on."""
        try:
            pooled = await self._create_resource()
        except BaseException:
            self._making -= 1
            self._room_again()
            raise
        if not self._made(pooled):
            raise PoolError("Pool is closed")
        return pooled

    async def release(self, resource: T) -> None:
        """Release a resource back to the pool. After close it is destroyed instead of kept."""
        pooled = self._held(resource)
        if pooled is None:
            if self._closed:
                return
            raise PoolError("Resource not found in pool")

        self._in_use.discard(pooled)
        pooled.in_use = False
        if self._closed:
            self._destroy_resource(pooled)
            return
        try:
            if self.options.on_release is not None:
                self.options.on_release(resource)
        finally:
            self._hand_on(pooled)

    async def close(self) -> None:
        """Close the async pool, tell those waiting, and destroy all idle resources."""
        self._close_books()


# ── Convenience functions ────────────────────────────────────────────────

def pool(create_fn: Callable[[], T], options: Optional[dict] = None) -> Pool[T]:
    """Create a resource pool.

    Args:
        create_fn: Factory for new resources.
        options: Pool options as a dict (forwarded to ``PoolOptions``).
    """
    pool_options = PoolOptions(**options) if options else PoolOptions()
    return Pool(create_fn, pool_options)


def acquire(pool_instance: Pool[T], timeout: Optional[float] = None) -> T:
    """Acquire a resource from *pool_instance*."""
    return pool_instance.acquire(timeout)


def release(pool_instance: Pool[T], resource: T) -> None:
    """Release *resource* back to *pool_instance*."""
    pool_instance.release(resource)


__all__ = [
    'Pool', 'AsyncPool', 'PoolOptions', 'PooledResource',
    'PoolError', 'PoolTimeoutError', 'PoolExhaustedError',
    'pool', 'acquire', 'release',
]
