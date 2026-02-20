# SPEC: notification-system

## Purpose
Multi-channel notification delivery with templates, preferences, and batching. The "voice" organ — sends the right message to the right person via the right channel at the right time.

## Composed From (Level 3)
- `router` — channel selection and routing
- `queue` — delivery queue with retry
- `cache` — template and preference caching
- `worker` — parallel delivery across channels
- `store` — notification history and read status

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
- Batching: multiple notifications to same user can be batched (digest mode)
- Priority: urgent skips batching and rate limits
- User preferences: per-user channel preferences and quiet hours
- Quiet hours: non-urgent notifications delayed until quiet hours end
- Retry: failed deliveries retry with backoff per channel
- History: all sent notifications stored for audit and status tracking
- Delivery report: confirmation per channel (sent, failed, bounced)
- Schedule: send at a future time, cancellable
