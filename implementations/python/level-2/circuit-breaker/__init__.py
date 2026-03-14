"""
circuit-breaker — Fault Tolerance

Provides circuit breaker pattern implementation for fault tolerance,
preventing cascading failures by monitoring and controlling access to potentially failing services.
"""

from typing import Callable, TypeVar, Any, Optional, Dict, Union
from dataclasses import dataclass, field
from enum import Enum
import time
import asyncio
from functools import wraps

T = TypeVar('T')
R = TypeVar('R')

class CircuitBreakerState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"        # Normal operation, requests pass through
    OPEN = "open"           # Failing fast, requests rejected immediately 
    HALF_OPEN = "half_open" # Testing if service has recovered

@dataclass
class CircuitBreakerOptions:
    """Configuration options for circuit breaker."""
    failure_threshold: int = 5          # Open after this many failures
    success_threshold: int = 1          # Close after this many successes in half-open
    timeout: float = 60.0              # Seconds before trying half-open
    failure_timeout: float = 10.0      # How long to track failures (sliding window)
    
    # What counts as a failure
    failure_exceptions: tuple = (Exception,)
    
    # Callbacks for state changes
    on_state_change: Optional[Callable[[CircuitBreakerState, CircuitBreakerState], None]] = None
    on_failure: Optional[Callable[[Exception], None]] = None
    on_success: Optional[Callable[[Any], None]] = None

class CircuitBreakerError(Exception):
    """Exception raised when circuit breaker is open."""
    pass

class CircuitBreakerOpenError(CircuitBreakerError):
    """Exception raised when circuit breaker prevents execution due to open state."""
    pass

class CircuitBreaker:
    """
    Circuit breaker implementation that wraps functions with fault tolerance.
    
    Monitors function calls and can prevent execution when too many failures occur,
    implementing the circuit breaker pattern for resilient systems.
    """
    
    def __init__(self, options: Optional[CircuitBreakerOptions] = None):
        self.options = options or CircuitBreakerOptions()
        self.state = CircuitBreakerState.CLOSED
        
        # Failure tracking
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = 0.0
        self.state_change_time = time.time()
        
        # Sliding window for failures
        self.failure_times: list[float] = []
        
    def __call__(self, func: Callable[..., R]) -> Callable[..., R]:
        """
        Decorator to wrap a function with circuit breaker protection.
        
        Args:
            func: Function to wrap
            
        Returns:
            Wrapped function with circuit breaker behavior
        """
        if asyncio.iscoroutinefunction(func):
            return self._wrap_async(func)
        else:
            return self._wrap_sync(func)
    
    def _wrap_sync(self, func: Callable[..., R]) -> Callable[..., R]:
        """Wrap synchronous function."""
        @wraps(func)
        def wrapper(*args, **kwargs) -> R:
            return self.call(func, *args, **kwargs)
        
        return wrapper
    
    def _wrap_async(self, func: Callable[..., R]) -> Callable[..., R]:
        """Wrap asynchronous function."""
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> R:
            return await self.call_async(func, *args, **kwargs)
        
        return async_wrapper
    
    def call(self, func: Callable[..., R], *args, **kwargs) -> R:
        """
        Execute function through circuit breaker (synchronous).
        
        Args:
            func: Function to call
            args: Function arguments
            kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            CircuitBreakerOpenError: If circuit is open
            Any exception from the wrapped function
        """
        self._check_and_update_state()
        
        if self.state == CircuitBreakerState.OPEN:
            raise CircuitBreakerOpenError("Circuit breaker is open")
        
        try:
            result = func(*args, **kwargs)
            self._on_success(result)
            return result
        except Exception as e:
            if isinstance(e, self.options.failure_exceptions):
                self._on_failure(e)
            raise
    
    async def call_async(self, func: Callable[..., R], *args, **kwargs) -> R:
        """
        Execute async function through circuit breaker.
        
        Args:
            func: Async function to call
            args: Function arguments
            kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            CircuitBreakerOpenError: If circuit is open
            Any exception from the wrapped function
        """
        self._check_and_update_state()
        
        if self.state == CircuitBreakerState.OPEN:
            raise CircuitBreakerOpenError("Circuit breaker is open")
        
        try:
            result = await func(*args, **kwargs)
            self._on_success(result)
            return result
        except Exception as e:
            if isinstance(e, self.options.failure_exceptions):
                self._on_failure(e)
            raise
    
    def _check_and_update_state(self):
        """Check and update circuit breaker state based on current conditions."""
        current_time = time.time()
        
        # Clean up old failure times (sliding window)
        cutoff_time = current_time - self.options.failure_timeout
        self.failure_times = [t for t in self.failure_times if t > cutoff_time]
        
        if self.state == CircuitBreakerState.CLOSED:
            # Check if we should open due to failures
            if self.options.failure_threshold > 0 and len(self.failure_times) >= self.options.failure_threshold:
                self._change_state(CircuitBreakerState.OPEN)
                
        elif self.state == CircuitBreakerState.OPEN:
            # Check if we should try half-open
            time_since_open = current_time - self.state_change_time
            if time_since_open >= self.options.timeout:
                self._change_state(CircuitBreakerState.HALF_OPEN)
                self.success_count = 0  # Reset success counter
                
        elif self.state == CircuitBreakerState.HALF_OPEN:
            # Already handled in success/failure callbacks
            pass
    
    def _on_success(self, result: Any):
        """Handle successful function execution."""
        if self.state == CircuitBreakerState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.options.success_threshold:
                self._change_state(CircuitBreakerState.CLOSED)
                self.failure_times.clear()
        
        if self.options.on_success:
            self.options.on_success(result)
    
    def _on_failure(self, exception: Exception):
        """Handle failed function execution."""
        current_time = time.time()
        self.failure_times.append(current_time)
        self.last_failure_time = current_time
        
        if self.state == CircuitBreakerState.HALF_OPEN:
            # Failure in half-open state - go back to open
            self._change_state(CircuitBreakerState.OPEN)
        elif self.state == CircuitBreakerState.CLOSED:
            # Check if we should open due to failures
            if len(self.failure_times) >= self.options.failure_threshold:
                self._change_state(CircuitBreakerState.OPEN)

        if self.options.on_failure:
            self.options.on_failure(exception)
    
    def _change_state(self, new_state: CircuitBreakerState):
        """Change circuit breaker state."""
        old_state = self.state
        self.state = new_state
        self.state_change_time = time.time()
        
        if self.options.on_state_change:
            self.options.on_state_change(old_state, new_state)
    
    def get_state(self) -> CircuitBreakerState:
        """Get current circuit breaker state."""
        self._check_and_update_state()
        return self.state
    
    def get_failure_count(self) -> int:
        """Get current failure count in sliding window."""
        self._check_and_update_state()
        return len(self.failure_times)
    
    def reset(self):
        """Manually reset circuit breaker to closed state."""
        self._change_state(CircuitBreakerState.CLOSED)
        self.failure_times.clear()
        self.success_count = 0
    
    def force_open(self):
        """Manually force circuit breaker to open state."""
        self._change_state(CircuitBreakerState.OPEN)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics."""
        self._check_and_update_state()
        
        return {
            "state": self.state.value,
            "failure_count": len(self.failure_times),
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time,
            "state_change_time": self.state_change_time,
            "time_since_state_change": time.time() - self.state_change_time
        }

# Convenience function matching the spec API
def circuit_breaker(func: Optional[Callable] = None, *, 
                   failure_threshold: int = 5,
                   success_threshold: int = 1, 
                   timeout: float = 60.0,
                   failure_timeout: float = 10.0,
                   failure_exceptions: tuple = (Exception,),
                   on_state_change: Optional[Callable] = None,
                   on_failure: Optional[Callable] = None,
                   on_success: Optional[Callable] = None) -> Union[Callable, CircuitBreaker]:
    """
    Create circuit breaker wrapper for a function.
    
    Can be used as decorator with or without arguments:
    
    @circuit_breaker
    def my_function():
        pass
    
    @circuit_breaker(failure_threshold=3)
    def my_function():
        pass
    
    Or as a wrapper:
    wrapped_func = circuit_breaker(my_function, failure_threshold=3)
    
    Args:
        func: Function to wrap (optional for decorator syntax)
        failure_threshold: Number of failures before opening
        success_threshold: Number of successes before closing from half-open
        timeout: Seconds before trying half-open from open
        failure_timeout: Sliding window for failure counting
        failure_exceptions: Exception types that count as failures
        on_state_change: Callback for state changes
        on_failure: Callback for failures
        on_success: Callback for successes
        
    Returns:
        Wrapped function or CircuitBreaker decorator
        
    Example:
        >>> @circuit_breaker(failure_threshold=3, timeout=30)
        ... def unreliable_service():
        ...     # Some operation that might fail
        ...     pass
    """
    options = CircuitBreakerOptions(
        failure_threshold=failure_threshold,
        success_threshold=success_threshold,
        timeout=timeout,
        failure_timeout=failure_timeout,
        failure_exceptions=failure_exceptions,
        on_state_change=on_state_change,
        on_failure=on_failure,
        on_success=on_success
    )
    
    breaker = CircuitBreaker(options)
    
    if func is None:
        # Used as @circuit_breaker(args...)
        return breaker
    else:
        # Used as @circuit_breaker or circuit_breaker(func, args...)
        return breaker(func)

# Global circuit breaker registry for shared instances
_circuit_breakers: Dict[str, CircuitBreaker] = {}

def get_circuit_breaker(name: str, options: Optional[CircuitBreakerOptions] = None) -> CircuitBreaker:
    """
    Get or create a named circuit breaker instance.
    
    Args:
        name: Circuit breaker name
        options: Configuration options (used only for new instances)
        
    Returns:
        CircuitBreaker instance
        
    Example:
        >>> cb = get_circuit_breaker('api_service', CircuitBreakerOptions(failure_threshold=3))
        >>> @cb
        ... def call_api():
        ...     pass
    """
    if name not in _circuit_breakers:
        _circuit_breakers[name] = CircuitBreaker(options)
    
    return _circuit_breakers[name]

def clear_circuit_breakers():
    """Clear all registered circuit breakers (useful for testing)."""
    _circuit_breakers.clear()

# Utility functions for common patterns
class BulkheadCircuitBreaker:
    """
    Circuit breaker with bulkhead pattern - separate breakers for different resources.
    """
    
    def __init__(self, default_options: Optional[CircuitBreakerOptions] = None):
        self.default_options = default_options or CircuitBreakerOptions()
        self.breakers: Dict[str, CircuitBreaker] = {}
    
    def get_breaker(self, resource: str, options: Optional[CircuitBreakerOptions] = None) -> CircuitBreaker:
        """Get circuit breaker for specific resource."""
        if resource not in self.breakers:
            breaker_options = options or self.default_options
            self.breakers[resource] = CircuitBreaker(breaker_options)
        
        return self.breakers[resource]
    
    def wrap(self, resource: str, func: Callable, options: Optional[CircuitBreakerOptions] = None) -> Callable:
        """Wrap function with resource-specific circuit breaker."""
        breaker = self.get_breaker(resource, options)
        return breaker(func)
    
    def get_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all resource breakers."""
        return {
            resource: breaker.get_stats() 
            for resource, breaker in self.breakers.items()
        }

__all__ = [
    'CircuitBreaker', 'CircuitBreakerState', 'CircuitBreakerOptions', 
    'CircuitBreakerError', 'CircuitBreakerOpenError',
    'circuit_breaker', 'get_circuit_breaker', 'clear_circuit_breakers',
    'BulkheadCircuitBreaker'
]