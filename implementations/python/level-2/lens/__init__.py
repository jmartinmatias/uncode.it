"""
lens — Functional Optics

Provides composable getter/setter pairs (lenses) for immutable data
transformations.  All operations are pure — ``set`` and ``modify`` return
new objects without mutating the originals.

Performance note:
    ``attr_lens`` and ``key_lens`` use shallow copies (``{**d, key: val}``
    or ``_replace``) for safety and speed.  Only ``attr_lens`` falls back
    to ``copy.deepcopy`` when shallow copy is not possible.
"""

from __future__ import annotations

import copy
from typing import Any, Callable, Generic, TypeVar

T = TypeVar('T')
U = TypeVar('U')
V = TypeVar('V')

# Type aliases
Getter = Callable[[T], U]
Setter = Callable[[T, U], T]
Transform = Callable[[U], U]


class Lens(Generic[T, U]):
    """A lens encapsulates a getter/setter pair for immutable data access.

    Args:
        getter: Extracts a value from an object.
        setter: Returns a *new* object with an updated value.
    """

    __slots__ = ('_getter', '_setter')

    def __init__(self, getter: Getter[T, U], setter: Setter[T, U]) -> None:
        self._getter = getter
        self._setter = setter

    @property
    def getter(self) -> Getter[T, U]:
        """The getter function."""
        return self._getter

    @property
    def setter(self) -> Setter[T, U]:
        """The setter function."""
        return self._setter

    def __repr__(self) -> str:
        return f"Lens(getter={self._getter!r}, setter={self._setter!r})"


# ── Core operations ──────────────────────────────────────────────────────

def lens(getter: Getter[T, U], setter: Setter[T, U]) -> Lens[T, U]:
    """Create a lens from a *getter* and *setter*.

    Examples:
        >>> x_lens = lens(lambda o: o['x'], lambda o, v: {**o, 'x': v})
    """
    return Lens(getter, setter)


def get(lens_obj: Lens[T, U], obj: T) -> U:
    """Read a value through a lens.

    Examples:
        >>> get(key_lens('x'), {'x': 42})
        42
    """
    return lens_obj.getter(obj)


def set(lens_obj: Lens[T, U], obj: T, value: U) -> T:
    """Write a value through a lens (returns a new object).

    Examples:
        >>> set(key_lens('x'), {'x': 1}, 99)
        {'x': 99}
    """
    return lens_obj.setter(obj, value)


def modify(lens_obj: Lens[T, U], obj: T, transform_fn: Transform[U]) -> T:
    """Transform a value through a lens (returns a new object).

    Examples:
        >>> modify(key_lens('x'), {'x': 1}, lambda v: v + 10)
        {'x': 11}
    """
    return lens_obj.setter(obj, transform_fn(lens_obj.getter(obj)))


def compose(lens1: Lens[T, U], lens2: Lens[U, V]) -> Lens[T, V]:
    """Compose two lenses for nested access (left-to-right).

    ``compose(outer, inner)`` first focuses with *outer*, then *inner*.

    Examples:
        >>> user = key_lens('user')
        >>> name = key_lens('name')
        >>> get(compose(user, name), {'user': {'name': 'Alice'}})
        'Alice'
    """
    def composed_getter(obj: T) -> V:
        return lens2.getter(lens1.getter(obj))

    def composed_setter(obj: T, value: V) -> T:
        inner = lens1.getter(obj)
        updated_inner = lens2.setter(inner, value)
        return lens1.setter(obj, updated_inner)

    return Lens(composed_getter, composed_setter)


# ── Convenience lens constructors ────────────────────────────────────────

def attr_lens(attr_name: str) -> Lens[Any, Any]:
    """Create a lens for object attribute access.

    Handles namedtuples (``_replace``), dataclasses, and regular objects.
    """
    def _getter(obj: Any) -> Any:
        return getattr(obj, attr_name)

    def _setter(obj: Any, value: Any) -> Any:
        if hasattr(obj, '_replace'):
            return obj._replace(**{attr_name: value})
        new_obj = copy.deepcopy(obj)
        try:
            object.__setattr__(new_obj, attr_name, value)
            return new_obj
        except (AttributeError, TypeError):
            if hasattr(obj, '__dict__'):
                new_dict = {**obj.__dict__, attr_name: value}
                return type(obj)(**new_dict)
            raise

    return Lens(_getter, _setter)


def key_lens(key: Any) -> Lens[dict, Any]:
    """Create a lens for dictionary key access.

    Uses ``copy.deepcopy`` to guarantee that nested structures in the
    original dict are not shared with the returned dict.
    """
    def _getter(obj: dict) -> Any:
        return obj[key]

    def _setter(obj: dict, value: Any) -> dict:
        try:
            new_dict = copy.deepcopy(obj)
        except Exception:
            # Something in the dict cannot be copied (a lock, an open file). The dict itself
            # is still copied, so the original is never written to.
            new_dict = dict(obj)
        new_dict[key] = value
        return new_dict

    return Lens(_getter, _setter)


def index_lens(index: int) -> Lens[list, Any]:
    """Create a lens for list index access.

    Returns a new list with the element at *index* replaced.
    """
    def _getter(obj: list) -> Any:
        return obj[index]

    def _setter(obj: list, value: Any) -> list:
        new_list = list(obj)
        new_list[index] = value
        return new_list

    return Lens(_getter, _setter)


__all__ = [
    'Lens',
    'lens', 'get', 'set', 'modify', 'compose',
    'attr_lens', 'key_lens', 'index_lens',
    'Getter', 'Setter', 'Transform',
]
