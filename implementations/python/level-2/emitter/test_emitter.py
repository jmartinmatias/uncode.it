"""
Test suite for emitter primitive - Event Emission Patterns
"""

import pytest
import asyncio
from unittest.mock import Mock
from emitter import (
    Emitter, TypedEmitter, AsyncEmitter,
    emitter, on, emit, once
)

class TestBasicEmitterFunctionality:
    """Test basic event emitter operations."""
    
    def test_should_create_emitter_instance(self):
        evt = emitter()
        assert isinstance(evt, Emitter)
    
    def test_should_register_and_emit_single_listener(self):
        evt = emitter()
        handler = Mock()
        
        on(evt, 'test', handler)
        emit(evt, 'test', 'data')
        
        handler.assert_called_once_with('data')
    
    def test_should_handle_emit_without_data(self):
        evt = emitter()
        handler = Mock()
        
        on(evt, 'test', handler)
        emit(evt, 'test')
        
        handler.assert_called_once_with()
    
    def test_should_handle_emit_with_no_listeners(self):
        evt = emitter()
        # Should not raise error
        emit(evt, 'nonexistent', 'data')
    
    def test_should_return_unsubscribe_function(self):
        evt = emitter()
        handler = Mock()
        
        unsubscribe = on(evt, 'test', handler)
        assert callable(unsubscribe)
        
        emit(evt, 'test', 'data')
        handler.assert_called_once_with('data')
        
        # Unsubscribe and verify handler is no longer called
        handler.reset_mock()
        unsubscribe()
        
        emit(evt, 'test', 'data')
        handler.assert_not_called()

class TestMultipleListeners:
    """Test emitter with multiple listeners."""
    
    def test_should_call_multiple_listeners_for_same_event(self):
        evt = emitter()
        handler1 = Mock()
        handler2 = Mock()
        handler3 = Mock()
        
        on(evt, 'test', handler1)
        on(evt, 'test', handler2) 
        on(evt, 'test', handler3)
        
        emit(evt, 'test', 'data')
        
        handler1.assert_called_once_with('data')
        handler2.assert_called_once_with('data')
        handler3.assert_called_once_with('data')
    
    def test_should_handle_different_events_separately(self):
        evt = emitter()
        handler1 = Mock()
        handler2 = Mock()
        
        on(evt, 'event1', handler1)
        on(evt, 'event2', handler2)
        
        emit(evt, 'event1', 'data1')
        emit(evt, 'event2', 'data2')
        
        handler1.assert_called_once_with('data1')
        handler2.assert_called_once_with('data2')
    
    def test_should_handle_partial_unsubscription(self):
        evt = emitter()
        handler1 = Mock()
        handler2 = Mock()
        
        unsub1 = on(evt, 'test', handler1)
        on(evt, 'test', handler2)
        
        # Unsubscribe first handler
        unsub1()
        
        emit(evt, 'test', 'data')
        
        handler1.assert_not_called()
        handler2.assert_called_once_with('data')

class TestOnceListeners:
    """Test one-time event listeners."""
    
    def test_should_call_once_listener_only_once(self):
        evt = emitter()
        handler = Mock()
        
        once(evt, 'test', handler)
        
        emit(evt, 'test', 'data1')
        emit(evt, 'test', 'data2')
        
        # Should only be called once
        handler.assert_called_once_with('data1')
    
    def test_should_auto_unsubscribe_once_listeners(self):
        evt = emitter()
        handler = Mock()
        
        once(evt, 'test', handler)
        
        # Verify listener is registered
        assert evt.listener_count('test') == 1
        
        emit(evt, 'test', 'data')
        
        # Verify listener is automatically removed
        assert evt.listener_count('test') == 0
    
    def test_should_mix_once_and_persistent_listeners(self):
        evt = emitter()
        once_handler = Mock()
        persistent_handler = Mock()
        
        once(evt, 'test', once_handler)
        on(evt, 'test', persistent_handler)
        
        emit(evt, 'test', 'data1')
        emit(evt, 'test', 'data2')
        
        # Once handler called once
        once_handler.assert_called_once_with('data1')
        
        # Persistent handler called twice
        assert persistent_handler.call_count == 2
    
    def test_should_allow_manual_unsubscribe_of_once_listeners(self):
        evt = emitter()
        handler = Mock()
        
        unsubscribe = once(evt, 'test', handler)
        unsubscribe()  # Manual unsubscribe before emission
        
        emit(evt, 'test', 'data')
        
        handler.assert_not_called()

class TestEmitterMethods:
    """Test emitter instance methods."""
    
    def test_should_register_listeners_via_instance_methods(self):
        evt = Emitter()
        handler = Mock()
        
        evt.on('test', handler)
        evt.emit('test', 'data')
        
        handler.assert_called_once_with('data')
    
    def test_should_handle_once_via_instance_methods(self):
        evt = Emitter()
        handler = Mock()
        
        evt.once('test', handler)
        evt.emit('test', 'data1')
        evt.emit('test', 'data2')
        
        handler.assert_called_once_with('data1')
    
    def test_should_remove_specific_listeners(self):
        evt = Emitter()
        handler1 = Mock()
        handler2 = Mock()
        
        evt.on('test', handler1)
        evt.on('test', handler2)
        
        evt.off('test', handler1)
        evt.emit('test', 'data')
        
        handler1.assert_not_called()
        handler2.assert_called_once_with('data')
    
    def test_should_remove_all_listeners_for_event(self):
        evt = Emitter()
        handler1 = Mock()
        handler2 = Mock()
        
        evt.on('test', handler1)
        evt.on('test', handler2)
        
        evt.off('test')  # Remove all
        evt.emit('test', 'data')
        
        handler1.assert_not_called()
        handler2.assert_not_called()
    
    def test_should_list_events_with_listeners(self):
        evt = Emitter()
        
        evt.on('event1', Mock())
        evt.on('event2', Mock())
        
        events = evt.list_events()
        assert 'event1' in events
        assert 'event2' in events
        assert len(events) == 2
    
    def test_should_count_listeners(self):
        evt = Emitter()
        
        assert evt.listener_count('test') == 0
        
        evt.on('test', Mock())
        assert evt.listener_count('test') == 1
        
        evt.on('test', Mock())
        assert evt.listener_count('test') == 2
        
        evt.once('test', Mock())
        assert evt.listener_count('test') == 3
    
    def test_should_remove_all_listeners(self):
        evt = Emitter()
        
        evt.on('event1', Mock())
        evt.on('event2', Mock())
        
        assert len(evt.list_events()) == 2
        
        evt.remove_all_listeners()
        
        assert len(evt.list_events()) == 0

class TestWildcardListeners:
    """Test wildcard event listeners."""
    
    def test_should_receive_all_events_via_on_any(self):
        evt = Emitter()
        wildcard_handler = Mock()
        
        evt.on_any(wildcard_handler)
        
        evt.emit('event1', 'data1')
        evt.emit('event2', 'data2')
        
        assert wildcard_handler.call_count == 2
        wildcard_handler.assert_any_call({'event': 'event1', 'data': 'data1'})
        wildcard_handler.assert_any_call({'event': 'event2', 'data': 'data2'})
    
    def test_should_unsubscribe_wildcard_listeners(self):
        evt = Emitter()
        handler = Mock()
        
        unsubscribe = evt.on_any(handler)
        evt.emit('test', 'data1')
        
        unsubscribe()
        evt.emit('test', 'data2')
        
        handler.assert_called_once()

class TestErrorHandling:
    """Test error handling in event listeners."""
    
    def test_should_continue_on_handler_exception(self):
        evt = Emitter()
        
        def failing_handler(data):
            raise ValueError("Handler failed")
        
        def working_handler(data):
            working_handler.called = True
        
        working_handler.called = False
        
        evt.on('test', failing_handler)
        evt.on('test', working_handler)
        
        # Should not raise exception
        evt.emit('test', 'data')
        
        # Working handler should still be called
        assert working_handler.called
    
    def test_should_handle_once_listener_exceptions(self):
        evt = Emitter()
        
        def failing_once_handler(data):
            raise RuntimeError("Once handler failed")
        
        evt.once('test', failing_once_handler)
        
        # Should not raise exception and should auto-unsubscribe
        evt.emit('test', 'data')
        
        assert evt.listener_count('test') == 0

class TestTypedEmitter:
    """Test typed emitter functionality."""
    
    def test_should_enforce_event_data_types(self):
        event_types = {
            'user:login': str,
            'user:data': dict
        }
        
        evt = TypedEmitter(event_types)
        handler = Mock()
        
        evt.on('user:login', handler)
        
        # Valid type should work
        evt.emit('user:login', 'username')
        handler.assert_called_once_with('username')
        
        # Invalid type should raise error
        with pytest.raises(TypeError):
            evt.emit('user:login', 123)
    
    def test_should_allow_untyped_events(self):
        evt = TypedEmitter({'typed_event': str})
        handler = Mock()
        
        evt.on('untyped_event', handler)
        
        # Should work with any type for untyped events
        evt.emit('untyped_event', 123)
        evt.emit('untyped_event', 'string')
        evt.emit('untyped_event', {'dict': 'data'})
        
        assert handler.call_count == 3

    def test_with_no_data_a_listener_is_called_as_emitter_calls_it(self):
        """With no argument; it was given None until 25 Dec 2026 (BUGS.md row 773)."""
        told = []
        for evt in (Emitter(), TypedEmitter(), TypedEmitter({'ready': str})):
            evt.on('ready', lambda *args: told.append(args))
            evt.on_any(lambda what: told.append(what))
            evt.emit('ready')
            emit(evt, 'ready')
            evt.emit('ready', None)  # a None that is given is passed on
        assert told == 3 * (2 * [(), {'event': 'ready', 'data': None}] + [(None,), {'event': 'ready', 'data': None}])

class TestAsyncEmitter:
    """Test async emitter functionality."""
    
    @pytest.mark.asyncio
    async def test_should_handle_async_handlers(self):
        evt = AsyncEmitter()
        
        async def async_handler(data):
            async_handler.called = True
            async_handler.data = data
        
        async_handler.called = False
        async_handler.data = None
        
        evt.on('test', async_handler)
        await evt.emit_async('test', 'async_data')
        
        assert async_handler.called
        assert async_handler.data == 'async_data'
    
    @pytest.mark.asyncio
    async def test_should_mix_sync_and_async_handlers(self):
        evt = AsyncEmitter()
        
        def sync_handler(data):
            sync_handler.called = True
        
        async def async_handler(data):
            async_handler.called = True
        
        sync_handler.called = False
        async_handler.called = False
        
        evt.on('test', sync_handler)
        evt.on('test', async_handler)
        
        await evt.emit_async('test', 'data')
        
        assert sync_handler.called
        assert async_handler.called

class TestComplexScenarios:
    """Test complex real-world scenarios."""
    
    def test_user_authentication_flow(self):
        """Test simulating user authentication events."""
        auth_emitter = Emitter()
        
        login_attempts = []
        successful_logins = []
        failed_logins = []
        
        def track_attempt(data):
            login_attempts.append(data)
        
        def track_success(data):
            successful_logins.append(data)
        
        def track_failure(data):
            failed_logins.append(data)
        
        auth_emitter.on('auth:attempt', track_attempt)
        auth_emitter.on('auth:success', track_success)
        auth_emitter.on('auth:failure', track_failure)
        
        # Simulate authentication flow
        auth_emitter.emit('auth:attempt', {'user': 'alice', 'timestamp': '2023-01-01'})
        auth_emitter.emit('auth:success', {'user': 'alice', 'timestamp': '2023-01-01'})
        
        auth_emitter.emit('auth:attempt', {'user': 'bob', 'timestamp': '2023-01-02'})
        auth_emitter.emit('auth:failure', {'user': 'bob', 'reason': 'invalid_password'})
        
        assert len(login_attempts) == 2
        assert len(successful_logins) == 1
        assert len(failed_logins) == 1
        
        assert successful_logins[0]['user'] == 'alice'
        assert failed_logins[0]['user'] == 'bob'
    
    def test_data_processing_pipeline(self):
        """Test simulating data processing pipeline with events."""
        pipeline = Emitter()
        
        processed_data = []
        error_count = 0
        
        def process_stage1(data):
            # Transform data
            transformed = f"stage1:{data}"
            pipeline.emit('stage1:complete', transformed)
        
        def process_stage2(data):
            # Further processing
            if 'error' in data:
                pipeline.emit('processing:error', data)
            else:
                final = f"stage2:{data}"
                pipeline.emit('processing:complete', final)
        
        def handle_completion(data):
            processed_data.append(data)
        
        def handle_error(data):
            nonlocal error_count
            error_count += 1
        
        # Wire up pipeline
        pipeline.on('data:input', process_stage1)
        pipeline.on('stage1:complete', process_stage2)
        pipeline.on('processing:complete', handle_completion)
        pipeline.on('processing:error', handle_error)
        
        # Process data
        pipeline.emit('data:input', 'test_data')
        pipeline.emit('data:input', 'error_data')
        
        assert len(processed_data) == 1
        assert processed_data[0] == 'stage2:stage1:test_data'
        assert error_count == 1
    
    def test_publish_subscribe_pattern(self):
        """Test implementing publish-subscribe pattern."""
        pubsub = Emitter()
        
        # Subscribers
        subscriber_a_messages = []
        subscriber_b_messages = []
        
        def subscriber_a(message):
            subscriber_a_messages.append(f"A:{message}")
        
        def subscriber_b(message):
            subscriber_b_messages.append(f"B:{message}")
        
        # Subscribe to topics
        pubsub.on('topic1', subscriber_a)
        pubsub.on('topic2', subscriber_a)
        pubsub.on('topic1', subscriber_b)
        
        # Publish messages
        pubsub.emit('topic1', 'message1')
        pubsub.emit('topic2', 'message2')
        pubsub.emit('topic1', 'message3')
        
        assert len(subscriber_a_messages) == 3
        assert len(subscriber_b_messages) == 2
        
        assert 'A:message1' in subscriber_a_messages
        assert 'A:message2' in subscriber_a_messages
        assert 'A:message3' in subscriber_a_messages
        
        assert 'B:message1' in subscriber_b_messages
        assert 'B:message3' in subscriber_b_messages
    
    def test_event_sourcing_simulation(self):
        """Test simulating event sourcing pattern."""
        event_store = Emitter()
        
        # Event handlers that maintain state
        user_state = {}
        event_log = []
        
        def log_event(event):
            event_log.append(event)
        
        def handle_user_created(event):
            user_id = event['user_id']
            user_state[user_id] = {
                'name': event['name'],
                'email': event['email'],
                'created_at': event['timestamp']
            }
        
        def handle_user_updated(event):
            user_id = event['user_id']
            if user_id in user_state:
                user_state[user_id].update(event['changes'])
        
        def handle_user_deleted(event):
            user_id = event['user_id']
            if user_id in user_state:
                del user_state[user_id]
        
        # Set up event handlers
        event_store.on_any(log_event)
        event_store.on('user:created', handle_user_created)
        event_store.on('user:updated', handle_user_updated)
        event_store.on('user:deleted', handle_user_deleted)
        
        # Emit events
        event_store.emit('user:created', {
            'user_id': '123',
            'name': 'Alice',
            'email': 'alice@example.com',
            'timestamp': '2023-01-01'
        })
        
        event_store.emit('user:updated', {
            'user_id': '123',
            'changes': {'email': 'alice.new@example.com'}
        })
        
        event_store.emit('user:created', {
            'user_id': '456', 
            'name': 'Bob',
            'email': 'bob@example.com',
            'timestamp': '2023-01-02'
        })
        
        event_store.emit('user:deleted', {'user_id': '456'})
        
        # Verify state
        assert len(event_log) == 4
        assert len(user_state) == 1
        assert '123' in user_state
        assert '456' not in user_state
        assert user_state['123']['email'] == 'alice.new@example.com'

class TestPerformanceAndMemory:
    """Test performance characteristics and memory management."""
    
    def test_should_handle_many_listeners(self):
        """Test handling large numbers of listeners."""
        evt = Emitter()
        handlers = []
        
        # Register many listeners
        for i in range(1000):
            handler = Mock()
            handlers.append(handler)
            evt.on('test', handler)
        
        # Emit event
        evt.emit('test', 'data')
        
        # Verify all were called
        for handler in handlers:
            handler.assert_called_once_with('data')
    
    def test_should_clean_up_empty_event_lists(self):
        """Test that empty event lists are cleaned up."""
        evt = Emitter()
        handler = Mock()
        
        unsubscribe = evt.on('test', handler)
        assert 'test' in evt.list_events()
        
        unsubscribe()
        assert 'test' not in evt.list_events()
    
    def test_should_handle_rapid_subscribe_unsubscribe(self):
        """Test rapid subscribe/unsubscribe operations."""
        evt = Emitter()
        
        for i in range(100):
            handler = Mock()
            unsubscribe = evt.on('test', handler)
            
            evt.emit('test', f'data_{i}')
            handler.assert_called_once_with(f'data_{i}')
            
            unsubscribe()
            assert evt.listener_count('test') == 0

class TestEdgeCases:
    """Test edge cases and unusual scenarios."""
    
    def test_should_handle_none_data(self):
        evt = Emitter()
        handler = Mock()
        
        evt.on('test', handler)
        evt.emit('test', None)
        
        handler.assert_called_once_with(None)
    
    def test_should_handle_empty_event_names(self):
        evt = Emitter()
        handler = Mock()
        
        evt.on('', handler)
        evt.emit('', 'data')
        
        handler.assert_called_once_with('data')
    
    def test_should_handle_unsubscribe_during_emit(self):
        """Test unsubscribing during event emission."""
        evt = Emitter()
        
        def self_unsubscribing_handler(data):
            self_unsubscribing_handler.called = True
            # This might happen in real scenarios
        
        self_unsubscribing_handler.called = False
        
        normal_handler = Mock()
        
        evt.on('test', self_unsubscribing_handler)
        evt.on('test', normal_handler)
        
        evt.emit('test', 'data')
        
        assert self_unsubscribing_handler.called
        normal_handler.assert_called_once_with('data')
    
    def test_should_handle_duplicate_unsubscribe_calls(self):
        """Test calling unsubscribe multiple times."""
        evt = Emitter()
        handler = Mock()
        
        unsubscribe = evt.on('test', handler)
        
        # Should not raise error
        unsubscribe()
        unsubscribe()
        unsubscribe()
        
        evt.emit('test', 'data')
        handler.assert_not_called()

class TestProvedRules:
    """Rules proved in Lean (emitter section of proofs/lean/Uncode/Level2.lean), about a model.
    These tests hold this code to them; they do not prove the code."""

    def test_emit_calls_the_listeners_of_that_event_in_order(self):
        from emitter import Emitter
        e, log = Emitter(), []
        e.on('x', lambda d: log.append('a'))
        e.on('y', lambda d: log.append('other'))
        e.on('x', lambda d: log.append('b'))
        e.on('x', lambda d: log.append('c'))
        e.emit('x', 1)
        e.emit('nobody', 1)
        assert log == ['a', 'b', 'c'] and e.listener_count('x') == 3

    def test_once_is_called_once_even_when_it_emits_from_inside(self):
        from emitter import Emitter
        e, calls = Emitter(), []

        def handler(d):
            calls.append(d)
            if len(calls) < 5:
                e.emit('x', d)

        e.once('x', handler)
        e.emit('x', 1)
        e.emit('x', 1)
        assert len(calls) == 1 and e.listener_count('x') == 0

    def test_an_unsubscribed_listener_is_never_called_again(self):
        from emitter import Emitter
        e, log = Emitter(), []
        off = e.on('x', lambda d: log.append('gone'))
        e.on('x', lambda d: log.append('stays'))
        off()
        off()
        e.emit('x', 1)
        e.emit('x', 1)
        assert log == ['stays', 'stays'] and e.listener_count('x') == 1

    def test_unsubscribing_after_off_leaves_no_ghost_event(self):
        from emitter import Emitter
        e = Emitter()
        off = e.on('x', lambda: None)
        e.off('x')
        off()
        assert e.list_events() == []

    def test_a_listener_that_raises_does_not_stop_the_others(self):
        from emitter import Emitter
        e, ran = Emitter(), []

        def bad(d):
            raise ValueError('boom')

        e.on('x', bad)
        e.on('x', lambda d: ran.append(d))
        e.emit('x', 1)
        assert ran == [1]

    def test_after_clear_nobody_is_called_and_emit_only_removes_once_listeners(self):
        from emitter import Emitter
        e, n = Emitter(), []
        e.on('x', lambda d: n.append(1))
        e.once('x', lambda d: n.append(1))
        e.on('y', lambda d: n.append(1))
        e.emit('x', 1)
        assert e.listener_count('x') == 1 and e.listener_count('y') == 1
        e.remove_all_listeners()
        e.emit('x', 1)
        e.emit('y', 1)
        assert len(n) == 2

    @pytest.mark.asyncio
    async def test_async_emit_waits_for_work_handed_back_by_a_plain_function(self):
        from emitter import AsyncEmitter
        a, got = AsyncEmitter(), []

        async def work(d):
            await asyncio.sleep(0)
            got.append(d)

        a.on('x', lambda d: work(d))
        await a.emit_async('x', 7)
        assert got == [7]

    @pytest.mark.asyncio
    async def test_async_once_is_called_once_and_wildcards_are_told(self):
        from emitter import AsyncEmitter
        a, calls, seen = AsyncEmitter(), [], []

        async def handler(d):
            calls.append(d)
            if len(calls) < 4:
                await a.emit_async('y', d)

        a.once('y', handler)
        a.on_any(lambda ev: seen.append(ev['event']))
        await a.emit_async('y', 1)
        assert len(calls) == 1 and seen.count('y') >= 1


class TestRulesWildcard:
    """Rules proved in Lean (emitter_wildcard_*, emitter_nobody_is_called_twice)."""

    def _emitter(self, log):
        from emitter import Emitter
        e = Emitter()
        e.on('a', lambda d: log.append(('a-listener', d)))
        e.on_any(lambda ev: log.append(('any-1', ev['event'])))
        e.on_any(lambda ev: log.append(('any-2', ev['event'])))
        return e

    def test_every_event_reaches_each_wildcard_listener_once_after_the_named(self):
        log = []
        e = self._emitter(log)
        e.emit('a', 1)
        e.emit('b', 2)
        e.emit('*', 3)  # an event that happens to be named "*" is an event like any other
        assert log == [('a-listener', 1), ('any-1', 'a'), ('any-2', 'a'),
                       ('any-1', 'b'), ('any-2', 'b'), ('any-1', '*'), ('any-2', '*')]

    @pytest.mark.asyncio
    async def test_emit_async_tells_the_same_listeners_in_the_same_order(self):
        from emitter import AsyncEmitter
        sync_log, async_log = [], []
        e = self._emitter(sync_log)
        for name in ('a', 'b', '*'):
            e.emit(name, 0)
        a = AsyncEmitter()
        a.on('a', lambda d: async_log.append(('a-listener', d)))
        a.on_any(lambda ev: async_log.append(('any-1', ev['event'])))
        a.on_any(lambda ev: async_log.append(('any-2', ev['event'])))
        for name in ('a', 'b', '*'):
            await a.emit_async(name, 0)
        assert async_log == sync_log and len(async_log) == 7


class TestAsyncListeners:
    """Until 25 Dec 2026 an async listener of a plain ``emit`` never ran, and only a RuntimeWarning at
    the end of the program said so. Every brick with an ``on`` is built on ``emit``."""

    @pytest.mark.asyncio
    async def test_emit_runs_an_async_listener_and_logs_its_error(self, caplog):
        import asyncio
        from emitter import Emitter
        told = []

        async def listen(data):
            await asyncio.sleep(0)
            told.append(data)

        async def broken(data):
            raise OSError('no disk')

        e = Emitter()
        e.on('x', broken)
        e.on('x', listen)
        e.on('x', lambda data: listen(data + 1))
        e.on_any(lambda ev: listen(ev['event']))
        e.emit('x', 1)
        assert told == []  # emit does not wait
        await asyncio.sleep(0.01)
        assert told == [1, 2, 'x']
        assert 'no disk' in caplog.text

    def test_without_an_event_loop_the_others_are_told_and_the_log_says_so(self, caplog):
        from emitter import Emitter
        told = []

        async def listen(data):
            told.append('async')

        e = Emitter()
        e.on('x', listen)
        e.on('x', told.append)
        e.emit('x', 1)
        assert told == [1]
        assert 'no event loop is running' in caplog.text


class TestFoundByTheComparison:
    """Found on 25 Dec 2026 by running the emitter beside its Lean definitions (scripts/emitter_diff.py)."""

    @staticmethod
    def _emit(waits, e, *data):
        if waits:
            asyncio.run(e.emit_async(*data))
        else:
            e.emit(*data)

    @pytest.mark.parametrize('waits', [False, True])
    def test_a_wildcard_listener_added_during_an_emit_is_told_from_the_next_one(self, waits):
        e, log = AsyncEmitter(), []
        e.once('x', lambda d: e.on_any(lambda ev: log.append(ev['data'])))
        self._emit(waits, e, 'x', 1)
        assert log == []
        self._emit(waits, e, 'x', 2)
        assert log == [2]

    @pytest.mark.parametrize('waits', [False, True])
    def test_a_wildcard_listener_removed_during_an_emit_is_still_told_that_once(self, waits):
        e, log = AsyncEmitter(), []
        e.on('x', lambda d: off())
        off = e.on_any(lambda ev: log.append(ev['data']))
        self._emit(waits, e, 'x', 1)
        self._emit(waits, e, 'x', 2)
        assert log == [1]

    def test_off_finds_a_method(self):
        class Person:
            heard = 0

            def listen(self, d):
                self.heard += 1

        e, ann, bob = Emitter(), Person(), Person()
        for person in (ann, bob):
            e.on('x', person.listen)
            e.once('x', person.listen)
        e.off('x', ann.listen)
        e.emit('x', 1)
        assert (ann.heard, bob.heard) == (0, 2) and e.listener_count('x') == 1

    @pytest.mark.parametrize('waits', [False, True])
    def test_a_wildcard_listener_is_told_none_when_there_is_no_data(self, waits):
        e, log = AsyncEmitter(), []
        e.on_any(log.append)
        self._emit(waits, e, 'x')
        self._emit(waits, e, 'x', None)
        assert log == [{'event': 'x', 'data': None}] * 2

    @pytest.mark.parametrize('waits', [False, True])
    def test_none_is_data_and_no_data_is_no_argument(self, waits):
        e, log = AsyncEmitter(), []
        e.on('x', lambda *args: log.append(args))
        self._emit(waits, e, 'x', None)
        self._emit(waits, e, 'x')
        assert log == [(None,), ()]
