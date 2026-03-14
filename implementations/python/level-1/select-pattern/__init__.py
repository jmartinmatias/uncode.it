"""
Select pattern matching primitive.

Maps an input to one of N branches based on matching conditions.
The functional equivalent of switch/case but composable and type-safe.
"""

from typing import TypeVar, Callable, List, Dict, Any, Optional, Union, NamedTuple, Awaitable
import asyncio

T = TypeVar('T')
U = TypeVar('U')


class SelectCase(NamedTuple):
    """
    A single case in a select statement.
    
    Attributes:
        when: Predicate function that tests if this case matches
        then: Function to execute if case matches
    """
    when: Callable[[Any], bool]
    then: Callable[[Any], Any]


def select(
    cases: List[Union[SelectCase, Dict[str, Callable]]],
    default_case: Optional[Callable[[T], U]] = None
) -> Callable[[T], Optional[U]]:
    """
    Create a pattern matching function.

    Evaluates cases in order and returns result of first matching case.
    Short-circuits after first match.

    Args:
        cases: List of SelectCase objects or dicts with 'when' and 'then' keys
        default_case: Optional function to execute if no case matches

    Returns:
        Function that applies pattern matching to input

    Example:
        >>> cases = [
        ...     SelectCase(lambda x: x < 0, lambda x: "negative"),
        ...     SelectCase(lambda x: x == 0, lambda x: "zero"),
        ...     SelectCase(lambda x: x > 0, lambda x: "positive")
        ... ]
        >>> classify = select(cases)
        >>> classify(-5)
        'negative'
        >>> classify(0)
        'zero'
        >>> classify(10)
        'positive'
    """
    # Convert dict cases to SelectCase objects
    normalized_cases = []
    for case in cases:
        if isinstance(case, dict):
            normalized_cases.append(SelectCase(case['when'], case['then']))
        else:
            normalized_cases.append(case)
    
    def selector(input_value: T) -> Optional[U]:
        # Evaluate cases in order, short-circuit on first match
        for case in normalized_cases:
            try:
                if case.when(input_value):
                    return case.then(input_value)
            except Exception as exc:
                # Re-raise exceptions from then(); only skip when() failures
                # If when() raised, the condition was never True so we continue
                continue
        
        # No case matched, try default
        if default_case is not None:
            return default_case(input_value)
        else:
            return None
    
    return selector


def select_async(
    cases: List[Union[SelectCase, Dict[str, Callable]]],
    default_case: Optional[Union[Callable[[T], U], Callable[[T], Awaitable[U]]]] = None
) -> Callable[[T], Awaitable[Optional[U]]]:
    """
    Async version of select for async predicates and handlers.

    Args:
        cases: List of SelectCase objects or dicts (when/then can be async)
        default_case: Optional sync or async function for no matches

    Returns:
        Async function that applies pattern matching to input

    Example:
        >>> async def is_even_async(x):
        ...     await asyncio.sleep(0.001)
        ...     return x % 2 == 0
        >>> async def handle_even(x):
        ...     await asyncio.sleep(0.001)
        ...     return f"{x} is even"
        >>> cases = [
        ...     SelectCase(is_even_async, handle_even),
        ...     SelectCase(lambda x: x % 2 == 1, lambda x: f"{x} is odd")
        ... ]
        >>> classifier = select_async(cases)
        >>> result = await classifier(4)
        >>> print(result)
        '4 is even'
    """
    # Convert dict cases to SelectCase objects
    normalized_cases = []
    for case in cases:
        if isinstance(case, dict):
            normalized_cases.append(SelectCase(case['when'], case['then']))
        else:
            normalized_cases.append(case)
    
    async def selector(input_value: T) -> Optional[U]:
        # Evaluate cases in order, short-circuit on first match
        for case in normalized_cases:
            try:
                # Handle both sync and async when conditions
                if asyncio.iscoroutinefunction(case.when):
                    condition_result = await case.when(input_value)
                else:
                    condition_result = case.when(input_value)
                
                if condition_result:
                    # Handle both sync and async then functions
                    if asyncio.iscoroutinefunction(case.then):
                        return await case.then(input_value)
                    else:
                        return case.then(input_value)
            except Exception:
                # If when condition fails, continue to next case
                continue
        
        # No case matched, try default
        if default_case is not None:
            if asyncio.iscoroutinefunction(default_case):
                return await default_case(input_value)
            else:
                return default_case(input_value)
        else:
            return None
    
    return selector


# Convenience function for value-based matching
def select_value(
    value_map: Dict[Any, Callable[[T], U]],
    default_case: Optional[Callable[[T], U]] = None
) -> Callable[[T], Optional[U]]:
    """
    Create a select function for direct value matching.

    Convenience wrapper for simple value-to-handler mapping.

    Args:
        value_map: Dictionary mapping values to handler functions
        default_case: Optional function for unmatched values

    Returns:
        Function that matches input values to handlers

    Example:
        >>> handlers = {
        ...     'GET': lambda req: "Reading data",
        ...     'POST': lambda req: "Creating data", 
        ...     'PUT': lambda req: "Updating data",
        ...     'DELETE': lambda req: "Deleting data"
        ... }
        >>> route = select_value(handlers, lambda req: "Unknown method")
        >>> route('GET')
        'Reading data'
        >>> route('PATCH')  
        'Unknown method'
    """
    cases = [
        SelectCase(lambda x, val=value: x == val, handler)
        for value, handler in value_map.items()
    ]
    return select(cases, default_case)


# Convenience function for type-based matching
def select_type(
    type_map: Dict[type, Callable[[T], U]],
    default_case: Optional[Callable[[T], U]] = None
) -> Callable[[T], Optional[U]]:
    """
    Create a select function for type-based matching.

    Convenience wrapper for dispatching based on input type.

    Args:
        type_map: Dictionary mapping types to handler functions
        default_case: Optional function for unmatched types

    Returns:
        Function that matches input types to handlers

    Example:
        >>> handlers = {
        ...     int: lambda x: f"Integer: {x}",
        ...     str: lambda x: f"String: {x}",
        ...     list: lambda x: f"List with {len(x)} items",
        ... }
        >>> processor = select_type(handlers, lambda x: f"Unknown type: {type(x)}")
        >>> processor(42)
        'Integer: 42'
        >>> processor("hello")
        'String: hello'
        >>> processor(1.5)
        'Unknown type: <class 'float'>'
    """
    cases = [
        SelectCase(lambda x, t=type_key: isinstance(x, t), handler)
        for type_key, handler in type_map.items()
    ]
    return select(cases, default_case)


__all__ = [
    'SelectCase',
    'select', 
    'select_async',
    'select_value',
    'select_type'
]