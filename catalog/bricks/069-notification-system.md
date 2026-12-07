# 069 · notification-system

Level 4 (Systems) · family: Systems · introduced 2026-03-03

## What it is

Multi-channel notification delivery with templates, preferences, and batching. The "voice" organ — sends the right message to the right person via the right channel at the right time.

## Interface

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

## Built from

Imports, in the TypeScript code: [emitter](041-emitter.md) (level 2), [result](049-result.md) (level 2), [cache](055-cache.md) (level 3), [store](062-store.md) (level 3).

## Used by

[agent](071-agent.md) (level 5), [web-service](073-web-service.md) (level 5).

A change here reaches 7 bricks in all. Beyond the ones above, through them: [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

8 theorems in `proofs/lean/Uncode/Level4.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `notify_channel_order`: The channel is the one the message names, else the user's preferred one, else the default.
- `notify_urgent_goes_now`: An urgent message goes at once, quiet hours or not.
- `nQuiet_end`: Quiet hours never take their own end hour.
- `notify_never_in_quiet_hours`: A message that is not urgent never goes inside its user's quiet hours, and is held less than a day: it goes at `t`, or at the end of the quiet hours, within 24 hours.
- `notify_due_is_sent`: A message that is due at a tick, and is urgent or outside quiet hours then, is sent at that tick: a held message is not lost.
- `notify_cancelled_never_goes`: A cancelled message waits no more: after `cancel k`, nothing scheduled under `k` is left to go.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-4/notification-system` |
| Python | `implementations/python/level-4/notification-system` |
| Go | `implementations/go/level-4/notification-system` |
| Rust | `implementations/rust/level-4/src/notification_system.rs` |
| lunna | `implementations/lunna/level-4/notification_system.lunna` |
| Reasoning pattern | `implementations/reasoning/level-4/notification-system` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/notification_diff.py`, 800 cases.

## Faults found

7 rows in `BUGS.md`: 3 failed the spec as it stood, 3 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 284 to 287, 465, 495, 502.

## Spec

`specs/level-4/notification-system/SPEC.md`, `specs/level-4/notification-system/SCENARIOS.md`
