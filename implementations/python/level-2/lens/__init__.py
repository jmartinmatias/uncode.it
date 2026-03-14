"""
lens — Functional Optics

Provides composable getter/setter pairs (lenses) for immutable data transformations.

Performance note — attr_lens / key_lens deepcopy cost:
    ``attr_lens`` and ``key_lens`` use ``copy.deepcopy`` in their setters to
    guarantee immutability.  For large or deeply-nested objects this can be
    expensive.  When performance is critical, supply a custom setter that uses
    shallow copies or structural sharing (e.g. ``dataclasses.replace``,
    ``namedtuple._replace``, or ``{**d, key: val}``).
"""

from typing import Any, Callable, TypeVar, Generic
from functools import wraps
import copy

T = TypeVar('T')
U = TypeVar('U')
V = TypeVar('V')

# Type aliases for clarity
Getter = Callable[[T], U]
Setter = Callable[[T, U], T]
Transform = Callable[[U], U]


class Lens(Generic[T, U]):
    """A lens encapsulates a getter/setter pair for immutable data access."""
    
    def __init__(self, getter: Getter[T, U], setter: Setter[T, U]) -> None:
        """Create a lens with getter and setter functions.
        
        Args:
            getter: Function that extracts a value from an object
            setter: Function that returns a new object with updated value
        """
        self._getter = getter
        self._setter = setter
    
    @property
    def getter(self) -> Getter[T, U]:
        """Get the getter function."""
        return self._getter
    
    @property 
    def setter(self) -> Setter[T, U]:
        """Get the setter function."""
        return self._setter


def lens(getter: Getter[T, U], setter: Setter[T, U]) -> Lens[T, U]:
    """Create a lens from getter and setter functions.
    
    Args:
        getter: Function that extracts a value from an object
        setter: Function that returns a new object with updated value
        
    Returns:
        A lens that can be used with get/set/modify/compose operations
        
    Examples:
        >>> x_lens = lens(lambda obj: obj.x, lambda obj, val: obj._replace(x=val))
        >>> name_lens = lens(lambda obj: obj['name'], lambda obj, val: {**obj, 'name': val})
    """
    return Lens(getter, setter)


def get(lens_obj: Lens[T, U], obj: T) -> U:
    """Get a value through a lens.
    
    Args:
        lens_obj: The lens to use for extraction
        obj: The object to extract from
        
    Returns:
        The value extracted by the lens
        
    Examples:
        >>> data = {'x': 42}
        >>> x_lens = lens(lambda obj: obj['x'], lambda obj, val: {**obj, 'x': val})
        >>> get(x_lens, data)
        42
    """
    return lens_obj.getter(obj)


def set(lens_obj: Lens[T, U], obj: T, value: U) -> T:
    """Set a value through a lens immutably.
    
    Args:
        lens_obj: The lens to use for setting
        obj: The object to update  
        value: The new value to set
        
    Returns:
        A new object with the value updated
        
    Examples:
        >>> data = {'x': 42}
        >>> x_lens = lens(lambda obj: obj['x'], lambda obj, val: {**obj, 'x': val})
        >>> set(x_lens, data, 100)
        {'x': 100}
    """
    return lens_obj.setter(obj, value)


def modify(lens_obj: Lens[T, U], obj: T, transform_fn: Transform[U]) -> T:
    """Modify a value through a lens immutably.
    
    Args:
        lens_obj: The lens to use for modification
        obj: The object to modify
        transform_fn: Function to transform the extracted value
        
    Returns:
        A new object with the transformed value
        
    Examples:
        >>> data = {'x': 42}
        >>> x_lens = lens(lambda obj: obj['x'], lambda obj, val: {**obj, 'x': val})
        >>> modify(x_lens, data, lambda x: x + 1)
        {'x': 43}
    """
    current_value = lens_obj.getter(obj)
    new_value = transform_fn(current_value)
    return lens_obj.setter(obj, new_value)


def compose(lens1: Lens[T, U], lens2: Lens[U, V]) -> Lens[T, V]:
    """Compose two lenses for nested access.
    
    Args:
        lens1: The outer lens 
        lens2: The inner lens
        
    Returns:
        A composed lens that applies lens1 then lens2
        
    Examples:
        >>> user_lens = lens(lambda obj: obj['user'], lambda obj, val: {**obj, 'user': val})
        >>> name_lens = lens(lambda obj: obj['name'], lambda obj, val: {**obj, 'name': val}) 
        >>> user_name_lens = compose(user_lens, name_lens)
        >>> data = {'user': {'name': 'Alice', 'age': 30}}
        >>> get(user_name_lens, data)
        'Alice'
    """
    def composed_getter(obj: T) -> V:
        intermediate = lens1.getter(obj)
        return lens2.getter(intermediate)
    
    def composed_setter(obj: T, value: V) -> T:
        intermediate = lens1.getter(obj) 
        updated_intermediate = lens2.setter(intermediate, value)
        return lens1.setter(obj, updated_intermediate)
    
    return Lens(composed_getter, composed_setter)


# Convenience functions for common lens patterns
def attr_lens(attr_name: str) -> Lens[Any, Any]:
    """Create a lens for object attribute access.
    
    Args:
        attr_name: The attribute name to access
        
    Returns:
        A lens for getting/setting the specified attribute
    """
    def getter(obj: Any) -> Any:
        return getattr(obj, attr_name)
    
    def setter(obj: Any, value: Any) -> Any:
        # Handle namedtuples with _replace method
        if hasattr(obj, '_replace'):
            return obj._replace(**{attr_name: value})
        
        # For regular objects, try to copy and set attribute
        new_obj = copy.deepcopy(obj)
        try:
            setattr(new_obj, attr_name, value)
            return new_obj
        except AttributeError:
            # If object is immutable, create a new instance with updated attribute
            if hasattr(obj, '__dict__'):
                new_dict = obj.__dict__.copy()
                new_dict[attr_name] = value
                return type(obj)(**new_dict)
            raise
    
    return Lens(getter, setter)


def key_lens(key: Any) -> Lens[dict, Any]:
    """Create a lens for dictionary key access.
    
    Args:
        key: The key to access in dictionaries
        
    Returns:
        A lens for getting/setting the specified key
    """
    def getter(obj: dict) -> Any:
        return obj[key]
    
    def setter(obj: dict, value: Any) -> dict:
        # Use deep copy to prevent mutation of nested structures
        new_dict = copy.deepcopy(obj)
        new_dict[key] = value
        return new_dict
    
    return Lens(getter, setter)


def index_lens(index: int) -> Lens[list, Any]:
    """Create a lens for list index access.

    Args:
        index: The index to access in lists

    Returns:
        A lens for getting/setting the specified index
    """
    def getter(obj: list) -> Any:
        return obj[index]

    def setter(obj: list, value: Any) -> list:
        new_list = obj.copy()
        new_list[index] = value
        return new_list

    return Lens(getter, setter)


__all__ = [
    'Lens',
    'lens', 'get', 'set', 'modify', 'compose',
    'attr_lens', 'key_lens', 'index_lens',
    'Getter', 'Setter', 'Transform',
]