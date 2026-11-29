/**
 * Tests for mirror --- Level 10 Primitive (Conscience)
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx mirror.test.ts
 */

import {
  createMirror,
  type Mirror,
  type AttachableSystem,
  type ReasoningStep,
  type TracedDecision,
  type Bias,
  type BlindSpot,
  type JournalEntry,
} from './mirror'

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

const sampleSystem: AttachableSystem = {
  id: 'sys-1',
  name: 'uncode-core',
  domain: 'programming-primitives',
}

const makeStep = (desc: string, confidence = 0.8, evidence: readonly string[] = ['data']): ReasoningStep => ({
  id: `step-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
  timestamp: Date.now(),
  description: desc,
  evidence,
  confidence,
})

const traceMultiple = (mirror: Mirror, count: number, sharedOutcomePrefix = 'chose option'): void => {
  for (let i = 0; i < count; i++) {
    mirror.traceDecision(
      `Decision ${i}`,
      `${sharedOutcomePrefix} ${i % 2 === 0 ? 'A' : 'B'}`,
      [makeStep('initial analysis', 0.8, ['shared-evidence']), makeStep(`step-${i}`)],
      ['alt-X', 'alt-Y'],
    )
  }
}

// ---- Tests ----------------------------------------------------------------

console.log('mirror --- Level 10 Primitive (Conscience) Tests\n')

// 1. Factory function returns valid mirror
console.log('--- Creation ---')
const m1 = createMirror()
assert(typeof m1.attach === 'function', 'factory returns mirror with attach()')
assert(typeof m1.traceDecision === 'function', 'factory returns mirror with traceDecision()')
assert(typeof m1.detectBiases === 'function', 'factory returns mirror with detectBiases()')
m1.destroy()

// 2. Initial status is clean
const m2 = createMirror()
const s2 = m2.status()
assert(s2.attached === false, 'initial status: not attached')
assert(s2.systemId === '', 'initial status: empty system id')
assert(s2.decisionsTraced === 0, 'initial status: zero decisions')
assert(s2.biasesDetected === 0, 'initial status: zero biases')
m2.destroy()

// 3. Attach to system
console.log('\n--- System attachment ---')
const m3 = createMirror()
m3.attach(sampleSystem)
const s3 = m3.status()
assert(s3.attached === true, 'system attached')
assert(s3.systemId === 'sys-1', 'system id stored')
m3.destroy()

// 4. Empty system id throws
const m4 = createMirror()
assertThrows(
  () => m4.attach({ ...sampleSystem, id: '' }),
  'empty system id throws',
)
m4.destroy()

// 5. Operations before attaching throw
const m5 = createMirror()
assertThrows(
  () => m5.traceDecision('test', 'result', [makeStep('step')]),
  'traceDecision without attach throws',
)
assertThrows(() => m5.detectBiases(), 'detectBiases without attach throws')
m5.destroy()

// 6. Trace a decision
console.log('\n--- Decision tracing ---')
const m6 = createMirror()
m6.attach(sampleSystem)
const chain6 = [makeStep('analyze'), makeStep('decide')]
const d6 = m6.traceDecision('Pick framework', 'chose React', chain6, ['Vue', 'Svelte'])
assert(d6.description === 'Pick framework', 'decision description stored')
assert(d6.outcome === 'chose React', 'decision outcome stored')
assert(d6.chain.length === 2, 'reasoning chain stored')
assert(d6.alternatives.length === 2, 'alternatives stored')
assert(d6.systemId === 'sys-1', 'decision linked to system')
m6.destroy()

// 7. Empty reasoning chain throws
const m7 = createMirror()
m7.attach(sampleSystem)
assertThrows(
  () => m7.traceDecision('test', 'result', []),
  'empty reasoning chain throws',
)
m7.destroy()

// 8. Detect confirmation bias
console.log('\n--- Bias detection ---')
const m8 = createMirror({ biasThreshold: 3 })
m8.attach(sampleSystem)
traceMultiple(m8, 4, 'chose option')
const biases8 = m8.detectBiases()
assert(biases8.length > 0, 'biases detected after threshold met')
const hasConfirmation = biases8.some(b => b.kind === 'confirmation')
assert(hasConfirmation, 'confirmation bias detected for repeated outcome patterns')
m8.destroy()

// 9. No biases below threshold
const m9 = createMirror({ biasThreshold: 10 })
m9.attach(sampleSystem)
traceMultiple(m9, 3)
const biases9 = m9.detectBiases()
assert(biases9.length === 0, 'no biases detected below threshold')
m9.destroy()

// 10. Detect anchoring bias
const m10 = createMirror({ biasThreshold: 2 })
m10.attach(sampleSystem)
const sharedAnchor = makeStep('always start here')
m10.traceDecision('D1', 'result1', [sharedAnchor, makeStep('then1')], [])
m10.traceDecision('D2', 'result2', [makeStep('always start here'), makeStep('then2')], [])
m10.traceDecision('D3', 'result3', [makeStep('always start here'), makeStep('then3')], [])
const biases10 = m10.detectBiases()
const hasAnchoring = biases10.some(b => b.kind === 'anchoring')
assert(hasAnchoring, 'anchoring bias detected for shared first step')
m10.destroy()

// 11. Find unexplored blind spots
console.log('\n--- Blind spot detection ---')
const m11 = createMirror()
m11.attach(sampleSystem)
m11.traceDecision('D1', 'A', [makeStep('step1')], ['B', 'C'])
m11.traceDecision('D2', 'A', [makeStep('step2')], ['D'])
const spots11 = m11.findBlindSpots()
const hasUnexplored = spots11.some(s => s.kind === 'unexplored')
assert(hasUnexplored, 'unexplored blind spots found for never-chosen alternatives')
m11.destroy()

// 12. Find assumed blind spots (low confidence, no evidence)
const m12 = createMirror()
m12.attach(sampleSystem)
m12.traceDecision('D1', 'result', [makeStep('guess', 0.1, [])], [])
const spots12 = m12.findBlindSpots()
const hasAssumed = spots12.some(s => s.kind === 'assumed')
assert(hasAssumed, 'assumed blind spot found for low-confidence unsubstantiated step')
m12.destroy()

// 13. Write journal entry
console.log('\n--- Journal ---')
const m13 = createMirror()
m13.attach(sampleSystem)
traceMultiple(m13, 4)
m13.detectBiases()
m13.findBlindSpots()
const j13 = m13.writeJournal('Daily reflection')
assert(j13.title === 'Daily reflection', 'journal title stored')
assert(j13.reflection.length > 0, 'journal reflection generated')
assert(typeof j13.insightCount === 'number', 'insight count computed')
assert(j13.biasesFound.length > 0 || j13.blindSpotsFound.length > 0, 'journal references found issues')
m13.destroy()

// 14. Empty journal title throws
const m14 = createMirror()
m14.attach(sampleSystem)
assertThrows(() => m14.writeJournal(''), 'empty journal title throws')
m14.destroy()

// 15. Journal max entries respected
const m15 = createMirror({ maxJournalEntries: 2 })
m15.attach(sampleSystem)
m15.writeJournal('Entry 1')
m15.writeJournal('Entry 2')
m15.writeJournal('Entry 3')
assert(m15.journal().length === 2, 'max journal entries enforced')
assert(m15.journal()[0].title === 'Entry 2', 'oldest entry evicted')
m15.destroy()

// 16. Event: decision:traced
console.log('\n--- Events ---')
const m16 = createMirror()
const decEvents: TracedDecision[] = []
m16.on('decision:traced', ({ decision }) => { decEvents.push(decision) })
m16.attach(sampleSystem)
m16.traceDecision('test', 'result', [makeStep('s')])
assert(decEvents.length === 1, 'decision:traced event emitted')
m16.destroy()

// 17. Event: bias:detected
const m17 = createMirror({ biasThreshold: 2 })
const biasEvents: Bias[] = []
m17.on('bias:detected', ({ bias }) => { biasEvents.push(bias) })
m17.attach(sampleSystem)
traceMultiple(m17, 4)
m17.detectBiases()
assert(biasEvents.length > 0, 'bias:detected events emitted')
m17.destroy()

// 18. Unsubscribe works
const m18 = createMirror()
let evtCount = 0
const unsub = m18.on('decision:traced', () => { evtCount++ })
m18.attach(sampleSystem)
m18.traceDecision('d1', 'r1', [makeStep('s1')])
assert(evtCount === 1, 'event received before unsubscribe')
unsub()
m18.traceDecision('d2', 'r2', [makeStep('s2')])
assert(evtCount === 1, 'no event after unsubscribe')
m18.destroy()

// 19. Status reflects all counts
console.log('\n--- Status ---')
const m19 = createMirror({ biasThreshold: 2 })
m19.attach(sampleSystem)
traceMultiple(m19, 4)
m19.detectBiases()
m19.findBlindSpots()
m19.writeJournal('Check')
const s19 = m19.status()
assert(s19.decisionsTraced === 4, 'status reflects decision count')
assert(s19.biasesDetected > 0, 'status reflects bias count')
assert(s19.journalEntries === 1, 'status reflects journal count')
m19.destroy()

// 20. Destroy clears all state
console.log('\n--- Lifecycle ---')
const m20 = createMirror()
m20.attach(sampleSystem)
m20.traceDecision('d', 'r', [makeStep('s')])
m20.destroy()
const s20 = m20.status()
assert(s20.attached === false, 'destroy clears attached state')
assert(s20.decisionsTraced === 0, 'destroy clears decisions')
assert(s20.biasesDetected === 0, 'destroy clears biases')

// ---- Summary --------------------------------------------------------------

console.log(`\n${'='.repeat(50)}`)
// Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
// twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
// when one unsubscribe was called twice. Two subscriptions with one removed (twice) hear what one hears.
{
  const heard = (twice: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createMirror(); const E = 'decision:traced'
    const u = o.on(E, f); if (twice) { o.on(E, f); u(); u() }
    o.attach(sampleSystem); o.traceDecision('test', 'result', [makeStep('s')]); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'one unsubscribe called twice leaves the other subscription')
}

// Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
// With a throwing listener first, the call does not throw and the next listener hears what it hears alone.
{
  const heard = (bad: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createMirror(); const E = 'decision:traced'
    if (bad) o.on(E, () => { throw new Error("listener fault") }); o.on(E, f)
    try {
    o.attach(sampleSystem); o.traceDecision('test', 'result', [makeStep('s')]) } catch { return -1 }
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
    const o = createMirror(); const E = 'decision:traced'
    if (selfFirst) { const u = o.on(E, () => { u() }) }; o.on(E, f)
    o.attach(sampleSystem); o.traceDecision('test', 'result', [makeStep('s')]); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that unsubscribes itself does not make the next one skipped')
}

console.log(`mirror tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
