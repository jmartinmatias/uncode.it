# SPEC: notification-system

## Purpose
Multi-channel notification delivery with templates and preferences. The "voice" organ: sends the right message to the right person via the right channel at the right time.

## Composed From (Level 3)
- `router`: channel selection and routing
- `cache`: template and preference caching
- `worker`: parallel delivery across channels
- `store`: notification history and read status

(Corrected 30 Nov 2026: `queue` (a delivery queue with retry) was listed here until then, and no language's code used it; the TypeScript and Python code created or loaded it and never called it.)

## Interface (pseudocode)
```
notificationSystem(config) → NotificationSystem

Config:
  channels: { [name]: ChannelConfig }  (email, sms, push, webhook, etc.)
  templates: { [name]: TemplateConfig }
  defaults: { channel, priority }

ns.send(notification)         → Promise<Result<DeliveryReport, Error>>
ns.sendBatch(notifications[]) → Promise<Result<DeliveryReport[], Error>>
ns.schedule(notification, at) → string (scheduledId)
ns.cancel(scheduledId)        → void
ns.history(userId, limit?)    → Notification[]
ns.preferences(userId)        → UserPreferences
ns.setPreferences(userId, prefs) → void
ns.on(event, fn)              → unsubscribe

Notification:
  to: string | string[]
  template: string
  data: object (template variables)
  channel?: string (override default)
  priority?: 'low' | 'normal' | 'urgent'

Events: 'sent', 'failed', 'bounced', 'opened', 'clicked'
```

## Behavior
- Routes to channel based on: explicit override > user preference > default
- Templates: named templates with variable interpolation
- Priority: urgent goes at once, quiet hours or not
  (Corrected 25 Dec 2026: digests, several messages to one user sent as one, and a limit on the messages a second stood here, and no language had either; TypeScript took `digest` and `rateLimit` and read neither. Both settings are gone.)
- User preferences: per-user channel preferences and quiet hours
  - Nothing goes through a channel its user has switched off, urgent or not: the report says `failed`, `Channel "sms" disabled by user preference`. In TypeScript `channels: { sms: false }`, in Python `channels_disabled=['sms']` (read since 25 Dec 2026; until then the message was sent). Go's `Disabled` turns off every message that is not urgent.
- Quiet hours: non-urgent notifications delayed until quiet hours end
  - Whose hours: those of the clock's local time. In TypeScript a user's quiet hours may name a zone by its IANA name (`timezone: 'Europe/Madrid'`): the hours are then read there, also on the nights the clock changes, and a name that is no zone is refused by `setPreferences` (25 Dec 2026; until then the setting was taken and not read). Python and Go have no such setting.
- Retry: failed deliveries retry with backoff per channel
  - Three retries unless the channel (in Go the system) says otherwise; below zero counts as none. The wait before the first is 1 second unless set (`retryDelayMs`, `retry_delay_s`, `WithRetryDelay`), and twice as long before each next one. A bounce is not tried again (25 Dec 2026; until then TypeScript never tried again, Go did so at once, Python with the same wait each time)
- History: all sent notifications stored for audit and status tracking
- Delivery report: confirmation per channel (sent, failed, bounced)
- Schedule: send at a future time, cancellable. What is not a time (NaN, an invalid Date) is refused

## Rules proved (29 Nov 2026)
Proved in Lean (`notify_*` in `proofs/lean/Uncode/Level4.lean`) on a model: time in minutes; a
message has an id, a user, an urgent flag and maybe a channel; a user may have quiet hours (a start
and an end hour, across midnight when the start is later) and a preferred channel. A message that
is not urgent, sent inside its user's quiet hours, waits until the hour turns to the end hour;
otherwise it goes at once. A tick sends every waiting message that is due, by the same rule; cancel
removes what waits under its id. Templates, retries, batching and the channels themselves are
outside the model. The code is tested against these rules.
- **The channel is the one the message names,** else the user's preferred one, else the default.
- **An urgent message goes at once,** quiet hours or not.
- **Any other message never goes inside its user's quiet hours,** and is held less than a day.
- **A held message is not lost:** a waiting message that is due at a tick, and is urgent or outside quiet hours then, is sent at that tick.
- **A cancelled message never goes:** after `cancel`, nothing scheduled under that id waits.

### The code against the definition itself (29 Nov 2026)
`scripts/notification_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/NotificationDiff.lean`), beside the notification system in Python, TypeScript and
Go, on one clock (minutes, in UTC): three users with random quiet hours and preferred channels, up
to eighteen sends, schedules, cancels and ticks. Every delivery must agree (which message, on which
channel, at what time, in what order), and so must the time each held message is reported to go
at. In the test suite: 800 cases (530 sends held by quiet hours), all three agree. The old code could
not be run this way (no clock); its faults were shown by tests that fail on it. Ten planted faults
were caught on 300 cases: in Python the end hour counted as quiet (29 disagreed), due only after its
time (12), cancel doing nothing (59), urgent held too (59), no next day for the end (15), a held
message dropped (91); in TypeScript no next day (15) and `runDue` doing nothing (194); in Go `RunDue`
in reverse order (75) and a held message dropped (91).

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **All three: a message held by quiet hours was never sent.** It is now held and sent when they end, and the report says when.
- **TypeScript: a schedule more than 24.8 days ahead went at once** (`setTimeout` overflow).
- **All three: no clock could be given,** and nothing sent what was due at a given time (`run_due`, `runDue`, `RunDue`).

### Not fixed
- **Go: preferences leave messages on unless they say otherwise** (decided 30 Nov 2026, BUGS row 287). The field is `Disabled`; it replaced `Enabled`, whose zero value turned the messages of a user who only chose a channel off. Go code that set `Enabled: false` now sets `Disabled: true`; `Enabled: true` is simply left out.
