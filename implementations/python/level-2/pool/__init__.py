"""
pool — Resource Pooling

Provides resource pooling functionality for managing and reusing expensive resources
like database connections, file handles, or network connections.

Eager initialization:
    On construction the ``Pool`` eagerly creates ``min_size`` resources via
    ``_ensure_min_resources()``.  If ``create_fn`` is expensive (e.g. opening a
    TCP connection), the constructor will block until all minimum resources are
    ready.  Set ``min_size=0`` to defer all creation to the first ``acquire()``.
"""

import asyncio
import logging
import threading
import time
from typing import Callable, Any, Optional, TypeVar, Generic, Union
from dataclasses import dataclass, field
from collections import deque
import uuid

logger = logging.getLogger(__name__)

T = TypeVar('T')

@dataclass
class PoolOptions:
    """Configuration options for resource pool."""
    size: int = 10                    # Maximum pool size
    timeout: float = 30.0            # Acquisition timeout in seconds
    max_idle_time: float = 300.0     # Max time resource can be idle (5 min)
    min_size: int = 1                # Minimum number of resources to maintain
    
    # Callbacks
    on_create: Optional[Callable[[Any], None]] = None
    on_destroy: Optional[Callable[[Any], None]] = None
    on_acquire: Optional[Callable[[Any], None]] = None
    on_release: Optional[Callable[[Any], None]] = None

class PoolError(Exception):
    """Base exception for pool-related errors."""
    pass

class PoolTimeoutError(PoolError):
    """Exception raised when resource acquisition times out."""
    pass

class PoolExhaustedError(PoolError):
    """Exception raised when pool is exhausted and cannot create more resources."""
    pass

class PooledResource(Generic[T]):
    """Wrapper for pooled resources with metadata."""
    
    def __init__(self, resource: T):
        self.resource = resource
        self.created_at = time.time()
        self.last_used = time.time()
        self.use_count = 0
        self.id = str(uuid.uuid4())
        self.in_use = False
    
    def mark_used(self):
        """Mark resource as recently used."""
        self.last_used = time.time()
        self.use_count += 1

class Pool(Generic[T]):
    """
    Resource pool that manages creation, reuse, and cleanup of expensive resources.
    
    Example:
        >>> def create_connection():
        ...     return MockConnection()
        >>> 
        >>> pool = Pool(create_connection, PoolOptions(size=5))
        >>> 
        >>> with pool.acquire() as conn:
        ...     conn.execute("SELECT 1")
    """
    
    def __init__(self, create_fn: Callable[[], T], options: Optional[PoolOptions] = None):
        self.create_fn = create_fn
        self.options = options or PoolOptions()
        
        # Pool state
        self._available: deque[PooledResource[T]] = deque()
        self._in_use: set[PooledResource[T]] = set()
        self._waiting: deque[asyncio.Future] = deque()
        
        # Thread safety
        self._lock = threading.RLock()
        self._condition = threading.Condition(self._lock)
        
        # Pool management
        self._closed = False
        self._total_created = 0
        self._total_destroyed = 0
        
        # Initialize minimum resources
        self._ensure_min_resources()
    
    def _ensure_min_resources(self):
        """Ensure minimum number of resources are available."""
        with self._lock:
            current_total = len(self._available) + len(self._in_use)
            needed = self.options.min_size - current_total
            
            for _ in range(needed):
                if self._total_created < self.options.size:
                    resource = self._create_resource()
                    self._available.append(resource)
    
    def _create_resource(self) -> PooledResource[T]:
        """Create a new pooled resource."""
        try:
            raw_resource = self.create_fn()
            pooled = PooledResource(raw_resource)
            self._total_created += 1
            
            if self.options.on_create:
                self.options.on_create(raw_resource)
            
            return pooled
        except Exception as e:
            raise PoolError(f"Failed to create resource: {e}")
    
    def _destroy_resource(self, pooled_resource: PooledResource[T]):
        """Destroy a pooled resource."""
        try:
            if self.options.on_destroy:
                self.options.on_destroy(pooled_resource.resource)
            
            self._total_destroyed += 1
        except Exception as e:
            # Log error but continue
            logger.warning("Error destroying resource: %s", e)
    
    def acquire(self, timeout: Optional[float] = None) -> T:
        """
        Acquire a resource from the pool.
        
        Args:
            timeout: Optional timeout override
            
        Returns:
            Resource from the pool
            
        Raises:
            PoolTimeoutError: If timeout is reached
            PoolError: If pool is closed or other error
        """
        if self._closed:
            raise PoolError("Pool is closed")
        
        timeout = timeout or self.options.timeout
        end_time = time.time() + timeout
        
        with self._condition:
            while True:
                # Try to get available resource
                if self._available:
                    pooled = self._available.popleft()
                    pooled.in_use = True
                    pooled.mark_used()
                    self._in_use.add(pooled)
                    
                    if self.options.on_acquire:
                        self.options.on_acquire(pooled.resource)
                    
                    return pooled.resource
                
                # Try to create new resource if under limit
                current_total = len(self._in_use) + len(self._available)
                if current_total < self.options.size:
                    pooled = self._create_resource()
                    pooled.in_use = True
                    pooled.mark_used()
                    self._in_use.add(pooled)
                    
                    if self.options.on_acquire:
                        self.options.on_acquire(pooled.resource)
                    
                    return pooled.resource
                
                # Wait for resource to become available
                remaining_time = end_time - time.time()
                if remaining_time <= 0:
                    raise PoolTimeoutError("Timeout waiting for resource")
                
                self._condition.wait(timeout=remaining_time)
    
    def release(self, resource: T):
        """
        Release a resource back to the pool.
        
        Args:
            resource: Resource to release
        """
        if self._closed:
            return
        
        with self._condition:
            # Find the pooled resource
            pooled = None
            for pr in self._in_use:
                if pr.resource is resource:
                    pooled = pr
                    break
            
            if pooled is None:
                raise PoolError("Resource not found in pool")
            
            # Remove from in-use and add to available
            self._in_use.remove(pooled)
            pooled.in_use = False
            
            # Check if resource should be destroyed (idle too long, etc.)
            if self._should_destroy_resource(pooled):
                self._destroy_resource(pooled)
                # Create replacement if needed for min_size
                if len(self._available) + len(self._in_use) < self.options.min_size:
                    new_resource = self._create_resource()
                    self._available.append(new_resource)
            else:
                self._available.append(pooled)
            
            if self.options.on_release:
                self.options.on_release(resource)
            
            # Notify waiting threads
            self._condition.notify()
    
    def _should_destroy_resource(self, pooled: PooledResource[T]) -> bool:
        """Check if resource should be destroyed instead of reused."""
        # Destroy if idle too long
        idle_time = time.time() - pooled.last_used
        if idle_time > self.options.max_idle_time:
            return True
        
        # Keep if we're below minimum size
        current_available = len(self._available)
        if current_available < self.options.min_size:
            return False
        
        return False
    
    def acquire_context(self, timeout: Optional[float] = None):
        """
        Get resource as context manager for automatic release.
        
        Args:
            timeout: Optional timeout override
            
        Returns:
            Context manager that yields the resource
            
        Example:
            >>> with pool.acquire_context() as resource:
            ...     # Use resource
            ...     pass
            # Resource automatically released
        """
        return PoolContextManager(self, timeout)
    
    def close(self):
        """Close the pool and cleanup all resources."""
        with self._lock:
            self._closed = True
            
            # Destroy all available resources
            while self._available:
                pooled = self._available.popleft()
                self._destroy_resource(pooled)
            
            # Note: in-use resources will be destroyed when released
    
    def get_stats(self) -> dict:
        """Get pool statistics."""
        with self._lock:
            return {
                'size': self.options.size,
                'available': len(self._available),
                'in_use': len(self._in_use),
                'total_created': self._total_created,
                'total_destroyed': self._total_destroyed,
                'min_size': self.options.min_size,
                'closed': self._closed
            }
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

class PoolContextManager:
    """Context manager for automatic resource release."""
    
    def __init__(self, pool: Pool[T], timeout: Optional[float] = None):
        self.pool = pool
        self.timeout = timeout
        self.resource = None
    
    def __enter__(self) -> T:
        self.resource = self.pool.acquire(self.timeout)
        return self.resource
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.resource is not None:
            self.pool.release(self.resource)

# Async pool for async resource management
class AsyncPool(Generic[T]):
    """
    Async version of resource pool using asyncio.
    """
    
    def __init__(self, create_fn: Callable[[], Union[T, Awaitable[T]]], 
                 options: Optional[PoolOptions] = None):
        self.create_fn = create_fn
        self.options = options or PoolOptions()
        
        # Pool state
        self._available: asyncio.Queue[PooledResource[T]] = asyncio.Queue()
        self._in_use: set[PooledResource[T]] = set()
        self._lock = asyncio.Lock()
        self._closed = False
        self._total_created = 0
        self._total_destroyed = 0
    
    async def _create_resource(self) -> PooledResource[T]:
        """Create a new async resource."""
        if asyncio.iscoroutinefunction(self.create_fn):
            raw_resource = await self.create_fn()
        else:
            raw_resource = self.create_fn()
        
        pooled = PooledResource(raw_resource)
        self._total_created += 1
        
        if self.options.on_create:
            self.options.on_create(raw_resource)
        
        return pooled
    
    async def acquire(self, timeout: Optional[float] = None) -> T:
        """Acquire resource asynchronously."""
        if self._closed:
            raise PoolError("Pool is closed")
        
        timeout = timeout or self.options.timeout
        
        try:
            # Try to get from available queue with timeout
            pooled = await asyncio.wait_for(self._available.get(), timeout=0.1)
            pooled.in_use = True
            pooled.mark_used()
            
            async with self._lock:
                self._in_use.add(pooled)
            
            if self.options.on_acquire:
                self.options.on_acquire(pooled.resource)
            
            return pooled.resource
            
        except asyncio.TimeoutError:
            # Try to create new resource
            async with self._lock:
                current_total = len(self._in_use) + self._available.qsize()
                if current_total < self.options.size:
                    pooled = await self._create_resource()
                    pooled.in_use = True
                    pooled.mark_used()
                    self._in_use.add(pooled)
                    
                    if self.options.on_acquire:
                        self.options.on_acquire(pooled.resource)
                    
                    return pooled.resource
            
            # Wait for resource with full timeout
            try:
                pooled = await asyncio.wait_for(self._available.get(), timeout=timeout)
                pooled.in_use = True
                pooled.mark_used()
                
                async with self._lock:
                    self._in_use.add(pooled)
                
                return pooled.resource
            except asyncio.TimeoutError:
                raise PoolTimeoutError("Timeout waiting for resource")
    
    async def release(self, resource: T):
        """Release resource back to pool."""
        if self._closed:
            return
        
        async with self._lock:
            # Find pooled resource
            pooled = None
            for pr in self._in_use:
                if pr.resource is resource:
                    pooled = pr
                    break
            
            if pooled is None:
                raise PoolError("Resource not found in pool")
            
            self._in_use.remove(pooled)
            pooled.in_use = False
            
            if self.options.on_release:
                self.options.on_release(resource)
        
        # Put back in available queue
        await self._available.put(pooled)
    
    async def close(self):
        """Close async pool."""
        async with self._lock:
            self._closed = True
            
            # Clean up available resources
            while not self._available.empty():
                try:
                    pooled = self._available.get_nowait()
                    if self.options.on_destroy:
                        self.options.on_destroy(pooled.resource)
                    self._total_destroyed += 1
                except asyncio.QueueEmpty:
                    break

# Convenience functions matching the spec API
def pool(create_fn: Callable[[], T], options: Optional[dict] = None) -> Pool[T]:
    """
    Create a resource pool.
    
    Args:
        create_fn: Function to create new resources
        options: Pool options as dict
        
    Returns:
        Pool instance
        
    Example:
        >>> def create_connection():
        ...     return DatabaseConnection()
        >>> 
        >>> conn_pool = pool(create_connection, {'size': 10})
    """
    if options is None:
        pool_options = PoolOptions()
    else:
        pool_options = PoolOptions(**options)
    
    return Pool(create_fn, pool_options)

def acquire(pool_instance: Pool[T], timeout: Optional[float] = None) -> T:
    """
    Acquire resource from pool.
    
    Args:
        pool_instance: Pool to acquire from
        timeout: Optional timeout
        
    Returns:
        Resource from pool
    """
    return pool_instance.acquire(timeout)

def release(pool_instance: Pool[T], resource: T):
    """
    Release resource back to pool.
    
    Args:
        pool_instance: Pool to release to
        resource: Resource to release
    """
    pool_instance.release(resource)

__all__ = [
    'Pool', 'AsyncPool', 'PoolOptions', 'PooledResource',
    'PoolError', 'PoolTimeoutError', 'PoolExhaustedError',
    'pool', 'acquire', 'release'
]