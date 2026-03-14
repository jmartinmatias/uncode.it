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

  // ── Summary ───────────────────────────────────────────────────────────────
  console.log(`\n${passed} passed, ${failed} failed`)
  if (failed > 0) process.exit(1)
}

run()
