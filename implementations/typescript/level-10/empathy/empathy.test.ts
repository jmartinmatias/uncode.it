/**
 * Tests for empathy --- Level 10 Primitive (Conscience)
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx empathy.test.ts
 */

import {
  createEmpathy,
  type Empathy,
  type Interaction,
  type QueryInteraction,
  type NavigationInteraction,
  type ErrorInteraction,
  type FeedbackInteraction,
  type UserProfile,
  type AnticipatedNeed,
  type AdaptationRecommendation,
} from './empathy'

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

const now = Date.now()

const makeQuery = (userId: string, complexity: 'simple' | 'moderate' | 'complex' = 'moderate', content = 'query'): QueryInteraction => ({
  kind: 'query',
  userId,
  timestamp: now + Math.random() * 1000,
  content,
  complexity,
})

const makeNav = (userId: string, from: string, to: string): NavigationInteraction => ({
  kind: 'navigation',
  userId,
  timestamp: now + Math.random() * 1000,
  from,
  to,
  duration: 500,
})

const makeError = (userId: string, errorType: string, recovered = false): ErrorInteraction => ({
  kind: 'error',
  userId,
  timestamp: now + Math.random() * 1000,
  errorType,
  context: 'test context',
  recovered,
})

const makeFeedback = (userId: string, sentiment: 'positive' | 'neutral' | 'negative', content = 'feedback'): FeedbackInteraction => ({
  kind: 'feedback',
  userId,
  timestamp: now + Math.random() * 1000,
  sentiment,
  content,
})

const observeMultiple = (empathy: Empathy, userId: string, count: number): void => {
  for (let i = 0; i < count; i++) {
    empathy.observe(makeQuery(userId, 'moderate'))
  }
}

// ---- Tests ----------------------------------------------------------------

console.log('empathy --- Level 10 Primitive (Conscience) Tests\n')

// 1. Factory function returns valid empathy engine
console.log('--- Creation ---')
const e1 = createEmpathy()
assert(typeof e1.observe === 'function', 'factory returns empathy with observe()')
assert(typeof e1.buildProfile === 'function', 'factory returns empathy with buildProfile()')
assert(typeof e1.anticipateNeeds === 'function', 'factory returns empathy with anticipateNeeds()')
e1.destroy()

// 2. Initial status is clean
const e2 = createEmpathy()
const s2 = e2.status()
assert(s2.usersTracked === 0, 'initial status: zero users tracked')
assert(s2.totalInteractions === 0, 'initial status: zero interactions')
assert(s2.profilesBuilt === 0, 'initial status: zero profiles')
e2.destroy()

// 3. Observe interactions
console.log('\n--- Observation ---')
const e3 = createEmpathy()
e3.observe(makeQuery('user-1', 'simple'))
e3.observe(makeNav('user-1', '/home', '/docs'))
assert(e3.interactions('user-1').length === 2, 'two interactions observed for user-1')
assert(e3.status().usersTracked === 1, 'one user tracked')
e3.destroy()

// 4. Empty userId throws
const e4 = createEmpathy()
assertThrows(
  () => e4.observe({ ...makeQuery('user-1'), userId: '' }),
  'empty userId throws',
)
e4.destroy()

// 5. Multi-user tracking
const e5 = createEmpathy()
e5.observe(makeQuery('user-1'))
e5.observe(makeQuery('user-2'))
e5.observe(makeQuery('user-2'))
assert(e5.status().usersTracked === 2, 'two users tracked')
assert(e5.interactions('user-1').length === 1, 'user-1 has 1 interaction')
assert(e5.interactions('user-2').length === 2, 'user-2 has 2 interactions')
e5.destroy()

// 6. Build profile
console.log('\n--- Profile building ---')
const e6 = createEmpathy({ profileThreshold: 3 })
observeMultiple(e6, 'user-1', 4)
const p6 = e6.buildProfile('user-1')
assert(p6.userId === 'user-1', 'profile userId matches')
assert(typeof p6.expertise === 'string', 'expertise level assigned')
assert(p6.interactionCount === 4, 'interaction count correct')
e6.destroy()

// 7. Build profile below threshold throws
const e7 = createEmpathy({ profileThreshold: 5 })
observeMultiple(e7, 'user-1', 3)
assertThrows(
  () => e7.buildProfile('user-1'),
  'build profile below threshold throws',
)
e7.destroy()

// 8. Build profile for unknown user throws
const e8 = createEmpathy()
assertThrows(() => e8.buildProfile('nonexistent'), 'build profile for unknown user throws')
e8.destroy()

// 9. Expert user detection
console.log('\n--- Expertise inference ---')
const e9 = createEmpathy({ profileThreshold: 3 })
for (let i = 0; i < 5; i++) {
  e9.observe(makeQuery('expert-user', 'complex'))
}
const p9 = e9.buildProfile('expert-user')
assert(p9.expertise === 'expert' || p9.expertise === 'advanced', 'complex-query user detected as expert/advanced')
e9.destroy()

// 10. Novice user detection
const e10 = createEmpathy({ profileThreshold: 3 })
e10.observe(makeQuery('novice-user', 'simple'))
e10.observe(makeError('novice-user', 'syntax'))
e10.observe(makeError('novice-user', 'syntax'))
e10.observe(makeError('novice-user', 'runtime'))
e10.observe(makeQuery('novice-user', 'simple'))
const p10 = e10.buildProfile('novice-user')
assert(p10.expertise === 'novice', 'high-error-rate user detected as novice')
e10.destroy()

// 11. Frustration detection from repeated errors
console.log('\n--- Frustration detection ---')
const e11 = createEmpathy({ profileThreshold: 3 })
e11.observe(makeError('user-1', 'timeout'))
e11.observe(makeError('user-1', 'timeout'))
e11.observe(makeError('user-1', 'timeout'))
e11.observe(makeQuery('user-1', 'simple'))
const p11 = e11.buildProfile('user-1')
assert(p11.frustrations.length > 0, 'frustrations detected from repeated errors')
assert(p11.frustrations.some(f => f.description.includes('timeout')), 'frustration references error type')
e11.destroy()

// 12. Frustration from negative feedback
const e12 = createEmpathy({ profileThreshold: 3 })
e12.observe(makeFeedback('user-1', 'negative', 'too slow'))
e12.observe(makeQuery('user-1', 'simple'))
e12.observe(makeQuery('user-1', 'simple'))
const p12 = e12.buildProfile('user-1')
assert(p12.frustrations.some(f => f.description.includes('too slow')), 'frustration detected from negative feedback')
e12.destroy()

// 13. Anticipate guidance need for novice
console.log('\n--- Need anticipation ---')
const e13 = createEmpathy({ profileThreshold: 3 })
e13.observe(makeQuery('novice', 'simple'))
e13.observe(makeError('novice', 'err'))
e13.observe(makeError('novice', 'err'))
e13.observe(makeError('novice', 'err'))
e13.observe(makeQuery('novice', 'simple'))
e13.buildProfile('novice')
const needs13 = e13.anticipateNeeds('novice')
const hasGuidance = needs13.some(n => n.kind === 'guidance')
assert(hasGuidance, 'guidance need anticipated for novice user')
e13.destroy()

// 14. Anticipate recovery need for frustrated user
const e14 = createEmpathy({ profileThreshold: 3 })
e14.observe(makeError('user-1', 'crash'))
e14.observe(makeError('user-1', 'crash'))
e14.observe(makeError('user-1', 'crash'))
e14.observe(makeQuery('user-1', 'simple'))
e14.buildProfile('user-1')
const needs14 = e14.anticipateNeeds('user-1')
const hasRecovery = needs14.some(n => n.kind === 'recovery')
assert(hasRecovery, 'recovery need anticipated for frustrated user')
e14.destroy()

// 15. Anticipate without profile throws
const e15 = createEmpathy()
assertThrows(() => e15.anticipateNeeds('no-profile'), 'anticipateNeeds without profile throws')
e15.destroy()

// 16. Generate recommendations
console.log('\n--- Recommendations ---')
const e16 = createEmpathy({ profileThreshold: 3 })
e16.observe(makeQuery('novice', 'simple'))
e16.observe(makeError('novice', 'err'))
e16.observe(makeError('novice', 'err'))
e16.observe(makeError('novice', 'err'))
e16.observe(makeQuery('novice', 'simple'))
e16.buildProfile('novice')
const recs16 = e16.generateRecommendations('novice')
assert(recs16.length > 0, 'recommendations generated')
assert(recs16.every(r => typeof r.priority === 'string'), 'all recommendations have priority')
assert(recs16.every(r => r.userId === 'novice'), 'all recommendations target correct user')
e16.destroy()

// 17. Event: interaction:observed
console.log('\n--- Events ---')
const e17 = createEmpathy()
const obsEvents: Interaction[] = []
e17.on('interaction:observed', ({ interaction }) => { obsEvents.push(interaction) })
e17.observe(makeQuery('user-1'))
assert(obsEvents.length === 1, 'interaction:observed event emitted')
e17.destroy()

// 18. Event: profile:updated
const e18 = createEmpathy({ profileThreshold: 2 })
const profEvents: UserProfile[] = []
e18.on('profile:updated', ({ profile }) => { profEvents.push(profile) })
observeMultiple(e18, 'user-1', 3)
e18.buildProfile('user-1')
assert(profEvents.length === 1, 'profile:updated event emitted')
e18.destroy()

// 19. Unsubscribe works
const e19 = createEmpathy()
let evtCount = 0
const unsub = e19.on('interaction:observed', () => { evtCount++ })
e19.observe(makeQuery('user-1'))
assert(evtCount === 1, 'event received before unsubscribe')
unsub()
e19.observe(makeQuery('user-1'))
assert(evtCount === 1, 'no event after unsubscribe')
e19.destroy()

// 20. Destroy clears all state
console.log('\n--- Lifecycle ---')
const e20 = createEmpathy({ profileThreshold: 2 })
observeMultiple(e20, 'user-1', 3)
e20.buildProfile('user-1')
e20.destroy()
const s20 = e20.status()
assert(s20.usersTracked === 0, 'destroy clears users')
assert(s20.totalInteractions === 0, 'destroy clears interactions')
assert(s20.profilesBuilt === 0, 'destroy clears profiles')

// ---- Summary --------------------------------------------------------------

console.log(`\n${'='.repeat(50)}`)
// Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
// twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
// when one unsubscribe was called twice. Two subscriptions with one removed (twice) hear what one hears.
{
  const heard = (twice: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createEmpathy(); const E = 'interaction:observed'
    const u = o.on(E, f); if (twice) { o.on(E, f); u(); u() }
    o.observe(makeQuery('user-1')); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'one unsubscribe called twice leaves the other subscription')
}

// Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
// With a throwing listener first, the call does not throw and the next listener hears what it hears alone.
{
  const heard = (bad: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createEmpathy(); const E = 'interaction:observed'
    if (bad) o.on(E, () => { throw new Error("listener fault") }); o.on(E, f)
    try {
    o.observe(makeQuery('user-1')) } catch { return -1 }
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
    const o = createEmpathy(); const E = 'interaction:observed'
    if (selfFirst) { const u = o.on(E, () => { u() }) }; o.on(E, f)
    o.observe(makeQuery('user-1')); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that unsubscribes itself does not make the next one skipped')
}

console.log(`empathy tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
