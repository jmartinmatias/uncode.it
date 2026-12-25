/**
 * state-machine — Level 3 test suite
 */

import { stateMachine } from './state-machine'

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) {
      console.log(`  ✓ ${name}`)
      passed++
    } else {
      console.error(`  ✗ ${name} — returned false`)
      failed++
    }
  } catch (e) {
    console.error(`  ✗ ${name} — threw: ${e}`)
    failed++
  }
}

// ─── Shared config factory ────────────────────────────────────────────────────

function trafficLight() {
  return stateMachine({
    initial: 'red',
    states: {
      red: { on: { NEXT: 'green' } },
      green: { on: { NEXT: 'yellow' } },
      yellow: { on: { NEXT: 'red' } },
    },
  })
}

function counter() {
  return stateMachine({
    initial: 'idle',
    context: { count: 0 },
    states: {
      idle: {
        on: {
          START: 'active',
        },
      },
      active: {
        on: {
          INCREMENT: {
            target: 'active',
            action: (ctx) => { ctx.count++ },
          },
          DECREMENT: {
            target: 'active',
            action: (ctx) => { ctx.count-- },
          },
          RESET: {
            target: 'active',
            action: (ctx) => { ctx.count = 0 },
          },
          STOP: 'idle',
        },
      },
    },
  })
}

async function run() {
  console.log('\nstate-machine — Level 3\n')

  // ── Basic transition ──────────────────────────────────────────────────────
  await test('basic transition moves to new state', () => {
    const m = trafficLight()
    const result = m.send('NEXT')
    return result.kind === 'ok' && m.state() === 'green'
  })

  await test('state() returns current state', () => {
    const m = trafficLight()
    return m.state() === 'red'
  })

  await test('multiple transitions work sequentially', () => {
    const m = trafficLight()
    m.send('NEXT') // → green
    m.send('NEXT') // → yellow
    m.send('NEXT') // → red
    return m.state() === 'red'
  })

  // ── Invalid event returns error ────────────────────────────────────────────
  await test('invalid event returns error Result', () => {
    const m = trafficLight()
    const result = m.send('UNKNOWN_EVENT')
    return result.kind === 'err' && result.error instanceof Error
  })

  await test('invalid event does not change state', () => {
    const m = trafficLight()
    m.send('INVALID')
    return m.state() === 'red'
  })

  // ── Guard blocks transition ────────────────────────────────────────────────
  await test('guard returning false blocks transition', () => {
    const m = stateMachine({
      initial: 'locked',
      context: { pinCorrect: false },
      states: {
        locked: {
          on: {
            UNLOCK: {
              target: 'unlocked',
              guard: (ctx) => ctx.pinCorrect,
            },
          },
        },
        unlocked: {},
      },
    })
    const result = m.send('UNLOCK')
    return result.kind === 'err' && m.state() === 'locked'
  })

  await test('guard returning true allows transition', () => {
    const m = stateMachine({
      initial: 'locked',
      context: { pinCorrect: true },
      states: {
        locked: {
          on: {
            UNLOCK: {
              target: 'unlocked',
              guard: (ctx) => ctx.pinCorrect,
            },
          },
        },
        unlocked: {},
      },
    })
    const result = m.send('UNLOCK')
    return result.kind === 'ok' && m.state() === 'unlocked'
  })

  // ── Action modifies context ────────────────────────────────────────────────
  await test('action modifies context during transition', () => {
    const m = counter()
    m.send('START')
    m.send('INCREMENT')
    m.send('INCREMENT')
    return (m.context() as { count: number }).count === 2
  })

  await test('action receives payload', () => {
    const captured: unknown[] = []
    const m = stateMachine({
      initial: 'a',
      states: {
        a: {
          on: {
            GO: {
              target: 'b',
              action: (ctx, payload) => { captured.push(payload) },
            },
          },
        },
        b: {},
      },
    })
    m.send('GO', 'hello payload')
    return captured.length === 1 && captured[0] === 'hello payload'
  })

  // ── Entry/exit effects ─────────────────────────────────────────────────────
  await test('exit effect fires when leaving a state', () => {
    const fired: string[] = []
    const m = stateMachine({
      initial: 'a',
      states: {
        a: {
          on: { GO: 'b' },
          exit: () => fired.push('exit-a'),
        },
        b: {},
      },
    })
    m.send('GO')
    return fired.includes('exit-a')
  })

  await test('entry effect fires when entering a state', () => {
    const fired: string[] = []
    const m = stateMachine({
      initial: 'a',
      states: {
        a: { on: { GO: 'b' } },
        b: {
          entry: () => fired.push('entry-b'),
        },
      },
    })
    m.send('GO')
    return fired.includes('entry-b')
  })

  await test('exit fires before entry on transition', () => {
    const order: string[] = []
    const m = stateMachine({
      initial: 'a',
      states: {
        a: {
          on: { GO: 'b' },
          exit: () => order.push('exit-a'),
        },
        b: {
          entry: () => order.push('entry-b'),
        },
      },
    })
    m.send('GO')
    return order[0] === 'exit-a' && order[1] === 'entry-b'
  })

  // ── can() ─────────────────────────────────────────────────────────────────
  await test('can() returns true when transition exists', () => {
    const m = trafficLight()
    return m.can('NEXT') === true
  })

  await test('can() returns false for undefined event', () => {
    const m = trafficLight()
    return m.can('JUMP') === false
  })

  await test('can() returns false when guard fails', () => {
    const m = stateMachine({
      initial: 'locked',
      context: { pinCorrect: false },
      states: {
        locked: {
          on: {
            UNLOCK: {
              target: 'unlocked',
              guard: (ctx) => ctx.pinCorrect,
            },
          },
        },
        unlocked: {},
      },
    })
    return m.can('UNLOCK') === false
  })

  await test('can() returns true when guard passes', () => {
    const m = stateMachine({
      initial: 'locked',
      context: { pinCorrect: true },
      states: {
        locked: {
          on: {
            UNLOCK: {
              target: 'unlocked',
              guard: (ctx) => ctx.pinCorrect,
            },
          },
        },
        unlocked: {},
      },
    })
    return m.can('UNLOCK') === true
  })

  // ── matches() ─────────────────────────────────────────────────────────────
  await test('matches() returns true for current state', () => {
    const m = trafficLight()
    return m.matches('red') === true
  })

  await test('matches() returns false for other states', () => {
    const m = trafficLight()
    return m.matches('green') === false
  })

  // ── Event listener / on() ─────────────────────────────────────────────────
  await test('on() listener notified on transition', () => {
    const events: unknown[] = []
    const m = trafficLight()
    m.on('transition', (data) => events.push(data))
    m.send('NEXT')
    return (
      events.length === 1 &&
      (events[0] as { from: string }).from === 'red' &&
      (events[0] as { to: string }).to === 'green'
    )
  })

  await test('on() unsubscribe stops notifications', () => {
    const events: unknown[] = []
    const m = trafficLight()
    const unsub = m.on('transition', (data) => events.push(data))
    m.send('NEXT')
    unsub()
    m.send('NEXT')
    return events.length === 1
  })

  await test('transition event includes event name', () => {
    const events: unknown[] = []
    const m = trafficLight()
    m.on('transition', (data) => events.push(data))
    m.send('NEXT')
    return (events[0] as { event: string }).event === 'NEXT'
  })

  // ── reset() ───────────────────────────────────────────────────────────────
  await test('reset() returns to initial state', () => {
    const m = trafficLight()
    m.send('NEXT')
    m.send('NEXT')
    m.reset()
    return m.state() === 'red'
  })

  await test('reset() restores initial context', () => {
    const m = counter()
    m.send('START')
    m.send('INCREMENT')
    m.send('INCREMENT')
    m.reset()
    return (m.context() as { count: number }).count === 0
  })

  // ── toJSON() ──────────────────────────────────────────────────────────────
  await test('toJSON() returns state and context', () => {
    const m = counter()
    m.send('START')
    m.send('INCREMENT')
    const json = m.toJSON()
    return json.state === 'active' && (json.context as { count: number }).count === 1
  })

  // ── Determinism ───────────────────────────────────────────────────────────
  await test('same inputs produce same state (deterministic)', () => {
    function run() {
      const m = trafficLight()
      m.send('NEXT')
      m.send('NEXT')
      return m.state()
    }
    return run() === run()
  })

  // ── Rules proved in Lean (state-machine section of proofs/lean/Uncode/Level3.lean), about a
  // model. These tests hold this code to them; they do not prove the code.
  type Ctx = { n: number; ready: boolean; log: string[] }
  const doorConfig = () => ({
    initial: 'closed',
    context: { n: 0, ready: false, log: [] as string[] },
    states: {
      closed: { exit: (c: Ctx) => { c.log.push('exit closed') }, on: {
        OPEN: { target: 'open', guard: (c: Ctx) => c.ready, action: (c: Ctx) => { c.n++; c.log.push('action') } },
        ARM: { target: 'closed', action: (c: Ctx) => { c.ready = true } },
        LOST: 'nowhere', BAD: 'toString' } },
      open: { entry: (c: Ctx) => { c.log.push('enter open') }, on: { CLOSE: 'closed' } },
      sealed: {},
    },
  })
  const door = (saved?: { state: string; context?: Ctx }) => stateMachine<Ctx>(doorConfig() as never, saved)
  const isOk = (r: unknown) => (r as { kind: string }).kind === 'ok'
  const snap = (m: ReturnType<typeof door>) => JSON.stringify(m.toJSON())

  await test('R1: can and send never disagree, for every event in every state', () => {
    const events = ['OPEN', 'ARM', 'LOST', 'BAD', 'CLOSE', 'toString', 'constructor', '__proto__', 'nope']
    for (const prep of [[], ['ARM'], ['ARM', 'OPEN']]) {
      for (const e of events) {
        const m = door(); prep.forEach(p => m.send(p))
        const can = m.can(e)
        if (can !== isOk(m.send(e))) return false
      }
    }
    return true
  })
  await test('R2: a refused event changes nothing: not the state, not the context', () => {
    for (const e of ['OPEN', 'LOST', 'BAD', 'toString', 'nope']) {
      const m = door(); const before = snap(m)
      if (isOk(m.send(e)) || snap(m) !== before) return false
    }
    return true
  })
  await test('R3: the machine never leaves the states that are defined', () => {
    const m = door(); const known = ['closed', 'open', 'sealed']
    for (const e of ['BAD', 'LOST', 'ARM', 'OPEN', 'toString', 'CLOSE', 'constructor', 'OPEN', 'LOST']) {
      m.send(e); if (!known.includes(m.state())) return false
    }
    let refusedInitial = false
    try { stateMachine({ initial: 'constructor', states: {} }) } catch { refusedInitial = true }
    return refusedInitial
  })
  await test('R4: on an accepted event: leave, then the action, then enter', () => {
    const m = door(); m.send('ARM'); m.send('OPEN')
    return JSON.stringify(m.context().log) === JSON.stringify(['exit closed', 'exit closed', 'action', 'enter open']) && m.context().n === 1
  })
  await test('R5: a state with no way out is final', () => {
    const m = door({ state: 'sealed' }); const before = snap(m)
    for (const e of ['OPEN', 'ARM', 'CLOSE', 'LOST']) m.send(e)
    return snap(m) === before
  })
  await test('R6: one notice per accepted event, each an arrow of the table', () => {
    const m = door(); const notices: { from: string; to: string; event: string }[] = []
    m.on('transition', n => notices.push(n))
    const sent = ['OPEN', 'ARM', 'LOST', 'OPEN', 'OPEN', 'CLOSE', 'nope']
    const accepted = sent.filter(e => isOk(m.send(e)))
    return notices.length === accepted.length && JSON.stringify(notices.map(n => n.event)) === JSON.stringify(accepted)
      && JSON.stringify(notices.map(n => n.from + '>' + n.to)) === JSON.stringify(['closed>closed', 'closed>open', 'open>closed'])
  })
  await test('R7: a machine saved and resumed ends where the uninterrupted one does', () => {
    const events = ['ARM', 'OPEN', 'CLOSE', 'ARM', 'OPEN']
    const whole = door(); events.forEach(e => whole.send(e))
    const first = door(); events.slice(0, 2).forEach(e => first.send(e))
    const resumed = door(JSON.parse(JSON.stringify(first.toJSON()))); events.slice(2).forEach(e => resumed.send(e))
    let refused = false
    try { door({ state: 'nowhere' }) } catch { refused = true }
    return snap(resumed) === snap(whole) && refused
  })
  // machine_whole_move_or_none, machine_a_failed_effect_changes_nothing
  await test('R8: a move happens whole or not at all: an effect that fails puts the machine back', () => {
    const m = stateMachine<{ n: number }>({
      initial: 'a', context: { n: 0 },
      states: { a: { exit: c => { c.n = 99 }, on: { GO: { target: 'b', action: () => { throw new Error('boom') } }, IN: 'c' } },
        b: {}, c: { entry: () => { throw new Error('no entry') } } },
    })
    const seen: unknown[] = []; m.on('transition', n => seen.push(n))
    const r1 = m.send('GO'), r2 = m.send('IN')
    return !isOk(r1) && !isOk(r2) && m.state() === 'a' && m.context().n === 0 && seen.length === 0
  })
  await test('R9: the context keeps dates and NaN', () => {
    const m = stateMachine({ initial: 'a', states: { a: {} }, context: { when: new Date(5), n: NaN } })
    const c = m.context() as { when: Date; n: number }
    return c.when instanceof Date && c.when.getTime() === 5 && Number.isNaN(c.n)
  })

  // ── Summary ───────────────────────────────────────────────────────────────
  // Added 29 Nov 2026 (TypeScript mutation sweep): nothing checked that can() answers no when
  // the guard throws, as send() does.
  await test('can() is false when the guard throws', () => {
    const m = stateMachine({
      initial: 'a',
      context: {},
      states: { a: { on: { GO: { target: 'b', guard: () => { throw new Error('boom') } } } }, b: {} },
    })
    return m.can('GO') === false
  })

  console.log(`\n${passed} passed, ${failed} failed`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
