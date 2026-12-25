"""Added 25 Dec 2026: what the caller's handlers may do to the bus. Each fails on the code before."""

import asyncio
import importlib.util
import os
import sys
import time

import pytest

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_callers_event_bus', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)
event_bus, Options = _mod.event_bus, _mod.EventBusOptions


async def cancelled_inside():
    """What a handler sees when something it waits for is cancelled."""
    inner = asyncio.ensure_future(asyncio.sleep(60))
    await asyncio.sleep(0)
    inner.cancel()
    await inner


async def test_a_handler_that_waited_for_something_cancelled_fails_that_event_only():
    bus, got = event_bus(Options(max_retries=1)), []

    async def handler(event):
        if event.payload == 2:
            await cancelled_inside()
        got.append(event.payload)

    bus.subscribe('t', handler)
    for n in (1, 2, 3):
        bus.publish('t', n)
    await asyncio.wait_for(bus.flush(), 5)
    bus.publish('t', 4)
    await asyncio.wait_for(bus.flush(), 5)
    assert got == [1, 3, 4]
    assert [d['event'].payload for d in bus.get_dead_letter()] == [2]


async def test_a_request_keeps_its_timeout_whatever_a_handler_does():
    bus = event_bus()

    async def never(_):
        await asyncio.sleep(60)

    bus.subscribe('q', never)
    began = time.monotonic()
    with pytest.raises(TimeoutError):
        await asyncio.wait_for(bus.request('q', 1, timeout=0.05), 5)
    assert time.monotonic() - began < 2
    # A handler that never ends does not hold back an answer another one gives.
    bus.subscribe('q', lambda event: bus.reply(event, 'answer'))
    assert await asyncio.wait_for(bus.request('q', 1, timeout=5), 4) == 'answer'


async def test_a_requests_handler_is_tried_again_like_any_other():
    bus, tries = event_bus(Options(max_retries=1)), []

    def handler(event):
        tries.append(event.payload)
        if len(tries) == 1:
            raise OSError('busy')
        bus.reply(event, 'answer')

    bus.subscribe('q', handler)
    assert await bus.request('q', 7, timeout=2) == 'answer'
    assert tries == [7, 7] and bus.get_dead_letter() == []


async def test_a_request_comes_after_the_events_published_before_it():
    bus, got = event_bus(), []

    async def handler(event):
        await asyncio.sleep(0.01 if event.payload == 'first' else 0)
        got.append(event.payload)
        return 'answer'

    bus.subscribe('q', handler)
    bus.publish('q', 'first')
    assert await bus.request('q', 'second', timeout=2) == 'answer'
    assert got == ['first', 'second']


async def test_a_handler_may_make_a_request_it_would_hear_itself():
    bus, answers = event_bus(), []

    async def everything(event):
        if event.topic == 'start':
            answers.append(await bus.request('q', 1, timeout=5))

    bus.subscribe('**', everything)
    bus.subscribe('q', lambda event: 'answer')
    bus.publish('start')
    await asyncio.wait_for(bus.flush(), 3)
    assert answers == ['answer']


async def test_requests_do_not_wait_for_one_another():
    bus = event_bus()
    gate, begun = asyncio.Event(), []

    async def slow(event):
        begun.append(event.payload)
        if len(begun) == 5:
            gate.set()
        await gate.wait()
        return event.payload

    bus.subscribe('q', slow)
    assert await asyncio.gather(*(bus.request('q', n, timeout=4) for n in range(5))) == [0, 1, 2, 3, 4]

    async def product(event):  # asks its own topic
        n = event.payload
        return 1 if n <= 1 else n * await bus.request('product', n - 1, timeout=4)

    async def order(event):  # asks for the user, whose handler asks for an order
        return 'plan' if event.payload == 'plan' else 'order of ' + await bus.request('user', 1, timeout=4)

    async def user(event):
        return 'ann, ' + await bus.request('order', 'plan', timeout=4)

    got = []

    async def on_start(event):
        got.append(await bus.request('order', 1, timeout=4))

    for topic, handler in [('product', product), ('order', order), ('user', user), ('start', on_start)]:
        bus.subscribe(topic, handler)
    began = time.monotonic()
    assert await bus.request('product', 4, timeout=4) == 24
    bus.publish('start')
    bus.publish('order', 1)  # its handler makes a request that comes back to it
    await asyncio.wait_for(bus.flush(), 3)
    assert got == ['order of ann, plan'] and time.monotonic() - began < 2


def test_a_one_event_subscription_gets_one_replayed_event():
    bus, got = event_bus(Options(persistent=True)), []
    for n in range(3):
        bus.publish('t', n)
    bus.subscribe_once('t', lambda event: got.append(event.payload))
    bus.replay('t')
    bus.publish('t', 9)
    assert got == [0]


def test_the_bus_works_on_after_the_loop_has_ended():
    bus, got = event_bus(), []
    bus.subscribe('t', lambda event: got.append(event.payload))

    async def first():
        bus.publish('t', 1)
        await bus.settle()

    asyncio.run(first())
    bus.publish('t', 2)
    assert got == [1, 2]

    async def second():
        bus.publish('t', 3)
        await bus.settle()

    asyncio.run(second())
    assert got == [1, 2, 3]


async def test_publish_from_a_thread_keeps_the_order():
    bus, got, gate = event_bus(), [], asyncio.Event()

    async def handler(event):
        if event.payload == 1:
            await gate.wait()
        got.append(event.payload)

    bus.subscribe('t', handler)
    bus.publish('t', 1)
    await asyncio.sleep(0)
    await asyncio.to_thread(bus.publish, 't', 2)
    gate.set()
    await asyncio.sleep(0.01)
    await asyncio.wait_for(bus.flush(), 5)
    assert got == [1, 2]


def test_one_handler_cannot_change_what_the_others_see():
    bus, got = event_bus(Options(persistent=True, max_retries=-1)), []

    def change(event):
        event.payload = 'changed'

    bus.subscribe('t', change)
    bus.subscribe('t', lambda event: got.append(event.payload))
    bus.publish('t', 'sent')
    assert got == ['sent'] and bus.history('t')[0].payload == 'sent'
    assert len(bus.get_dead_letter()) == 1  # tried once, whatever max_retries says
