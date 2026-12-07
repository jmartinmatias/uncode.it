/**
 * Tests for mirror --- Level 10 Primitive (Conscience)
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx mirror.test.ts
 *
 * Rewritten 7 Dec 2026 with the brick. Of the 44 checks before, the 3 of the listeners are kept
 * as they were; the 41 others are replaced by these, which follow the rules proved in Lean on a
 * model (Level10.lean, `mirror_*`). A check marked [old: fails] fails on the code as it was.
 */

import {
  createMirror,
  findBiases,
  findBlindSpotsIn,
  outcomeKey,
  blindSpotSubject,
  type Mirror,
  type ReasoningStep,
  type AttachableSystem,
  type Bias,
  type BlindSpot,
  type TracedDecision,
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
  id: `step-${desc}`,
  timestamp: 0,
  description: desc,
  evidence,
  confidence,
})

/** A mirror attached to the sample system, with a clock that says 1, 2, 3 and so on. */
const attached = (config: { biasThreshold?: number; maxJournalEntries?: number } = {}): Mirror => {
  let t = 0
  const m = createMirror({ ...config, now: () => ++t })
  m.attach(sampleSystem)
  return m
}

/** Trace a decision of one step: outcome, first step, evidence, alternatives, confidence. */
const trace = (m: Mirror, outcome: string, first = 'look', evidence: string[] = [], alternatives: string[] = [], confidence = 0.8): TracedDecision =>
  m.traceDecision(`about ${outcome}`, outcome, [makeStep(first, confidence, evidence)], alternatives)

const showBiases = (bs: readonly Bias[]): string => bs.map((b) => `${b.kind}:${b.pattern}:${b.frequency}`).join(' | ')
const showSpots = (ss: readonly BlindSpot[]): string => ss.map((s) => `${s.kind}:${blindSpotSubject(s)}`).join(' | ')

// ---- Tests ----------------------------------------------------------------

console.log('mirror --- Level 10 Primitive (Conscience) Tests\n')

console.log('--- Creation and attaching ---')
{
  const m = createMirror()
  const s = m.status()
  assert(!s.attached && s.systemId === '' && s.decisionsTraced === 0 && s.biasesDetected === 0 && s.blindSpotsFound === 0 && s.journalEntries === 0, 'a new mirror is attached to nothing and holds nothing')
  assertThrows(() => m.traceDecision('d', 'o', [makeStep('s')]), 'tracing before attaching is refused')
  assertThrows(() => m.detectBiases(), 'detecting before attaching is refused')
  assertThrows(() => m.findBlindSpots(), 'searching before attaching is refused')
  assertThrows(() => m.writeJournal('t'), 'writing before attaching is refused')
  assertThrows(() => m.attach({ id: '', name: 'n', domain: 'd' }), 'an empty system id is refused')
  assertThrows(() => m.attach({ id: 'i', name: '', domain: 'd' }), 'an empty system name is refused')
  assertThrows(() => m.attach(null as unknown as AttachableSystem), 'no system is refused')
  const heard: string[] = []
  m.on('system:attached', (e) => heard.push(e.system.id))
  m.attach(sampleSystem)
  assert(m.status().attached && m.status().systemId === 'sys-1' && heard.join() === 'sys-1', 'attaching is told of and shows in the status')
  let refused = false
  try { m.attach({ id: 'sys-2', name: 'other', domain: 'd' }) } catch { refused = true }
  assert(refused && m.status().systemId === 'sys-1' && heard.length === 1, 'attaching while a system is attached is refused and changes nothing [old: fails]')
}

console.log('\n--- Decision tracing ---')
{
  const m = attached()
  const heard: string[] = []
  m.on('decision:traced', (e) => heard.push(e.decision.id))
  const d = m.traceDecision('Pick framework', 'chose React', [makeStep('compare', 0.9, ['benchmarks']), makeStep('decide')], ['Vue', 'Svelte'])
  assert(d.description === 'Pick framework' && d.outcome === 'chose React' && d.chain.length === 2 && d.alternatives.join() === 'Vue,Svelte' && d.systemId === 'sys-1', 'a decision is kept as it was given')
  assert(d.id === 'dec-1' && trace(m, 'x').id === 'dec-2' && attached().traceDecision('d', 'o', [makeStep('s')]).id === 'dec-1', 'decisions are numbered from 1 in each mirror [old: fails]')
  assert(d.timestamp === 1 && m.decisions()[1].timestamp === 2, 'a decision carries the time of the clock given')
  assert(heard.join() === 'dec-1,dec-2' && m.decisions().map((x) => x.id).join() === 'dec-1,dec-2', 'decisions are told of and listed oldest first')
  assertThrows(() => m.traceDecision('d', 'o', []), 'an empty chain is refused')
  assert(m.traceDecision('d', 'o', [makeStep('s')]).alternatives.length === 0, 'the alternatives default to none')

  // the decision is a copy: writing to what was given changes nothing traced
  const evidence = ['e1']
  const chain = [{ id: 's', timestamp: 0, description: 'first', evidence, confidence: 0.5 }]
  const alts = ['a1']
  const kept = m.traceDecision('d', 'o', chain, alts)
  chain.push({ id: 'later', timestamp: 0, description: 'later', evidence: [], confidence: 0.5 })
  chain[0].description = 'rewritten'
  evidence.push('e2')
  alts.push('a2')
  const now = m.decisions().find((x) => x.id === kept.id)!
  assert(now.chain.length === 1 && now.chain[0].description === 'first' && now.chain[0].evidence.join() === 'e1' && now.alternatives.join() === 'a1', 'writing to the lists given changes nothing traced [old: fails]')
  let wrote = false
  const had = now.chain.length
  try { (now.chain as ReasoningStep[]).push(makeStep('x')); wrote = now.chain.length !== had } catch { /* frozen */ }
  assert(!wrote, 'a traced decision cannot be written to [old: fails]')
  const f = attached()
  for (let i = 0; i < 3; i++) trace(f, 'same', 'premise', [], ['never'])
  let changed = false
  try { (f.detectBiases()[0] as { frequency: number }).frequency = 99; changed = f.biases()[0].frequency === 99 } catch { /* frozen */ }
  try { (f.findBlindSpots()[0] as { severity: string }).severity = 'none'; changed = changed || (f.blindSpots()[0].severity as string) === 'none' } catch { /* frozen */ }
  assert(!changed, 'a bias or blind spot handed out cannot be written to [old: fails]')

  // what is traced is checked when it is traced
  const before = m.decisions().length
  assertThrows(() => m.traceDecision('d', undefined as unknown as string, [makeStep('s')]), 'an outcome that is no string is refused [old: fails]')
  assertThrows(() => m.traceDecision('d', 'o', [makeStep('s', NaN)]), 'a confidence that is not a number is refused [old: fails]')
  assertThrows(() => m.traceDecision('d', 'o', [makeStep('s', 1.5)]), 'a confidence above 1 is refused [old: fails]')
  assertThrows(() => m.traceDecision('d', 'o', [makeStep('s')], [1 as unknown as string]), 'an alternative that is no string is refused [old: fails]')
  assert(m.decisions().length === before && m.detectBiases().length >= 0, 'a refused decision is not kept and detection still works')
}

console.log('\n--- Biases ---')
{
  assert(outcomeKey('Chose Option A now') === 'chose option a' && outcomeKey('GO') === 'go' && outcomeKey('') === '', 'the key of an outcome is its first three words in lower case')

  // confirmation: the threshold is of the decisions that share the key
  const m = attached()
  trace(m, 'ship it now', 'a'); trace(m, 'ship it now', 'b'); trace(m, 'wait', 'c')
  assert(showBiases(m.detectBiases()) === '', 'two decisions of a kind are no bias at the threshold of three [old: fails]')
  trace(m, 'Ship it NOW please', 'd')
  const bs = m.detectBiases()
  assert(showBiases(bs) === 'confirmation:ship it now:3' && bs[0].affectedDecisions.join() === 'dec-1,dec-2,dec-4', 'three decisions of one key are a confirmation bias, of those decisions')

  const two = attached({ biasThreshold: 2 })
  trace(two, 'x', 'a'); trace(two, 'x', 'b')
  assert(showBiases(two.detectBiases()) === 'confirmation:x:2', 'the threshold can be two')
  const one = attached({ biasThreshold: 1 })
  trace(one, 'x', 'a'); trace(one, 'x', 'b')
  assert(showBiases(one.detectBiases()) === '', 'a threshold that is not a whole number of two or more counts as three [old: fails]')

  // every pattern, most frequent first
  const all = attached({ biasThreshold: 2 })
  for (const o of ['p', 'q', 'p', 'q', 'q']) trace(all, o, `step ${all.decisions().length}`)
  assert(showBiases(all.detectBiases()) === 'confirmation:q:3 | confirmation:p:2', 'every pattern is reported, most frequent first [old: fails]')

  // anchoring
  const an = attached()
  trace(an, 'o1', 'same premise'); trace(an, 'o2', 'same premise'); trace(an, 'o3', 'other')
  assert(showBiases(an.detectBiases()) === '', 'two chains from one premise are no anchoring at the threshold of three [old: fails]')
  trace(an, 'o4', 'same premise')
  const ab = an.detectBiases()
  assert(showBiases(ab) === 'anchoring:same premise:3' && ab[0].kind === 'anchoring' && ab[0].anchor === 'same premise', 'three chains from one premise are an anchoring bias')

  // recency: evidence in at least two of the last three
  const re = attached()
  trace(re, 'o1', 's1', ['old']); trace(re, 'o2', 's2', ['x']); trace(re, 'o3', 's3', ['y', 'z', 'y']); trace(re, 'o4', 's4', ['z', 'y'])
  const rb = re.detectBiases()
  assert(showBiases(rb) === 'recency:y, z:3' && rb[0].affectedDecisions.join() === 'dec-2,dec-3,dec-4', 'evidence shared by the last two decisions is a recency bias, each piece once [old: fails]')
  trace(re, 'o5', 's5', ['w'])
  assert(showBiases(re.detectBiases()) === 'recency:y, z:3', 'the recency bias follows the last three decisions')
  trace(re, 'o6', 's6', []); trace(re, 'o7', 's7', [])
  assert(showBiases(re.detectBiases()) === '', 'no shared evidence in the last three, no recency bias')

  // the order among those of the same frequency: confirmation, recency, anchoring
  const tie = attached()
  for (let i = 0; i < 3; i++) trace(tie, 'same', 'premise', ['e'])
  assert(tie.detectBiases().map((b) => b.kind).join() === 'confirmation,recency,anchoring', 'of the same frequency: confirmation, recency, anchoring')
  trace(tie, 'same', 'premise', [])
  assert(showBiases(tie.detectBiases()) === 'confirmation:same:4 | anchoring:premise:4 | recency:e:3', 'a more frequent bias comes first')

  // below the threshold there is nothing, whatever the last three share
  const low = attached({ biasThreshold: 5 })
  for (let i = 0; i < 4; i++) trace(low, `o${i}`, `s${i}`, ['e'])
  assert(low.detectBiases().length === 0, 'with fewer decisions than the threshold there is no bias')

  // the pure function
  assert(findBiases([], 3).length === 0 && showBiases(findBiases(tie.decisions(), 4)) === 'confirmation:same:4 | anchoring:premise:4 | recency:e:3', 'findBiases gives the same from a list of decisions')
}

console.log('\n--- Detections do not pile up ---')
{
  const m = attached()
  const told: string[] = []
  m.on('bias:detected', (e) => told.push(`${e.bias.kind}:${e.bias.pattern}`))
  for (let i = 0; i < 3; i++) trace(m, 'same', `s${i}`)
  m.detectBiases(); m.detectBiases(); m.detectBiases()
  assert(m.biases().length === 1 && m.status().biasesDetected === 1, 'detecting again does not list a bias again [old: fails]')
  assert(told.join() === 'confirmation:same', 'a bias is told of once [old: fails]')
  trace(m, 'same', 's3')
  m.detectBiases()
  assert(told.length === 1 && m.biases()[0].frequency === 4, 'a bias that grows is not told of again, and its frequency follows [old: fails]')
  for (let i = 0; i < 3; i++) trace(m, 'other thing', `t${i}`)
  m.detectBiases()
  assert(told.join() === 'confirmation:same,confirmation:other thing' && m.biases().length === 2, 'a new bias is told of')

  const s = attached()
  const spotted: string[] = []
  s.on('blindspot:found', (e) => spotted.push(`${e.blindSpot.kind}:${blindSpotSubject(e.blindSpot)}`))
  trace(s, 'a', 'guess', [], ['b'], 0.1); trace(s, 'c', 'guess', [], ['b'], 0.2)
  s.findBlindSpots(); s.findBlindSpots()
  assert(showSpots(s.blindSpots()) === 'assumed:guess | unexplored:b' && s.status().blindSpotsFound === 2, 'searching again does not list a blind spot again, and each is listed once [old: fails]')
  assert(spotted.join() === 'assumed:guess,unexplored:b', 'a blind spot is told of once [old: fails]')
  trace(s, 'b', 'sure', ['proof'])
  s.findBlindSpots()
  assert(showSpots(s.blindSpots()) === 'assumed:guess', 'an alternative that is chosen at last is a blind spot no more [old: fails]')
}

console.log('\n--- Blind spots ---')
{
  const m = attached()
  trace(m, 'a', 'weak with evidence', ['e'], [], 0.1)
  trace(m, 'b', 'at the line', [], [], 0.3)
  trace(m, 'c', 'just below', [], [], 0.29)
  assert(showSpots(m.findBlindSpots()) === 'assumed:just below', 'an assumption is a step below 0.3 with no evidence')

  const u = attached()
  trace(u, 'a', 's', ['e'], ['b', 'c', 'b']); trace(u, 'c', 's', ['e'], ['a', 'd'])
  const us = u.findBlindSpots()
  assert(showSpots(us) === 'unexplored:b | unexplored:d' && us[0].kind === 'unexplored' && us[0].reason.includes("'b'"), 'an unexplored area is an alternative never chosen, each once')

  // neglected: the first half against the second, from four decisions on
  const n = attached()
  trace(n, 'o1', 'security', ['e']); trace(n, 'o2', 'cost', ['e']); trace(n, 'o3', 'speed', ['e'])
  assert(showSpots(n.findBlindSpots()) === '', 'with three decisions nothing is neglected')
  trace(n, 'o4', 'cost', ['e'])
  const ns = n.findBlindSpots()
  assert(showSpots(ns) === 'neglected:security', 'a topic of the first half that the second half lacks is neglected')
  trace(n, 'o5', 'speed', ['e']); trace(n, 'o6', 'speed', ['e'])
  // six decisions: the first half is security, cost, speed; the second cost, speed, speed
  const again = attached()
  for (const t of ['security', 'cost', 'security', 'speed', 'cost', 'speed']) trace(again, `o-${again.decisions().length}`, t, ['e'])
  const sp = again.findBlindSpots()
  assert(showSpots(sp) === 'neglected:security' && sp[0].kind === 'neglected' && sp[0].lastConsidered === 3, 'last considered is the time of the last decision that had the topic [old: fails]')

  // most severe first
  const sev = attached()
  trace(sev, 'o1', 'dropped', ['e'], ['never']); trace(sev, 'o2', 'kept', ['e']); trace(sev, 'o3', 'kept', ['e']); trace(sev, 'o4', 'hunch', [], [], 0)
  const ss = sev.findBlindSpots()
  assert(showSpots(ss) === 'assumed:hunch | unexplored:never | neglected:dropped' && ss.map((s) => s.severity).join() === 'high,medium,low', 'the blind spots come most severe first [old: fails]')
  assert(showSpots(findBlindSpotsIn(sev.decisions())) === showSpots(ss) && findBlindSpotsIn([]).length === 0, 'findBlindSpotsIn gives the same from a list of decisions')
}

console.log('\n--- Journal ---')
{
  const m = attached()
  const empty = m.writeJournal('Before anything')
  assert(empty.id === 'jrn-1' && empty.reflection.startsWith('No decisions traced yet') && empty.insightCount === 0, 'an entry with no decisions says so')
  assertThrows(() => m.writeJournal(''), 'an empty title is refused')
  for (let i = 0; i < 4; i++) trace(m, 'same', 'premise', ['e'], [`alt${i}`, `more${i}`])
  const quiet = m.writeJournal('Not looked yet')
  assert(quiet.insightCount === 0 && quiet.reflection.includes('4 decision(s)') && quiet.reflection.includes('none detected'), 'an entry holds what was last found, nothing when nothing was looked for')
  m.detectBiases(); m.findBlindSpots()
  const e = m.writeJournal('Daily reflection')
  assert(e.title === 'Daily reflection' && e.id === 'jrn-3' && e.timestamp === 7, 'an entry carries its title, number and time')
  assert(e.biasesFound.length === 3 && e.blindSpotsFound.length === 8 && e.insightCount === 11, 'an entry holds every bias and blind spot last found, not the last five [old: fails]')
  assert(e.reflection === 'Reflected on 4 decision(s). Found 3 bias(es) and 8 blind spot(s). Key patterns: confirmation, anchoring, recency.', 'the reflection counts what was found and names the kinds')
  assert(m.journal().map((x) => x.id).join() === 'jrn-1,jrn-2,jrn-3' && m.status().journalEntries === 3, 'the journal is oldest first')

  const heard: string[] = []
  const small = attached({ maxJournalEntries: 2 })
  small.on('journal:written', (x) => heard.push(x.entry.title))
  for (const t of ['Entry 1', 'Entry 2', 'Entry 3']) small.writeJournal(t)
  assert(small.journal().map((x) => x.title).join() === 'Entry 2,Entry 3' && heard.length === 3, 'the journal keeps the last entries up to its capacity')
  for (const bad of [0, -1, NaN, 1.5]) {
    const j = attached({ maxJournalEntries: bad })
    j.writeJournal('a'); j.writeJournal('b')
    assert(j.journal().length === 2, `a capacity of ${bad} counts as the default${bad <= 0 ? ' [old: fails]' : ''}`)
  }
}

console.log('\n--- Lifecycle ---')
{
  const m = attached()
  let heard = 0
  m.on('decision:traced', () => { heard++ })
  for (let i = 0; i < 3; i++) trace(m, 'same', 'premise', ['e'], ['alt'])
  m.detectBiases(); m.findBlindSpots(); m.writeJournal('j')
  m.destroy()
  const s = m.status()
  assert(!s.attached && s.decisionsTraced === 0 && s.biasesDetected === 0 && s.blindSpotsFound === 0 && s.journalEntries === 0 && m.journal().length === 0, 'destroy forgets everything')
  m.attach({ id: 'sys-2', name: 'second', domain: 'd' })
  const told: string[] = []
  m.on('bias:detected', (e) => told.push(e.bias.kind))
  for (let i = 0; i < 3; i++) trace(m, 'same', 'premise')
  m.detectBiases()
  assert(heard === 3 && m.decisions()[0].id === 'dec-1' && m.decisions()[0].systemId === 'sys-2' && told.join() === 'confirmation,anchoring', 'after destroy the mirror is as new: it attaches, numbers from 1 and tells again [old: fails]')
}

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
{
  const heard = (withBad: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createMirror(); const E = 'decision:traced'
    if (withBad) o.on(E, () => { throw new Error('listener fault') })
    o.on(E, f)
    let threw = false
    o.attach(sampleSystem)
    try { o.traceDecision('test', 'result', [makeStep('s')]) } catch { threw = true }
    o.destroy(); return threw ? -1 : n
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
