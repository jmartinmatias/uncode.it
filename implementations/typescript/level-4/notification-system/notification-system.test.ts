/**
 * Test suite for notification-system -- Level 4
 */

import {
  notificationSystem,
  type NotificationSystem,
  type NotificationSystemConfig,
  type DeliveryReport,
  type DeliveryResult,
  type Notification,
  type UserPreferences,
} from './notification-system'
import { type Result, isOk } from '../../level-2/result/index'

// ---- Custom test runner --------------------------------------------------

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`  PASS: ${name}`) }
    else    { failed++; console.log(`  FAIL: ${name}`) }
  } catch (e) {
    failed++; console.log(`  FAIL: ${name} -- threw: ${e}`)
  }
}

function delay(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

// ---- Test helpers --------------------------------------------------------

function createTestConfig(overrides: Partial<NotificationSystemConfig> = {}): NotificationSystemConfig {
  const sent: { to: string; subject: string; body: string }[] = []

  return {
    channels: {
      email: {
        send: async (to, subject, body) => {
          sent.push({ to, subject, body })
          return { status: 'sent' as const, messageId: `msg_${Date.now()}` }
        },
      },
      sms: {
        send: async (to, subject, body) => {
          sent.push({ to, subject, body })
          return { status: 'sent' as const, messageId: `sms_${Date.now()}` }
        },
      },
      push: {
        send: async (to, subject, body) => {
          sent.push({ to, subject, body })
          return { status: 'sent' as const, messageId: `push_${Date.now()}` }
        },
      },
      webhook: {
        send: async (to, subject, body) => {
          sent.push({ to, subject, body })
          return { status: 'sent' as const, messageId: `wh_${Date.now()}` }
        },
      },
    },
    templates: {
      welcome: {
        subject: 'Welcome, {{name}}!',
        body: 'Hello {{name}}, welcome to {{app}}.',
      },
      alert: {
        subject: 'Alert: {{title}}',
        body: '{{message}}',
        channel: 'sms',
      },
      order: {
        subject: 'Order #{{orderId}} confirmed',
        body: 'Your order #{{orderId}} for {{item}} has been confirmed.',
      },
    },
    defaults: { channel: 'email', priority: 'normal' },
    ...overrides,
  }
}

// ---- Tests ---------------------------------------------------------------

async function run() {
  console.log('notification-system -- Level 4 tests\n')

  // -- Basic send --

  await test('sends a notification via default channel', async () => {
    const sentMessages: { to: string; subject: string; body: string }[] = []
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async (to, subject, body) => {
            sentMessages.push({ to, subject, body })
            return { status: 'sent', messageId: 'msg1' }
          },
        },
      },
    })

    const result = await ns.send({
      to: 'user@test.com',
      template: 'welcome',
      data: { name: 'Alice', app: 'TestApp' },
    })

    return (
      isOk(result) &&
      result.value.status === 'sent' &&
      sentMessages.length === 1 &&
      sentMessages[0].subject === 'Welcome, Alice!' &&
      sentMessages[0].body === 'Hello Alice, welcome to TestApp.'
    )
  })

  await test('sends to specific channel override', async () => {
    const smsMessages: string[] = []
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async () => ({ status: 'sent', messageId: 'e1' }),
        },
        sms: {
          send: async (to) => {
            smsMessages.push(to)
            return { status: 'sent', messageId: 's1' }
          },
        },
      },
    })

    const result = await ns.send({
      to: 'user1',
      template: 'welcome',
      data: { name: 'Bob', app: 'App' },
      channel: 'sms',
    })

    return isOk(result) && smsMessages.length === 1 && smsMessages[0] === 'user1'
  })

  // -- Template interpolation --

  await test('template variables are interpolated', async () => {
    const captured: { subject: string; body: string }[] = []
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async (_, subject, body) => {
            captured.push({ subject, body })
            return { status: 'sent', messageId: 'm1' }
          },
        },
      },
    })

    await ns.send({
      to: 'user@test.com',
      template: 'order',
      data: { orderId: '12345', item: 'Widget' },
    })

    return (
      captured.length === 1 &&
      captured[0].subject === 'Order #12345 confirmed' &&
      captured[0].body === 'Your order #12345 for Widget has been confirmed.'
    )
  })

  await test('missing template variables are left as-is', async () => {
    const captured: { body: string }[] = []
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async (_, _s, body) => {
            captured.push({ body })
            return { status: 'sent', messageId: 'm1' }
          },
        },
      },
    })

    await ns.send({
      to: 'user@test.com',
      template: 'welcome',
      data: { name: 'Charlie' }, // missing 'app'
    })

    return captured[0].body === 'Hello Charlie, welcome to {{app}}.'
  })

  // -- Multiple recipients --

  await test('sends to multiple recipients', async () => {
    const recipients: string[] = []
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async (to) => {
            recipients.push(to)
            return { status: 'sent', messageId: 'm1' }
          },
        },
      },
    })

    const result = await ns.send({
      to: ['user1@test.com', 'user2@test.com', 'user3@test.com'],
      template: 'welcome',
      data: { name: 'Team', app: 'App' },
    })

    return isOk(result) && recipients.length === 3
  })

  // -- Batch send --

  await test('sendBatch sends multiple notifications', async () => {
    const recipients: string[] = []
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async (to) => {
            recipients.push(to)
            return { status: 'sent', messageId: 'm1' }
          },
        },
      },
    })

    const result = await ns.sendBatch([
      { to: 'user1', template: 'welcome', data: { name: 'A', app: 'X' } },
      { to: 'user2', template: 'welcome', data: { name: 'B', app: 'Y' } },
    ])

    return isOk(result) && result.value.length === 2 && recipients.length === 2
  })

  // -- User preferences --

  await test('user preferences are stored and retrieved', () => {
    const ns = notificationSystem(createTestConfig())

    ns.setPreferences('user1', {
      channels: { email: true, sms: false },
    })

    const prefs = ns.preferences('user1')
    return prefs !== undefined && prefs.channels.email === true && prefs.channels.sms === false
  })

  await test('preferences returns undefined for unknown user', () => {
    const ns = notificationSystem(createTestConfig())
    return ns.preferences('unknown') === undefined
  })

  await test('user preferred channel is used when no explicit override', async () => {
    const channelUsed: string[] = []
    const ns = notificationSystem({
      channels: {
        email: {
          send: async () => { channelUsed.push('email'); return { status: 'sent' } },
        },
        sms: {
          send: async () => { channelUsed.push('sms'); return { status: 'sent' } },
        },
      },
      templates: {
        test: { subject: 'Test', body: 'Body' },
      },
      defaults: { channel: 'email', priority: 'normal' },
    })

    ns.setPreferences('user1', {
      channels: { sms: true, email: false },
    })

    await ns.send({ to: 'user1', template: 'test', data: {} })
    return channelUsed.length === 1 && channelUsed[0] === 'sms'
  })

  await test('disabled channel in preferences causes failure', async () => {
    const ns = notificationSystem({
      channels: {
        email: {
          send: async () => ({ status: 'sent' as const }),
        },
      },
      templates: {
        test: { subject: 'Test', body: 'Body' },
      },
      defaults: { channel: 'email', priority: 'normal' },
    })

    ns.setPreferences('user1', {
      channels: { email: false },
    })

    // Force channel to email
    const result = await ns.send({ to: 'user1', template: 'test', data: {}, channel: 'email' })
    // Should fail because user disabled email
    return isOk(result) === false || result.value.status === 'failed'
  })

  // -- Template channel default --

  await test('template default channel is used', async () => {
    const channelUsed: string[] = []
    const ns = notificationSystem({
      channels: {
        email: {
          send: async () => { channelUsed.push('email'); return { status: 'sent' } },
        },
        sms: {
          send: async () => { channelUsed.push('sms'); return { status: 'sent' } },
        },
      },
      templates: {
        alert: { subject: 'Alert', body: 'Alert body', channel: 'sms' },
      },
      defaults: { channel: 'email', priority: 'normal' },
    })

    await ns.send({ to: 'user1', template: 'alert', data: {} })
    return channelUsed.length === 1 && channelUsed[0] === 'sms'
  })

  // -- Delivery failure --

  await test('handles delivery failure gracefully', async () => {
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          retryDelayMs: 1, send: async () => { throw new Error('SMTP error') },
        },
      },
    })

    const result = await ns.send({
      to: 'user@test.com',
      template: 'welcome',
      data: { name: 'X', app: 'Y' },
    })

    return !isOk(result)
  })

  await test('bounced status is reported', async () => {
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async () => ({ status: 'bounced' as const, error: 'Invalid address' }),
        },
      },
    })

    const bouncedEvents: DeliveryReport[] = []
    ns.on('bounced', r => bouncedEvents.push(r))

    await ns.send({
      to: 'bad@test.com',
      template: 'welcome',
      data: { name: 'X', app: 'Y' },
    })

    return bouncedEvents.length === 1 && bouncedEvents[0].status === 'bounced'
  })

  // -- History --

  await test('notification history is tracked', async () => {
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async () => ({ status: 'sent' as const, messageId: 'm1' }),
        },
      },
    })

    await ns.send({ to: 'user1', template: 'welcome', data: { name: 'A', app: 'B' } })
    await ns.send({ to: 'user1', template: 'order', data: { orderId: '1', item: 'X' } })
    await ns.send({ to: 'user2', template: 'welcome', data: { name: 'C', app: 'D' } })

    const h1 = ns.history('user1')
    const h2 = ns.history('user2')
    return h1.length >= 2 && h2.length >= 1
  })

  await test('history limit works', async () => {
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async () => ({ status: 'sent' as const, messageId: 'm1' }),
        },
      },
    })

    await ns.send({ to: 'user1', template: 'welcome', data: { name: 'A', app: 'B' } })
    await ns.send({ to: 'user1', template: 'order', data: { orderId: '1', item: 'X' } })
    await ns.send({ to: 'user1', template: 'welcome', data: { name: 'A', app: 'C' } })

    const limited = ns.history('user1', 2)
    return limited.length === 2
  })

  await test('history returns empty for unknown user', () => {
    const ns = notificationSystem(createTestConfig())
    return ns.history('nobody').length === 0
  })

  // -- Events --

  await test('emits sent event on successful delivery', async () => {
    const sentEvents: DeliveryReport[] = []
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async () => ({ status: 'sent' as const, messageId: 'm1' }),
        },
      },
    })

    ns.on('sent', r => sentEvents.push(r))

    await ns.send({ to: 'user1', template: 'welcome', data: { name: 'A', app: 'B' } })
    return sentEvents.length === 1 && sentEvents[0].status === 'sent'
  })

  await test('emits failed event on delivery failure', async () => {
    const failedEvents: DeliveryReport[] = []
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          retryDelayMs: 1, send: async () => { throw new Error('fail') },
        },
      },
    })

    ns.on('failed', r => failedEvents.push(r))

    await ns.send({ to: 'user1', template: 'welcome', data: { name: 'A', app: 'B' } })
    return failedEvents.length === 1 && failedEvents[0].status === 'failed'
  })

  // -- Scheduling --

  await test('schedule sends notification at future time', async () => {
    const sentTimes: number[] = []
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async () => {
            sentTimes.push(Date.now())
            return { status: 'sent' as const, messageId: 'm1' }
          },
        },
      },
    })

    const before = Date.now()
    ns.schedule(
      { to: 'user1', template: 'welcome', data: { name: 'A', app: 'B' } },
      Date.now() + 50,
    )

    await delay(120)
    return sentTimes.length === 1 && sentTimes[0] - before >= 40
  })

  await test('cancel prevents scheduled notification', async () => {
    const sentCount = { value: 0 }
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async () => {
            sentCount.value++
            return { status: 'sent' as const, messageId: 'm1' }
          },
        },
      },
    })

    const id = ns.schedule(
      { to: 'user1', template: 'welcome', data: { name: 'A', app: 'B' } },
      Date.now() + 50,
    )

    ns.cancel(id)
    await delay(100)
    return sentCount.value === 0
  })

  await test('cancel with invalid id is harmless', () => {
    const ns = notificationSystem(createTestConfig())
    ns.cancel('nonexistent')
    return true
  })

  // -- Unknown channel --

  await test('unknown channel results in failure', async () => {
    const ns = notificationSystem(createTestConfig())

    const result = await ns.send({
      to: 'user1',
      template: 'welcome',
      data: { name: 'A', app: 'B' },
      channel: 'carrier-pigeon',
    })

    return !isOk(result)
  })

  // -- Unknown template --

  await test('unknown template uses fallback rendering', async () => {
    const captured: { body: string }[] = []
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async (_, _s, body) => {
            captured.push({ body })
            return { status: 'sent' as const, messageId: 'm1' }
          },
        },
      },
    })

    await ns.send({
      to: 'user1',
      template: 'nonexistent',
      data: { key: 'value' },
    })

    return captured.length === 1 && captured[0].body.includes('value')
  })

  // -- DeliveryReport shape --

  await test('delivery report has expected fields', async () => {
    const ns = notificationSystem({
      ...createTestConfig(),
      channels: {
        email: {
          send: async () => ({ status: 'sent' as const, messageId: 'abc123' }),
        },
      },
    })

    const result = await ns.send({
      to: 'user@test.com',
      template: 'welcome',
      data: { name: 'X', app: 'Y' },
    })

    if (!isOk(result)) return false
    const r = result.value
    return (
      typeof r.notificationId === 'string' &&
      r.to === 'user@test.com' &&
      r.channel === 'email' &&
      r.status === 'sent' &&
      typeof r.timestamp === 'number' &&
      r.messageId === 'abc123'
    )
  })

  // -- Empty recipients --

  await test('empty recipients array returns error', async () => {
    const ns = notificationSystem(createTestConfig())
    const result = await ns.send({
      to: [],
      template: 'welcome',
      data: { name: 'A', app: 'B' },
    })
    return !isOk(result)
  })

  // -- Found while writing the notification rules (29 Nov 2026) --

  function recorder() {
    const got: { to: string; at: number }[] = []
    let now = new Date(2026, 10, 29, 23, 0, 0).getTime() // 23:00 local
    const ch = { send: async (to: string) => { got.push({ to, at: now }); return { status: 'sent' as const, messageId: 'm' } } }
    const ns = notificationSystem(createTestConfig({ channels: { email: ch, sms: ch, push: ch, webhook: ch }, now: () => now }))
    return { got, ns, setNow: (t: number) => { now = t }, now: () => now }
  }

  await test('a message held by quiet hours goes when they end', async () => {
    const r = recorder()
    r.ns.setPreferences('u', { channels: { email: true }, quietHours: { start: 22, end: 7 } })
    await r.ns.send({ to: ['u'], template: 'welcome', data: { name: 'A', app: 'B' } })
    if (r.got.length !== 0) return false
    r.setNow(new Date(2026, 10, 30, 6, 59).getTime()); await r.ns.runDue()
    if (r.got.length !== 0) return false
    r.setNow(new Date(2026, 10, 30, 7, 0).getTime()); await r.ns.runDue(); await r.ns.runDue()
    return (r.got.length as number) === 1 && r.got[0]!.to === 'u'
  })

  // Until 25 Dec 2026 a timezone was taken and not read: the hours were those of the machine.
  type Quiet = { start: number; end: number; timezone?: string }
  /** What becomes of a message sent at a time to a user with these quiet hours: when it is said to go, and when it went. */
  async function sentAt(at: number, quietHours: Quiet, priority: 'normal' | 'urgent' = 'normal'): Promise<{ said?: number; went: number }> {
    let now = at, went = -1
    const ns = notificationSystem(createTestConfig({ channels: { email: { send: async () => { went = now; return { status: 'sent' as const } } } }, now: () => now }))
    ns.setPreferences('u', { channels: { email: true }, quietHours })
    const r = await ns.send({ to: 'u', template: 'welcome', data: { name: 'A', app: 'B' }, priority })
    if (!isOk(r)) throw new Error('not sent')
    const said = r.value.deliverAt
    if (said !== undefined) {
      now = said - 1; await ns.runDue()
      if (went !== -1) throw new Error('it went inside the quiet hours')
      now = said; await ns.runDue()
    }
    return { said, went }
  }

  await test('quiet hours are read in the zone the user named', async () => {
    const cases: [string, string, number, number, string | null][] = [
      ['2026-12-25T04:00:00Z', 'America/New_York', 22, 7, '2026-12-25T12:00:00Z'], // 23:00 there
      ['2026-12-25T04:00:00Z', 'Asia/Tokyo', 22, 7, null],                         // 13:00 there
      ['2026-12-24T16:29:59Z', 'Asia/Kathmandu', 22, 7, '2026-12-25T01:15:00Z'],   // 22:14, five hours and three quarters ahead
      ['2026-12-24T16:14:59Z', 'Asia/Kathmandu', 22, 7, null],                     // 21:59
      ['2026-12-25T01:15:00Z', 'Asia/Kathmandu', 22, 7, null],                     // 07:00: they are over
      ['2026-03-28T22:30:00Z', 'Europe/Madrid', 22, 7, '2026-03-29T05:00:00Z'],    // the night of 23 hours
      ['2026-03-28T22:30:00Z', 'Europe/Madrid', 22, 2, '2026-03-29T01:00:00Z'],    // there was no two o'clock: three
      ['2026-10-24T21:30:00Z', 'Europe/Madrid', 22, 7, '2026-10-25T06:00:00Z'],    // the night of 25 hours
      ['2026-12-25T11:00:00Z', 'UTC', 9, 17, '2026-12-25T17:00:00Z'],              // not over midnight
      ['2026-12-25T11:00:00Z', 'UTC', 9, 9, null],                                 // no hours at all
    ]
    for (const [at, timezone, start, end, until] of cases) {
      const t = Date.parse(at), r = await sentAt(t, { start, end, timezone }), want = until === null ? t : Date.parse(until)
      if (r.went !== want || r.said !== (until === null ? undefined : want)) throw new Error(`${at} ${timezone} ${start}-${end}: ${JSON.stringify(r)}`)
    }
    const night = Date.parse('2026-12-25T04:00:00Z')
    return (await sentAt(night, { start: 22, end: 7, timezone: 'America/New_York' }, 'urgent')).went === night
  })

  await test('a held message goes in the first minute outside the quiet hours, in any zone, on any day', async () => {
    let seed = 11
    const roll = (n: number): number => (seed = (seed * 48271) % 2147483647) % n
    const zones = [undefined, 'Europe/Madrid', 'America/New_York', 'Australia/Lord_Howe', 'Asia/Kathmandu', 'America/St_Johns', 'Pacific/Apia', 'UTC']
    let held = 0
    for (let n = 0; n < 240; n++) {
      const timezone = zones[n % zones.length], start = roll(24), end = roll(24)
      const turn = [Date.parse('2026-03-29T01:00:00Z'), Date.parse('2026-10-25T01:00:00Z'), Date.parse('2026-04-04T15:00:00Z'), Date.parse('2026-01-01T00:00:00Z') + roll(365) * 86_400_000][n % 4]!
      const at = turn + (roll(2880) - 1440) * 60_000
      const clock = new Intl.DateTimeFormat('en-GB', { timeZone: timezone, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
      const quiet = (t: number): boolean => {
        const h = parseInt(clock.format(t), 10)
        return start < end ? h >= start && h < end : start > end && (h >= start || h < end)
      }
      let want = at
      while (quiet(want)) want += 60_000
      const r = await sentAt(at, { start, end, timezone })
      if (r.went !== want) throw new Error(`${new Date(at).toISOString()} ${timezone} ${start}-${end}: ${new Date(r.went).toISOString()} for ${new Date(want).toISOString()}`)
      held += Number(want !== at)
    }
    return held > 60
  })

  await test('a zone that does not exist is refused, and the preferences stay as they were', async () => {
    const ns = notificationSystem(createTestConfig()), before = { channels: { email: true } }
    ns.setPreferences('u', before)
    for (const timezone of ['Europe/Nowhere', '', '22:00']) {
      let refused = false
      try { ns.setPreferences('u', { ...before, quietHours: { start: 22, end: 7, timezone } }) } catch (e) { refused = e instanceof RangeError }
      if (!refused) throw new Error(`${JSON.stringify(timezone)} was taken`)
    }
    return JSON.stringify(ns.preferences('u')) === JSON.stringify(before)
  })

  // Added 25 Dec 2026, each failing on the code before.
  await test('two messages whose data is the same as JSON keep their own text', async () => {
    const bodies: string[] = []
    const ns = notificationSystem({
      channels: { mail: { send: async (_to, _subject, body) => { bodies.push(body); return { status: 'sent' as const } } } },
      templates: { alert: { subject: 'alert', body: 'failed: {{error}}' } },
      defaults: { channel: 'mail', priority: 'normal' },
    })
    for (const error of [new Error('disk full'), new Error('login refused'), NaN, null, 10n]) {
      await ns.send({ to: 'ann', template: 'alert', data: { error } })
    }
    return bodies.join(' | ') === 'failed: Error: disk full | failed: Error: login refused | failed: NaN | failed: null | failed: 10'
  })

  await test('a failed delivery is tried again, as often as maxRetries says, with a growing wait', async () => {
    const seen: string[] = []
    const failing: [string, () => Promise<{ status: 'sent' | 'failed' | 'bounced'; error?: string }>][] = [
      ['throws', async () => { throw new Error('busy') }],
      ['failed', async () => ({ status: 'failed', error: 'busy' })],
      ['bounced', async () => ({ status: 'bounced', error: 'no such address' })],
    ]
    for (const [name, send] of failing) {
      for (const maxRetries of [undefined, 2, 0, -1, NaN]) {
        let tries = 0
        const at: number[] = []
        const ns = notificationSystem({
          channels: { mail: { maxRetries, retryDelayMs: 4, send: async () => { tries++; at.push(performance.now()); return send() } } },
          templates: {}, defaults: { channel: 'mail', priority: 'normal' },
        })
        const r = await ns.send({ to: 'ann', template: 't', data: {} })
        const waited = at.length < 3 || at[2] - at[1] >= 7
        seen.push(`${name} ${tries} ${r.kind}${waited ? '' : ' too soon'}`)
      }
    }
    let tries = 0
    const events: string[] = []
    const ns = notificationSystem({
      channels: { mail: { retryDelayMs: 1, send: async () => { if (++tries < 3) throw new Error('busy'); return { status: 'sent' as const } } } },
      templates: {}, defaults: { channel: 'mail', priority: 'normal' },
    })
    ns.on('sent', () => { events.push('sent') })
    ns.on('failed', () => { events.push('failed') })
    const r = await ns.send({ to: 'ann', template: 't', data: {} })
    return seen.join() === ['throws 4 err', 'throws 3 err', 'throws 1 err', 'throws 1 err', 'throws 1 err',
      'failed 4 err', 'failed 3 err', 'failed 1 err', 'failed 1 err', 'failed 1 err',
      'bounced 1 err', 'bounced 1 err', 'bounced 1 err', 'bounced 1 err', 'bounced 1 err'].join()
      && r.kind === 'ok' && tries === 3 && events.join() === 'sent' && ns.history('ann').length === 1
  })

  await test('the tries for one recipient do not hold back the others', async () => {
    const calls: string[] = []
    const ns = notificationSystem({
      channels: { mail: { maxRetries: 1, retryDelayMs: 1, send: async (to) => { calls.push(to); if (to === 'gone') throw new Error('no'); return { status: 'sent' as const } } } },
      templates: {}, defaults: { channel: 'mail', priority: 'normal' },
    })
    const r = await ns.send({ to: ['gone', 'ann', 'bob'], template: 't', data: {} })
    return r.kind === 'ok' && calls.join() === 'gone,ann,bob,gone'
  })

  await test('schedule refuses what is not a time', async () => {
    let sent = 0
    const ns = notificationSystem({
      channels: { mail: { send: async () => { sent++; return { status: 'sent' as const } } } },
      templates: {}, defaults: { channel: 'mail', priority: 'normal' },
    })
    let refused = 0
    for (const at of [new Date('no date'), NaN]) {
      try { ns.schedule({ to: 'ann', template: 't', data: {} }, at) } catch { refused++ }
    }
    await new Promise((r) => setTimeout(r, 10))
    return refused === 2 && sent === 0
  })

  await test('a schedule a month ahead does not fire at once', async () => {
    const r = recorder()
    const id = r.ns.schedule({ to: ['u'], template: 'welcome', data: { name: 'A', app: 'B' } }, r.now() + 30 * 24 * 3600 * 1000)
    await delay(30)
    const ok = r.got.length === 0
    r.ns.cancel(id)
    return ok
  })

  // -- Summary --
  console.log(`\n${passed} passed, ${failed} failed, ${passed + failed} total`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 }).catch(e => { console.error(e); process.exit(1) })
