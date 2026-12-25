import { emitter } from './index'

let passed = 0; let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) { passed++; console.log(`✅ ${name}`) }
    else        { failed++; console.log(`❌ ${name}`) }
  } catch (e) {
    failed++; console.log(`❌ ${name} — threw: ${e}`)
  }
}

async function run() {
  // S1: on + emit
  await test('S1: on + emit delivers data', () => {
    const e = emitter<{ click: number }>()
    let v = 0
    e.on('click', data => v = data)
    e.emit('click', 42)
    return v === 42
  })

  // S2: Multiple handlers
  await test('S2: multiple handlers all receive event', () => {
    const e = emitter<{ x: number }>()
    const a: number[] = []; const b: number[] = []
    e.on('x', d => a.push(d))
    e.on('x', d => b.push(d))
    e.emit('x', 1)
    return a[0] === 1 && b[0] === 1
  })

  // S3: Unsubscribe via return value
  await test('S3: unsubscribe stops handler', () => {
    const e = emitter<{ x: undefined }>()
    let count = 0
    const unsub = e.on('x', () => count++)
    e.emit('x', undefined)
    unsub()
    e.emit('x', undefined)
    return count === 1
  })

  // S4: once fires once
  await test('S4: once fires only once', () => {
    const e = emitter<{ x: undefined }>()
    let count = 0
    e.once('x', () => count++)
    e.emit('x', undefined)
    e.emit('x', undefined)
    return count === 1
  })

  // S5: off removes specific handler
  await test('S5: off removes specific handler', () => {
    const e = emitter<{ x: undefined }>()
    let count = 0
    const fn = () => count++
    e.on('x', fn)
    e.off('x', fn)
    e.emit('x', undefined)
    return count === 0
  })

  // S6: clear removes all listeners for event
  await test('S6: clear event removes all listeners for that event', () => {
    const e = emitter<{ x: undefined; y: undefined }>()
    let xCount = 0; let yCount = 0
    e.on('x', () => xCount++)
    e.on('x', () => xCount++)
    e.on('y', () => yCount++)
    e.clear('x')
    e.emit('x', undefined)
    e.emit('y', undefined)
    return xCount === 0 && yCount === 1
  })

  // S7: Emit with no handlers — no error
  await test('S7: emit with no handlers does not throw', () => {
    const e = emitter()
    e.emit('nonexistent', 42)
    return true
  })

  // S8: Registration order preserved
  await test('S8: registration order preserved', () => {
    const e = emitter<{ x: undefined }>()
    const order: number[] = []
    e.on('x', () => order.push(1))
    e.on('x', () => order.push(2))
    e.on('x', () => order.push(3))
    e.emit('x', undefined)
    return order[0] === 1 && order[1] === 2 && order[2] === 3
  })

  // S9: listenerCount
  await test('S9: listenerCount', () => {
    const e = emitter<{ x: undefined; y: undefined }>()
    e.on('x', () => {})
    e.on('x', () => {})
    e.on('y', () => {})
    return e.listenerCount('x') === 2 && e.listenerCount('y') === 1
  })

  // S10: clear all
  await test('S10: clear all events', () => {
    const e = emitter<{ x: undefined; y: undefined }>()
    e.on('x', () => {})
    e.on('y', () => {})
    e.clear()
    return e.listenerCount('x') === 0 && e.listenerCount('y') === 0
  })

  // S11: once unsubscribe before fire
  await test('S11: once — unsubscribe before emit prevents handler', () => {
    const e = emitter<{ x: undefined }>()
    let count = 0
    const unsub = e.once('x', () => count++)
    unsub()
    e.emit('x', undefined)
    return count === 0
  })

  // S12: Different events are independent
  await test('S12: different events are independent', () => {
    const e = emitter<{ a: number; b: number }>()
    let aVal = 0; let bVal = 0
    e.on('a', d => aVal = d)
    e.on('b', d => bVal = d)
    e.emit('a', 1)
    return aVal === 1 && bVal === 0
  })

  // S13: Multiple emits accumulate
  await test('S13: multiple emits accumulate', () => {
    const e = emitter<{ x: number }>()
    const values: number[] = []
    e.on('x', d => values.push(d))
    e.emit('x', 1)
    e.emit('x', 2)
    e.emit('x', 3)
    return values.length === 3 && values[0] === 1 && values[1] === 2 && values[2] === 3
  })

  // S14: listenerCount after off
  await test('S14: listenerCount decrements after off', () => {
    const e = emitter<{ x: undefined }>()
    const fn = () => {}
    e.on('x', fn)
    e.on('x', () => {})
    e.off('x', fn)
    return e.listenerCount('x') === 1
  })

  // S15: listenerCount for unregistered event
  await test('S15: listenerCount for unregistered event is 0', () => {
    const e = emitter<{ x: undefined }>()
    return e.listenerCount('x') === 0
  })

  // S16: once listenerCount decrements after emit
  await test('S16: once decrements listenerCount after emit', () => {
    const e = emitter<{ x: undefined }>()
    e.once('x', () => {})
    const before = e.listenerCount('x')
    e.emit('x', undefined)
    const after = e.listenerCount('x')
    return before === 1 && after === 0
  })

  // ── Rules proved in Lean (emitter section of proofs/lean/Uncode/Level2.lean), about a model.
  // These tests hold this code to them; they do not prove the code.
  type Any = Record<string, unknown>
  await test('R1: emit calls the listeners of that event, in the order they subscribed, and no others', () => {
    const e = emitter<Any>(); const log: string[] = []
    e.on('x', () => log.push('a')); e.on('y', () => log.push('other')); e.on('x', () => log.push('b')); e.on('x', () => log.push('c'))
    e.emit('x', 1); e.emit('nobody', 1)
    return log.join() === 'a,b,c' && e.listenerCount('x') === 3
  })
  await test('R2: once is called the first time and never again, also when it emits from inside', () => {
    const e = emitter<Any>(); let n = 0
    e.once('x', () => { n++; if (n < 5) e.emit('x', 1) })
    e.emit('x', 1); e.emit('x', 1)
    return n === 1 && e.listenerCount('x') === 0
  })
  await test('R3: an unsubscribed listener is never called again; unsubscribing twice changes nothing more', () => {
    const e = emitter<Any>(); const log: string[] = []
    const off = e.on('x', () => log.push('gone')); e.on('x', () => log.push('stays'))
    off(); off(); e.emit('x', 1); e.emit('x', 1)
    return log.join() === 'stays,stays' && e.listenerCount('x') === 1
  })
  await test('R4: a listener that throws does not stop the others; onError is told', () => {
    const seen: string[] = []
    const e = emitter<Any>({ onError: (err, event) => seen.push(event + ':' + (err as Error).message) })
    let ran = 0
    e.on('x', () => { throw new Error('boom') }); e.on('x', () => { ran++ })
    e.emit('x', 1)
    const quiet = emitter<Any>(); quiet.on('x', () => { throw new Error('boom') }); quiet.on('x', () => { ran++ }); quiet.emit('x', 1)
    return ran === 2 && seen.join() === 'x:boom'
  })
  await test('R5: the same function subscribed twice is two listeners, each with its own unsubscribe', () => {
    const e = emitter<Any>(); let n = 0; const h = () => { n++ }
    const first = e.on('x', h); e.on('x', h)
    e.emit('x', 1); first(); e.emit('x', 1)
    const afterOne = n
    e.off('x', h); e.emit('x', 1)
    return afterOne === 3 && n === 3 && e.listenerCount('x') === 0
  })
  // Until 25 Dec 2026 this ended the whole program with an unhandled rejection.
  await test('R8: an async listener that rejects is like one that throws', async () => {
    const lost: unknown[] = []
    const hear = (e: unknown) => { lost.push(e) }
    process.on('unhandledRejection', hear)
    const told: string[] = []
    const e = emitter<Any>({ onError: (error, event) => { told.push(`${event}: ${(error as Error).message}`) } })
    const silent = emitter<Any>()
    const reporter = emitter<Any>({ onError: async () => { throw new Error('the reporter fails too') } })
    for (const one of [e, silent, reporter]) {
      one.on('x', async () => { throw new Error('async') })
      one.on('x', () => { told.push('next') })
      one.emit('x', 1)
    }
    await new Promise((r) => setTimeout(r, 5))
    process.off('unhandledRejection', hear)
    return told.join() === 'next,next,next,x: async' && lost.length === 0
  })
  await test('R6: off finds a listener registered with once', () => {
    const e = emitter<Any>(); let n = 0; const h = () => { n++ }
    e.once('x', h); e.off('x', h); e.emit('x', 1)
    return n === 0
  })
  await test('R7: after clear nobody is called; an emit only removes once-listeners', () => {
    const e = emitter<Any>(); let n = 0
    e.on('x', () => { n++ }); e.once('x', () => { n++ }); e.on('y', () => { n++ })
    e.emit('x', 1)
    const left = e.listenerCount('x') === 1 && e.listenerCount('y') === 1
    e.clear(); e.emit('x', 1); e.emit('y', 1)
    return left && n === 2
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`emitter: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
