"""
store — Level 3 Primitive

Immutable state container with subscriptions and computed values.

Idiomatic Python patterns:
  - Context manager for transactions: `with store.transaction() as state:`
  - Dict-like access: store['key'], store['key'] = value
  - Callable transaction function also supported (backward compat)

Composes from:
  - lens (Lens, get, set, modify) from level-2
  - emitter (Emitter) from level-2
  - option from level-2
"""

from __future__ import annotations

import inspect
import logging
import threading
import sys
import os
import importlib.util
from typing import Any, Callable, Dict, List, Optional, Tuple, TypeVar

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
    """Shallow equality: identity check, then dict key-by-key ``is``, else ``==``."""
    if a is b:
        return True
    if a is None or b is None:
        return False
    if type(a) is not type(b):
        return False
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return False
        return all(a[k] is b[k] for k in a)
    return a == b


# ─── Transaction context manager ──────────────────────────────────────────────

class _TransactionContext:
    """Context manager for store transactions.

    Usage:
        with store.transaction() as state:
            state['count'] = state.get('count', 0) + 1
            state['name'] = 'Alice'
    """

    def __init__(self, store_ref: 'Store'):
        self._store = store_ref
        self._draft: Any = None

    def __enter__(self) -> Any:
        self._store._lock.acquire()  # held until __exit__: the whole block is one change
        self._store._in_transaction = True
        current = self._store._state
        self._start = current
        if isinstance(current, dict):
            self._draft = dict(current)
        else:
            self._draft = current
        return self._draft

    def _result(self) -> Any:
        """What the block leaves: the store as its updates left it, with the changes made to the
        draft on top. Until 29 Nov 2026 the draft alone was kept, so set and update called on the
        store inside the block were lost (SPEC: "multiple updates within fn → single subscriber
        notification at end")."""
        start, now, draft = self._start, self._store._state, self._draft
        if isinstance(start, dict) and isinstance(draft, dict):
            if draft == start:
                return now
            if now is start:
                return draft
            merged = dict(now) if isinstance(now, dict) else {}
            for k in start:
                if k not in draft:
                    merged.pop(k, None)
            for k, v in draft.items():
                if k not in start or start[k] is not v:
                    merged[k] = v
            return merged
        return now if draft is start else draft

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        try:
            if exc_type is None:
                # Commit the transaction
                result = self._result()
                if result is not self._store._state:
                    self._store._push_history(result)
                self._store._in_transaction = False
                if result is not self._start:
                    self._store._notify()
            else:
                self._store._in_transaction = False
        finally:
            self._store._lock.release()
        return None  # don't suppress exceptions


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
                try:
                    out = fn(new_value)
                    if inspect.isawaitable(out):
                        _emitter_mod._run_beside('change', out)  # an async subscriber runs too, beside the change
                except Exception as exc:  # as in _notify
                    logging.getLogger(__name__).warning("Error in store subscriber: %s", exc)

    def get(self) -> Any:
        return self._last_value

    def subscribe(self, fn: Callable) -> Unsubscribe:
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)
        self._subscribers.append(entry)

        def unsub():
            if entry in self._subscribers:
                self._subscribers.remove(entry)

        return unsub


# ─── Store ─────────────────────────────────────────────────────────────────────

class Store:
    """
    Immutable state container with dict-like access and transaction context manager.

    Every set/update creates new state; old state is preserved in history.
    Subscribers are called on every change (except within a transaction).

    Dict-like access (when state is a dict):
        store['key']          # get value
        store['key'] = value  # set value (creates new state)
    """

    def __init__(self, initial_state: Any, max_history: Optional[int] = None):
        if max_history is not None and (isinstance(max_history, bool) or not isinstance(max_history, int) or max_history < 1):
            raise ValueError("store: max_history is a whole number of at least 1, or None for no limit")
        # One change at a time. Until 29 Nov 2026 there was no lock: four threads each adding 1
        # twenty thousand times lost 9,600 to 17,900 of the 80,000 updates (SPEC: "concurrent
        # updates are serialized"). Reentrant, so that a subscriber may change the store.
        self._lock = threading.RLock()
        self._max_history = max_history
        self._state = initial_state
        self._past: List[Any] = [initial_state]
        self._history_index: int = 0
        self._subscribers: List[Callable] = []
        self._computed_cache: Dict[str, Tuple[Any, Any]] = {}  # name -> (value, state_id)
        self._in_transaction: bool = False

    # ── Internal helpers ────────────────────────────────────────────────────

    def _notify(self) -> None:
        # A subscriber that raises does not stop the others or the change that told them, as in Go
        # (logged, as the emitter does). Until 29 Nov 2026 the error came out of the change after it
        # was made, and the subscribers after it were not told.
        for fn in list(self._subscribers):
            try:
                out = fn(self._state)
                if inspect.isawaitable(out):
                    _emitter_mod._run_beside('change', out)  # an async subscriber runs too, beside the change
            except Exception as exc:
                logging.getLogger(__name__).warning("Error in store subscriber: %s", exc)

    def _push_history(self, new_state: Any) -> None:
        # Truncate redo history
        del self._past[self._history_index + 1:]
        self._past.append(new_state)
        if self._max_history is not None and len(self._past) > self._max_history:
            del self._past[:len(self._past) - self._max_history]  # the oldest go first (added 29 Nov 2026)
        self._history_index = len(self._past) - 1
        self._state = new_state
        # Invalidate computed cache
        self._computed_cache.clear()

    # ── Dict-like access ────────────────────────────────────────────────────

    def __getitem__(self, key: Any) -> Any:
        """Dict-like access: store['key'] returns state[key]."""
        if isinstance(self._state, dict):
            return self._state[key]
        raise TypeError(f'State of type {type(self._state).__name__} does not support item access')

    def __setitem__(self, key: Any, value: Any) -> None:
        """Dict-like mutation: store['key'] = value creates new state."""
        with self._lock:
            if isinstance(self._state, dict):
                new_state = {**self._state, key: value}
                self._push_history(new_state)
                if not self._in_transaction:
                    self._notify()
            else:
                raise TypeError(f'State of type {type(self._state).__name__} does not support item assignment')

    def __contains__(self, key: Any) -> bool:
        """Support `key in store` for dict states."""
        if isinstance(self._state, dict):
            return key in self._state
        return False

    # ── get ─────────────────────────────────────────────────────────────────

    def get(self, lens: Optional[Any] = None) -> Any:
        """Return current state, or a focused value through a Lens."""
        if lens is None:
            return self._state
        return _lens_get(lens, self._state)

    # ── set ─────────────────────────────────────────────────────────────────

    def set(self, new_state: Any) -> None:
        """Replace the state entirely."""
        with self._lock:
            self._push_history(new_state)
            if not self._in_transaction:
                self._notify()

    # ── update ──────────────────────────────────────────────────────────────

    def update(self, fn_or_lens: Any, fn: Optional[Callable] = None) -> None:
        """
        update(fn) — transform state with fn: S -> S
        update(lens, fn) — focused update via a Lens
        """
        with self._lock:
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
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)
        self._subscribers.append(entry)

        def unsub():
            if entry in self._subscribers:
                self._subscribers.remove(entry)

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

    def transaction(self, fn: Any = None) -> Any:
        """Apply a batch update with a single notification.

        Can be used two ways:

        1. As a context manager (Pythonic):
            with store.transaction() as state:
                state['count'] = state.get('count', 0) + 1

        2. With a function (backward compatible):
            store.transaction(lambda state: {**state, 'count': state['count'] + 1})
        """
        if fn is not None and callable(fn):
            # Backward compatible: transaction(fn)
            with self._lock:
                self._in_transaction = True
                try:
                    new_state = fn(self._state)
                    self._push_history(new_state)
                finally:
                    self._in_transaction = False
                self._notify()
            return None
        else:
            # Context manager style: with store.transaction() as state:
            # (the lock is taken when the block is entered and given back when it ends)
            return _TransactionContext(self)

    # ── history / undo / redo ────────────────────────────────────────────────

    def history(self) -> List[Any]:
        """Return the full history of states."""
        return list(self._past)

    def undo(self) -> None:
        """Navigate to the previous state."""
        with self._lock:
            if self._history_index > 0:
                self._history_index -= 1
                self._state = self._past[self._history_index]
                self._computed_cache.clear()
                self._notify()

    def redo(self) -> None:
        """Navigate forward (after undo)."""
        with self._lock:
            if self._history_index < len(self._past) - 1:
                self._history_index += 1
                self._state = self._past[self._history_index]
                self._computed_cache.clear()
                self._notify()


# ─── Factory function ──────────────────────────────────────────────────────────

def store(initial_state: Any, max_history: Optional[int] = None) -> Store:
    """
    Create an immutable state container.

    Args:
        initial_state: The starting state value.

    Returns:
        A Store instance.

    Example:
        >>> s = store({'count': 0})
        >>> s['count']
        0
        >>> s['count'] = 1
        >>> s.get()
        {'count': 1}
    """
    return Store(initial_state, max_history)


__all__ = [
    'Store',
    'DerivedStream',
    'store',
    'Lens',
]
