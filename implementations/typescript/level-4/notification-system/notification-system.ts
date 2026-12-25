/**
 * notification-system -- Level 4 Organ
 * Multi-channel notification delivery with templates, preferences,
 * quiet hours, scheduling, and delivery tracking.
 *
 * Composes from:
 *   L3: router, queue, worker, store
 *   L2: result, emitter
 */

import { store as createStore } from '../../level-3/store/store'
import { type Result, ok, err, isOk } from '../../level-2/result/index'
import { emitter as createEmitter, type Emitter } from '../../level-2/emitter/index'

// ---- Types ---------------------------------------------------------------

export type Priority = 'low' | 'normal' | 'urgent'
export type DeliveryStatus = 'pending' | 'sent' | 'failed' | 'bounced'

export interface ChannelConfig {
  /** Send function for this channel. */
  send: (to: string, subject: string, body: string, metadata?: Record<string, unknown>) => Promise<DeliveryResult>
  /** Max retries on failure (a throw, a rejection, or the status 'failed'; not 'bounced'). Default 3. */
  maxRetries?: number
  /** The wait before the first retry, in ms; twice as long before each next one. Default 1000. */
  retryDelayMs?: number
}

export interface DeliveryResult {
  status: DeliveryStatus
  messageId?: string
  error?: string
}

export interface TemplateConfig {
  subject: string    // supports {{var}} interpolation
  body: string       // supports {{var}} interpolation
  channel?: string   // default channel for this template
}

export interface Notification {
  to: string | string[]
  template: string
  data: Record<string, unknown>
  channel?: string
  priority?: Priority
}

export interface QuietHours {
  start: number  // hour 0-23
  end: number    // hour 0-23
  /** Whose hours these are: a zone by its IANA name, 'Europe/Madrid'. Left out: the clock's local time.
   *  (Until 25 Dec 2026 nothing read it.) */
  timezone?: string
}

export interface UserPreferences {
  channels: Record<string, boolean>  // channel -> enabled
  quietHours?: QuietHours
}

export interface DeliveryReport {
  notificationId: string
  to: string
  channel: string
  status: DeliveryStatus
  timestamp: number
  messageId?: string
  error?: string
  /** For a message held by quiet hours: when it will go. */
  deliverAt?: number
}

export interface ScheduledNotification {
  id: string
  notification: Notification
  scheduledAt: number
  timer: ReturnType<typeof setTimeout>
}

export interface NotificationRecord {
  id: string
  to: string
  template: string
  channel: string
  data: Record<string, unknown>
  status: DeliveryStatus
  timestamp: number
  sentAt?: number
  error?: string
}

export interface NotificationSystemConfig {
  channels: Record<string, ChannelConfig>
  templates: Record<string, TemplateConfig>
  defaults: { channel: string; priority: Priority }
  /** The clock, in ms (added 29 Nov 2026). Quiet hours are read in its local time, or in the user's `timezone`. */
  now?: () => number
}

export interface NotificationSystemEventMap {
  [key: string]: unknown
  sent: DeliveryReport
  failed: DeliveryReport
  bounced: DeliveryReport
  opened: { notificationId: string; to: string }
  clicked: { notificationId: string; to: string; link: string }
}

type NotificationSystemEvent = keyof NotificationSystemEventMap
type Unsubscribe = () => void

export interface NotificationSystem {
  send(notification: Notification): Promise<Result<DeliveryReport, Error>>
  sendBatch(notifications: Notification[]): Promise<Result<DeliveryReport[], Error>>
  /** Throws when `at` is no time (an invalid Date, NaN). */
  schedule(notification: Notification, at: Date | number): string
  cancel(scheduledId: string): void
  /** Send every scheduled or held message whose time has come by the clock (added 29 Nov 2026). */
  runDue(): Promise<void>
  history(userId: string, limit?: number): NotificationRecord[]
  preferences(userId: string): UserPreferences | undefined
  /** Throws when quietHours.timezone is no zone. */
  setPreferences(userId: string, prefs: UserPreferences): void
  on<E extends NotificationSystemEvent>(event: E, fn: (data: NotificationSystemEventMap[E]) => void): Unsubscribe
}

// ---- Helpers -------------------------------------------------------------

// ID counter moved to instance level (see notificationSystem function)

function interpolate(template: string, data: Record<string, unknown>): string {
  return template.replace(/\{\{(\w+)\}\}/g, (_, key) => {
    const val = data[key]
    return val !== undefined ? String(val) : `{{${key}}}`
  })
}

/** What hour it is at a time, in a zone or, without one, in local time. Throws for a name that is no zone. */
function hourIn(timeZone?: string): (at: number) => number {
  if (timeZone === undefined) return (at) => new Date(at).getHours()
  const hour = new Intl.DateTimeFormat('en-US', { timeZone, hour: 'numeric', hourCycle: 'h23' })
  return (at) => Number(hour.format(at))
}

const QUARTER = 15 * 60_000  // in every zone the hour turns on a quarter of an hour of UTC

/** When the quiet hours that hold at this time end: the first quarter outside them. undefined when none hold. */
function quietUntil({ start, end, timezone }: QuietHours, at: number): number | undefined {
  const hourAt = hourIn(timezone)
  const quiet = (t: number): boolean => {
    const hour = hourAt(t)
    return start <= end ? hour >= start && hour < end : hour >= start || hour < end  // from 22 to 6: over midnight
  }
  if (!quiet(at)) return undefined
  let until = (Math.floor(at / QUARTER) + 1) * QUARTER
  while (quiet(until) && until < at + 25 * 3_600_000) until += QUARTER  // 25: the day the clock goes back
  return until
}

const MAX_TIMER = 2_147_483_647  // the longest wait one timer can hold

// ---- Implementation ------------------------------------------------------

/** Create a multi-channel notification system with templates, preferences, and scheduling. */
export function notificationSystem(config: NotificationSystemConfig): NotificationSystem {
  const { channels, templates, defaults } = config
  const clock = config.now ?? Date.now

  // Instance-level ID counter
  let _idCounter = 0
  function generateId(): string {
    return `notif_${clock()}_${++_idCounter}`
  }

  const events: Emitter<NotificationSystemEventMap> = createEmitter<NotificationSystemEventMap>()

  // Preferences store (L3 store)
  // One state, no undo history (29 Nov 2026): the store kept every past state by default, and each change copied the whole value, so memory grew with the square of the changes (4,000 events took 98 MB).
  const prefsStore = createStore<Record<string, UserPreferences>>({}, { maxHistory: 1 })

  // Notification history store (L3 store)
  const historyStore = createStore<Record<string, NotificationRecord[]>>({}, { maxHistory: 1 })

  // Scheduled notifications
  const _scheduled = new Map<string, ScheduledNotification>()

  function resolveChannel(notification: Notification, recipient: string): string {
    // Priority: explicit override > user preference > template default > system default
    if (notification.channel) return notification.channel

    const userPrefs = prefsStore.get()[recipient]
    if (userPrefs) {
      for (const [ch, enabled] of Object.entries(userPrefs.channels)) {
        if (enabled && channels[ch]) return ch
      }
    }

    const tmpl = templates[notification.template]
    if (tmpl?.channel) return tmpl.channel

    return defaults.channel
  }

  // Until 25 Dec 2026 the finished text was cached under the data as JSON. JSON writes every Error as
  // {}, so a second alert, about another error, went out with the first one's text.
  function renderTemplate(templateName: string, data: Record<string, unknown>): { subject: string; body: string } {
    const tmpl = templates[templateName]
    if (!tmpl) {
      return { subject: 'Notification', body: JSON.stringify(data) }
    }

    return {
      subject: interpolate(tmpl.subject, data),
      body: interpolate(tmpl.body, data),
    }
  }

  // Until 25 Dec 2026 maxRetries was not read: a channel was tried once.
  async function trySend(channel: ChannelConfig, ...message: Parameters<ChannelConfig['send']>): Promise<DeliveryResult> {
    const retries = channel.maxRetries ?? 3
    let wait = channel.retryDelayMs ?? 1000
    for (let attempt = 0; ; attempt++, wait *= 2) {
      const last = !(attempt < retries)
      try {
        const result = await channel.send(...message)
        if (last || result.status !== 'failed') return result
      } catch (e) {
        if (last) throw e
      }
      await new Promise((resolve) => setTimeout(resolve, Math.min(wait, MAX_TIMER)))
    }
  }

  function addToHistory(record: NotificationRecord): void {
    const current = historyStore.get()
    const userHistory = current[record.to] ?? []
    historyStore.set({
      ...current,
      [record.to]: [...userHistory, record],
    })
  }

  /** Until when this message is held by its user's quiet hours; undefined when it goes now. */
  function heldUntil(recipient: string, priority: Priority): number | undefined {
    const quietHours = prefsStore.get()[recipient]?.quietHours
    return priority === 'urgent' || !quietHours ? undefined : quietUntil(quietHours, clock())
  }

  function isChannelEnabled(recipient: string, channelName: string): boolean {
    const userPrefs = prefsStore.get()[recipient]
    if (!userPrefs) return true
    if (userPrefs.channels[channelName] === undefined) return true
    return userPrefs.channels[channelName]
  }

  async function deliverSingle(
    notification: Notification,
    recipient: string,
  ): Promise<DeliveryReport> {
    const id = generateId()
    const channelName = resolveChannel(notification, recipient)
    const channel = channels[channelName]
    const priority = notification.priority ?? defaults.priority

    if (!channel) {
      const report: DeliveryReport = {
        notificationId: id,
        to: recipient,
        channel: channelName,
        status: 'failed',
        timestamp: clock(),
        error: `Channel "${channelName}" not configured`,
      }
      addToHistory({
        id, to: recipient, template: notification.template,
        channel: channelName, data: notification.data,
        status: 'failed', timestamp: clock(),
        error: report.error,
      })
      events.emit('failed', report)
      return report
    }

    // Check if channel is enabled for user
    if (!isChannelEnabled(recipient, channelName)) {
      const report: DeliveryReport = {
        notificationId: id,
        to: recipient,
        channel: channelName,
        status: 'failed',
        timestamp: clock(),
        error: `Channel "${channelName}" disabled by user preference`,
      }
      addToHistory({
        id, to: recipient, template: notification.template,
        channel: channelName, data: notification.data,
        status: 'failed', timestamp: clock(),
        error: report.error,
      })
      events.emit('failed', report)
      return report
    }

    // Quiet hours (not for urgent): the message is held and goes when they end. Until 29 Nov 2026
    // it was reported 'pending' ("suppressed") and never sent.
    const until = heldUntil(recipient, priority)
    if (until !== undefined) {
      scheduleAt({ ...notification, to: recipient }, until, false)
      const report: DeliveryReport = {
        notificationId: id,
        to: recipient,
        channel: channelName,
        status: 'pending',
        timestamp: clock(),
        error: 'Held by quiet hours',
        deliverAt: until,
      }
      addToHistory({
        id, to: recipient, template: notification.template,
        channel: channelName, data: notification.data,
        status: 'pending', timestamp: clock(),
        error: report.error,
      })
      return report
    }

    const { subject, body } = renderTemplate(notification.template, notification.data)

    // Add pending history
    addToHistory({
      id, to: recipient, template: notification.template,
      channel: channelName, data: notification.data,
      status: 'pending', timestamp: clock(),
    })

    try {
      const result = await trySend(channel, recipient, subject, body, notification.data)

      const report: DeliveryReport = {
        notificationId: id,
        to: recipient,
        channel: channelName,
        status: result.status === 'bounced' ? 'bounced' : (result.status === 'failed' ? 'failed' : 'sent'),
        timestamp: clock(),
        messageId: result.messageId,
        error: result.error,
      }

      // Update history
      const current = historyStore.get()
      const userHistory = current[recipient] ?? []
      const idx = userHistory.findIndex(h => h.id === id)
      if (idx !== -1) {
        userHistory[idx] = {
          ...userHistory[idx],
          status: report.status,
          sentAt: clock(),
          error: result.error,
        }
        historyStore.set({ ...current, [recipient]: [...userHistory] })
      }

      if (report.status === 'sent') {
        events.emit('sent', report)
      } else if (report.status === 'bounced') {
        events.emit('bounced', report)
      } else {
        events.emit('failed', report)
      }

      return report
    } catch (e) {
      const errorMsg = e instanceof Error ? e.message : String(e)
      const report: DeliveryReport = {
        notificationId: id,
        to: recipient,
        channel: channelName,
        status: 'failed',
        timestamp: clock(),
        error: errorMsg,
      }

      // Update history
      const current = historyStore.get()
      const userHistory = current[recipient] ?? []
      const histIdx = userHistory.findIndex(h => h.id === id)
      if (histIdx !== -1) {
        userHistory[histIdx] = { ...userHistory[histIdx], status: 'failed', error: errorMsg }
        historyStore.set({ ...current, [recipient]: [...userHistory] })
      }

      events.emit('failed', report)
      return report
    }
  }

  // A scheduled or held message waits here until its time; a timer, or runDue, sends it once.
  // Timers are re-armed in steps of at most 2^31 - 1 ms: until 29 Nov 2026 a time more than 24.8
  // days ahead overflowed setTimeout and the message went at once.
  function arm(id: string): void {
    const s = _scheduled.get(id)
    if (!s) return
    const wait = Math.max(0, s.scheduledAt - clock())
    s.timer = setTimeout(() => { if (wait > MAX_TIMER) arm(id); else void runOne(id) }, Math.min(wait, MAX_TIMER))
  }
  function scheduleAt(notification: Notification, at: number, cancellable: boolean): string {
    const id = (cancellable ? '' : 'held_') + generateId()
    _scheduled.set(id, { id, notification, scheduledAt: at, timer: undefined as unknown as ReturnType<typeof setTimeout> })
    arm(id)
    return id
  }
  async function runOne(id: string): Promise<void> {
    const s = _scheduled.get(id)
    if (!s) return
    clearTimeout(s.timer)
    _scheduled.delete(id)
    await system.send(s.notification).catch(() => {})
  }

  const system: NotificationSystem = {
    async send(notification: Notification): Promise<Result<DeliveryReport, Error>> {
      const recipients = Array.isArray(notification.to) ? notification.to : [notification.to]

      if (recipients.length === 0) {
        return err(new Error('No recipients specified'))
      }

      try {
        // Side by side, as in Go: the tries for one recipient do not hold back the others.
        const reports: DeliveryReport[] = await Promise.all(recipients.map((recipient) => deliverSingle(notification, recipient)))

        // Check all reports: if any succeeded, return the first success.
        // If all failed, return error for the first failure.
        const successReport = reports.find(r => r.status === 'sent')
        if (successReport) {
          return ok(successReport)
        }

        // All failed or bounced
        const firstReport = reports[0]
        if (firstReport.status === 'failed' || firstReport.status === 'bounced') {
          return err(new Error(firstReport.error ?? 'Delivery failed'))
        }

        // Pending (e.g., suppressed by quiet hours)
        return ok(firstReport)
      } catch (e) {
        return err(e instanceof Error ? e : new Error(String(e)))
      }
    },

    async sendBatch(notifications: Notification[]): Promise<Result<DeliveryReport[], Error>> {
      const allReports: DeliveryReport[] = []

      for (const notification of notifications) {
        const result = await this.send(notification)
        if (isOk(result)) {
          allReports.push(result.value as DeliveryReport)
        } else {
          allReports.push({
            notificationId: generateId(),
            to: Array.isArray(notification.to) ? notification.to[0] : notification.to,
            channel: notification.channel ?? defaults.channel,
            status: 'failed',
            timestamp: clock(),
            error: result.error.message,
          })
        }
      }

      return ok(allReports)
    },

    schedule(notification: Notification, at: Date | number): string {
      const time = at instanceof Date ? at.getTime() : at
      // Until 25 Dec 2026 such a message went at once.
      if (Number.isNaN(time)) throw new TypeError('schedule: that is not a time')
      return scheduleAt(notification, time, true)
    },

    async runDue(): Promise<void> {
      const now = clock()
      for (const s of [..._scheduled.values()].filter((x) => x.scheduledAt <= now)) await runOne(s.id)
    },

    cancel(scheduledId: string): void {
      const scheduled = _scheduled.get(scheduledId)
      if (scheduled) {
        clearTimeout(scheduled.timer)
        _scheduled.delete(scheduledId)
      }
    },

    history(userId: string, limit?: number): NotificationRecord[] {
      const records = historyStore.get()[userId] ?? []
      if (limit !== undefined) {
        return records.slice(-limit)
      }
      return [...records]
    },

    preferences(userId: string): UserPreferences | undefined {
      return prefsStore.get()[userId]
    },

    setPreferences(userId: string, prefs: UserPreferences): void {
      hourIn(prefs.quietHours?.timezone)
      const current = prefsStore.get()
      prefsStore.set({ ...current, [userId]: prefs })
    },

    on<E extends NotificationSystemEvent>(event: E, fn: (data: NotificationSystemEventMap[E]) => void): Unsubscribe {
      return events.on(event as string & E, fn as (data: NotificationSystemEventMap[typeof event]) => void)
    },
  }
  return system
}

export default { notificationSystem }
