"""
Test suite for queue primitive — Level 3
"""

import pytest
import asyncio
import threading
import time
from queue import queue, QueueOptions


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


class TestProvedRules:
    """Rules proved in Lean (proofs/lean/Uncode/Level3.lean, queue).

    The rules are proved on a model; these tests check this code against them.
    """

    @pytest.mark.asyncio
    async def test_every_message_ends_in_one_place_and_attempts_stay_in_bounds(self):
        # queue_every_message_ends_in_one_place, queue_attempts_per_message,
        # queue_dead_letter_was_tried_every_time, queue_first_success_is_one_attempt
        max_retries = 2
        q = queue(QueueOptions(max_retries=max_retries, retry_delay_ms=0))
        tries = {}
        consumed = []
        q.on('consume', lambda m: consumed.append(m))

        def handler(m):
            tries[m] = tries.get(m, 0) + 1
            if tries[m] < m:
                raise RuntimeError('not yet')

        q.consume(handler)
        q.push_batch([1, 2, 3, 4, 5])
        await asyncio.wait_for(q.drain(), 5)
        dead = q.dead_letter()
        assert sorted(consumed + dead) == [1, 2, 3, 4, 5]
        assert consumed == [1, 2, 3] and dead == [4, 5]
        assert all(1 <= tries[m] <= max_retries + 1 for m in tries)
        assert all(tries[m] == max_retries + 1 for m in dead)
        assert tries[1] == 1

    @pytest.mark.asyncio
    async def test_when_nothing_fails_all_consumed_once_in_order(self):
        # queue_keeps_the_order, queue_nothing_fails
        q = queue(QueueOptions(retry_delay_ms=0))
        got = []
        q.consume(lambda m: got.append(m))
        sent = list(range(50))
        q.push_batch(sent)
        await asyncio.wait_for(q.drain(), 5)
        assert got == sent and q.dead_letter() == []

    @pytest.mark.asyncio
    async def test_a_retried_message_keeps_its_place(self):
        q = queue(QueueOptions(max_retries=3, retry_delay_ms=5))
        got = []
        failed = []
        q.on('consume', lambda m: got.append(m))

        def handler(m):
            if m == 1 and not failed:
                failed.append(True)
                raise RuntimeError('once')

        q.consume(handler)
        q.push_batch([1, 2, 3])
        await asyncio.wait_for(q.drain(), 5)
        assert got == [1, 2, 3]

    @pytest.mark.asyncio
    async def test_drain_waits_for_the_message_being_handled(self):
        # found by reading: drain returned while a message was still being handled
        q = queue(QueueOptions(retry_delay_ms=0))
        finished = []

        async def handler(_):
            await asyncio.sleep(0.06)
            finished.append(True)

        q.consume(handler)
        q.push(1)
        await asyncio.sleep(0.01)
        await asyncio.wait_for(q.drain(), 5)
        assert finished == [True]

    @pytest.mark.asyncio
    async def test_drain_waits_for_a_message_waiting_to_be_retried(self):
        q = queue(QueueOptions(max_retries=1, retry_delay_ms=60))
        calls = []

        def handler(_):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError('once')

        q.consume(handler)
        q.push(1)
        await asyncio.sleep(0.01)
        await asyncio.wait_for(q.drain(), 5)
        assert len(calls) == 2 and q.dead_letter() == []

    @pytest.mark.asyncio
    async def test_clear_drops_a_message_waiting_to_be_retried(self):
        q = queue(QueueOptions(max_retries=2, retry_delay_ms=40))
        calls = []

        def handler(_):
            calls.append(1)
            raise RuntimeError('always')

        q.consume(handler)
        q.push(1)
        await asyncio.sleep(0.01)
        q.clear()
        await asyncio.sleep(0.2)
        assert len(calls) == 1 and q.dead_letter() == [] and q.size() == 0

    @pytest.mark.asyncio
    async def test_push_batch_over_the_limit_adds_nothing(self):
        # found by reading: a batch over the limit left its first part in the queue
        q = queue(QueueOptions(max_size=3))
        q.pause()
        q.push(1)
        with pytest.raises(Exception):
            q.push_batch([2, 3, 4])
        assert q.size() == 1

    @pytest.mark.asyncio
    async def test_a_returned_future_is_waited_for(self):
        # found by reading: a plain function handing back a Future was counted as consumed at once
        q = queue(QueueOptions(max_retries=0, retry_delay_ms=0))
        loop = asyncio.get_event_loop()
        fut = loop.create_future()
        consumed = []
        q.on('consume', lambda m: consumed.append(m))
        q.consume(lambda _: fut)
        q.push(1)
        await asyncio.sleep(0.02)
        assert consumed == []
        fut.set_exception(RuntimeError('late failure'))
        await asyncio.wait_for(q.drain(), 5)
        assert consumed == [] and q.dead_letter() == [1]

    @pytest.mark.asyncio
    async def test_no_copy_is_kept_for_an_iterator_nobody_started(self):
        # found by reading: every consumed message was also kept for `async for`, used or not
        q = queue(QueueOptions(retry_delay_ms=0))
        q.consume(lambda _: None)
        q.push_batch(list(range(200)))
        await asyncio.wait_for(q.drain(), 5)
        assert q._iter_queue.qsize() == 0

    @pytest.mark.asyncio
    async def test_clear_ends_an_endless_retry_wait(self):
        q = queue(QueueOptions(max_retries=2, retry_delay_ms=float('inf')))
        calls = []

        def handler(_):
            calls.append(1)
            raise RuntimeError('always')

        q.consume(handler)
        q.push(1)
        await asyncio.sleep(0.02)
        assert len(calls) == 1
        q.clear()
        await asyncio.wait_for(q.drain(), 2)
        assert len(calls) == 1 and q.dead_letter() == [] and q.size() == 0

    # ── The queue as a machine (qm* in Level3.lean) ──
    # The tests above about drain, clear, the batch and the retried message are the code's side of
    # queue_not_drained_while_a_message_is_out, queue_cleared_message_never_comes_back,
    # queue_batch_is_all_or_nothing and queue_retried_message_keeps_its_place.

    @pytest.mark.asyncio
    async def test_the_size_limit_holds_up_to_one_and_one_over_does_happen(self):
        # queue_at_most_one_over_the_limit, queue_one_over_the_limit_can_happen. Found by the Lean
        # model, not by reading: the limit is checked when a message is pushed, not when one comes
        # back for its retry.
        q = queue(QueueOptions(max_size=1, max_retries=1, retry_delay_ms=40))
        failed = []
        got = []
        q.on('consume', lambda m: got.append(m))

        def handler(m):
            if m == 7 and not failed:
                failed.append(True)
                raise RuntimeError('once')

        q.consume(handler)
        q.push(7)
        await asyncio.sleep(0.01)      # 7 is out, waiting for its retry: the line is empty
        q.push(8)                      # so 8 is accepted
        with pytest.raises(Exception):
            q.push(9)                  # and the line is full again
        q.pause()
        await asyncio.sleep(0.08)      # 7 comes back to the front of a full line
        assert q.size() == 2
        q.resume()
        await asyncio.wait_for(q.drain(), 5)
        assert got == [7, 8] and q.dead_letter() == []


class TestAsyncFor:
    """Reading the queue with `async for`. Without a consumer the loop is the consumer (25 Dec 2026)."""

    @staticmethod
    def reader(q):
        got = []

        async def read():
            async for message in q:
                got.append(message)

        return got, asyncio.ensure_future(read())

    @pytest.mark.asyncio
    async def test_what_was_read_makes_room_under_a_limit(self):
        # the third push was refused, though the first two had been read
        q = queue(QueueOptions(max_size=2))
        got, reading = self.reader(q)
        for i in range(6):
            q.push(i)
            await asyncio.sleep(0.002)
        assert got == [0, 1, 2, 3, 4, 5] and q.size() == 0 and q.peek() is None
        q.close()
        await asyncio.wait_for(reading, 2)

    @pytest.mark.asyncio
    async def test_drain_comes_back_and_each_message_is_reported_once(self):
        q = queue()
        consumed = []
        q.on('consume', consumed.append)
        got, reading = self.reader(q)
        q.push_batch([1, 2, 3])
        await asyncio.wait_for(q.drain(), 2)
        assert got == [1, 2, 3] and consumed == [1, 2, 3]
        q.close()
        await asyncio.wait_for(reading, 2)

    @pytest.mark.asyncio
    async def test_what_was_pushed_before_the_loop_began_is_read_first(self):
        q = queue()
        q.push_batch(['a', 'b'])
        q.close()
        got, reading = self.reader(q)
        await asyncio.wait_for(reading, 2)
        assert got == ['a', 'b'] and q.size() == 0

    @pytest.mark.asyncio
    async def test_a_loop_begun_again_goes_on_where_the_first_stopped(self):
        q = queue()
        q.push_batch([1, 2, 3])
        async for message in q:
            assert message == 1
            break
        assert q.size() == 2
        q.close()
        assert [message async for message in q] == [2, 3]

    @pytest.mark.asyncio
    async def test_cleared_messages_are_not_read(self):
        q = queue()
        got, reading = self.reader(q)
        await asyncio.sleep(0)
        q.push_batch([1, 2])
        q.clear()
        q.push(3)
        q.close()
        await asyncio.wait_for(reading, 2)
        assert got == [3]

    @pytest.mark.asyncio
    async def test_pause_holds_the_loop_back(self):
        q = queue()
        got, reading = self.reader(q)
        await asyncio.sleep(0)
        q.pause()
        q.push(1)
        await asyncio.sleep(0.01)
        assert got == [] and q.size() == 1
        q.resume()
        await asyncio.sleep(0.01)
        assert got == [1]
        q.close()
        await asyncio.wait_for(reading, 2)

    @pytest.mark.asyncio
    async def test_a_push_from_another_thread_wakes_the_loop(self):
        q = queue()
        got, reading = self.reader(q)
        await asyncio.sleep(0.01)
        t = threading.Thread(target=lambda: (time.sleep(0.1), q.push(1), q.close()))  # the event loop sleeps by then
        t.start()
        # nothing else wakes the event loop before the 5 s are over: it used to sleep until then
        began = asyncio.get_running_loop().time()
        await asyncio.wait_for(reading, 5)
        t.join()
        assert got == [1] and asyncio.get_running_loop().time() - began < 2

    @pytest.mark.asyncio
    async def test_beside_a_consumer_the_loop_gets_a_copy(self):
        q = queue(QueueOptions(max_size=3))
        handled = []
        q.consume(handled.append)
        got, reading = self.reader(q)
        await asyncio.sleep(0)
        for i in range(5):
            q.push(i)
            await asyncio.sleep(0.002)
        q.close()
        await asyncio.wait_for(reading, 2)
        assert handled == got == [0, 1, 2, 3, 4]
