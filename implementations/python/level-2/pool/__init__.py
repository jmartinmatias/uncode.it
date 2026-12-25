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


class _Place(Generic[T]):
    """A place in line, and what was handed to whoever stands in it, if anything yet."""

    __slots__ = ('turn', 'pooled')

    def __init__(self, lock: threading.RLock) -> None:
        self.turn = threading.Condition(lock)
        self.pooled: Optional[PooledResource[T]] = None


# ── Pool ─────────────────────────────────────────────────────────────────

class Pool(Generic[T]):
    """Thread-safe resource pool.

    Example::

        pool = Pool(create_connection, PoolOptions(size=5))
        with pool.acquire_context() as conn:
            conn.execute("SELECT 1")
    """

    def __init__(self, create_fn: Callable[[], T], options: Optional[PoolOptions] = None) -> None:
        self.create_fn = create_fn
        self.options = options or PoolOptions()

        self._available: deque[PooledResource[T]] = deque()
        self._in_use: set[PooledResource[T]] = set()

        self._lock = threading.RLock()
        self._line: deque[_Place[T]] = deque()  # those waiting, first in line first

        self._closed = False
        self._total_created = 0
        self._total_destroyed = 0

        self._ensure_min_resources()

    # ── Internal ─────────────────────────────────────────────────────────

    def _ensure_min_resources(self) -> None:
        with self._lock:
            current = len(self._available) + len(self._in_use)
            for _ in range(max(0, self.options.min_size - current)):
                if self._total_created < self.options.size:
                    self._available.append(self._create_resource())

    def _create_resource(self) -> PooledResource[T]:
        try:
            raw = self.create_fn()
            pooled = PooledResource(raw)
            self._total_created += 1
            if self.options.on_create is not None:
                self.options.on_create(raw)
            return pooled
        except Exception as exc:
            raise PoolError(f"Failed to create resource: {exc}") from exc

    def _destroy_resource(self, pooled: PooledResource[T]) -> None:
        try:
            if self.options.on_destroy is not None:
                self.options.on_destroy(pooled.resource)
            self._total_destroyed += 1
        except Exception as exc:
            logger.warning("Error destroying resource: %s", exc)

    def _should_destroy(self, pooled: PooledResource[T]) -> bool:
        idle = time.monotonic() - pooled.last_used
        if idle > self.options.max_idle_time:
            return True
        return False

    def _something_free(self) -> bool:
        """Is a resource idle, or is there room to make one? Never so once closed."""
        return not self._closed and (len(self._available) > 0 or len(self._in_use) < self.options.size)

    def _call_next(self) -> None:
        if self._line and self._something_free():
            self._line[0].turn.notify()

    def _hand_out(self, pooled: PooledResource[T]) -> None:
        pooled.in_use = True
        pooled.mark_used()
        self._in_use.add(pooled)

    def _take_back(self, pooled: PooledResource[T]) -> None:
        """Straight to the first in line; with nobody there it lies idle; after close it is destroyed."""
        self._in_use.discard(pooled)
        pooled.in_use = False
        if self._closed:
            self._destroy_resource(pooled)
        elif self._line:
            place = self._line.popleft()
            self._hand_out(pooled)
            place.pooled = pooled
            place.turn.notify()
            self._call_next()  # something else may be free, and only this one had been told
        else:
            self._available.append(pooled)

    def _stand_in_line(self, deadline: float) -> Optional[PooledResource[T]]:
        """Wait until handed a resource, or until first in line with something free: then None."""
        place: _Place[T] = _Place(self._lock)
        self._line.append(place)
        try:
            while place.pooled is None and not (self._line[0] is place and self._something_free()):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise PoolTimeoutError("Timeout waiting for resource")
                place.turn.wait(timeout=remaining)
        except BaseException:
            if place.pooled is not None:  # interrupted with one just handed over
                self._take_back(place.pooled)
            raise
        finally:
            if place.pooled is None:
                self._line.remove(place)
        return place.pooled

    # ── Public API ───────────────────────────────────────────────────────

    def acquire(self, timeout: Optional[float] = None) -> T:
        """Acquire a resource from the pool, waiting in line at most *timeout* seconds (0: not at all;
        not given: the pool's own limit).

        Raises:
            PoolTimeoutError: If the timeout is reached.
            PoolError: If the pool is closed, or making a resource fails.
        """
        if self._closed:
            raise PoolError("Pool is closed")

        deadline = time.monotonic() + (self.options.timeout if timeout is None else timeout)

        with self._lock:
            if self._closed:
                raise PoolError("Pool is closed")
            # Until 25 Dec 2026 one given back was left for whoever took the lock first, so whoever
            # gave back and asked again at once overtook everyone in line; and those in line, woken
            # after the closing, had the closed pool make a new one.
            pooled = None
            if self._line or not self._something_free():
                pooled = self._stand_in_line(deadline)
            if pooled is None:
                try:
                    pooled = self._available.popleft() if self._available else self._create_resource()
                    self._hand_out(pooled)
                finally:
                    self._call_next()
            if self.options.on_acquire is not None:
                self.options.on_acquire(pooled.resource)
            return pooled.resource

    def release(self, resource: T) -> None:
        """Return a resource to the pool. After close it is destroyed instead of kept."""
        with self._lock:
            pooled: Optional[PooledResource[T]] = None
            for pr in self._in_use:
                if pr.resource is resource:
                    pooled = pr
                    break

            if self._closed:
                # Until 24 Nov 2026 a resource given back after close was dropped without
                # on_destroy ever being called for it.
                if pooled is not None:
                    self._take_back(pooled)
                return

            if pooled is None:
                raise PoolError("Resource not found in pool")

            if self._should_destroy(pooled):
                self._in_use.discard(pooled)
                pooled.in_use = False
                self._destroy_resource(pooled)
                try:
                    if len(self._available) + len(self._in_use) < self.options.min_size:
                        self._available.append(self._create_resource())
                finally:
                    self._call_next()
            else:
                self._take_back(pooled)

            if self.options.on_release is not None:
                self.options.on_release(resource)

    def acquire_context(self, timeout: Optional[float] = None) -> _PoolContextManager[T]:
        """Get a resource as a context manager for automatic release."""
        return _PoolContextManager(self, timeout)

    def close(self) -> None:
        """Close the pool and destroy all available resources."""
        with self._lock:
            self._closed = True
            while self._available:
                self._destroy_resource(self._available.popleft())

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

class AsyncPool(Generic[T]):
    """Async version of the resource pool using ``asyncio``.

    Resources are made as they are asked for: ``min_size`` and ``max_idle_time`` have no effect here.
    """

    def __init__(
        self,
        create_fn: Callable[[], Union[T, Awaitable[T]]],
        options: Optional[PoolOptions] = None,
    ) -> None:
        self.create_fn = create_fn
        self.options = options or PoolOptions()

        self._available: asyncio.Queue[PooledResource[T]] = asyncio.Queue()
        self._in_use: set[PooledResource[T]] = set()
        self._lock = asyncio.Lock()
        # Those waiting, first in line first. Each is told which resource it was handed, or None
        # when its time has run out.
        self._line: deque[asyncio.Future[Optional[PooledResource[T]]]] = deque()
        self._closed = False
        self._total_created = 0
        self._total_destroyed = 0

    async def _create_resource(self) -> PooledResource[T]:
        raw = self.create_fn()
        if inspect.isawaitable(raw):
            # Also a plain function that hands back something to wait for.
            raw = await raw
        pooled = PooledResource(raw)
        self._total_created += 1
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
        if self._closed:
            raise PoolError("Pool is closed")

        effective_timeout = self.options.timeout if timeout is None else timeout
        loop = asyncio.get_running_loop()
        deadline = loop.time() + effective_timeout

        async with self._lock:
            if self._closed:
                raise PoolError("Pool is closed")
            pooled: Optional[PooledResource[T]] = None
            place: Optional[asyncio.Future[Optional[PooledResource[T]]]] = None
            if not self._available.empty():
                pooled = self._available.get_nowait()
            elif len(self._in_use) < self.options.size:
                pooled = await self._create_resource()
            elif deadline - loop.time() > 0:
                place = loop.create_future()
                self._line.append(place)
            else:
                raise PoolTimeoutError("Timeout waiting for resource")
            if pooled is not None:
                self._hand_out(pooled)

        if place is not None:
            pooled = await self._wait_for_turn(place, deadline - loop.time())
        if self.options.on_acquire is not None:
            self.options.on_acquire(pooled.resource)
        return pooled.resource

    async def _wait_for_turn(self, place: asyncio.Future[Optional[PooledResource[T]]], limit: float) -> PooledResource[T]:
        # Not asyncio.wait_for: before Python 3.12 it can swallow a cancellation.
        timer = asyncio.get_running_loop().call_later(limit, lambda: place.done() or place.set_result(None))
        try:
            pooled = await place
        except asyncio.CancelledError:
            if not place.cancelled() and place.result() is not None:  # it had just been handed one
                self._take_back(place.result())
            elif place in self._line:
                self._line.remove(place)
            raise
        finally:
            timer.cancel()
        if pooled is None:
            if place in self._line:  # else a release has just passed it over
                self._line.remove(place)
            raise PoolTimeoutError("Timeout waiting for resource")
        return pooled

    def _hand_out(self, pooled: PooledResource[T]) -> None:
        pooled.in_use = True
        pooled.mark_used()
        self._in_use.add(pooled)

    def _take_back(self, pooled: PooledResource[T]) -> None:
        """Straight to the first in line; with nobody there it lies idle; after close it is destroyed.

        Until 25 Dec 2026 it was left for whoever asked first, so a task that gave back and asked
        again at once overtook everyone in line.
        """
        self._in_use.discard(pooled)
        pooled.in_use = False
        if self._closed:
            if self.options.on_destroy is not None:
                self.options.on_destroy(pooled.resource)
            self._total_destroyed += 1
            return
        while self._line:
            place = self._line.popleft()
            if not place.done():  # else it has just given up
                self._hand_out(pooled)
                place.set_result(pooled)
                return
        self._available.put_nowait(pooled)

    async def release(self, resource: T) -> None:
        """Release a resource back to the pool. After close it is destroyed instead of kept."""
        async with self._lock:
            pooled = None
            for pr in self._in_use:
                if pr.resource is resource:
                    pooled = pr
                    break
            if pooled is None:
                if self._closed:
                    return
                raise PoolError("Resource not found in pool")

            self._take_back(pooled)
            if not self._closed and self.options.on_release is not None:
                self.options.on_release(resource)

    async def close(self) -> None:
        """Close the async pool and destroy every idle resource; if one fails to go, that is raised at the end."""
        async with self._lock:
            self._closed = True
            failed: Optional[Exception] = None
            while not self._available.empty():
                try:
                    pooled = self._available.get_nowait()
                    if self.options.on_destroy is not None:
                        self.options.on_destroy(pooled.resource)
                    self._total_destroyed += 1
                except asyncio.QueueEmpty:
                    break
                except Exception as exc:
                    # Until 25 Dec 2026 this ended the closing, and the others were never destroyed.
                    failed = failed or exc
            if failed is not None:
                raise failed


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
