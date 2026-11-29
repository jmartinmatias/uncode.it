/**
 * Tests for narrative --- Level 10 Primitive (Conscience)
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx narrative.test.ts
 */

import {
  createNarrative,
  type Narrative,
  type ChronicleEvent,
  type MilestoneEvent,
  type IncidentEvent,
  type ShiftEvent,
  type DiscoveryEvent,
  type Chapter,
  type NarrativeArc,
  type MissionDrift,
  type MeaningReport,
} from './narrative'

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

const baseTime = 1000000

const makeMilestone = (id: string, ts: number, title = 'Milestone', significance: 'minor' | 'moderate' | 'major' = 'moderate'): MilestoneEvent => ({
  kind: 'milestone',
  id,
  timestamp: ts,
  title,
  description: `${title} description`,
  significance,
})

const makeIncident = (id: string, ts: number, title = 'Incident', resolved = false): IncidentEvent => ({
  kind: 'incident',
  id,
  timestamp: ts,
  title,
  description: `${title} description`,
  severity: 'medium',
  resolved,
})

const makeShift = (id: string, ts: number, from: string, to: string): ShiftEvent => ({
  kind: 'shift',
  id,
  timestamp: ts,
  title: `Shift from ${from} to ${to}`,
  description: `Shifting focus from ${from} to ${to}`,
  from,
  to,
})

const makeDiscovery = (id: string, ts: number, title = 'Discovery'): DiscoveryEvent => ({
  kind: 'discovery',
  id,
  timestamp: ts,
  title,
  description: `${title} description`,
  impact: 'medium',
})

// ---- Tests ----------------------------------------------------------------

console.log('narrative --- Level 10 Primitive (Conscience) Tests\n')

// 1. Factory function returns valid narrative engine
console.log('--- Creation ---')
const n1 = createNarrative()
assert(typeof n1.chronicle === 'function', 'factory returns narrative with chronicle()')
assert(typeof n1.formChapters === 'function', 'factory returns narrative with formChapters()')
assert(typeof n1.trackArc === 'function', 'factory returns narrative with trackArc()')
n1.destroy()

// 2. Initial status is clean
const n2 = createNarrative()
const s2 = n2.status()
assert(s2.eventsChronicled === 0, 'initial status: zero events')
assert(s2.chaptersFormed === 0, 'initial status: zero chapters')
assert(s2.arcsTracked === 0, 'initial status: zero arcs')
n2.destroy()

// 3. Chronicle events
console.log('\n--- Chronicling ---')
const n3 = createNarrative()
n3.chronicle(makeMilestone('e1', baseTime, 'Launch'))
n3.chronicle(makeIncident('e2', baseTime + 100, 'Outage'))
assert(n3.events().length === 2, 'two events chronicled')
assert(n3.events()[0].kind === 'milestone', 'first event is milestone')
n3.destroy()

// 4. Duplicate event id throws
const n4 = createNarrative()
n4.chronicle(makeMilestone('e1', baseTime))
assertThrows(
  () => n4.chronicle(makeMilestone('e1', baseTime + 1)),
  'duplicate event id throws',
)
n4.destroy()

// 5. Empty event id throws
const n5 = createNarrative()
assertThrows(
  () => n5.chronicle({ ...makeMilestone('e1', baseTime), id: '' }),
  'empty event id throws',
)
n5.destroy()

// 6. Empty event title throws
const n6 = createNarrative()
assertThrows(
  () => n6.chronicle({ ...makeMilestone('e1', baseTime), title: '' }),
  'empty event title throws',
)
n6.destroy()

// 7. Form chapters groups events
console.log('\n--- Chapter formation ---')
const n7 = createNarrative({ maxEventsPerChapter: 3 })
for (let i = 0; i < 7; i++) {
  n7.chronicle(makeMilestone(`e${i}`, baseTime + i * 100))
}
const chapters7 = n7.formChapters()
assert(chapters7.length === 3, 'events split into 3 chapters (3+3+1)')
assert(chapters7[0].events.length === 3, 'first chapter has 3 events')
assert(chapters7[2].events.length === 1, 'last chapter has 1 event')
n7.destroy()

// 8. Chapters have themes
const n8 = createNarrative({ maxEventsPerChapter: 5 })
n8.chronicle(makeMilestone('m1', baseTime))
n8.chronicle(makeMilestone('m2', baseTime + 1))
n8.chronicle(makeMilestone('m3', baseTime + 2))
const chapters8 = n8.formChapters()
assert(chapters8[0].theme === 'Progress and Achievement', 'milestone-heavy chapter gets progress theme')
n8.destroy()

// 9. Empty events returns no chapters
const n9 = createNarrative()
assert(n9.formChapters().length === 0, 'no chapters from empty events')
n9.destroy()

// 10. Track a narrative arc
console.log('\n--- Arc tracking ---')
const n10 = createNarrative()
const arc10 = n10.trackArc('Feature Alpha', 'planning', 'shipped')
assert(arc10.name === 'Feature Alpha', 'arc name stored')
assert(arc10.origin === 'planning', 'arc origin stored')
assert(arc10.destination === 'shipped', 'arc destination stored')
assert(arc10.status === 'active', 'arc starts active')
assert(arc10.progress === 0, 'arc starts at 0 progress')
n10.destroy()

// 11. Empty arc name throws
const n11 = createNarrative()
assertThrows(() => n11.trackArc('', 'a', 'b'), 'empty arc name throws')
n11.destroy()

// 12. Advance an arc
const n12 = createNarrative()
n12.chronicle(makeMilestone('e1', baseTime))
const arc12 = n12.trackArc('Build', 'start', 'end')
const advanced12 = n12.advanceArc(arc12.id, 'e1', 'in-progress')
assert(advanced12.trajectory === 'in-progress', 'arc trajectory updated')
assert(advanced12.events.length === 1, 'event linked to arc')
assert(advanced12.progress > 0, 'arc progress increased')
n12.destroy()

// 13. Advance nonexistent arc throws
const n13 = createNarrative()
assertThrows(() => n13.advanceArc('fake-id', 'e1', 'traj'), 'advance nonexistent arc throws')
n13.destroy()

// 14. Complete an arc
console.log('\n--- Arc completion ---')
const n14 = createNarrative()
const arc14 = n14.trackArc('Release', 'dev', 'prod')
const completed14 = n14.completeArc(arc14.id)
assert(completed14.status === 'completed', 'arc marked completed')
assert(completed14.progress === 1, 'completed arc at 100% progress')
n14.destroy()

// 15. Cannot advance completed arc
const n15 = createNarrative()
n15.chronicle(makeMilestone('e1', baseTime))
const arc15 = n15.trackArc('Done', 'a', 'b')
n15.completeArc(arc15.id)
assertThrows(
  () => n15.advanceArc(arc15.id, 'e1', 'traj'),
  'cannot advance completed arc',
)
n15.destroy()

// 16. Detect drift -- sudden drift from shift events
console.log('\n--- Drift detection ---')
const n16 = createNarrative()
n16.chronicle(makeShift('s1', baseTime, 'frontend', 'backend'))
const arc16 = n16.trackArc('Build UI', 'frontend design', 'frontend shipped')
n16.advanceArc(arc16.id, 's1', 'unexpected backend work')
n16.chronicle(makeShift('s2', baseTime + 1, 'backend', 'infra'))
n16.advanceArc(arc16.id, 's2', 'infrastructure changes')
n16.chronicle(makeMilestone('m1', baseTime + 2))
n16.advanceArc(arc16.id, 'm1', 'still off track')
const drifts16 = n16.detectDrift()
const hasSuddenDrift = drifts16.some(d => d.kind === 'sudden')
assert(hasSuddenDrift, 'sudden drift detected from shift events on arc')
n16.destroy()

// 17. Generate meaning report
console.log('\n--- Meaning reports ---')
const n17 = createNarrative()
n17.chronicle(makeMilestone('m1', baseTime, 'Launch', 'major'))
n17.chronicle(makeIncident('i1', baseTime + 50, 'Bug'))
n17.chronicle(makeDiscovery('d1', baseTime + 100, 'New pattern'))
n17.formChapters()
n17.trackArc('Sprint 1', 'kickoff', 'demo')
const report17 = n17.generateReport('Sprint Review', baseTime - 10, baseTime + 200)
assert(report17.title === 'Sprint Review', 'report title stored')
assert(report17.insights.length > 0, 'report has insights')
assert(typeof report17.coherenceScore === 'number', 'coherence score computed')
assert(typeof report17.valueAssessment === 'string', 'value assessment generated')
n17.destroy()

// 18. Report invalid period throws
const n18 = createNarrative()
assertThrows(
  () => n18.generateReport('Bad', 100, 50),
  'report with start >= end throws',
)
n18.destroy()

// 19. Event: event:chronicled
console.log('\n--- Events ---')
const n19 = createNarrative()
const chronicledEvents: ChronicleEvent[] = []
n19.on('event:chronicled', ({ event }) => { chronicledEvents.push(event) })
n19.chronicle(makeMilestone('e1', baseTime))
assert(chronicledEvents.length === 1, 'event:chronicled event emitted')
n19.destroy()

// 20. Destroy clears all state
console.log('\n--- Lifecycle ---')
const n20 = createNarrative()
n20.chronicle(makeMilestone('e1', baseTime))
n20.formChapters()
n20.trackArc('Arc', 'a', 'b')
n20.destroy()
const s20 = n20.status()
assert(s20.eventsChronicled === 0, 'destroy clears events')
assert(s20.chaptersFormed === 0, 'destroy clears chapters')
assert(s20.arcsTracked === 0, 'destroy clears arcs')

// ---- Summary --------------------------------------------------------------

console.log(`\n${'='.repeat(50)}`)
// Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
// twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
// when one unsubscribe was called twice. Two subscriptions with one removed (twice) hear what one hears.
{
  const heard = (twice: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createNarrative(); const E = 'event:chronicled'
    const u = o.on(E, f); if (twice) { o.on(E, f); u(); u() }
    o.chronicle(makeMilestone('e1', baseTime)); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'one unsubscribe called twice leaves the other subscription')
}

// Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
// With a throwing listener first, the call does not throw and the next listener hears what it hears alone.
{
  const heard = (bad: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createNarrative(); const E = 'event:chronicled'
    if (bad) o.on(E, () => { throw new Error("listener fault") }); o.on(E, f)
    try {
    o.chronicle(makeMilestone('e1', baseTime)) } catch { return -1 }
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
    const o = createNarrative(); const E = 'event:chronicled'
    if (selfFirst) { const u = o.on(E, () => { u() }) }; o.on(E, f)
    o.chronicle(makeMilestone('e1', baseTime)); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that unsubscribes itself does not make the next one skipped')
}

console.log(`narrative tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
