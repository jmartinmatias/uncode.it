"""
Test suite for state-machine primitive — Level 3
"""

import sys
import os
import importlib.util
import pytest

# Load __init__.py by file path to avoid naming conflicts (directory has a dash)
_HERE = os.path.dirname(os.path.abspath(__file__))
_INIT_PATH = os.path.join(_HERE, '__init__.py')
_SPEC = importlib.util.spec_from_file_location('state_machine_l3', _INIT_PATH)
_sm_mod = importlib.util.module_from_spec(_SPEC)
sys.modules['state_machine_l3'] = _sm_mod
_SPEC.loader.exec_module(_sm_mod)

state_machine = _sm_mod.state_machine
Ok = _sm_mod.Ok
Err = _sm_mod.Err


# ─── Helpers ──────────────────────────────────────────────────────────────────

def is_ok(result) -> bool:
    return isinstance(result, Ok)


def is_err(result) -> bool:
    return isinstance(result, Err)


# ─── Fixture machines ─────────────────────────────────────────────────────────

def make_traffic_light():
    return state_machine(
        initial='red',
        states={
            'red':    {'on': {'NEXT': 'green'}},
            'green':  {'on': {'NEXT': 'yellow'}},
            'yellow': {'on': {'NEXT': 'red'}},
        },
    )


def make_counter():
    def increment(ctx, payload):
        ctx['count'] += 1

    def decrement(ctx, payload):
        ctx['count'] -= 1

    def reset_count(ctx, payload):
        ctx['count'] = 0

    return state_machine(
        initial='idle',
        context={'count': 0},
        states={
            'idle': {'on': {'START': 'active'}},
            'active': {
                'on': {
                    'INCREMENT': {'target': 'active', 'action': increment},
                    'DECREMENT': {'target': 'active', 'action': decrement},
                    'RESET':     {'target': 'active', 'action': reset_count},
                    'STOP':      'idle',
                },
            },
        },
    )


# ─── Basic transition ─────────────────────────────────────────────────────────

class TestBasicTransition:
    def test_send_moves_to_new_state(self):
        m = make_traffic_light()
        result = m.send('NEXT')
        assert is_ok(result)
        assert m.state() == 'green'

    def test_state_returns_current_state(self):
        m = make_traffic_light()
        assert m.state() == 'red'

    def test_multiple_transitions_sequential(self):
        m = make_traffic_light()
        m.send('NEXT')  # green
        m.send('NEXT')  # yellow
        m.send('NEXT')  # red
        assert m.state() == 'red'

    def test_send_returns_ok_with_new_state_name(self):
        m = make_traffic_light()
        result = m.send('NEXT')
        assert is_ok(result)
        assert result.value == 'green'


# ─── Invalid event ────────────────────────────────────────────────────────────

class TestInvalidEvent:
    def test_invalid_event_returns_err(self):
        m = make_traffic_light()
        result = m.send('UNKNOWN_EVENT')
        assert is_err(result)
        assert isinstance(result.error, Exception)

    def test_invalid_event_does_not_change_state(self):
        m = make_traffic_light()
        m.send('INVALID')
        assert m.state() == 'red'


# ─── Guard ───────────────────────────────────────────────────────────────────

class TestGuard:
    def test_guard_false_blocks_transition(self):
        m = state_machine(
            initial='locked',
            context={'pin_correct': False},
            states={
                'locked': {
                    'on': {
                        'UNLOCK': {
                            'target': 'unlocked',
                            'guard': lambda ctx, p: ctx['pin_correct'],
                        },
                    },
                },
                'unlocked': {},
            },
        )
        result = m.send('UNLOCK')
        assert is_err(result)
        assert m.state() == 'locked'

    def test_guard_true_allows_transition(self):
        m = state_machine(
            initial='locked',
            context={'pin_correct': True},
            states={
                'locked': {
                    'on': {
                        'UNLOCK': {
                            'target': 'unlocked',
                            'guard': lambda ctx, p: ctx['pin_correct'],
                        },
                    },
                },
                'unlocked': {},
            },
        )
        result = m.send('UNLOCK')
        assert is_ok(result)
        assert m.state() == 'unlocked'

    def test_guard_receives_payload(self):
        received = []

        def guard(ctx, payload):
            received.append(payload)
            return True

        m = state_machine(
            initial='a',
            states={
                'a': {'on': {'GO': {'target': 'b', 'guard': guard}}},
                'b': {},
            },
        )
        m.send('GO', 'my-payload')
        assert received == ['my-payload']


# ─── Action modifies context ──────────────────────────────────────────────────

class TestAction:
    def test_action_modifies_context(self):
        m = make_counter()
        m.send('START')
        m.send('INCREMENT')
        m.send('INCREMENT')
        assert m.context()['count'] == 2

    def test_action_receives_payload(self):
        captured = []

        def action(ctx, payload):
            captured.append(payload)

        m = state_machine(
            initial='a',
            states={
                'a': {'on': {'GO': {'target': 'b', 'action': action}}},
                'b': {},
            },
        )
        m.send('GO', 'hello payload')
        assert captured == ['hello payload']

    def test_action_can_use_payload_to_set_context(self):
        def set_name(ctx, payload):
            ctx['name'] = payload

        m = state_machine(
            initial='a',
            context={'name': None},
            states={
                'a': {'on': {'SET': {'target': 'b', 'action': set_name}}},
                'b': {},
            },
        )
        m.send('SET', 'Alice')
        assert m.context()['name'] == 'Alice'


# ─── Entry / exit effects ─────────────────────────────────────────────────────

class TestEntryExitEffects:
    def test_exit_fires_when_leaving_state(self):
        fired = []
        m = state_machine(
            initial='a',
            states={
                'a': {'on': {'GO': 'b'}, 'exit': lambda ctx: fired.append('exit-a')},
                'b': {},
            },
        )
        m.send('GO')
        assert 'exit-a' in fired

    def test_entry_fires_when_entering_state(self):
        fired = []
        m = state_machine(
            initial='a',
            states={
                'a': {'on': {'GO': 'b'}},
                'b': {'entry': lambda ctx: fired.append('entry-b')},
            },
        )
        m.send('GO')
        assert 'entry-b' in fired

    def test_exit_fires_before_entry(self):
        order = []
        m = state_machine(
            initial='a',
            states={
                'a': {
                    'on': {'GO': 'b'},
                    'exit': lambda ctx: order.append('exit-a'),
                },
                'b': {
                    'entry': lambda ctx: order.append('entry-b'),
                },
            },
        )
        m.send('GO')
        assert order == ['exit-a', 'entry-b']

    def test_effects_receive_context(self):
        ctx_received = []
        m = state_machine(
            initial='a',
            context={'value': 42},
            states={
                'a': {
                    'on': {'GO': 'b'},
                    'exit': lambda ctx: ctx_received.append(ctx.get('value')),
                },
                'b': {},
            },
        )
        m.send('GO')
        assert ctx_received == [42]


# ─── can() ───────────────────────────────────────────────────────────────────

class TestCanMethod:
    def test_can_returns_true_when_transition_exists(self):
        m = make_traffic_light()
        assert m.can('NEXT') is True

    def test_can_returns_false_for_undefined_event(self):
        m = make_traffic_light()
        assert m.can('JUMP') is False

    def test_can_returns_false_when_guard_fails(self):
        m = state_machine(
            initial='locked',
            context={'pin_correct': False},
            states={
                'locked': {
                    'on': {
                        'UNLOCK': {
                            'target': 'unlocked',
                            'guard': lambda ctx, p: ctx['pin_correct'],
                        },
                    },
                },
                'unlocked': {},
            },
        )
        assert m.can('UNLOCK') is False

    def test_can_returns_true_when_guard_passes(self):
        m = state_machine(
            initial='locked',
            context={'pin_correct': True},
            states={
                'locked': {
                    'on': {
                        'UNLOCK': {
                            'target': 'unlocked',
                            'guard': lambda ctx, p: ctx['pin_correct'],
                        },
                    },
                },
                'unlocked': {},
            },
        )
        assert m.can('UNLOCK') is True


# ─── matches() ───────────────────────────────────────────────────────────────

class TestMatchesMethod:
    def test_matches_current_state(self):
        m = make_traffic_light()
        assert m.matches('red') is True

    def test_matches_false_for_other_state(self):
        m = make_traffic_light()
        assert m.matches('green') is False


# ─── on() / event listener ───────────────────────────────────────────────────

class TestEventListener:
    def test_listener_notified_on_transition(self):
        events = []
        m = make_traffic_light()
        m.on('transition', lambda data: events.append(data))
        m.send('NEXT')
        assert len(events) == 1
        assert events[0]['from'] == 'red'
        assert events[0]['to'] == 'green'

    def test_listener_includes_event_name(self):
        events = []
        m = make_traffic_light()
        m.on('transition', lambda data: events.append(data))
        m.send('NEXT')
        assert events[0]['event'] == 'NEXT'

    def test_unsubscribe_stops_notifications(self):
        events = []
        m = make_traffic_light()
        unsub = m.on('transition', lambda data: events.append(data))
        m.send('NEXT')
        unsub()
        m.send('NEXT')
        assert len(events) == 1

    def test_multiple_listeners(self):
        calls_a = []
        calls_b = []
        m = make_traffic_light()
        m.on('transition', lambda d: calls_a.append(d))
        m.on('transition', lambda d: calls_b.append(d))
        m.send('NEXT')
        assert len(calls_a) == 1
        assert len(calls_b) == 1


# ─── reset() ─────────────────────────────────────────────────────────────────

class TestReset:
    def test_reset_returns_to_initial_state(self):
        m = make_traffic_light()
        m.send('NEXT')
        m.send('NEXT')
        m.reset()
        assert m.state() == 'red'

    def test_reset_restores_initial_context(self):
        m = make_counter()
        m.send('START')
        m.send('INCREMENT')
        m.send('INCREMENT')
        m.reset()
        assert m.context()['count'] == 0

    def test_machine_works_normally_after_reset(self):
        m = make_traffic_light()
        m.send('NEXT')
        m.reset()
        result = m.send('NEXT')
        assert is_ok(result)
        assert m.state() == 'green'


# ─── toJSON() ────────────────────────────────────────────────────────────────

class TestToJSON:
    def test_to_json_returns_state_and_context(self):
        m = make_counter()
        m.send('START')
        m.send('INCREMENT')
        j = m.to_json()
        assert j['state'] == 'active'
        assert j['context']['count'] == 1

    def test_to_json_is_a_snapshot_copy(self):
        m = make_counter()
        m.send('START')
        j = m.to_json()
        m.send('INCREMENT')
        # The snapshot should not be affected by subsequent mutations
        assert j['context']['count'] == 0


# ─── Determinism ─────────────────────────────────────────────────────────────

class TestDeterminism:
    def test_same_inputs_produce_same_state(self):
        def run():
            m = make_traffic_light()
            m.send('NEXT')
            m.send('NEXT')
            return m.state()

        assert run() == run()


class TestProvedRules:
    """Rules proved in Lean (state-machine section of proofs/lean/Uncode/Level3.lean), about a
    model. These tests hold this code to them; they do not prove the code."""

    @staticmethod
    def door(saved=None):
        def arm(c, p):
            c['ready'] = True

        def act(c, p):
            c['n'] += 1
            c['log'].append('action')

        return state_machine(
            initial='closed',
            context={'n': 0, 'ready': False, 'log': []},
            states={
                'closed': {'exit': lambda c: c['log'].append('exit closed'), 'on': {
                    'OPEN': {'target': 'open', 'guard': lambda c, p: c['ready'], 'action': act},
                    'ARM': {'target': 'closed', 'action': arm},
                    'LOST': 'nowhere', 'BROKEN': 42}},
                'open': {'entry': lambda c: c['log'].append('enter open'), 'on': {'CLOSE': 'closed'}},
                'sealed': {},
            },
            saved=saved,
        )

    def test_can_and_send_never_disagree(self):
        for prep in ([], ['ARM'], ['ARM', 'OPEN']):
            for e in ['OPEN', 'ARM', 'LOST', 'BROKEN', 'CLOSE', 'nope']:
                m = self.door()
                for p in prep:
                    m.send(p)
                assert m.can(e) == isinstance(m.send(e), Ok), (prep, e)

    def test_a_refused_event_changes_nothing(self):
        for e in ['OPEN', 'LOST', 'BROKEN', 'nope']:
            m = self.door()
            before = m.to_json()
            assert isinstance(m.send(e), Err) and m.to_json() == before

    def test_the_machine_never_leaves_the_defined_states(self):
        m = self.door()
        for e in ['LOST', 'ARM', 'OPEN', 'BROKEN', 'CLOSE', 'OPEN', 'LOST']:
            m.send(e)
            assert m.state() in ('closed', 'open', 'sealed')

    def test_leave_then_action_then_enter(self):
        m = self.door()
        m.send('ARM')
        m.send('OPEN')
        assert m.context()['log'] == ['exit closed', 'exit closed', 'action', 'enter open'] and m.context()['n'] == 1

    def test_a_state_with_no_way_out_is_final(self):
        m = self.door(saved={'state': 'sealed'})
        before = m.to_json()
        for e in ['OPEN', 'ARM', 'CLOSE', 'LOST']:
            m.send(e)
        assert m.to_json() == before

    def test_one_notice_per_accepted_event(self):
        m, notices = self.door(), []
        m.on('transition', notices.append)
        sent = ['OPEN', 'ARM', 'LOST', 'OPEN', 'OPEN', 'CLOSE', 'nope']
        accepted = [e for e in sent if isinstance(m.send(e), Ok)]
        assert [n['event'] for n in notices] == accepted
        assert [(n['from'], n['to']) for n in notices] == [('closed', 'closed'), ('closed', 'open'), ('open', 'closed')]

    def test_saved_and_resumed_ends_where_the_uninterrupted_one_does(self):
        events = ['ARM', 'OPEN', 'CLOSE', 'ARM', 'OPEN']
        whole = self.door()
        for e in events:
            whole.send(e)
        first = self.door()
        for e in events[:2]:
            first.send(e)
        resumed = self.door(saved=first.to_json())
        for e in events[2:]:
            resumed.send(e)
        assert resumed.to_json() == whole.to_json()
        with pytest.raises(ValueError):
            self.door(saved={'state': 'nowhere'})

    # machine_whole_move_or_none, machine_a_failed_effect_changes_nothing
    def test_a_move_happens_whole_or_not_at_all(self):
        def boom(c, p):
            raise RuntimeError('boom')

        def no_entry(c):
            raise RuntimeError('no entry')

        m = state_machine(
            initial='a', context={'n': 0},
            states={'a': {'exit': lambda c: c.update(n=99), 'on': {'GO': {'target': 'b', 'action': boom}, 'IN': 'c'}},
                    'b': {}, 'c': {'entry': no_entry}})
        seen = []
        m.on('transition', seen.append)
        held = m.context()
        assert isinstance(m.send('GO'), Err) and isinstance(m.send('IN'), Err)
        assert m.state() == 'a' and m.context() == {'n': 0} and seen == []
        assert held is m.context()            # the context a caller holds is still the machine's
