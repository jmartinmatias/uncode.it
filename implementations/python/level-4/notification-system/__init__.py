"""
notification-system — Level 4 Primitive

Multi-channel notification delivery with templates, preferences,
scheduling, and batching. The "voice" organ.

Composes from L3: router, cache, worker, store
Composes from L2: result, emitter
"""

from __future__ import annotations

import asyncio
import dataclasses
import datetime
import importlib.util
import inspect
import os
import re
import sys
import time
import uuid
from dataclasses import KW_ONLY, dataclass, field
from typing import (
    Any, Callable, Dict, List, Optional, Union,
)

# ─── Module loader ────────────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_l3 = os.path.normpath(os.path.join(_here, '..', '..', 'level-3'))
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

# ─── L3 imports ───────────────────────────────────────────────────────────────

_router_mod = _load_module('l4_ns_router', os.path.join(_l3, 'router', '__init__.py'))
_cache_mod = _load_module('l4_ns_cache', os.path.join(_l3, 'cache', '__init__.py'))
Cache = _cache_mod.Cache
_worker_mod = _load_module('l4_ns_worker', os.path.join(_l3, 'worker', '__init__.py'))
_store_mod = _load_module('l4_ns_store', os.path.join(_l3, 'store', '__init__.py'))
Store = _store_mod.Store

# ─── L2 imports ───────────────────────────────────────────────────────────────

_result_mod = _load_module('l4_ns_result', os.path.join(_l2, 'result', '__init__.py'))
Ok = _result_mod.Ok
Err = _result_mod.Err
ok = _result_mod.ok
err = _result_mod.err

_emitter_mod = _load_module('l4_ns_emitter', os.path.join(_l2, 'emitter', '__init__.py'))
Emitter = _emitter_mod.Emitter

# ─── Data types ───────────────────────────────────────────────────────────────

@dataclass
class ChannelConfig:
    name: str
    send: Callable[[str, str, Dict[str, Any]], Any]  # (to, rendered, data) -> result
    max_retries: int = 3
    retry_delay_s: float = 1.0  # before the first retry; twice as long before each next one


@dataclass
class TemplateConfig:
    name: str
    body: str  # Template with {{var}} placeholders


@dataclass
class Notification:
    to: Union[str, List[str]]
    template: str
    data: Dict[str, Any] = field(default_factory=dict)
    channel: Optional[str] = None
    priority: str = 'normal'  # 'low', 'normal', 'urgent'
    id: str = field(default_factory=lambda: str(uuid.uuid4()))


@dataclass
class DeliveryReport:
    notification_id: str
    channel: str
    status: str  # 'sent', 'failed', 'bounced'
    recipient: str
    timestamp: float = field(default_factory=time.time)
    error: Optional[str] = None
    deliver_at: Optional[float] = None  # for a 'delayed' report: when it will go


@dataclass
class UserPreferences:
    user_id: str
    preferred_channel: Optional[str] = None
    quiet_hours: Optional[Dict[str, int]] = None  # {'start': 22, 'end': 7}
    channels_disabled: List[str] = field(default_factory=list)


@dataclass
class NotificationConfig:
    channels: Dict[str, ChannelConfig] = field(default_factory=dict)
    templates: Dict[str, TemplateConfig] = field(default_factory=dict)
    default_channel: str = 'email'
    _: KW_ONLY  # default_priority stood here until 25 Dec 2026 and nothing read it: what follows is given by name
    # The clock, in seconds (added 29 Nov 2026). Quiet hours are read in the clock's local time.
    now: Optional[Callable[[], float]] = None


# ─── Template rendering ──────────────────────────────────────────────────────

def _render_template(template: str, data: Dict[str, Any]) -> str:
    """Render a template with {{var}} placeholders."""
    def replacer(match):
        key = match.group(1).strip()
        return str(data.get(key, match.group(0)))
    return re.sub(r'\{\{(\s*\w+\s*)\}\}', replacer, template)


# ─── Notification System ─────────────────────────────────────────────────────

class NotificationSystem:
    """
    Multi-channel notification system composing router, cache,
    worker, and store.

    Usage:
        ns = notification_system(NotificationConfig(
            channels={'email': ChannelConfig(name='email', send=send_email)},
            templates={'welcome': TemplateConfig(name='welcome', body='Hello {{name}}!')},
        ))
        result = await ns.send(Notification(to='user@example.com', template='welcome', data={'name': 'Alice'}))
    """

    def __init__(self, config: NotificationConfig):
        self._config = config
        self._emitter = Emitter()
        self._history: List[Dict[str, Any]] = []
        self._preferences: Dict[str, UserPreferences] = {}
        self._scheduled: Dict[str, Dict[str, Any]] = {}
        self._template_cache = Cache(max_size=100)
        self._scheduler_task: Optional[asyncio.Task] = None
        self._scheduler_running = False
        self._now: Callable[[], float] = config.now or time.time

    async def send(self, notification: Notification) -> Union[Ok, Err]:
        """Send a single notification."""
        try:
            recipients = notification.to if isinstance(notification.to, list) else [notification.to]
            reports: List[DeliveryReport] = []

            for recipient in recipients:
                report = await self._deliver(notification, recipient)
                reports.append(report)

            # Store in history
            self._history.append({
                'notification': notification,
                'reports': reports,
                'timestamp': self._now(),
            })

            failed = [r for r in reports if r.status == 'failed']
            if failed and not any(r.status == 'sent' for r in reports):
                return err(Exception(f'All deliveries failed: {[r.error for r in failed]}'))

            return ok(reports)

        except Exception as e:
            self._emitter.emit('failed', {'notification': notification, 'error': e})
            return err(e)

    async def send_batch(self, notifications: List[Notification]) -> Union[Ok, Err]:
        """Send multiple notifications. Returns Ok with list of per-notification results."""
        all_results: List[Union[Ok, Err]] = []
        for n in notifications:
            result = await self.send(n)
            all_results.append(result)

        reports = []
        errors = []
        for result in all_results:
            if isinstance(result, Ok):
                reports.append(result.value)
            else:
                reports.append([])
                errors.append(result.error)

        if errors and not any(isinstance(r, Ok) for r in all_results):
            return err(Exception(f'All notifications failed: {errors}'))
        return ok(reports)

    def _hold(self, notification: Notification, at: float) -> None:
        """Keep a message held by quiet hours until `at` (it cannot be cancelled by an id)."""
        self._scheduled['held-' + str(uuid.uuid4())] = {'notification': notification, 'at': at, 'id': None}

    def schedule(self, notification: Notification, at: float) -> str:
        """Schedule a notification for future delivery. Returns scheduled ID."""
        if at != at:
            raise ValueError('schedule: that is not a time')
        sched_id = str(uuid.uuid4())
        self._scheduled[sched_id] = {
            'notification': notification,
            'at': at,
            'id': sched_id,
        }
        return sched_id

    def cancel(self, scheduled_id: str) -> bool:
        """Cancel a scheduled notification."""
        return self._scheduled.pop(scheduled_id, None) is not None

    async def process_scheduled(self) -> List[Union[Ok, Err]]:
        """Send every scheduled or held notification that is due by the clock, in the order they
        were added, by the same rules as send (one due in quiet hours is held again)."""
        now = self._now()
        due = [(sid, e) for sid, e in list(self._scheduled.items()) if e['at'] <= now]
        results = []
        for sid, entry in due:
            if self._scheduled.pop(sid, None) is not None:
                results.append(await self.send(entry['notification']))
        return results

    run_due = process_scheduled

    def start_scheduler(self, interval_s: float = 10.0) -> None:
        """Start background timer to process scheduled notifications."""
        if self._scheduler_running:
            return
        self._scheduler_running = True
        stopped = self._scheduler_stopped = asyncio.Event()

        async def _scheduler_loop():
            while not stopped.is_set():
                try:
                    await asyncio.wait_for(stopped.wait(), interval_s)
                except asyncio.TimeoutError:
                    if stopped.is_set():  # stopped at the very moment the wait ran out
                        return
                    try:
                        await self.process_scheduled()
                    except Exception:
                        pass

        loop = asyncio.get_running_loop()
        self._scheduler_task = loop.create_task(_scheduler_loop())

    def stop_scheduler(self) -> None:
        """Stop background scheduled notification processing. A round of sending that has begun is
        finished: until 25 Dec 2026 it was cut off, and the message being sent was lost."""
        self._scheduler_running = False
        if self._scheduler_task:
            self._scheduler_stopped.set()
            self._scheduler_task = None

    def history(self, user_id: Optional[str] = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Return notification history."""
        h = self._history
        if user_id:
            h = [
                entry for entry in h
                if any(
                    r.recipient == user_id for r in entry.get('reports', [])
                )
            ]
        if limit is not None:
            h = h[-limit:]
        return h

    def preferences(self, user_id: str) -> UserPreferences:
        """Get user preferences."""
        return self._preferences.get(user_id, UserPreferences(user_id=user_id))

    def set_preferences(self, user_id: str, prefs: UserPreferences) -> None:
        """Set user preferences."""
        self._preferences[user_id] = prefs

    def on(self, event: str, fn: Callable) -> Callable:
        return self._emitter.on(event, fn)

    # ── Internal ──────────────────────────────────────────────────────────────

    async def _deliver(self, notification: Notification, recipient: str) -> DeliveryReport:
        """Deliver to a single recipient via the resolved channel."""
        channel_name = self._resolve_channel(notification, recipient)
        channel = self._config.channels.get(channel_name)

        prefs = self._preferences.get(recipient)
        why = None
        if channel is None:
            why = f'Channel not found: {channel_name}'
        elif prefs and channel_name in prefs.channels_disabled:  # until 25 Dec 2026 nothing read it, and it was sent
            why = f'Channel "{channel_name}" disabled by user preference'
        if why:
            report = DeliveryReport(
                notification_id=notification.id,
                channel=channel_name,
                status='failed',
                recipient=recipient,
                error=why,
            )
            self._emitter.emit('failed', report)
            return report

        # Quiet hours (not for urgent): the message is held and goes when they end. Until
        # 29 Nov 2026 it was reported 'delayed' and never sent.
        if notification.priority != 'urgent':
            if prefs and prefs.quiet_hours:
                now = datetime.datetime.fromtimestamp(self._now())
                start = prefs.quiet_hours.get('start', 22)
                end = prefs.quiet_hours.get('end', 7)
                if start > end:
                    in_quiet = now.hour >= start or now.hour < end
                else:
                    in_quiet = start <= now.hour < end
                if in_quiet:
                    until = now.replace(hour=end, minute=0, second=0, microsecond=0)
                    if until <= now:
                        until += datetime.timedelta(days=1)
                    at = until.timestamp()
                    self._hold(dataclasses.replace(notification, to=recipient), at)
                    return DeliveryReport(
                        notification_id=notification.id,
                        channel=channel_name,
                        status='delayed',
                        recipient=recipient,
                        deliver_at=at,
                    )

        # Render template
        template = self._config.templates.get(notification.template)
        if template is None:
            rendered = str(notification.data)
        else:
            rendered = _render_template(template.body, notification.data)

        # Send with retry
        last_error: Optional[BaseException] = None
        retries = max(0, channel.max_retries)  # below zero counts as none; until 25 Dec 2026 nothing was sent
        for attempt in range(retries + 1):
            try:
                # Waited for when it must be, a future too: until 25 Dec 2026 a channel that sent from a
                # thread (run_in_executor) was reported 'sent' at once, and its failure was never seen.
                result = channel.send(recipient, rendered, notification.data)
                if inspect.isawaitable(result):
                    await result

                report = DeliveryReport(
                    notification_id=notification.id,
                    channel=channel_name,
                    status='sent',
                    recipient=recipient,
                )
                self._emitter.emit('sent', report)
                return report

            except (Exception, asyncio.CancelledError) as e:
                # A channel may raise CancelledError because something it waited for was cancelled; until
                # 25 Dec 2026 that ended the scheduler without a word.
                cancelling = getattr(asyncio.current_task(), 'cancelling', None)  # Python 3.11 on
                if isinstance(e, asyncio.CancelledError) and (cancelling is None or cancelling() > 0):
                    raise
                last_error = e
                if attempt < retries:
                    await asyncio.sleep(channel.retry_delay_s * 2 ** attempt)

        report = DeliveryReport(
            notification_id=notification.id,
            channel=channel_name,
            status='failed',
            recipient=recipient,
            error=str(last_error) or repr(last_error),
        )
        self._emitter.emit('failed', report)
        return report

    def _resolve_channel(self, notification: Notification, recipient: str) -> str:
        """Resolve channel: explicit > user preference > default."""
        if notification.channel:
            return notification.channel
        prefs = self._preferences.get(recipient)
        if prefs and prefs.preferred_channel:
            return prefs.preferred_channel
        return self._config.default_channel


# ─── Factory ──────────────────────────────────────────────────────────────────

def notification_system(config: Optional[NotificationConfig] = None) -> NotificationSystem:
    """Create a notification system."""
    return NotificationSystem(config or NotificationConfig())


__all__ = [
    'notification_system',
    'NotificationSystem',
    'NotificationConfig',
    'ChannelConfig',
    'TemplateConfig',
    'Notification',
    'DeliveryReport',
    'UserPreferences',
]
