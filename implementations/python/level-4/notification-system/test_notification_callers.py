"""Added 25 Dec 2026: what the caller's channel may do. Each fails on the code before."""

import asyncio
import importlib.util
import os
import sys
import time

import pytest

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_callers_notification', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)
Notification = _mod.Notification


def system(send, **channel):
    channel.setdefault('retry_delay_s', 0.001)
    return _mod.notification_system(_mod.NotificationConfig(
        channels={'email': _mod.ChannelConfig(name='email', send=send, **channel)}))


async def test_a_channel_that_sends_from_a_thread_is_waited_for():
    tries = []

    def send_now():
        time.sleep(0.01)
        tries.append(1)
        if len(tries) < 3:
            raise OSError('busy')

    ns = system(lambda to, body, data: asyncio.get_running_loop().run_in_executor(None, send_now))
    result = await ns.send(Notification(to='ann', template='t'))
    assert [r.status for r in result.value] == ['sent'] and len(tries) == 3


async def test_the_wait_doubles_and_retries_below_zero_are_none():
    at = []

    def fail(to, body, data):
        at.append(time.monotonic())
        raise OSError('down')

    result = await system(fail, max_retries=2, retry_delay_s=0.02).send(Notification(to='ann', template='t'))
    assert type(result).__name__ == 'Err' and len(at) == 3
    assert at[1] - at[0] >= 0.019 and at[2] - at[1] >= 0.039
    at.clear()
    result = await system(fail, max_retries=-1).send(Notification(to='ann', template='t'))
    assert type(result).__name__ == 'Err' and len(at) == 1 and 'down' in str(result.error)


async def test_the_scheduler_goes_on_after_a_channel_that_waited_for_something_cancelled():
    sent = []

    async def send(to, body, data):
        if to == 'bad':
            inner = asyncio.ensure_future(asyncio.sleep(60))
            await asyncio.sleep(0)
            inner.cancel()
            await inner
        sent.append(to)

    ns = system(send, max_retries=0)
    for to in ('bad', 'ann'):
        ns.schedule(Notification(to=to, template='t'), 0)
    ns.start_scheduler(0.005)
    for _ in range(200):
        if sent:
            break
        await asyncio.sleep(0.005)
    ns.stop_scheduler()
    assert sent == ['ann']


async def test_stopping_the_scheduler_does_not_lose_the_message_being_sent():
    sent, begun, gate = [], asyncio.Event(), asyncio.Event()

    async def send(to, body, data):
        begun.set()
        await gate.wait()
        sent.append(to)

    ns = system(send)
    ns.schedule(Notification(to='ann', template='t'), 0)
    ns.start_scheduler(0.001)
    await asyncio.wait_for(begun.wait(), 5)
    ns.stop_scheduler()
    gate.set()
    await asyncio.sleep(0.01)
    assert sent == ['ann']
    ns.schedule(Notification(to='bob', template='t'), 0)
    await asyncio.sleep(0.01)
    assert sent == ['ann']  # and it has stopped


def test_schedule_refuses_what_is_not_a_time():
    with pytest.raises(ValueError):
        system(print).schedule(Notification(to='ann', template='t'), float('nan'))
