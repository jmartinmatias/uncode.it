"""Tests for notification-system — Level 4"""

import asyncio
import importlib.util
import os
import sys
import time

import pytest

# ─── Load module ──────────────────────────────────────────────────────────────

_here = os.path.dirname(os.path.abspath(__file__))

def _load_module(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_mod = _load_module('test_l4_notification_system', os.path.join(_here, '__init__.py'))
notification_system = _mod.notification_system
NotificationSystem = _mod.NotificationSystem
NotificationConfig = _mod.NotificationConfig
ChannelConfig = _mod.ChannelConfig
TemplateConfig = _mod.TemplateConfig
Notification = _mod.Notification
DeliveryReport = _mod.DeliveryReport
UserPreferences = _mod.UserPreferences


def is_ok(x):
    return type(x).__name__ == 'Ok'

def is_err(x):
    return type(x).__name__ == 'Err'


# ─── Helpers ──────────────────────────────────────────────────────────────────

def make_test_channel(name='email', sent=None):
    """Create a test channel that records sent messages."""
    if sent is None:
        sent = []

    def send(to, body, data):
        sent.append({'to': to, 'body': body, 'data': data})

    return ChannelConfig(name=name, send=send), sent


# ─── Tests ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_send_basic_notification():
    """Send a simple notification."""
    channel, sent = make_test_channel()
    ns = notification_system(NotificationConfig(
        channels={'email': channel},
        templates={'hello': TemplateConfig(name='hello', body='Hello {{name}}!')},
        default_channel='email',
    ))

    result = await ns.send(Notification(
        to='alice@example.com',
        template='hello',
        data={'name': 'Alice'},
    ))
    assert is_ok(result)
    assert len(sent) == 1
    assert sent[0]['to'] == 'alice@example.com'
    assert sent[0]['body'] == 'Hello Alice!'


@pytest.mark.asyncio
async def test_send_to_multiple_recipients():
    """Send notification to multiple recipients."""
    channel, sent = make_test_channel()
    ns = notification_system(NotificationConfig(
        channels={'email': channel},
        templates={'msg': TemplateConfig(name='msg', body='Hi {{name}}')},
    ))

    result = await ns.send(Notification(
        to=['alice@ex.com', 'bob@ex.com'],
        template='msg',
        data={'name': 'team'},
    ))
    assert is_ok(result)
    assert len(sent) == 2


@pytest.mark.asyncio
async def test_template_rendering():
    """Templates render variables correctly."""
    channel, sent = make_test_channel()
    ns = notification_system(NotificationConfig(
        channels={'email': channel},
        templates={'order': TemplateConfig(
            name='order',
            body='Order #{{order_id}} for {{amount}} confirmed.',
        )},
    ))

    await ns.send(Notification(
        to='user@ex.com',
        template='order',
        data={'order_id': '123', 'amount': '$99'},
    ))
    assert sent[0]['body'] == 'Order #123 for $99 confirmed.'


@pytest.mark.asyncio
async def test_channel_override():
    """Notification channel can be explicitly overridden."""
    email_ch, email_sent = make_test_channel('email')
    sms_ch, sms_sent = make_test_channel('sms')

    ns = notification_system(NotificationConfig(
        channels={'email': email_ch, 'sms': sms_ch},
        templates={'msg': TemplateConfig(name='msg', body='test')},
        default_channel='email',
    ))

    await ns.send(Notification(to='user', template='msg', channel='sms'))
    assert len(sms_sent) == 1
    assert len(email_sent) == 0


@pytest.mark.asyncio
async def test_user_preference_channel():
    """User preference determines channel when no explicit override."""
    email_ch, email_sent = make_test_channel('email')
    sms_ch, sms_sent = make_test_channel('sms')

    ns = notification_system(NotificationConfig(
        channels={'email': email_ch, 'sms': sms_ch},
        templates={'msg': TemplateConfig(name='msg', body='test')},
        default_channel='email',
    ))
    ns.set_preferences('user1', UserPreferences(user_id='user1', preferred_channel='sms'))

    await ns.send(Notification(to='user1', template='msg'))
    assert len(sms_sent) == 1
    assert len(email_sent) == 0


@pytest.mark.asyncio
async def test_channel_not_found():
    """Missing channel returns error."""
    ns = notification_system(NotificationConfig(
        templates={'msg': TemplateConfig(name='msg', body='test')},
    ))

    result = await ns.send(Notification(to='user', template='msg', channel='smoke_signal'))
    # All deliveries fail -> Err
    assert is_err(result)


@pytest.mark.asyncio
async def test_delivery_retry():
    """Failed deliveries are retried."""
    attempt_count = 0

    def flaky_send(to, body, data):
        nonlocal attempt_count
        attempt_count += 1
        if attempt_count < 3:
            raise ConnectionError('down')

    ch = ChannelConfig(name='flaky', send=flaky_send, max_retries=3, retry_delay_s=0.01)
    ns = notification_system(NotificationConfig(
        channels={'flaky': ch},
        templates={'msg': TemplateConfig(name='msg', body='test')},
        default_channel='flaky',
    ))

    result = await ns.send(Notification(to='user', template='msg'))
    assert is_ok(result)
    assert result.value[0].status == 'sent'
    assert attempt_count == 3


@pytest.mark.asyncio
async def test_all_retries_exhausted():
    """Returns failed report when all retries fail."""
    def always_fail(to, body, data):
        raise ConnectionError('permanent failure')

    ch = ChannelConfig(name='bad', send=always_fail, max_retries=2, retry_delay_s=0.01)
    ns = notification_system(NotificationConfig(
        channels={'bad': ch},
        templates={'msg': TemplateConfig(name='msg', body='test')},
        default_channel='bad',
    ))

    result = await ns.send(Notification(to='user', template='msg'))
    # Should be Err since all deliveries failed
    assert is_err(result)


@pytest.mark.asyncio
async def test_schedule_and_cancel():
    """Notifications can be scheduled and cancelled."""
    channel, sent = make_test_channel()
    ns = notification_system(NotificationConfig(
        channels={'email': channel},
        templates={'msg': TemplateConfig(name='msg', body='test')},
    ))

    sched_id = ns.schedule(
        Notification(to='user', template='msg'),
        at=time.time() + 3600,  # far future
    )
    assert sched_id

    cancelled = ns.cancel(sched_id)
    assert cancelled is True

    # Process scheduled — nothing should send
    await ns.process_scheduled()
    assert len(sent) == 0


@pytest.mark.asyncio
async def test_schedule_due():
    """Due scheduled notifications are sent."""
    channel, sent = make_test_channel()
    ns = notification_system(NotificationConfig(
        channels={'email': channel},
        templates={'msg': TemplateConfig(name='msg', body='test')},
    ))

    ns.schedule(
        Notification(to='user', template='msg'),
        at=time.time() - 1,  # already due
    )

    await ns.process_scheduled()
    assert len(sent) == 1


@pytest.mark.asyncio
async def test_notification_history():
    """Sent notifications are recorded in history."""
    channel, sent = make_test_channel()
    ns = notification_system(NotificationConfig(
        channels={'email': channel},
        templates={'msg': TemplateConfig(name='msg', body='test')},
    ))

    await ns.send(Notification(to='alice', template='msg'))
    await ns.send(Notification(to='bob', template='msg'))

    h = ns.history()
    assert len(h) == 2

    h_alice = ns.history(user_id='alice')
    assert len(h_alice) == 1


@pytest.mark.asyncio
async def test_send_batch():
    """Batch send processes all notifications."""
    channel, sent = make_test_channel()
    ns = notification_system(NotificationConfig(
        channels={'email': channel},
        templates={'msg': TemplateConfig(name='msg', body='Hi {{name}}')},
    ))

    result = await ns.send_batch([
        Notification(to='a', template='msg', data={'name': 'A'}),
        Notification(to='b', template='msg', data={'name': 'B'}),
    ])
    assert is_ok(result)
    assert len(sent) == 2


@pytest.mark.asyncio
async def test_event_emission():
    """Notification system emits events."""
    events = []
    channel, _ = make_test_channel()
    ns = notification_system(NotificationConfig(
        channels={'email': channel},
        templates={'msg': TemplateConfig(name='msg', body='test')},
    ))
    ns.on('sent', lambda e: events.append('sent'))

    await ns.send(Notification(to='user', template='msg'))
    assert 'sent' in events


@pytest.mark.asyncio
async def test_preferences_get_set():
    """User preferences can be set and retrieved."""
    ns = notification_system()

    prefs = ns.preferences('user1')
    assert prefs.user_id == 'user1'
    assert prefs.preferred_channel is None

    ns.set_preferences('user1', UserPreferences(user_id='user1', preferred_channel='sms'))
    prefs = ns.preferences('user1')
    assert prefs.preferred_channel == 'sms'


@pytest.mark.asyncio
async def test_missing_template_fallback():
    """Missing template uses data as string."""
    channel, sent = make_test_channel()
    ns = notification_system(NotificationConfig(
        channels={'email': channel},
    ))

    await ns.send(Notification(to='user', template='nonexistent', data={'key': 'val'}))
    assert len(sent) == 1
    assert 'key' in sent[0]['body']


# ─── Found while writing the notification rules (29 Nov 2026) ───

@pytest.mark.asyncio
async def test_a_message_held_by_quiet_hours_goes_when_they_end():
    import datetime
    clock = [datetime.datetime(2026, 11, 29, 23, 0).timestamp()]
    channel, sent = make_test_channel()
    ns = notification_system(NotificationConfig(channels={'email': channel},
                                                templates={'t': TemplateConfig(name='t', body='hi')},
                                                now=lambda: clock[0]))
    ns.set_preferences('u', UserPreferences(user_id='u', quiet_hours={'start': 22, 'end': 7}))
    await ns.send(Notification(to='u', template='t'))
    assert sent == []
    clock[0] = datetime.datetime(2026, 11, 30, 6, 59).timestamp()
    await ns.run_due()
    assert sent == []
    clock[0] = datetime.datetime(2026, 11, 30, 7, 0).timestamp()
    await ns.run_due()
    await ns.run_due()
    assert [s['to'] for s in sent] == ['u']


# ─── start_scheduler and stop_scheduler, untested until 29 Nov 2026 ───

@pytest.mark.asyncio
async def test_a_scheduler_stopped_as_its_timer_goes_off_sends_nothing_more(monkeypatch):
    import time as _t
    channel, sent = make_test_channel()
    ns = notification_system(NotificationConfig(
        channels={'email': channel},
        templates={'hello': TemplateConfig(name='hello', body='Hello {{name}}!')},
        default_channel='email',
    ))
    wait_for = asyncio.wait_for

    async def stopped_as_it_runs_out(waiting, timeout):
        try:
            return await wait_for(waiting, timeout)
        except asyncio.TimeoutError:
            ns.stop_scheduler()
            raise

    monkeypatch.setattr(asyncio, 'wait_for', stopped_as_it_runs_out)
    ns.schedule(Notification(to='b@example.com', template='hello', data={'name': 'B'}), _t.time())
    ns.start_scheduler(interval_s=0.01)
    await asyncio.sleep(0.05)
    assert sent == []


@pytest.mark.asyncio
async def test_the_background_scheduler_sends_what_is_due_and_stops():
    import time as _t
    channel, sent = make_test_channel()
    ns = notification_system(NotificationConfig(
        channels={'email': channel},
        templates={'hello': TemplateConfig(name='hello', body='Hello {{name}}!')},
        default_channel='email',
    ))
    ns.schedule(Notification(to='a@example.com', template='hello', data={'name': 'A'}), _t.time() + 0.03)
    ns.start_scheduler(interval_s=0.02)
    ns.start_scheduler(interval_s=0.02)  # a second start starts no second loop
    await asyncio.sleep(0.12)
    assert [m['to'] for m in sent] == ['a@example.com']  # sent once, when due
    ns.stop_scheduler()
    ns.schedule(Notification(to='b@example.com', template='hello', data={'name': 'B'}), _t.time())
    await asyncio.sleep(0.06)
    assert len(sent) == 1  # stopped: nothing more goes
    ns.stop_scheduler()


def test_a_setting_nothing_read_is_gone_and_no_other_takes_its_place():
    """25 Dec 2026. The settings that stood after `default_priority` are given by name: by position each would
    have moved one place up, and `NotificationConfig({}, {}, 'sms', 'low')` would have set the clock."""
    for call in (lambda: NotificationConfig({}, {}, 'sms', 'low'), lambda: NotificationConfig(default_priority='low'),
                 lambda: TemplateConfig('a', 'b', 'c')):
        with pytest.raises(TypeError):
            call()
    assert NotificationConfig({}, {}, 'sms').default_channel == 'sms'


@pytest.mark.asyncio
async def test_nothing_goes_through_a_channel_the_user_switched_off():
    """Until 25 Dec 2026 `channels_disabled` was taken and not read: the message was sent."""
    got, failed = [], []
    ns = notification_system(NotificationConfig(
        channels={name: ChannelConfig(name=name, send=lambda to, *_, name=name: got.append((name, to))) for name in ('email', 'sms')},
        templates={'t': TemplateConfig(name='t', body='hi')}))
    ns.on('failed', failed.append)
    ns.set_preferences('ana', UserPreferences(user_id='ana', channels_disabled=['sms']))
    for priority in ('normal', 'urgent'):
        await ns.send(Notification(to=['ana', 'bo'], template='t', channel='sms', priority=priority))
    assert got == [('sms', 'bo')] * 2
    assert [(r.recipient, r.status, r.error) for r in failed] == [('ana', 'failed', 'Channel "sms" disabled by user preference')] * 2
    await ns.send(Notification(to='ana', template='t'))  # by email, which is left on
    assert got[2:] == [('email', 'ana')]
