"""
state-machine — Level 3 Primitive

Manage explicit state transitions with guards and effects.

Only defined transitions allowed — invalid events return Err.
Guards can block transitions; actions mutate context; entry/exit effects fire.
Emits 'transition' events with { from, to, event }.

Composes from:
  - Level-2 matcher (event-to-transition routing)
  - Level-2 result (Ok, Err)
  - Level-2 emitter (Emitter)
"""

from __future__ import annotations

import copy
import importlib.util
import os
import sys
from typing import (
    Any, Callable, Dict, List, Optional, Tuple, Union
)

# ─── Level-2 imports ──────────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    """Load a module from an absolute file path under the given name."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)  # type: ignore
    return mod

_here = os.path.dirname(__file__)
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

_result_mod = _load_module('l2_result_sm', os.path.join(_l2, 'result', '__init__.py'))
Ok = _result_mod.Ok
Err = _result_mod.Err
ok = _result_mod.ok
err = _result_mod.err

_emitter_mod = _load_module('l2_emitter_sm', os.path.join(_l2, 'emitter', '__init__.py'))
Emitter = _emitter_mod.Emitter

_matcher_mod = _load_module('l2_matcher_sm', os.path.join(_l2, 'matcher', '__init__.py'))

# ─── Types ────────────────────────────────────────────────────────────────────

Context = Dict[str, Any]
GuardFn = Callable[[Context, Any], bool]
ActionFn = Callable[[Context, Any], None]
EffectFn = Callable[[Context], None]
UnsubscribeFn = Callable[[], None]

Result = Union[Ok, Err]


class TransitionDescriptor:
    """Normalised form of a transition (target + optional guard + action)."""

    __slots__ = ('target', 'guard', 'action')

    def __init__(
        self,
        target: str,
        guard: Optional[GuardFn] = None,
        action: Optional[ActionFn] = None,
    ) -> None:
        self.target = target
        self.guard = guard
        self.action = action


def _resolve_transition(raw) -> TransitionDescriptor:
    """Convert a raw transition value (str or dict) to TransitionDescriptor."""
    if isinstance(raw, str):
        return TransitionDescriptor(target=raw)
    if isinstance(raw, dict):
        return TransitionDescriptor(
            target=raw['target'],
            guard=raw.get('guard'),
            action=raw.get('action'),
        )
    if isinstance(raw, TransitionDescriptor):
        return raw
    raise ValueError(f'Invalid transition: {raw!r}')


class StateConfig:
    """Configuration for a single state."""

    def __init__(
        self,
        on: Optional[Dict[str, Any]] = None,
        entry: Optional[EffectFn] = None,
        exit: Optional[EffectFn] = None,
    ):
        self.on: Dict[str, Any] = on or {}
        self.entry = entry
        self.exit = exit


class MachineConfig:
    """Full machine configuration."""

    def __init__(
        self,
        initial: str,
        states: Dict[str, Union[StateConfig, Dict]],
        context: Optional[Context] = None,
    ):
        self.initial = initial
        self.states: Dict[str, StateConfig] = {}
        for name, raw in states.items():
            if isinstance(raw, StateConfig):
                self.states[name] = raw
            elif isinstance(raw, dict):
                self.states[name] = StateConfig(
                    on=raw.get('on'),
                    entry=raw.get('entry'),
                    exit=raw.get('exit'),
                )
            else:
                raise ValueError(f'Invalid state config for {name!r}: {raw!r}')
        self.context: Context = context or {}


# ─── Machine ──────────────────────────────────────────────────────────────────

class Machine:
    """
    A finite state machine instance.

    Created via :func:`state_machine`.
    """

    def __init__(self, config: MachineConfig, saved: Optional[Dict[str, Any]] = None):
        if config.initial not in config.states:
            raise ValueError(
                f"Initial state {config.initial!r} is not defined in states"
            )

        self._config = config
        self._state: str = config.initial
        self._context: Context = copy.deepcopy(config.context)
        self._initial_state = config.initial
        self._initial_context: Context = copy.deepcopy(config.context)
        self._emitter = Emitter()
        if saved is not None:
            # Resumed from what to_json() gave. reset() still goes back to the configuration's start.
            if saved.get('state') not in config.states:
                raise ValueError(f"Saved state {saved.get('state')!r} is not defined in states")
            self._state = saved['state']
            if saved.get('context') is not None:
                self._context = copy.deepcopy(saved['context'])

    # ── Public API ────────────────────────────────────────────────────────────

    def send(self, event: str, payload: Any = None) -> Result:
        """
        Send an event to the machine.

        Returns Ok(new_state) or Err(Exception) when the transition is
        invalid or blocked by a guard.
        """
        state_conf = self._config.states.get(self._state)
        if state_conf is None:
            return err(Exception(f"State {self._state!r} is not defined"))

        # Look up the transition using L2 matcher logic
        # (We use the matcher as a dispatcher: match event name to transition)
        raw = state_conf.on.get(event)
        if raw is None:
            return err(
                Exception(
                    f"No transition for event {event!r} in state {self._state!r}"
                )
            )

        try:
            transition = _resolve_transition(raw)
        except (ValueError, KeyError, TypeError) as e:
            return err(Exception(f"Transition for event {event!r} is not well formed: {e}"))

        # The arrow must point at a defined state (asked before the guard, as `can` does)
        if transition.target not in self._config.states:
            return err(Exception(f"Target state {transition.target!r} is not defined"))

        # Check guard
        if transition.guard is not None:
            try:
                passed = transition.guard(self._context, payload)
            except Exception as e:
                return err(Exception(f"Guard raised: {e}"))
            if not passed:
                return err(
                    Exception(
                        f"Guard rejected event {event!r} in state {self._state!r}"
                    )
                )

        from_state = self._state
        to_state = transition.target
        target_conf = self._config.states[to_state]

        # A move happens whole or not at all. If leaving, the action or entering fails, the
        # machine is put back as it was, context included, and the failure comes back as an
        # error. The context dict itself is kept, so a reference a caller holds stays valid.
        # What an effect already did to the outside world cannot be undone.
        before = copy.deepcopy(self._context)
        try:
            if state_conf.exit is not None:      # 1. leave
                state_conf.exit(self._context)
            if transition.action is not None:    # 2. the arrow's action
                transition.action(self._context, payload)
            self._state = to_state               # 3. the state changes
            if target_conf.entry is not None:    # 4. enter
                target_conf.entry(self._context)
        except Exception as e:
            self._state = from_state
            self._context.clear()
            self._context.update(before)
            return err(e)

        # 5. Emit transition
        self._emitter.emit(
            'transition',
            {'from': from_state, 'to': to_state, 'event': event},
        )

        return ok(self._state)

    def state(self) -> str:
        """Return the current state name."""
        return self._state

    def context(self) -> Context:
        """Return the current context (mutable reference)."""
        return self._context

    def matches(self, state: str) -> bool:
        """True if the machine is in the given state."""
        return self._state == state

    def can(self, event: str, payload: Any = None) -> bool:
        """
        True if the given event can be sent from the current state
        (transition exists AND guard passes).
        """
        state_conf = self._config.states.get(self._state)
        if state_conf is None:
            return False
        raw = state_conf.on.get(event)
        if raw is None:
            return False
        # The same questions send asks, so the two never disagree.
        try:
            transition = _resolve_transition(raw)
        except (ValueError, KeyError, TypeError):
            return False
        if transition.target not in self._config.states:
            return False
        if transition.guard is not None:
            try:
                return bool(transition.guard(self._context, payload))
            except Exception:
                return False
        return True

    def on(self, event: str, handler: Callable[[Any], None]) -> UnsubscribeFn:
        """
        Listen to machine events (e.g. 'transition').

        Returns an unsubscribe callable.
        """
        return self._emitter.on(event, handler)

    def reset(self) -> None:
        """Reset to initial state and context."""
        self._state = self._initial_state
        self._context = copy.deepcopy(self._initial_context)

    def to_json(self) -> Dict[str, Any]:
        """Serialise current state and context to a plain dict."""
        return {'state': self._state, 'context': copy.deepcopy(self._context)}

    # Alias for spec compatibility
    toJSON = to_json


# ─── Factory ──────────────────────────────────────────────────────────────────

def state_machine(
    initial: str,
    states: Dict[str, Any],
    context: Optional[Context] = None,
    saved: Optional[Dict[str, Any]] = None,
) -> Machine:
    """
    Create a state machine.

    Args:
        initial: The initial state name.
        states:  Dict of state name -> config dict or StateConfig.
                 Each config dict may have:
                   on: {event: target_or_descriptor}
                   entry: callable(context)
                   exit:  callable(context)
        context: Optional mutable context dict.

    Example::

        m = state_machine(
            initial='red',
            states={
                'red':    {'on': {'NEXT': 'green'}},
                'green':  {'on': {'NEXT': 'yellow'}},
                'yellow': {'on': {'NEXT': 'red'}},
            },
        )
        result = m.send('NEXT')   # Ok('green')
        m.state()                  # 'green'
    """
    config = MachineConfig(initial=initial, states=states, context=context)
    return Machine(config, saved)


__all__ = [
    'state_machine',
    'Machine',
    'MachineConfig',
    'StateConfig',
    'TransitionDescriptor',
]
