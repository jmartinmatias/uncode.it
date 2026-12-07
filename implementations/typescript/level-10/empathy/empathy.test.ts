/**
 * Tests for empathy, level 10.
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx empathy.test.ts
 *
 * Reworked 7 Dec 2026 with the brick. Of the 38 checks before, 35 are kept as they were or with
 * the profile no longer built by hand; the check that buildProfile emits 'profile:updated' is
 * replaced (observe emits it now), and the checks marked "fault" are new: each fails on the code
 * as it was (buildProfile is still called before the needs are asked for, as the code before
 * needed, so that the file runs on it to the end). The last part follows the rules proved in Lean on a model (Level10.lean, empathy_*).
 */

import {
  createEmpathy,
  inferExpertise,
  needsOf,
  priorityOf,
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

let clock = 1000
const tick = (): number => ++clock

const makeQuery = (userId: string, complexity: 'simple' | 'moderate' | 'complex' = 'moderate', content = 'query', timestamp = tick()): QueryInteraction => ({
  kind: 'query', userId, timestamp, content, complexity,
})

const makeNav = (userId: string, from: string, to: string, timestamp = tick()): NavigationInteraction => ({
  kind: 'navigation', userId, timestamp, from, to, duration: 500,
})

const makeError = (userId: string, errorType: string, recovered = false, timestamp = tick()): ErrorInteraction => ({
  kind: 'error', userId, timestamp, errorType, context: 'test context', recovered,
})

const makeFeedback = (userId: string, sentiment: 'positive' | 'neutral' | 'negative', content = 'feedback', timestamp = tick()): FeedbackInteraction => ({
  kind: 'feedback', userId, timestamp, sentiment, content,
})

const observeMultiple = (empathy: Empathy, userId: string, count: number): void => {
  for (let i = 0; i < count; i++) {
    empathy.observe(makeQuery(userId, 'moderate'))
  }
}

// ---- Tests ----------------------------------------------------------------

console.log('empathy, level 10: tests\n')

console.log('--- Creation ---')
const e1 = createEmpathy()
assert(typeof e1.observe === 'function', 'factory returns empathy with observe()')
assert(typeof e1.buildProfile === 'function', 'factory returns empathy with buildProfile()')
assert(typeof e1.anticipateNeeds === 'function', 'factory returns empathy with anticipateNeeds()')
e1.destroy()

const e2 = createEmpathy()
const s2 = e2.status()
assert(s2.usersTracked === 0, 'initial status: zero users tracked')
assert(s2.totalInteractions === 0, 'initial status: zero interactions')
assert(s2.profilesBuilt === 0, 'initial status: zero profiles')
assert(e2.profiles().length === 0, 'no profile before anything is observed')
e2.destroy()

console.log('\n--- Observation ---')
const e3 = createEmpathy()
e3.observe(makeQuery('user-1', 'simple'))
e3.observe(makeNav('user-1', '/home', '/docs'))
assert(e3.interactions('user-1').length === 2, 'two interactions observed for user-1')
assert(e3.status().usersTracked === 1, 'one user tracked')
assert(e3.interactions('nobody').length === 0, 'nothing is kept of a user never seen')
e3.destroy()

const e4 = createEmpathy()
assertThrows(() => e4.observe({ ...makeQuery('user-1'), userId: '' }), 'empty userId throws')
// fault: a userId of spaces, an unknown kind, an unknown complexity or sentiment and a time that
// is no number were all kept
assertThrows(() => e4.observe({ ...makeQuery('user-1'), userId: ' \t\n' }), 'fault: a blank userId throws')
assertThrows(() => e4.observe({ ...makeQuery('user-1'), kind: 'search' } as unknown as Interaction), 'fault: an unknown kind throws')
assertThrows(() => e4.observe({ ...makeQuery('user-1'), complexity: 'hard' } as unknown as Interaction), 'fault: an unknown complexity throws')
assertThrows(() => e4.observe({ ...makeFeedback('user-1', 'neutral'), sentiment: 'angry' } as unknown as Interaction), 'fault: an unknown sentiment throws')
assertThrows(() => e4.observe(makeQuery('user-1', 'simple', 'q', NaN)), 'fault: a time that is not a number throws')
assertThrows(() => e4.observe(makeQuery('user-1', 'simple', 'q', Infinity)), 'fault: a time without end throws')
assertThrows(() => e4.observe(null as unknown as Interaction), 'no interaction at all throws')
assert(e4.status().usersTracked === 0 && e4.status().totalInteractions === 0, 'fault: nothing is kept of a refused interaction')
{
  let heard = 0
  e4.on('interaction:observed', () => { heard++ })
  try { e4.observe({ ...makeQuery('user-1'), kind: 'search' } as unknown as Interaction) } catch { /* refused */ }
  assert(heard === 0, 'fault: a refused interaction emits nothing')
}
e4.destroy()

const e5 = createEmpathy()
e5.observe(makeQuery('user-1'))
e5.observe(makeQuery('user-2'))
e5.observe(makeQuery('user-2'))
assert(e5.status().usersTracked === 2, 'two users tracked')
assert(e5.interactions('user-1').length === 1, 'user-1 has 1 interaction')
assert(e5.interactions('user-2').length === 2, 'user-2 has 2 interactions')
e5.destroy()

// fault: the caller's own object was kept, so changing it afterwards changed what the engine held
{
  const e = createEmpathy({ profileThreshold: 1 })
  const mine = { ...makeQuery('user-1', 'complex') } as { -readonly [K in keyof QueryInteraction]: QueryInteraction[K] }
  e.observe(mine)
  mine.complexity = 'simple'
  assert((e.interactions('user-1')[0] as QueryInteraction).complexity === 'complex', 'fault: changing the object after observe changes nothing kept')
  const got = e.interactions('user-1')[0] as { complexity: string }
  got.complexity = 'simple'
  assert((e.interactions('user-1')[0] as QueryInteraction).complexity === 'complex', 'fault: changing what interactions() gave changes nothing kept')
}

// fault: every interaction was kept for ever; profileDepth did not exist
{
  const e = createEmpathy({ profileDepth: 3, profileThreshold: 1 })
  for (let i = 0; i < 5; i++) e.observe(makeQuery('user-1', 'simple', `q${i}`))
  const kept = e.interactions('user-1') as QueryInteraction[]
  assert(kept.length === 3, 'fault: no more interactions are kept than profileDepth')
  assert(kept.map(k => k.content).join() === 'q2,q3,q4', 'fault: the kept interactions are the newest, oldest first')
  assert(e.buildProfile('user-1').interactionCount === 3, 'fault: the profile counts the kept interactions')
  e.observe(makeQuery('user-2', 'simple'))
  assert(e.interactions('user-1').length === 3 && e.interactions('user-2').length === 1, 'the depth is for each user')
}

console.log('\n--- Profile ---')
const e6 = createEmpathy({ profileThreshold: 3 })
observeMultiple(e6, 'user-1', 4)
const p6 = e6.buildProfile('user-1')
assert(p6.userId === 'user-1', 'profile userId matches')
assert(typeof p6.expertise === 'string', 'expertise level assigned')
assert(p6.interactionCount === 4, 'interaction count correct')
e6.destroy()

const e7 = createEmpathy({ profileThreshold: 5 })
observeMultiple(e7, 'user-1', 3)
assertThrows(() => e7.buildProfile('user-1'), 'build profile below threshold throws')
assert(e7.profile('user-1') === null, 'profile() is null below the threshold')
assert(e7.status().profilesBuilt === 0, 'a user below the threshold is not counted as a profile')
e7.destroy()

const e8 = createEmpathy()
assertThrows(() => e8.buildProfile('nonexistent'), 'build profile for unknown user throws')
assert(e8.profile('nonexistent') === null, 'profile() of an unknown user is null')
e8.destroy()

// fault: the profile was the one last built by hand, so it went stale as the user went on
{
  const e = createEmpathy({ profileThreshold: 3 })
  e.observe(makeError('user-1', 'syntax'))
  e.observe(makeError('user-1', 'syntax'))
  e.observe(makeQuery('user-1', 'simple'))
  assert(e.buildProfile('user-1').expertise === 'novice', 'three interactions, two of them errors: a novice')
  for (let i = 0; i < 20; i++) e.observe(makeQuery('user-1', 'complex'))
  assert(e.profile('user-1')!.expertise === 'expert', 'fault: profile() follows what was observed since')
  assert(e.profile('user-1')!.interactionCount === 23, 'fault: profile() counts what was observed since')
  assert(!e.anticipateNeeds('user-1').some(n => n.kind === 'guidance'), 'fault: no guidance for a user who is no longer a novice')
}

// fault: the profile handed out was the engine's own, so changing it changed the engine
{
  const e = createEmpathy({ profileThreshold: 1 })
  e.observe(makeNav('user-1', '/a', '/docs'))
  e.observe(makeNav('user-1', '/a', '/docs'))
  const p = e.buildProfile('user-1')
  ;(p.preferences as unknown[]).length = 0
  ;(p.goals as unknown[]).push({ id: 'fake' })
  const again = e.profile('user-1')!
  assert(again.preferences.length === 1 && again.goals.length === 0, 'fault: changing a profile handed out changes nothing kept')
}

// fault: firstSeen and lastSeen were the times of the first and last to arrive, not the earliest and latest
{
  const e = createEmpathy({ profileThreshold: 1 })
  e.observe(makeQuery('user-1', 'simple', 'q', 50))
  e.observe(makeQuery('user-1', 'simple', 'q', 90))
  e.observe(makeQuery('user-1', 'simple', 'q', 20))
  const p = e.buildProfile('user-1')
  assert(p.firstSeen === 20 && p.lastSeen === 90, 'fault: first and last seen are the earliest and latest times')
}

// fault: profiles() came in the order the profiles were built
{
  const e = createEmpathy({ profileThreshold: 1 })
  e.observe(makeQuery('early', 'simple', 'q', 100))
  e.observe(makeQuery('late', 'simple', 'q', 300))
  e.observe(makeQuery('middle', 'simple', 'q', 200))
  e.observe(makeQuery('also-late', 'simple', 'q', 300))
  e.buildProfile('early'); e.buildProfile('middle'); e.buildProfile('late'); e.buildProfile('also-late')
  assert(e.profiles().map(p => p.userId).join() === 'late,also-late,middle,early', 'fault: profiles() gives the user seen last first, equals as first seen')
  e.observe(makeQuery('early', 'simple', 'q', 400))
  assert(e.profiles()[0].userId === 'early', 'a user seen again moves to the front')
}

console.log('\n--- Expertise ---')
const e9 = createEmpathy({ profileThreshold: 3 })
for (let i = 0; i < 5; i++) e9.observe(makeQuery('expert-user', 'complex'))
assert(e9.buildProfile('expert-user').expertise === 'expert', 'complex-query user detected as expert')
e9.destroy()

const e10 = createEmpathy({ profileThreshold: 3 })
e10.observe(makeQuery('novice-user', 'simple'))
e10.observe(makeError('novice-user', 'syntax'))
e10.observe(makeError('novice-user', 'syntax'))
e10.observe(makeError('novice-user', 'runtime'))
e10.observe(makeQuery('novice-user', 'simple'))
assert(e10.buildProfile('novice-user').expertise === 'novice', 'high-error-rate user detected as novice')
e10.destroy()

// fault: a user who never asked anything was rated advanced, 0 complex queries being "no fewer" than 0 simple ones
{
  const e = createEmpathy({ profileThreshold: 3 })
  for (const n of [makeNav('u', '/a', '/b'), makeNav('u', '/b', '/c'), makeNav('u', '/c', '/d')]) e.observe(n)
  assert(e.buildProfile('u').expertise === 'intermediate', 'fault: without a query nobody is advanced')
  assert(inferExpertise([makeQuery('u', 'moderate'), makeQuery('u', 'moderate')]) === 'intermediate', 'fault: without a complex query nobody is advanced')
  assert(inferExpertise([makeQuery('u', 'complex'), makeQuery('u', 'simple')]) === 'advanced', 'as many complex as simple, and one at least: advanced')
  assert(inferExpertise([makeQuery('u', 'complex'), makeQuery('u', 'complex'), makeQuery('u', 'simple')]) === 'expert', 'more complex than simple, no error: expert')
  // the lines are drawn with whole numbers: 1 error in 10 is not under a tenth
  const ten = (errors: number): Interaction[] => [
    ...Array.from({ length: errors }, () => makeError('u', 'x')),
    ...Array.from({ length: 10 - errors }, () => makeQuery('u', 'complex')),
  ]
  assert(inferExpertise(ten(0)) === 'expert' && inferExpertise(ten(1)) === 'advanced', 'one error in ten is not under a tenth')
  assert(inferExpertise(ten(2)) === 'intermediate' && inferExpertise(ten(4)) === 'intermediate', 'two in ten is not under a fifth, four in ten not over two fifths')
  assert(inferExpertise(ten(5)) === 'novice', 'five errors in ten: a novice')
}

console.log('\n--- Preferences and goals ---')
{
  const e = createEmpathy({ profileThreshold: 1 })
  e.observe(makeNav('u', '/', '/docs'))
  e.observe(makeNav('u', '/', '/api'))
  e.observe(makeNav('u', '/', '/docs'))
  e.observe(makeNav('u', '/', '/blog'))
  e.observe(makeQuery('u', 'moderate'))
  e.observe(makeQuery('u', 'complex'))
  e.observe(makeQuery('u', 'complex'))
  e.observe(makeQuery('u', 'moderate'))
  const p = e.buildProfile('u')
  const nav = p.preferences.filter(x => x.category === 'navigation')
  assert(nav.length === 1 && nav[0].value === '/docs' && nav[0].observedCount === 2 && nav[0].confidence === 0.5, 'a destination gone to twice is a preference, with its share of the navigations')
  const cx = p.preferences.filter(x => x.category === 'query-complexity')
  assert(cx.length === 1 && cx[0].value === 'moderate' && cx[0].observedCount === 2 && cx[0].confidence === 0.5, 'the complexity asked most often, the first seen among equals')
  assert(p.goals.map(g => g.id).join() === 'goal:explore,goal:learn', 'three destinations and two complex queries: both goals')
  assert(p.goals[0].description === 'Exploring multiple areas: /docs, /api, /blog' && p.goals[0].progress === 0.6 && p.goals[0].relatedInteractions === 4, 'the exploring goal names the first three destinations')
  assert(p.goals[1].progress === 0.4 && p.goals[1].relatedInteractions === 2, 'the learning goal counts the complex queries')
  // fault: the id of a goal was made of a counter and the time, so it changed each time the profile was built
  assert(e.buildProfile('u').goals[0].id === p.goals[0].id, 'fault: a goal keeps its id from one reading to the next')
}

console.log('\n--- Frustrations ---')
const e11 = createEmpathy({ profileThreshold: 3 })
e11.observe(makeError('user-1', 'timeout'))
e11.observe(makeError('user-1', 'timeout'))
e11.observe(makeError('user-1', 'timeout'))
e11.observe(makeQuery('user-1', 'simple'))
const p11 = e11.buildProfile('user-1')
assert(p11.frustrations.length > 0, 'frustrations detected from repeated errors')
assert(p11.frustrations.some(f => f.description.includes('timeout')), 'frustration references error type')
assert(p11.frustrations[0].severity === 'medium' && p11.frustrations[0].occurrences === 3, 'three errors of one type: medium')
assert(p11.frustrations[0].id === 'frustration:error:timeout' && e11.buildProfile('user-1').frustrations[0].id === p11.frustrations[0].id,
  'fault: a frustration keeps its id from one reading to the next')
e11.destroy()

const e12 = createEmpathy({ profileThreshold: 3 })
e12.observe(makeFeedback('user-1', 'negative', 'too slow'))
e12.observe(makeQuery('user-1', 'simple'))
e12.observe(makeQuery('user-1', 'simple'))
const p12 = e12.buildProfile('user-1')
assert(p12.frustrations.some(f => f.description.includes('too slow')), 'frustration detected from negative feedback')
e12.destroy()

{
  const e = createEmpathy({ profileThreshold: 1 })
  e.observe(makeError('u', 'crash', false, 70))
  e.observe(makeError('u', 'once', false, 99))
  e.observe(makeError('u', 'crash', false, 40))
  e.observe(makeFeedback('u', 'negative', 'first', 80))
  e.observe(makeFeedback('u', 'positive', 'nice', 95))
  e.observe(makeFeedback('u', 'negative', 'second', 60))
  const fs = e.buildProfile('u').frustrations
  assert(fs.length === 2 && fs[0].id === 'frustration:error:crash' && fs[1].id === 'frustration:feedback', 'an error type met once is no frustration; the feedback comes last')
  assert(fs[0].severity === 'low' && fs[1].severity === 'medium' && fs[1].description === 'Negative feedback: first', 'two errors: low; two negative feedbacks: medium')
  // fault: lastSeen was the time of the last to arrive, not the latest
  assert(fs[0].lastSeen === 70 && fs[1].lastSeen === 80, 'fault: a frustration was last seen at its latest time')
}

console.log('\n--- Needs ---')
const e13 = createEmpathy({ profileThreshold: 3 })
e13.observe(makeQuery('novice', 'simple'))
e13.observe(makeError('novice', 'err'))
e13.observe(makeError('novice', 'err'))
e13.observe(makeError('novice', 'err'))
e13.observe(makeQuery('novice', 'simple'))
e13.buildProfile('novice')
const needs13 = e13.anticipateNeeds('novice')
assert(needs13.some(n => n.kind === 'guidance'), 'guidance need anticipated for novice user')
e13.destroy()

const e14 = createEmpathy({ profileThreshold: 3 })
e14.observe(makeError('user-1', 'crash'))
e14.observe(makeError('user-1', 'crash'))
e14.observe(makeError('user-1', 'crash'))
e14.observe(makeQuery('user-1', 'simple'))
e14.buildProfile('user-1')
const needs14 = e14.anticipateNeeds('user-1')
assert(needs14.some(n => n.kind === 'recovery'), 'recovery need anticipated for frustrated user')
e14.destroy()

const e15 = createEmpathy()
assertThrows(() => e15.anticipateNeeds('no-profile'), 'anticipateNeeds without profile throws')
assertThrows(() => e15.generateRecommendations('no-profile'), 'generateRecommendations without profile throws')
e15.destroy()

// a user with a medium frustration (three of one error), a high one (three negative feedbacks)
// and enough errors to be a novice
const troubled = (userId: string): Interaction[] => [
  makeError(userId, 'crash'), makeError(userId, 'crash'), makeError(userId, 'crash'),
  makeFeedback(userId, 'negative', 'bad'), makeFeedback(userId, 'negative', 'worse'), makeFeedback(userId, 'negative', 'worst'),
]

// fault: the needs came in the order they were found, a medium frustration before a high one
{
  const needs = needsOf('u', troubled('u'))
  assert(needs.map(n => `${n.kind}:${n.confidence}`).join() === 'guidance:0.9,recovery:0.9,recovery:0.7', 'fault: the needs come most certain first, equals in the order found')
  assert(needs.length === 3 && needs[1].area.startsWith('Negative feedback') && needs[2].area.startsWith('Repeated crash'), 'the high frustration before the medium one')
}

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
assert(recs16[0].title === 'Provide guided onboarding' && recs16[0].priority === 'critical' && recs16[0].description === recs16[0].need.reason, 'a recommendation carries the title of its kind and the reason of its need')
e16.destroy()

// fault: with a cap, the recommendations were for the first needs found, not for the most certain
{
  const e = createEmpathy({ profileThreshold: 1, maxRecommendations: 2 })
  // not a novice here: 3 errors among 9
  for (const i of [...troubled('u'), makeQuery('u'), makeQuery('u'), makeQuery('u')]) e.observe(i)
  e.buildProfile('u')
  const all = e.anticipateNeeds('u')
  assert(all.length === 2 && all[0].confidence === 0.9 && all[1].confidence === 0.7, 'two recoveries, the high one first')
  const one = createEmpathy({ profileThreshold: 1, maxRecommendations: 1 })
  for (const i of [...troubled('u'), makeQuery('u'), makeQuery('u'), makeQuery('u')]) one.observe(i)
  one.buildProfile('u')
  const recs = one.generateRecommendations('u')
  assert(recs.length === 1 && recs[0].priority === 'critical' && recs[0].need.area.startsWith('Negative feedback'), 'fault: with a cap of one, the recommendation is for the most certain need')
}

// fault: recommendation ids were counted over all engines and carried the time
{
  const make = (): AdaptationRecommendation[] => {
    const e = createEmpathy({ profileThreshold: 1 })
    for (const i of troubled('u')) e.observe(i)
    e.buildProfile('u')
    return [...e.generateRecommendations('u'), ...e.generateRecommendations('u')]
  }
  const a = make()
  const b = make()
  assert(a.map(r => r.id).join() === 'rec-1,rec-2,rec-3,rec-4,rec-5,rec-6', 'fault: recommendation ids are counted from 1 in each engine')
  assert(a.map(r => r.id).join() === b.map(r => r.id).join(), 'fault: two engines fed alike give the same ids')
}

// fault: a maxRecommendations of 0 gave none, and one that is not a number gave all
{
  const count = (config: object): number => {
    const e = createEmpathy({ profileThreshold: 1, ...config })
    for (const i of troubled('u')) e.observe(i)
    e.buildProfile('u')
    return e.generateRecommendations('u').length
  }
  assert(count({ maxRecommendations: 0 }) === 3 && count({ maxRecommendations: -2 }) === 3 && count({ maxRecommendations: 1.5 }) === 3, 'fault: a cap that is not a whole number of at least 1 counts as 10')
  assert(count({ maxRecommendations: 2 }) === 2 && count({ maxRecommendations: NaN }) === 3, 'a cap of 2 gives 2')
  const e = createEmpathy({ profileThreshold: 0, profileDepth: 0 })
  e.observe(makeQuery('u')); e.observe(makeQuery('u'))
  assert(e.profile('u') === null && e.interactions('u').length === 2, 'a threshold and a depth below 1 count as 3 and 200')
}

console.log('\n--- Status ---')
{
  const e = createEmpathy({ profileThreshold: 2 })
  for (const i of troubled('u')) e.observe(i)
  e.observe(makeQuery('v'))
  e.buildProfile('u')
  e.anticipateNeeds('u')
  e.generateRecommendations('u')
  const s = e.status()
  assert(s.usersTracked === 2 && s.totalInteractions === 7 && s.profilesBuilt === 1, 'status counts the users, the kept interactions and the profiles')
  assert(s.needsAnticipated === 6 && s.recommendationsGenerated === 3, 'status counts the needs and recommendations given')
}

console.log('\n--- Events ---')
const e17 = createEmpathy()
const obsEvents: Interaction[] = []
e17.on('interaction:observed', ({ interaction }) => { obsEvents.push(interaction) })
e17.observe(makeQuery('user-1'))
assert(obsEvents.length === 1, 'interaction:observed event emitted')
e17.destroy()

// replaces the check that buildProfile emits 'profile:updated': observe emits it, once the user has a profile
const e18 = createEmpathy({ profileThreshold: 2 })
const profEvents: UserProfile[] = []
const order: string[] = []
e18.on('interaction:observed', () => { order.push('observed') })
e18.on('profile:updated', ({ profile }) => { profEvents.push(profile); order.push('updated') })
observeMultiple(e18, 'user-1', 3)
assert(profEvents.length === 2 && profEvents[1].interactionCount === 3, 'fault: profile:updated is emitted by each observe once the threshold is reached')
assert(order.join() === 'observed,observed,updated,observed,updated', 'interaction:observed comes before profile:updated')
e18.buildProfile('user-1')
assert(profEvents.length === 2, 'buildProfile changes nothing and emits nothing')
e18.destroy()

{
  const e = createEmpathy({ profileThreshold: 1, maxRecommendations: 1 })
  const needs: AnticipatedNeed[] = []
  const recs: AdaptationRecommendation[] = []
  e.on('need:anticipated', ({ need }) => { needs.push(need) })
  e.on('recommendation:generated', ({ recommendation }) => { recs.push(recommendation) })
  for (const i of troubled('u')) e.observe(i)
  e.buildProfile('u')
  const got = e.generateRecommendations('u')
  assert(needs.length === 3 && recs.length === 1 && recs[0].id === got[0].id, 'need:anticipated for every need, recommendation:generated for every recommendation')
}

const e19 = createEmpathy()
let evtCount = 0
const unsub = e19.on('interaction:observed', () => { evtCount++ })
e19.observe(makeQuery('user-1'))
assert(evtCount === 1, 'event received before unsubscribe')
unsub()
e19.observe(makeQuery('user-1'))
assert(evtCount === 1, 'no event after unsubscribe')
e19.destroy()

console.log('\n--- Lifecycle ---')
const e20 = createEmpathy({ profileThreshold: 2 })
observeMultiple(e20, 'user-1', 3)
e20.buildProfile('user-1')
let after20 = 0
e20.on('interaction:observed', () => { after20++ })
e20.destroy()
const s20 = e20.status()
assert(s20.usersTracked === 0, 'destroy clears users')
assert(s20.totalInteractions === 0, 'destroy clears interactions')
assert(s20.profilesBuilt === 0, 'destroy clears profiles')
e20.destroy()
e20.observe(makeQuery('user-1'))
assert(e20.status().totalInteractions === 1 && after20 === 0, 'after destroy the engine can be used again, without its old listeners')

// Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
// twice changes nothing more. Two subscriptions with one removed (twice) hear what one hears.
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
{
  const heard = (bad: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createEmpathy(); const E = 'interaction:observed'
    if (bad) o.on(E, () => { throw new Error('listener fault') }); o.on(E, f)
    try {
      o.observe(makeQuery('user-1')) } catch { return -1 }
    o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that throws does not stop the others or the call')
}

// Added 29 Nov 2026: the list is copied before it is gone over, so a listener that unsubscribes itself
// does not make the next one skipped.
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

// ---- The rules proved in Lean, on random runs --------------------------------

console.log('\n--- Rules (Level10.lean, empathy_*) ---')
{
  let seed = 20261207
  const rnd = (n: number): number => {
    seed = (seed * 1103515245 + 12345) % 2147483648
    return Math.floor(seed / 65536) % n
  }
  const CX = ['simple', 'moderate', 'complex'] as const
  const SENT = ['positive', 'neutral', 'negative'] as const
  const some = (userId: string): Interaction => {
    const k = rnd(8)
    const ts = rnd(50)
    if (k < 3) return makeQuery(userId, CX[rnd(3)], 'q', ts)
    if (k < 5) return makeNav(userId, '/', `/d${rnd(5)}`, ts)
    if (k < 7) return makeError(userId, `t${rnd(3)}`, false, ts)
    return makeFeedback(userId, SENT[rnd(3)], 'said', ts)
  }
  const bad: Record<string, number> = {}
  const rule = (name: string, holds: boolean): void => { if (!holds) bad[name] = (bad[name] ?? 0) + 1 }
  const RANK = { novice: 0, intermediate: 1, advanced: 2, expert: 3 }
  for (let run = 0; run < 300; run++) {
    const depth = [1, 2, 3, 5, 8, 200][rnd(6)]
    const th = 1 + rnd(4)
    const cap = [1, 2, 10][rnd(3)]
    const e = createEmpathy({ profileDepth: depth, profileThreshold: th, maxRecommendations: cap })
    const users = ['a', 'b', 'c'].slice(0, 1 + rnd(3))
    const all: Record<string, Interaction[]> = { a: [], b: [], c: [] }
    for (let i = rnd(40); i > 0; i--) {
      const u = users[rnd(users.length)]
      const before = users.map(v => JSON.stringify(e.interactions(v)))
      const x = some(u)
      e.observe(x)
      all[u].push(x)
      rule('empathy_users_apart', users.every((v, k) => v === u || JSON.stringify(e.interactions(v)) === before[k]))
      const kept = e.interactions(u)
      rule('empathy_observed_is_newest', JSON.stringify(kept[kept.length - 1]) === JSON.stringify(x))
    }
    for (const u of users) {
      const kept = e.interactions(u)
      rule('empathy_kept_bounded', kept.length <= depth)
      rule('empathy_kept_are_newest', JSON.stringify(kept) === JSON.stringify(all[u].slice(Math.max(0, all[u].length - depth))))
      const p = e.profile(u)
      rule('empathy_profiles_exact', (p !== null) === (kept.length >= th))
      if (p === null) continue
      const queries = kept.filter((i): i is QueryInteraction => i.kind === 'query')
      const complex = queries.filter(q => q.complexity === 'complex').length
      const simple = queries.filter(q => q.complexity === 'simple').length
      const errors = kept.filter((i): i is ErrorInteraction => i.kind === 'error')
      const navs = kept.filter((i): i is NavigationInteraction => i.kind === 'navigation')
      const negative = kept.filter(i => i.kind === 'feedback' && i.sentiment === 'negative')
      rule('empathy_expert_iff', (p.expertise === 'expert') === (complex > simple && errors.length * 10 < kept.length))
      rule('empathy_novice_iff', (p.expertise === 'novice') === (errors.length * 5 > kept.length * 2))
      rule('empathy_no_complex_query_not_advanced', complex > 0 || RANK[p.expertise] <= 1)
      const dests = [...new Set(navs.map(n => n.to))]
      const navPrefs = p.preferences.filter(x => x.category === 'navigation')
      rule('empathy_navigation_preference_exact', dests.every(d =>
        navPrefs.filter(x => x.value === d && x.observedCount === navs.filter(n => n.to === d).length).length
          === (navs.filter(n => n.to === d).length >= 2 ? 1 : 0)) && navPrefs.every(x => dests.includes(x.value)))
      rule('empathy_navigation_confidence_bounded', navPrefs.every(x => x.confidence > 0 && x.confidence <= 1))
      const cx = p.preferences.filter(x => x.category === 'query-complexity')
      rule('empathy_complexity_none_iff', cx.length === (queries.length > 0 ? 1 : 0))
      rule('empathy_complexity_is_most_asked', cx.every(x => CX.every(c => queries.filter(q => q.complexity === c).length <= x.observedCount)
        && queries.filter(q => q.complexity === x.value).length === x.observedCount))
      rule('empathy_explore_goal_iff', p.goals.some(g => g.id === 'goal:explore') === (dests.length >= 3))
      rule('empathy_learn_goal_iff', p.goals.some(g => g.id === 'goal:learn') === (complex >= 2))
      rule('empathy_goal_progress_in_range', p.goals.every(g => g.progress >= 0.4 && g.progress <= 1 && g.progress * 5 <= g.relatedInteractions + 1e-9))
      const types = [...new Set(errors.map(x => x.errorType))]
      rule('empathy_error_frustration_iff', types.every(t =>
        p.frustrations.filter(f => f.id === `frustration:error:${t}`).length === (errors.filter(x => x.errorType === t).length >= 2 ? 1 : 0)))
      rule('empathy_error_frustration_counts', p.frustrations.filter(f => f.id !== 'frustration:feedback').every(f =>
        f.occurrences === errors.filter(x => `frustration:error:${x.errorType}` === f.id).length
        && f.severity === (f.occurrences >= 4 ? 'high' : f.occurrences === 3 ? 'medium' : 'low')))
      const fb = p.frustrations.filter(f => f.id === 'frustration:feedback')
      rule('empathy_feedback_frustration_iff', fb.length === (negative.length >= 1 ? 1 : 0))
      rule('empathy_feedback_frustration_counts', fb.every(f => f.occurrences === negative.length
        && f.severity === (negative.length >= 3 ? 'high' : negative.length === 2 ? 'medium' : 'low')))
      rule('empathy_one_frustration_per_source', new Set(p.frustrations.map(f => f.id)).size === p.frustrations.length)
      rule('empathy_last_seen_is_upper', kept.every(i => i.timestamp <= p.lastSeen) && kept.some(i => i.timestamp === p.lastSeen))
      rule('empathy_first_seen_is_lower', kept.every(i => i.timestamp >= p.firstSeen) && kept.some(i => i.timestamp === p.firstSeen))
      rule('empathy_frustration_seen_before_user', p.frustrations.every(f => f.lastSeen <= p.lastSeen))
      const needs = e.anticipateNeeds(u)
      rule('empathy_needs_ranked', needs.every((n, k) => k === 0 || needs[k - 1].confidence >= n.confidence))
      rule('empathy_guidance_iff_novice', needs.some(n => n.kind === 'guidance') === (p.expertise === 'novice'))
      rule('empathy_recovery_exact', p.frustrations.every(f =>
        needs.filter(n => n.kind === 'recovery' && n.area === f.description && n.confidence === (f.severity === 'high' ? 0.9 : 0.7)).length
          === (f.severity === 'low' ? 0 : 1)) && needs.filter(n => n.kind === 'recovery').length === p.frustrations.filter(f => f.severity !== 'low').length)
      rule('empathy_advanced_need_iff', needs.some(n => n.kind === 'advanced') === (RANK[p.expertise] >= 2 && complex >= 2))
      rule('empathy_simplification_need_iff', needs.some(n => n.kind === 'simplification') === (p.expertise === 'intermediate' && simple >= 3))
      rule('empathy_one_need_from_expertise', needs.filter(n => n.kind !== 'recovery').length <= 1)
      rule('empathy_confidence_in_range', needs.every(n => n.confidence >= 0.6 && n.confidence <= 0.9))
      rule('empathy_priority_never_low', needs.every(n => priorityOf(n.confidence) !== 'low'))
      const recs = e.generateRecommendations(u)
      rule('empathy_recommendations_capped', recs.length === Math.min(cap, needs.length))
      rule('empathy_recommendations_are_needs', recs.every((r, k) => JSON.stringify(r.need) === JSON.stringify(needs[k])))
      rule('empathy_recommendations_keep_most_certain', needs.slice(recs.length).every(n => recs.every(r => r.need.confidence >= n.confidence)))
    }
    const ps = e.profiles()
    rule('empathy_profiles_ranked', ps.every((p, k) => k === 0 || ps[k - 1].lastSeen >= p.lastSeen))
    rule('empathy_one_profile_per_user', new Set(ps.map(p => p.userId)).size === ps.length
      && ps.length === users.filter(u => e.profile(u) !== null).length)
  }
  const RULES = [
    'empathy_kept_bounded', 'empathy_kept_are_newest', 'empathy_observed_is_newest', 'empathy_users_apart',
    'empathy_expert_iff', 'empathy_novice_iff', 'empathy_no_complex_query_not_advanced',
    'empathy_navigation_preference_exact', 'empathy_navigation_confidence_bounded',
    'empathy_complexity_is_most_asked', 'empathy_complexity_none_iff', 'empathy_explore_goal_iff',
    'empathy_learn_goal_iff', 'empathy_goal_progress_in_range', 'empathy_error_frustration_iff',
    'empathy_error_frustration_counts', 'empathy_feedback_frustration_iff', 'empathy_feedback_frustration_counts',
    'empathy_one_frustration_per_source', 'empathy_needs_ranked', 'empathy_guidance_iff_novice',
    'empathy_recovery_exact', 'empathy_advanced_need_iff', 'empathy_simplification_need_iff',
    'empathy_one_need_from_expertise', 'empathy_confidence_in_range', 'empathy_priority_never_low',
    'empathy_recommendations_capped', 'empathy_recommendations_are_needs', 'empathy_recommendations_keep_most_certain',
    'empathy_last_seen_is_upper', 'empathy_first_seen_is_lower', 'empathy_frustration_seen_before_user',
    'empathy_profiles_exact', 'empathy_one_profile_per_user', 'empathy_profiles_ranked',
  ]
  for (const name of RULES) assert(!(name in bad), `${name} on 300 random runs`)
  assert(priorityOf(0.9) === 'critical' && priorityOf(0.8) === 'high' && priorityOf(0.7) === 'high' && priorityOf(0.6) === 'medium' && priorityOf(0.4) === 'low',
    'empathy_priority_monotone: the priority follows the confidence')
}

// ---- Summary --------------------------------------------------------------

console.log(`\n${'='.repeat(50)}`)
console.log(`empathy tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
