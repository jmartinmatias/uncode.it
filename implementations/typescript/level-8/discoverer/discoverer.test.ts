/**
 * Tests for discoverer --- Level 8 Primitive
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx discoverer.test.ts
 */

import {
  discoverer,
  type Discoverer,
  type DiscovererRegistry,
  type RegistryPrimitive,
  type Gap,
  type Proposal,
  type CouncilEvaluator,
  type CouncilVerdict,
} from './discoverer'

// ---- Test harness ---------------------------------------------------------

let passed = 0
let failed = 0

const assert = (condition: boolean, msg: string): void => {
  if (condition) {
    passed++
    console.log(`  PASS: ${msg}`)
  } else {
    failed++
    console.error(`  FAIL: ${msg}`)
  }
}

const assertThrows = (fn: () => void, msg: string): void => {
  try {
    fn()
    failed++
    console.error(`  FAIL: ${msg} (did not throw)`)
  } catch {
    passed++
    console.log(`  PASS: ${msg}`)
  }
}

// ---- Helpers --------------------------------------------------------------

const makePrimitive = (overrides: Partial<RegistryPrimitive> = {}): RegistryPrimitive => ({
  name: 'identity',
  level: 0,
  lang: 'typescript',
  composesFrom: [],
  tags: ['core'],
  score: 0.9,
  ...overrides,
})

const makeRegistry = (id: string, primitives: RegistryPrimitive[]): DiscovererRegistry => ({
  id,
  list: () => [...primitives],
})

const acceptAllCouncil: CouncilEvaluator = {
  evaluate: () => ({ accepted: true, score: 1.0, feedback: 'Approved' }),
}

const rejectAllCouncil: CouncilEvaluator = {
  evaluate: () => ({ accepted: false, score: 0.2, feedback: 'Not convincing' }),
}

const thresholdCouncil = (threshold: number): CouncilEvaluator => ({
  evaluate: (proposal: Proposal) => {
    const score = proposal.gap.frequency / 10
    return { accepted: score >= threshold, score, feedback: `Frequency-based: ${score}` }
  },
})

// ---- Tests ----------------------------------------------------------------

console.log('discoverer --- Level 8 Primitive Tests\n')

// 1. Factory function returns valid discoverer
console.log('--- Creation ---')
const d1 = discoverer()
assert(typeof d1.scan === 'function', 'factory returns discoverer with scan()')
assert(typeof d1.propose === 'function', 'factory returns discoverer with propose()')
d1.destroy()

// 2. Initial status
const d2 = discoverer()
const s2 = d2.status()
assert(s2.registries === 0, 'initial status: zero registries')
assert(s2.gaps === 0, 'initial status: zero gaps')
assert(s2.proposals === 0, 'initial status: zero proposals')
d2.destroy()

// 3. Add registry
console.log('\n--- Registry management ---')
const d3 = discoverer()
d3.addRegistry(makeRegistry('reg-1', []))
assert(d3.status().registries === 1, 'registry added')
d3.destroy()

// 4. Duplicate registry throws
const d4 = discoverer()
d4.addRegistry(makeRegistry('reg-dup', []))
assertThrows(() => d4.addRegistry(makeRegistry('reg-dup', [])), 'duplicate registry throws')
d4.destroy()

// 5. Empty registry id throws
const d5 = discoverer()
assertThrows(() => d5.addRegistry({ id: '', list: () => [] }), 'empty registry id throws')
d5.destroy()

// 6. Remove registry
const d6 = discoverer()
d6.addRegistry(makeRegistry('reg-rm', []))
assert(d6.removeRegistry('reg-rm') === true, 'remove existing registry returns true')
assert(d6.removeRegistry('reg-rm') === false, 'remove missing registry returns false')
d6.destroy()

// 7. Scan with no registries returns empty
console.log('\n--- Gap detection ---')
const d7 = discoverer()
const gaps7 = d7.scan()
assert(gaps7.length === 0, 'scan with no registries finds no gaps')
d7.destroy()

// 8. Scan detects gaps from frequent co-occurring pairs
const d8 = discoverer({ gapThreshold: 2 })
d8.addRegistry(makeRegistry('reg-gap', [
  makePrimitive({ name: 'pipe', level: 1, composesFrom: ['filter', 'map', 'reduce'] }),
  makePrimitive({ name: 'transform', level: 1, composesFrom: ['filter', 'map', 'identity'] }),
  makePrimitive({ name: 'process', level: 1, composesFrom: ['filter', 'map', 'compose'] }),
]))
const gaps8 = d8.scan()
assert(gaps8.length > 0, 'gaps detected from co-occurring pairs')
const filterMapGap = gaps8.find(g => g.pair.includes('filter') && g.pair.includes('map'))
assert(filterMapGap !== undefined, 'filter+map gap detected')
assert(filterMapGap!.frequency >= 3, 'gap frequency is correct')
d8.destroy()

// 9. Scan does not report gaps for existing combined primitives
const d9 = discoverer({ gapThreshold: 2 })
d9.addRegistry(makeRegistry('reg-covered', [
  makePrimitive({ name: 'pipe', level: 1, composesFrom: ['filter', 'map', 'reduce'] }),
  makePrimitive({ name: 'transform', level: 1, composesFrom: ['filter', 'map', 'identity'] }),
  // This primitive covers the filter+map gap exactly (length 2)
  makePrimitive({ name: 'filter-map', level: 2, composesFrom: ['filter', 'map'] }),
]))
const gaps9 = d9.scan()
const coveredGap = gaps9.find(g => g.pair.includes('filter') && g.pair.includes('map'))
assert(coveredGap === undefined, 'no gap when dedicated primitive already exists')
d9.destroy()

// 10. Propose generates proposals from gaps
console.log('\n--- Proposal generation ---')
const d10 = discoverer({ gapThreshold: 2 })
d10.addRegistry(makeRegistry('reg-prop', [
  makePrimitive({ name: 'a', level: 1, composesFrom: ['store', 'cache', 'emitter'] }),
  makePrimitive({ name: 'b', level: 1, composesFrom: ['store', 'cache', 'validator'] }),
]))
const proposals10 = d10.propose()
assert(proposals10.length > 0, 'proposals generated from gaps')
assert(proposals10[0].status === 'draft', 'new proposals start as draft')
assert(proposals10[0].composesFrom.includes('store'), 'proposal references gap constituents')
d10.destroy()

// 11. Propose is idempotent (does not duplicate proposals)
const d11 = discoverer({ gapThreshold: 2 })
d11.addRegistry(makeRegistry('reg-idem', [
  makePrimitive({ name: 'a', level: 1, composesFrom: ['x', 'y', 'z1'] }),
  makePrimitive({ name: 'b', level: 1, composesFrom: ['x', 'y', 'z2'] }),
]))
d11.propose()
const secondRound = d11.propose()
assert(secondRound.length === 0, 'second propose() does not create duplicates')
assert(d11.proposals().length > 0, 'all proposals still accessible')
d11.destroy()

// 12. Submit with auto-accept (no council)
console.log('\n--- Submission ---')
const d12 = discoverer({ gapThreshold: 2 })
d12.addRegistry(makeRegistry('reg-auto', [
  makePrimitive({ name: 'a', level: 1, composesFrom: ['p', 'q', 'z3'] }),
  makePrimitive({ name: 'b', level: 1, composesFrom: ['p', 'q', 'z4'] }),
]))
d12.propose()
const submitted12 = d12.submitAll()
assert(submitted12.length > 0, 'submitAll returns submitted proposals')
assert(submitted12[0].status === 'accepted', 'auto-accepted without council')
d12.destroy()

// 13. Submit with accept-all council
const d13 = discoverer({ gapThreshold: 2, council: acceptAllCouncil })
d13.addRegistry(makeRegistry('reg-council-acc', [
  makePrimitive({ name: 'a', level: 1, composesFrom: ['r', 's', 'z5'] }),
  makePrimitive({ name: 'b', level: 1, composesFrom: ['r', 's', 'z6'] }),
]))
d13.propose()
const submitted13 = d13.submitAll()
assert(submitted13[0].status === 'accepted', 'council accepts proposal')
assert(submitted13[0].evaluationScore === 1.0, 'evaluation score recorded')
d13.destroy()

// 14. Submit with reject-all council
const d14 = discoverer({ gapThreshold: 2, council: rejectAllCouncil })
d14.addRegistry(makeRegistry('reg-council-rej', [
  makePrimitive({ name: 'a', level: 1, composesFrom: ['u', 'v', 'z7'] }),
  makePrimitive({ name: 'b', level: 1, composesFrom: ['u', 'v', 'z8'] }),
]))
d14.propose()
const submitted14 = d14.submitAll()
assert(submitted14[0].status === 'rejected', 'council rejects proposal')
assert(typeof submitted14[0].rejectionReason === 'string', 'rejection reason recorded')
d14.destroy()

// 15. Submit non-existent proposal throws
const d15 = discoverer()
assertThrows(() => d15.submit('nonexistent'), 'submit unknown proposal throws')
d15.destroy()

// 16. Submit already-submitted proposal throws
const d16 = discoverer({ gapThreshold: 2 })
d16.addRegistry(makeRegistry('reg-double', [
  makePrimitive({ name: 'a', level: 1, composesFrom: ['m', 'n', 'z9'] }),
  makePrimitive({ name: 'b', level: 1, composesFrom: ['m', 'n', 'z10'] }),
]))
d16.propose()
const proposals16 = d16.proposals()
d16.submit(proposals16[0].id)
assertThrows(() => d16.submit(proposals16[0].id), 'submit non-draft proposal throws')
d16.destroy()

// 17. Event: gap:detected
console.log('\n--- Events ---')
const d17 = discoverer({ gapThreshold: 2 })
const detectedGaps: Gap[] = []
d17.on('gap:detected', ({ gap }) => { detectedGaps.push(gap) })
d17.addRegistry(makeRegistry('reg-ev-gap', [
  makePrimitive({ name: 'a', level: 1, composesFrom: ['e', 'f', 'z11'] }),
  makePrimitive({ name: 'b', level: 1, composesFrom: ['e', 'f', 'z12'] }),
]))
d17.scan()
assert(detectedGaps.length > 0, 'gap:detected event emitted')
d17.destroy()

// 18. Event: proposal:created and proposal:accepted
const d18 = discoverer({ gapThreshold: 2, council: acceptAllCouncil })
const createdEvents: Proposal[] = []
const acceptedEvents: Proposal[] = []
d18.on('proposal:created', ({ proposal }) => { createdEvents.push(proposal) })
d18.on('proposal:accepted', ({ proposal }) => { acceptedEvents.push(proposal) })
d18.addRegistry(makeRegistry('reg-ev-prop', [
  makePrimitive({ name: 'a', level: 1, composesFrom: ['g', 'h', 'z13'] }),
  makePrimitive({ name: 'b', level: 1, composesFrom: ['g', 'h', 'z14'] }),
]))
d18.propose()
d18.submitAll()
assert(createdEvents.length > 0, 'proposal:created event emitted')
assert(acceptedEvents.length > 0, 'proposal:accepted event emitted')
d18.destroy()

// 19. Unsubscribe works
const d19 = discoverer()
let evCount = 0
const unsub19 = d19.on('gap:detected', () => { evCount++ })
unsub19()
d19.addRegistry(makeRegistry('reg-unsub', [
  makePrimitive({ name: 'a', level: 1, composesFrom: ['i', 'j', 'z15'] }),
  makePrimitive({ name: 'b', level: 1, composesFrom: ['i', 'j', 'z16'] }),
]))
d19.scan()
assert(evCount === 0, 'no events after unsubscribe')
d19.destroy()

// 20. Destroy clears all state
const d20 = discoverer({ gapThreshold: 2 })
d20.addRegistry(makeRegistry('reg-destroy', [
  makePrimitive({ name: 'a', level: 1, composesFrom: ['k', 'l', 'z17'] }),
  makePrimitive({ name: 'b', level: 1, composesFrom: ['k', 'l', 'z18'] }),
]))
d20.propose()
d20.destroy()
assert(d20.status().registries === 0, 'destroy clears registries')
assert(d20.status().gaps === 0, 'destroy clears gaps')
assert(d20.status().proposals === 0, 'destroy clears proposals')

// ---- Summary --------------------------------------------------------------

console.log(`\n${'='.repeat(50)}`)
// Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
// twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
// when one unsubscribe was called twice. Two subscriptions with one removed (twice) hear what one hears.
{
  const heard = (twice: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = discoverer({ gapThreshold: 2 }); const E = 'gap:detected'
    const u = o.on(E, f); if (twice) { o.on(E, f); u(); u() }
    o.addRegistry(makeRegistry('reg-unsub', [makePrimitive({ name: 'a', level: 1, composesFrom: ['e', 'f', 'z11'] }), makePrimitive({ name: 'b', level: 1, composesFrom: ['e', 'f', 'z12'] })]))
    o.scan(); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'one unsubscribe called twice leaves the other subscription')
}

// Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
// With a throwing listener first, the call does not throw and the next listener hears what it hears alone.
{
  const heard = (bad: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = discoverer({ gapThreshold: 2 }); const E = 'gap:detected'
    if (bad) o.on(E, () => { throw new Error("listener fault") }); o.on(E, f)
    try {
    o.addRegistry(makeRegistry('reg-bad', [makePrimitive({ name: 'a', level: 1, composesFrom: ['e', 'f', 'z11'] }), makePrimitive({ name: 'b', level: 1, composesFrom: ['e', 'f', 'z12'] })]))
    o.scan() } catch { return -1 }
    o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that throws does not stop the others or the call')
}

// Added 29 Nov 2026: the list is copied before it is gone over, so a listener that unsubscribes itself
// does not make the next one skipped. With one first, the next listener hears what it hears alone.
{
  const heard = (selfFirst: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = discoverer({ gapThreshold: 2 }); const E = 'gap:detected'
    if (selfFirst) { const u = o.on(E, () => { u() }) }; o.on(E, f)
    o.addRegistry(makeRegistry('reg-self', [makePrimitive({ name: 'a', level: 1, composesFrom: ['e', 'f', 'z11'] }), makePrimitive({ name: 'b', level: 1, composesFrom: ['e', 'f', 'z12'] })]))
    o.scan(); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that unsubscribes itself does not make the next one skipped')
}

console.log(`discoverer tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
