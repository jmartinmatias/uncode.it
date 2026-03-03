"""
Test suite for queue primitive — Level 3
"""

import pytest
import asyncio
from queue import queue, Queue, QueueOptions


class TestPushConsume:
    """Basic push/consume behavior."""

    @pytest.mark.asyncio
    async def test_push_consume_basic(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        received = []
        q.consume(lambda msg: received.append(msg))
        q.push('hello')
        await asyncio.sleep(0.02)
        assert received == ['hello']

    @pytest.mark.asyncio
    async def test_fifo_order(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        received = []
        q.consume(lambda msg: received.append(msg))
        q.push(1)
        q.push(2)
        q.push(3)
        await asyncio.sleep(0.05)
        assert received == [1, 2, 3]

    @pytest.mark.asyncio
    async def test_push_batch(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        received = []
        q.consume(lambda msg: received.append(msg))
        q.push_batch([10, 20, 30])
        await asyncio.sleep(0.05)
        assert received == [10, 20, 30]

    @pytest.mark.asyncio
    async def test_async_consumer(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        received = []

        async def async_handler(msg):
            await asyncio.sleep(0)
            received.append(msg)

        q.consume(async_handler)
        q.push('async')
        await asyncio.sleep(0.05)
        assert received == ['async']


class TestRetry:
    """Retry behavior."""

    @pytest.mark.asyncio
    async def test_retry_on_handler_failure(self):
        q = queue(QueueOptions(max_retries=2, retry_delay_ms=0))
        attempts = []
        retry_events = []

        q.on('retry', lambda d: retry_events.append(d))

        def flaky(msg):
            attempts.append(1)
            if len(attempts) < 3:
                raise RuntimeError('not yet')

        q.consume(flaky)
        q.push('x')
        await asyncio.sleep(0.05)
        assert len(attempts) == 3
        assert len(retry_events) == 2

    @pytest.mark.asyncio
    async def test_dead_letter_after_max_retries(self):
        q = queue(QueueOptions(max_retries=2, retry_delay_ms=0))
        dead_events = []

        q.on('dead-letter', lambda msg: dead_events.append(msg))
        q.consume(lambda _: (_ for _ in ()).throw(RuntimeError('always fail')))

        def always_fail(msg):
            raise RuntimeError('always fail')

        q2 = queue(QueueOptions(max_retries=2, retry_delay_ms=0))
        dead_events2 = []
        q2.on('dead-letter', lambda msg: dead_events2.append(msg))
        q2.consume(always_fail)
        q2.push('dead-msg')
        await asyncio.sleep(0.05)

        dl = q2.dead_letter()
        assert dl == ['dead-msg']
        assert dead_events2 == ['dead-msg']


class TestPauseResume:
    """Pause/resume behavior."""

    @pytest.mark.asyncio
    async def test_pause_stops_consumption(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        received = []
        q.consume(lambda msg: received.append(msg))
        q.push(1)
        await asyncio.sleep(0.01)

        q.pause()
        q.push(2)
        await asyncio.sleep(0.02)
        after_pause = len(received)

        q.resume()
        await asyncio.sleep(0.02)

        assert after_pause == 1
        assert len(received) == 2

    @pytest.mark.asyncio
    async def test_messages_queued_while_paused(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        received = []
        q.consume(lambda msg: received.append(msg))

        q.pause()
        q.push(1)
        q.push(2)
        await asyncio.sleep(0.02)
        assert len(received) == 0

        q.resume()
        await asyncio.sleep(0.02)
        assert received == [1, 2]


class TestDrain:
    """Drain behavior."""

    @pytest.mark.asyncio
    async def test_drain_resolves_when_empty(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        received = []
        q.consume(lambda msg: received.append(msg))
        q.push(1)
        q.push(2)
        q.push(3)

        await q.drain()
        assert len(received) == 3

    @pytest.mark.asyncio
    async def test_drain_immediate_if_empty(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        # Should resolve immediately
        await asyncio.wait_for(q.drain(), timeout=0.1)


class TestMultipleConsumers:
    """Multiple consumer round-robin behavior."""

    @pytest.mark.asyncio
    async def test_round_robin_distribution(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        c1 = []
        c2 = []

        q.consume(lambda msg: c1.append(msg))
        q.consume(lambda msg: c2.append(msg))

        for i in range(1, 5):
            q.push(i)

        await asyncio.sleep(0.05)

        assert len(c1) == 2
        assert len(c2) == 2
        assert sorted(c1 + c2) == [1, 2, 3, 4]

    @pytest.mark.asyncio
    async def test_unsubscribe_consumer(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        received = []
        unsub = q.consume(lambda msg: received.append(msg))
        unsub()
        q.push('x')
        await asyncio.sleep(0.02)
        assert received == []


class TestMaxSize:
    """maxSize behavior."""

    def test_max_size_rejects_when_full(self):
        q = queue(QueueOptions(max_size=2, retry_delay_ms=0))
        # No consumer, queue won't drain
        q.push(1)
        q.push(2)
        with pytest.raises(OverflowError):
            q.push(3)


class TestPeekSizeClear:
    """peek / size / clear behavior."""

    def test_peek(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        assert q.peek() is None
        q.push('a')
        q.push('b')
        assert q.peek() == 'a'

    def test_size(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        assert q.size() == 0
        q.push(1)
        q.push(2)
        assert q.size() == 2

    def test_clear(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        q.push(1)
        q.push(2)
        q.clear()
        assert q.size() == 0


class TestEvents:
    """Queue events."""

    def test_push_event_fires(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        pushed = []
        q.on('push', lambda msg: pushed.append(msg))
        q.push('x')
        q.push('y')
        assert pushed == ['x', 'y']

    @pytest.mark.asyncio
    async def test_consume_event_fires(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        consumed = []
        q.on('consume', lambda msg: consumed.append(msg))
        q.consume(lambda _: None)
        q.push('z')
        await asyncio.sleep(0.02)
        assert consumed == ['z']

    @pytest.mark.asyncio
    async def test_drain_event_fires(self):
        q = queue(QueueOptions(retry_delay_ms=0))
        drained = []
        q.on('drain', lambda _: drained.append(True))
        q.consume(lambda _: None)
        q.push(1)
        await asyncio.sleep(0.02)
        assert drained == [True]
