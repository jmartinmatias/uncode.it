"""
store — Level 3 Primitive

Immutable state container with subscriptions and computed values.

Composes from:
  - lens (Lens, get, set, modify) from level-2
  - emitter (Emitter) from level-2
  - option from level-2
"""

from __future__ import annotations

import sys
import os
import importlib.util
from typing import Any, Callable, Dict, Generic, List, Optional, Tuple, TypeVar

# ─── Load level-2 modules ──────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    """Load a Python module from an absolute file path."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)  # type: ignore
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

# Load lens module
_lens_mod = _load_module(
    'l3_store_lens',
    os.path.join(_l2, 'lens', '__init__.py'),
)
Lens = _lens_mod.Lens
_lens_get = _lens_mod.get
_lens_set = _lens_mod.set
_lens_modify = _lens_mod.modify

# Load emitter module
_emitter_mod = _load_module(
    'l3_store_emitter',
    os.path.join(_l2, 'emitter', '__init__.py'),
)
Emitter = _emitter_mod.Emitter

# ─── Types ─────────────────────────────────────────────────────────────────────

S = TypeVar('S')
A = TypeVar('A')

Subscriber = Callable[[Any], None]
Unsubscribe = Callable[[], None]


# ─── Shallow equality helper ───────────────────────────────────────────────────

def _shallow_equal(a: Any, b: Any) -> bool:
    if a is b:
        return True
    if a is None or b is None:
        return False
    if type(a) is not type(b):
        return False
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a.keys()) != set(b.keys()):
            return False
        return all(a[k] is b[k] for k in a)
    return a == b


# ─── DerivedStream ─────────────────────────────────────────────────────────────

class DerivedStream:
    """A derived, read-only stream from a store selector."""

    def __init__(self, parent_subscribe: Callable, selector: Callable[[Any], Any], initial_state: Any):
        self._selector = selector
        self._last_value = selector(initial_state)
        self._subscribers: List[Callable] = []

        # Hook into parent store updates
        parent_subscribe(self._on_parent_update)

    def _on_parent_update(self, new_state: Any) -> None:
        new_value = self._selector(new_state)
        if not _shallow_equal(new_value, self._last_value) and new_value is not self._last_value:
            self._last_value = new_value
            for fn in list(self._subscribers):
                fn(new_value)

    def get(self) -> Any:
        return self._last_value

    def subscribe(self, fn: Callable) -> Unsubscribe:
        self._subscribers.append(fn)

        def unsub():
            if fn in self._subscribers:
                self._subscribers.remove(fn)

        return unsub


# ─── Store ─────────────────────────────────────────────────────────────────────

class Store:
    """
    Immutable state container.

    Every set/update creates new state; old state is preserved in history.
    Subscribers are called on every change (except within a transaction).
    """

    def __init__(self, initial_state: Any):
        self._state = initial_state
        self._past: List[Any] = [initial_state]
        self._history_index: int = 0
        self._subscribers: List[Callable] = []
        self._computed_cache: Dict[str, Tuple[Any, Any]] = {}  # name → (value, state_id)
        self._in_transaction: bool = False

    # ── Internal helpers ────────────────────────────────────────────────────

    def _notify(self) -> None:
        for fn in list(self._subscribers):
            fn(self._state)

    def _push_history(self, new_state: Any) -> None:
        # Truncate redo history
        del self._past[self._history_index + 1:]
        self._past.append(new_state)
        self._history_index = len(self._past) - 1
        self._state = new_state
        # Invalidate computed cache
        self._computed_cache.clear()

    # ── get ─────────────────────────────────────────────────────────────────

    def get(self, lens: Optional[Any] = None) -> Any:
        """Return current state, or a focused value through a Lens."""
        if lens is None:
            return self._state
        return _lens_get(lens, self._state)

    # ── set ─────────────────────────────────────────────────────────────────

    def set(self, new_state: Any) -> None:
        """Replace the state entirely."""
        self._push_history(new_state)
        if not self._in_transaction:
            self._notify()

    # ── update ──────────────────────────────────────────────────────────────

    def update(self, fn_or_lens: Any, fn: Optional[Callable] = None) -> None:
        """
        update(fn) — transform state with fn: S → S
        update(lens, fn) — focused update via a Lens
        """
        if fn is None:
            # update(fn)
            new_state = fn_or_lens(self._state)
            self._push_history(new_state)
        else:
            # update(lens, fn)
            current = _lens_get(fn_or_lens, self._state)
            updated = fn(current)
            new_state = _lens_set(fn_or_lens, self._state, updated)
            self._push_history(new_state)

        if not self._in_transaction:
            self._notify()

    # ── subscribe ────────────────────────────────────────────────────────────

    def subscribe(self, fn: Callable) -> Unsubscribe:
        """Register a subscriber. Returns an unsubscribe function."""
        self._subscribers.append(fn)

        def unsub():
            if fn in self._subscribers:
                self._subscribers.remove(fn)

        return unsub

    # ── select ───────────────────────────────────────────────────────────────

    def select(self, selector_fn: Callable[[Any], Any]) -> DerivedStream:
        """Return a DerivedStream that emits only when the selector value changes."""
        return DerivedStream(self.subscribe, selector_fn, self._state)

    # ── computed ─────────────────────────────────────────────────────────────

    def computed(self, name: str, fn: Callable[[Any], Any]) -> Callable[[], Any]:
        """
        Return a cached getter function. The value is recalculated when state changes.
        The name must be unique per store instance.
        """
        def getter() -> Any:
            cached = self._computed_cache.get(name)
            if cached is not None:
                cached_value, cached_state = cached
                if cached_state is self._state:
                    return cached_value
            value = fn(self._state)
            self._computed_cache[name] = (value, self._state)
            return value

        return getter

    # ── transaction ──────────────────────────────────────────────────────────

    def transaction(self, fn: Callable[[Any], Any]) -> None:
        """Apply fn to state and emit a single notification."""
        self._in_transaction = True
        try:
            new_state = fn(self._state)
            self._push_history(new_state)
        finally:
            self._in_transaction = False
        self._notify()

    # ── history / undo / redo ────────────────────────────────────────────────

    def history(self) -> List[Any]:
        """Return the full history of states."""
        return list(self._past)

    def undo(self) -> None:
        """Navigate to the previous state."""
        if self._history_index > 0:
            self._history_index -= 1
            self._state = self._past[self._history_index]
            self._computed_cache.clear()
            self._notify()

    def redo(self) -> None:
        """Navigate forward (after undo)."""
        if self._history_index < len(self._past) - 1:
            self._history_index += 1
            self._state = self._past[self._history_index]
            self._computed_cache.clear()
            self._notify()


# ─── Factory function ──────────────────────────────────────────────────────────

def store(initial_state: Any) -> Store:
    """
    Create an immutable state container.

    Args:
        initial_state: The starting state value.

    Returns:
        A Store instance.

    Example:
        >>> s = store({'count': 0})
        >>> s.set({'count': 1})
        >>> s.get()
        {'count': 1}
    """
    return Store(initial_state)


__all__ = [
    'Store',
    'DerivedStream',
    'store',
    'Lens',
]
