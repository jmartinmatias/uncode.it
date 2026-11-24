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
        self._condition = threading.Condition(self._lock)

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

    # ── Public API ───────────────────────────────────────────────────────

    def acquire(self, timeout: Optional[float] = None) -> T:
        """Acquire a resource from the pool.

        Raises:
            PoolTimeoutError: If the timeout is reached.
            PoolError: If the pool is closed.
        """
        if self._closed:
            raise PoolError("Pool is closed")

        deadline = time.monotonic() + (timeout or self.options.timeout)

        with self._condition:
            while True:
                # Try reusing an available resource
                if self._available:
                    pooled = self._available.popleft()
                    pooled.in_use = True
                    pooled.mark_used()
                    self._in_use.add(pooled)
                    if self.options.on_acquire is not None:
                        self.options.on_acquire(pooled.resource)
                    return pooled.resource

                # Try creating a new one
                current = len(self._in_use) + len(self._available)
                if current < self.options.size:
                    pooled = self._create_resource()
                    pooled.in_use = True
                    pooled.mark_used()
                    self._in_use.add(pooled)
                    if self.options.on_acquire is not None:
                        self.options.on_acquire(pooled.resource)
                    return pooled.resource

                # Wait
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise PoolTimeoutError("Timeout waiting for resource")
                self._condition.wait(timeout=remaining)

    def release(self, resource: T) -> None:
        """Return a resource to the pool. After close it is destroyed instead of kept."""
        if self._closed:
            # Until 24 Nov 2026 a resource given back after close was dropped without
            # on_destroy ever being called for it.
            with self._condition:
                for pr in list(self._in_use):
                    if pr.resource is resource:
                        self._in_use.discard(pr)
                        self._destroy_resource(pr)
                        break
            return

        with self._condition:
            pooled: Optional[PooledResource[T]] = None
            for pr in self._in_use:
                if pr.resource is resource:
                    pooled = pr
                    break

            if pooled is None:
                raise PoolError("Resource not found in pool")

            self._in_use.discard(pooled)
            pooled.in_use = False

            if self._should_destroy(pooled):
                self._destroy_resource(pooled)
                if len(self._available) + len(self._in_use) < self.options.min_size:
                    self._available.append(self._create_resource())
            else:
                self._available.append(pooled)

            if self.options.on_release is not None:
                self.options.on_release(resource)

            self._condition.notify()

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
    """Async version of the resource pool using ``asyncio``."""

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
        # Waiters sleep on this until a resource is given back.
        self._freed = asyncio.Condition(self._lock)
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

        async with self._freed:
            while True:
                pooled: Optional[PooledResource[T]] = None
                try:
                    pooled = self._available.get_nowait()
                except asyncio.QueueEmpty:
                    if len(self._in_use) + self._available.qsize() < self.options.size:
                        pooled = await self._create_resource()
                if pooled is not None:
                    pooled.in_use = True
                    pooled.mark_used()
                    self._in_use.add(pooled)
                    if self.options.on_acquire is not None:
                        self.options.on_acquire(pooled.resource)
                    return pooled.resource
                remaining = deadline - loop.time()
                if remaining <= 0:
                    raise PoolTimeoutError("Timeout waiting for resource")
                try:
                    await asyncio.wait_for(self._freed.wait(), timeout=remaining)
                except asyncio.TimeoutError:
                    raise PoolTimeoutError("Timeout waiting for resource") from None

    async def release(self, resource: T) -> None:
        """Release a resource back to the pool. After close it is destroyed instead of kept."""
        async with self._freed:
            pooled = None
            for pr in self._in_use:
                if pr.resource is resource:
                    pooled = pr
                    break
            if pooled is None:
                if self._closed:
                    return
                raise PoolError("Resource not found in pool")

            self._in_use.discard(pooled)
            pooled.in_use = False
            if self._closed:
                if self.options.on_destroy is not None:
                    self.options.on_destroy(pooled.resource)
                self._total_destroyed += 1
                return
            if self.options.on_release is not None:
                self.options.on_release(resource)
            self._available.put_nowait(pooled)
            self._freed.notify()

    async def close(self) -> None:
        """Close the async pool."""
        async with self._lock:
            self._closed = True
            while not self._available.empty():
                try:
                    pooled = self._available.get_nowait()
                    if self.options.on_destroy is not None:
                        self.options.on_destroy(pooled.resource)
                    self._total_destroyed += 1
                except asyncio.QueueEmpty:
                    break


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
