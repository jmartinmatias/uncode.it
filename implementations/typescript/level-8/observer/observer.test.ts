/**
 * Tests for observer --- Level 8 Primitive
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx observer.test.ts
 */

import {
  observer,
  type Observer,
  type Ecosystem,
  type ObservedPrimitive,
  type ObserverSnapshot,
  type Insight,
  type Anomaly,
  type CompositionPattern,
} from './observer'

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

const makePrimitive = (overrides: Partial<ObservedPrimitive> = {}): ObservedPrimitive => ({
  name: 'identity',
  level: 0,
  lang: 'typescript',
  composesFrom: [],
  tags: ['core'],
  score: 0.9,
  ...overrides,
})

const makeEcosystem = (id: string, primitives: ObservedPrimitive[]): Ecosystem => ({
  id,
  name: `Ecosystem ${id}`,
  list: () => [...primitives],
})

// ---- Tests ----------------------------------------------------------------

console.log('observer --- Level 8 Primitive Tests\n')

// 1. Factory function returns valid observer
console.log('--- Creation ---')
const obs1 = observer()
assert(typeof obs1.analyze === 'function', 'factory returns observer with analyze()')
assert(typeof obs1.on === 'function', 'factory returns observer with on()')
obs1.destroy()

// 2. Initial status is clean
const obs2 = observer()
const s2 = obs2.status()
assert(s2.running === false, 'initial status: not running')
assert(s2.ecosystems === 0, 'initial status: zero ecosystems')
assert(s2.snapshots === 0, 'initial status: zero snapshots')
obs2.destroy()

// 3. Add ecosystem
console.log('\n--- Ecosystem management ---')
const obs3 = observer()
const eco3 = makeEcosystem('eco-1', [makePrimitive()])
obs3.addEcosystem(eco3)
assert(obs3.status().ecosystems === 1, 'ecosystem added')
obs3.destroy()

// 4. Observing the same ecosystem again changes nothing (changed 29 Nov 2026: the spec makes it
// idempotent; it threw)
const obs4 = observer()
obs4.addEcosystem(makeEcosystem('eco-dup', []))
obs4.addEcosystem(makeEcosystem('eco-dup', []))
assert(obs4.status().ecosystems === 1, 'observing an ecosystem twice keeps one')
obs4.destroy()

// 5. Empty ecosystem id throws
const obs5 = observer()
assertThrows(
  () => obs5.addEcosystem({ id: '', name: 'bad', list: () => [] }),
  'empty ecosystem id throws',
)
obs5.destroy()

// 6. Remove ecosystem
const obs6 = observer()
obs6.addEcosystem(makeEcosystem('eco-rm', []))
assert(obs6.removeEcosystem('eco-rm') === true, 'remove existing ecosystem returns true')
assert(obs6.removeEcosystem('eco-rm') === false, 'remove missing ecosystem returns false')
assert(obs6.status().ecosystems === 0, 'ecosystem count is 0 after removal')
obs6.destroy()

// 7. Analyze with no ecosystems produces empty snapshot
console.log('\n--- Analysis ---')
const obs7 = observer()
const snap7 = obs7.analyze()
assert(snap7.ecosystems === 0, 'empty analysis: zero ecosystems')
assert(snap7.primitivesAnalyzed === 0, 'empty analysis: zero primitives')
assert(snap7.patterns.length === 0, 'empty analysis: zero patterns')
assert(snap7.insights.length === 0, 'empty analysis: zero insights')
assert(snap7.anomalies.length === 0, 'empty analysis: zero anomalies')
obs7.destroy()

// 8. Pattern detection -- pair occurring above threshold
console.log('\n--- Pattern detection ---')
const sharedPrims = [
  makePrimitive({ name: 'pipe', level: 1, composesFrom: ['identity', 'compose'] }),
  makePrimitive({ name: 'guard', level: 1, composesFrom: ['identity', 'compose'] }),
  makePrimitive({ name: 'retry', level: 1, composesFrom: ['identity', 'compose'] }),
]
const obs8 = observer({ patternThreshold: 2 })
obs8.addEcosystem(makeEcosystem('eco-a', sharedPrims))
const snap8 = obs8.analyze()
assert(snap8.patterns.length > 0, 'detects composition patterns')
const identityCompose = snap8.patterns.find(
  p => p.pair.includes('identity') && p.pair.includes('compose'),
)
assert(identityCompose !== undefined, 'detects identity+compose pattern')
assert(identityCompose!.frequency >= 3, 'pattern frequency is correct')
obs8.destroy()

// 9. Pattern detection across multiple ecosystems
const obs9 = observer({ patternThreshold: 2 })
obs9.addEcosystem(makeEcosystem('eco-x', [
  makePrimitive({ name: 'a', composesFrom: ['filter', 'map'] }),
  makePrimitive({ name: 'b', composesFrom: ['filter', 'map'] }),
]))
obs9.addEcosystem(makeEcosystem('eco-y', [
  makePrimitive({ name: 'c', composesFrom: ['filter', 'map'] }),
]))
const snap9 = obs9.analyze()
const crossEcoPattern = snap9.patterns.find(
  p => p.pair.includes('filter') && p.pair.includes('map'),
)
assert(crossEcoPattern !== undefined, 'pattern detected across ecosystems')
assert(crossEcoPattern!.ecosystems.length === 2, 'pattern spans both ecosystems')
obs9.destroy()

// 10. Deprecation candidate insight
console.log('\n--- Insight generation ---')
const obs10 = observer({ deprecationThreshold: 1 })  // until 29 Nov 2026 the old option name, so the setting was dropped
obs10.addEcosystem(makeEcosystem('eco-dep', [
  makePrimitive({ name: 'bad-prim', score: 0.1 }),
  makePrimitive({ name: 'good-prim', score: 0.95 }),
]))
const snap10 = obs10.analyze()
const deprecation = snap10.insights.find(
  i => i.kind === 'deprecation-candidate' && i.primitive === 'bad-prim',
)
assert(deprecation !== undefined, 'low-score primitive flagged for deprecation')
obs10.destroy()

// 11. Quality trend insight
const obs11 = observer()
obs11.addEcosystem(makeEcosystem('eco-quality', [
  makePrimitive({ name: 'a', score: 0.9 }),
  makePrimitive({ name: 'b', score: 0.85 }),
  makePrimitive({ name: 'c', score: 0.95 }),
]))
const snap11 = obs11.analyze()
const trend = snap11.insights.find(i => i.kind === 'quality-trend')
assert(trend !== undefined, 'quality trend insight generated')
assert(
  trend !== undefined && trend.kind === 'quality-trend' && trend.direction === 'improving',
  'high-score ecosystem yields improving trend',
)
obs11.destroy()

// 12. Merge candidate insight (changed 29 Nov 2026: seen in more than twice the threshold, and the
// two share a tag, as the spec says; it was 3 times in 2 ecosystems)
const obs12 = observer({ patternThreshold: 2 })
obs12.addEcosystem(makeEcosystem('eco-m1', [
  makePrimitive({ name: 'store', tags: ['data'] }),
  makePrimitive({ name: 'cache', tags: ['data'] }),
  makePrimitive({ name: 'p1', composesFrom: ['store', 'cache'] }),
  makePrimitive({ name: 'p2', composesFrom: ['store', 'cache'] }),
  makePrimitive({ name: 'p3', composesFrom: ['store', 'cache'] }),
]))
obs12.addEcosystem(makeEcosystem('eco-m3', [
  makePrimitive({ name: 'p5', composesFrom: ['store', 'cache'] }),
]))
obs12.addEcosystem(makeEcosystem('eco-m2', [
  makePrimitive({ name: 'p4', composesFrom: ['store', 'cache'] }),
]))
const snap12 = obs12.analyze()
const merge = snap12.insights.find(
  i => i.kind === 'merge-candidate' && i.primitives.includes('store') && i.primitives.includes('cache'),
)
assert(merge !== undefined, 'merge candidate detected for frequent cross-ecosystem pair')
obs12.destroy()

// 13. Anomaly detection -- orphan primitive
console.log('\n--- Anomaly detection ---')
const obs13 = observer()
obs13.addEcosystem(makeEcosystem('eco-orphan', [
  makePrimitive({ name: 'orphan', level: 3, composesFrom: [] }),
  makePrimitive({ name: 'connected', level: 1, composesFrom: ['orphan'] }),
]))
const snap13 = obs13.analyze()
// 'orphan' at L3 has no composesFrom but IS composedBy 'connected', so not an orphan.
// 'connected' at L1 composes from 'orphan' so is also not orphan.
// Let's test a true orphan
const obs13b = observer()
obs13b.addEcosystem(makeEcosystem('eco-orphan2', [
  makePrimitive({ name: 'true-orphan', level: 3, composesFrom: [] }),
  makePrimitive({ name: 'other', level: 0, composesFrom: [] }),
]))
const snap13b = obs13b.analyze()
const orphanAnomaly = snap13b.anomalies.find(
  a => a.type === 'orphan-primitive' && a.primitives.includes('true-orphan'),
)
assert(orphanAnomaly !== undefined, 'orphan primitive anomaly detected (L3, no composition)')
obs13b.destroy()

// 14. Anomaly detection -- score outlier
const obs14 = observer()
obs14.addEcosystem(makeEcosystem('eco-outlier', [
  makePrimitive({ name: 'normal1', score: 0.80 }),
  makePrimitive({ name: 'normal2', score: 0.82 }),
  makePrimitive({ name: 'normal3', score: 0.81 }),
  makePrimitive({ name: 'normal4', score: 0.79 }),
  makePrimitive({ name: 'normal5', score: 0.83 }),
  makePrimitive({ name: 'normal6', score: 0.80 }),
  makePrimitive({ name: 'outlier', score: 0.01 }),
]))
const snap14 = obs14.analyze()
const outlierAnomaly = snap14.anomalies.find(
  a => a.type === 'score-outlier' && a.primitives.includes('outlier'),
)
assert(outlierAnomaly !== undefined, 'score outlier anomaly detected')
obs14.destroy()

// 14b. Of n scores none is more than sqrt(n - 1) deviations from their mean: exactly two at n = 5.
// Small whole numbers, on which the comparison is exact.
const outliersOf = (scores: number[]): string => {
  const o = observer()
  o.addEcosystem(makeEcosystem('eco-few', scores.map((score, k) => makePrimitive({ name: `p${k}`, score }))))
  const found = o.analyze().anomalies.filter(a => a.type === 'score-outlier').flatMap(a => a.primitives)
  o.destroy()
  return found.join(',')
}
assert(outliersOf([3, 3, 3, 3, 900]) === '', 'five scores with a wild one hold no outlier')
assert(outliersOf([3, 3, 3, 3, 3, 900]) === 'p5', 'six scores with a wild one hold that outlier')

// 15. Event emission -- pattern:detected
console.log('\n--- Events ---')
const obs15 = observer({ patternThreshold: 2 })
const detectedPatterns: CompositionPattern[] = []
obs15.on('pattern:detected', ({ pattern }) => { detectedPatterns.push(pattern) })
obs15.addEcosystem(makeEcosystem('eco-ev', [
  makePrimitive({ name: 'a', composesFrom: ['x', 'y'] }),
  makePrimitive({ name: 'b', composesFrom: ['x', 'y'] }),
]))
obs15.analyze()
assert(detectedPatterns.length > 0, 'pattern:detected event emitted')
obs15.destroy()

// 16. Event emission -- insight:new
const obs16 = observer()
const newInsights: Insight[] = []
obs16.on('insight:new', ({ insight }) => { newInsights.push(insight) })
obs16.addEcosystem(makeEcosystem('eco-ins', [
  makePrimitive({ name: 'scored', score: 0.9 }),
]))
obs16.analyze()
assert(newInsights.length > 0, 'insight:new event emitted')
obs16.destroy()

// 17. Event emission -- analysis:complete
const obs17 = observer()
let analysisCompleteCount = 0
obs17.on('analysis:complete', () => { analysisCompleteCount++ })
obs17.analyze()
obs17.analyze()
assert(analysisCompleteCount === 2, 'analysis:complete event emitted on each analyze()')
obs17.destroy()

// 18. Start/stop lifecycle
console.log('\n--- Lifecycle ---')
const obs18 = observer()
obs18.addEcosystem(makeEcosystem('eco-life', [makePrimitive()]))
obs18.start(100_000) // long interval so it won't re-fire during test
assert(obs18.status().running === true, 'start() sets running to true')
assert(obs18.status().snapshots >= 1, 'start() runs an immediate analysis')
obs18.stop()
assert(obs18.status().running === false, 'stop() sets running to false')
obs18.destroy()

// 19. Unsubscribe works
const obs19 = observer()
let eventCount = 0
const unsub = obs19.on('analysis:complete', () => { eventCount++ })
obs19.analyze()
assert(eventCount === 1, 'event received before unsubscribe')
unsub()
obs19.analyze()
assert(eventCount === 1, 'no event after unsubscribe')
obs19.destroy()

// 20. Snapshots are retained up to maxSnapshots
const obs20 = observer({ maxSnapshots: 3 })
obs20.addEcosystem(makeEcosystem('eco-snap', [makePrimitive()]))
obs20.analyze()
obs20.analyze()
obs20.analyze()
obs20.analyze()
obs20.analyze()
assert(obs20.snapshots().length === 3, 'snapshots capped at maxSnapshots')
obs20.destroy()

// ---- Found while writing the observer's rules (29 Nov 2026) ----
{
  const o = observer({ patternThreshold: 1 })
  o.addEcosystem(makeEcosystem('e', [makePrimitive({ name: 'u', composesFrom: ['a', 'a', 'b'] })]))
  const ps = o.analyze().patterns
  assert(ps.length === 1 && ps[0].pair.join() === 'a,b' && ps[0].frequency === 1, 'a primitive listed twice makes no pair with itself')
}
{
  const o = observer()
  o.addEcosystem(makeEcosystem('e1', [makePrimitive({ name: 'u1', composesFrom: ['a', 'b'] }), makePrimitive({ name: 'u2', composesFrom: ['a', 'b'] })]))
  const before = o.analyze().patterns.length
  o.addEcosystem(makeEcosystem('e2', [makePrimitive({ name: 'v', composesFrom: ['b', 'a'] })]))
  assert(before === 0 && o.analyze().patterns.length === 1, 'a pattern needs three contexts by default')
}
{
  const o = observer()
  o.addEcosystem(makeEcosystem('e', [makePrimitive({ name: 'used' }), makePrimitive({ name: 'idle' }),
    makePrimitive({ name: 'user', composesFrom: ['used'], deprecated: true })]))
  const d = o.analyze().insights.filter((i: any) => i.kind === 'deprecation-candidate').map((i: any) => i.primitive)
  assert(d.join() === 'idle', 'a deprecation candidate is a primitive nothing uses')
}

// ---- Summary --------------------------------------------------------------

console.log(`\n${'='.repeat(50)}`)
// Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
// twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
// when one unsubscribe was called twice. Two subscriptions with one removed (twice) hear what one hears.
{
  const heard = (twice: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = observer({ patternThreshold: 2 }); const E = 'pattern:detected'
    const u = o.on(E, f); if (twice) { o.on(E, f); u(); u() }
    o.addEcosystem(makeEcosystem('eco-unsub', [makePrimitive({ name: 'a', composesFrom: ['x', 'y'] }), makePrimitive({ name: 'b', composesFrom: ['x', 'y'] })]))
    o.analyze(); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'one unsubscribe called twice leaves the other subscription')
}

// Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
// With a throwing listener first, the call does not throw and the next listener hears what it hears alone.
{
  const heard = (bad: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = observer({ patternThreshold: 2 }); const E = 'pattern:detected'
    if (bad) o.on(E, () => { throw new Error("listener fault") }); o.on(E, f)
    try {
    o.addEcosystem(makeEcosystem('eco-bad', [makePrimitive({ name: 'a', composesFrom: ['x', 'y'] }), makePrimitive({ name: 'b', composesFrom: ['x', 'y'] })]))
    o.analyze() } catch { return -1 }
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
    const o = observer({ patternThreshold: 2 }); const E = 'pattern:detected'
    if (selfFirst) { const u = o.on(E, () => { u() }) }; o.on(E, f)
    o.addEcosystem(makeEcosystem('eco-self', [makePrimitive({ name: 'a', composesFrom: ['x', 'y'] }), makePrimitive({ name: 'b', composesFrom: ['x', 'y'] })]))
    o.analyze(); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that unsubscribes itself does not make the next one skipped')
}

// Decision 10, 30 Nov 2026: the spec's names, beside the code's own
const obsSpec = observer()
assert(obsSpec.patterns().length === 0 && obsSpec.insights().length === 0, 'no patterns or insights before the first analysis')
obsSpec.observe(makeEcosystem('eco-spec', [makePrimitive()]))
assert(obsSpec.status().ecosystems === 1, 'observe adds the ecosystem')
const snapSpec = obsSpec.analyze()
assert(obsSpec.patterns().length === snapSpec.patterns.length && obsSpec.insights().length === snapSpec.insights.length, 'patterns and insights are those of the last analysis')
assert(obsSpec.unobserve('eco-spec') === true && obsSpec.unobserve('eco-spec') === false, 'unobserve removes it, once')
obsSpec.destroy()

const obsLong = observer()
const realInterval = globalThis.setInterval
let askedFor = 0
globalThis.setInterval = ((_: () => void, ms: number) => { askedFor = ms; return realInterval(() => {}, 1000) }) as unknown as typeof setInterval
obsLong.start(30 * 86400000)
globalThis.setInterval = realInterval
obsLong.destroy()
assert(askedFor === 2147483647, 'an interval longer than one timer can hold counts as the longest one, not as 1 ms')

console.log(`observer tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
