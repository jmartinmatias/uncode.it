/**
 * Tests for narrative --- Level 10 Primitive
 *
 * Rewritten 7 Dec 2026 with the brick: of the 42 checks before, 39 were of the chapters cut every
 * ten events, the progress of an arc and the three kinds of drift, which are gone or changed
 * (specs/level-10/narrative/SPEC.md). These follow the rules proved in Lean on a model
 * (Level10.lean, `narrative_*`). The three checks of the listeners (29 Nov 2026) are kept.
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx narrative.test.ts
 */

import {
  createNarrative,
  tokens,
  strayWords,
  deviation,
  byTime,
  splitChapters,
  type ChronicleEvent,
  type Narrative,
  type NarrativeArc,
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

const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b)

const throws = (fn: () => unknown): boolean => {
  try { fn(); return false } catch { return true }
}

const ev = (kind: string, id: string, timestamp: number, extra: object = {}): ChronicleEvent =>
  ({ kind, id, timestamp, title: `Event ${id}`, description: '', ...extra }) as ChronicleEvent

const milestone = (id: string, t: number): ChronicleEvent => ev('milestone', id, t)
const shift = (id: string, t: number): ChronicleEvent => ev('shift', id, t)

const idsOf = (n: Narrative): string[][] => n.chapters().map((c) => c.events.map((e) => e.id))

/** A narrative with the events e1..eN, all milestones, at the times 1..N. */
const withEvents = (count: number, config: object = {}): Narrative => {
  const n = createNarrative(config)
  for (let i = 1; i <= count; i++) n.chronicle(milestone(`e${i}`, i))
  return n
}

// ---- Chronicle ------------------------------------------------------------

console.log('\n--- chronicle ---')
{
  const n = createNarrative()
  n.chronicle(milestone('e1', 5))
  n.chronicle(ev('incident', 'e2', 3, { severity: 'high', resolved: false }))
  assert(same(n.events().map((e) => e.id), ['e1', 'e2']), 'events() gives the events in the order chronicled')
  assert(throws(() => n.chronicle(milestone('e1', 9))), 'an id already there is refused')
  assert(throws(() => n.chronicle(milestone('', 1))), 'an empty id is refused')
  assert(throws(() => n.chronicle(milestone('  \t', 1))), 'a blank id is refused')
  assert(throws(() => n.chronicle({ ...milestone('e3', 1), title: ' ' })), 'a blank title is refused')
  assert(throws(() => n.chronicle(ev('party', 'e3', 1))), 'an unknown kind is refused')
  assert(throws(() => n.chronicle(milestone('e3', NaN))), 'a time that is NaN is refused')
  assert(throws(() => n.chronicle(milestone('e3', Infinity))), 'a time that is infinite is refused')
  assert(throws(() => n.chronicle({ ...milestone('e3', 1), timestamp: '7' as unknown as number })), 'a time that is a text is refused')
  assert(throws(() => n.chronicle(null as unknown as ChronicleEvent)), 'null is refused')
  assert(n.events().length === 2 && n.status().eventsChronicled === 2, 'a refused event changes nothing')
  const heard: string[] = []
  n.on('event:chronicled', ({ event }) => heard.push(event.id))
  n.chronicle(milestone('e3', 1))
  try { n.chronicle(milestone('e3', 1)) } catch { /* refused */ }
  assert(same(heard, ['e3']), 'event:chronicled is emitted once for an event kept, and not for one refused')
}
{
  const n = createNarrative()
  const mine = { kind: 'milestone', id: 'm', timestamp: 5, title: 'Mine' } as { kind: 'milestone'; id: string; timestamp: number; title: string }
  n.chronicle(mine)
  mine.id = 'changed'
  mine.timestamp = 99
  assert(n.events()[0].id === 'm' && n.events()[0].timestamp === 5, 'changing the object afterwards changes no history')
  assert(throws(() => n.chronicle(milestone('m', 6))), 'and its id is still taken')
  assert(throws(() => { (n.events()[0] as { id: string }).id = 'x' }) && n.events()[0].id === 'm', 'an event handed out cannot be changed')
}

// ---- Chapters -------------------------------------------------------------

console.log('\n--- chapters ---')
{
  assert(same(createNarrative().chapters(), []), 'with no event there is no chapter')
  const n = withEvents(12)
  assert(same(idsOf(n).map((c) => c.length), [12]), 'with no shift there is one chapter, however many events')
  const c = n.chapters()[0]
  assert(c.id === 'ch-1' && c.title === 'Chapter 1' && c.open === true && c.startTime === 1 && c.endTime === 12, 'a chapter has its id, title, times and open')
  assert(c.theme === 'Progress and Achievement' && c.summary === '12 events chronicled: 12 milestone(s).', 'a chapter has its theme and summary')
}
{
  const n = createNarrative({ chapterMinEvents: 2 })
  n.chronicle(milestone('a', 1)); n.chronicle(milestone('b', 2)); n.chronicle(shift('s', 3)); n.chronicle(milestone('c', 4))
  assert(same(idsOf(n), [['a', 'b'], ['s', 'c']]), 'a shift starts a new chapter when the one before is long enough')
  assert(same(n.chapters().map((c) => c.open), [false, true]), 'only the last chapter is open')
  assert(same(n.chapters().map((c) => c.id), ['ch-1', 'ch-2']), 'the chapters are numbered by their place')
  assert(n.chapters()[1].theme === 'Transition and Change', 'among kinds with as many events, the theme is of the kind that comes first')
}
{
  const n = createNarrative({ chapterMinEvents: 3 })
  n.chronicle(milestone('a', 1)); n.chronicle(milestone('b', 2)); n.chronicle(shift('s', 3)); n.chronicle(milestone('c', 4))
  assert(same(idsOf(n), [['a', 'b', 's', 'c']]), 'a shift joins the chapter when the chapter is too short')
  n.chronicle(shift('s2', 5))
  assert(same(idsOf(n), [['a', 'b', 's', 'c'], ['s2']]), 'and the next shift, the chapter now long enough, starts one')
}
{
  const n = createNarrative({ chapterMinEvents: 1 })
  n.chronicle(shift('s1', 1))
  assert(same(idsOf(n), [['s1']]), 'a shift that is the first event starts the first chapter and leaves no empty one')
  n.chronicle(shift('s2', 2)); n.chronicle(shift('s3', 3))
  assert(same(idsOf(n), [['s1'], ['s2'], ['s3']]), 'with a least of 1, every shift starts a chapter')
}
{
  const n = createNarrative({ chapterMinEvents: 1 })
  n.chronicle(milestone('late', 9)); n.chronicle(shift('s', 5)); n.chronicle(milestone('early', 1)); n.chronicle(milestone('tie1', 5)); n.chronicle(milestone('tie0', 1))
  assert(same(idsOf(n), [['early', 'tie0'], ['s', 'tie1', 'late']]), 'the chapters follow the times, not the order chronicled; equal times stay in the order chronicled')
  const before = n.chapters()[0].id
  assert(n.chapters()[0].id === before && n.formChapters()[0].id === before, 'a chapter keeps its id from one call to the next')
  n.chronicle(milestone('more', 10))
  assert(n.chapters()[1].events.length === 4, 'chapters() is current after a chronicle')
  const heard: string[] = []
  n.on('chapter:formed', ({ chapter }) => heard.push(chapter.id))
  n.chapters()
  assert(heard.length === 0, 'chapters() emits nothing')
  n.formChapters()
  assert(same(heard, ['ch-1', 'ch-2']), 'formChapters() emits chapter:formed for each chapter')
}
{
  for (const bad of [0, -1, 2.5, NaN, Infinity, '3', null, undefined]) {
    const n = createNarrative({ chapterMinEvents: bad as unknown as number })
    for (let i = 1; i <= 9; i++) n.chronicle(milestone(`e${i}`, i))
    n.chronicle(shift('s1', 10))
    const nine = n.chapters().length
    n.chronicle(shift('s2', 11))
    assert(nine === 1 && n.chapters().length === 2, `a chapterMinEvents of ${String(bad)} counts as 10`)
  }
}

// ---- Words ----------------------------------------------------------------

console.log('\n--- words ---')
{
  assert(same(tokens('Fast, reliable DATABASE. fast!'), ['fast', 'reliable', 'database']), 'words: capitals made small, punctuation ends a word, a word counts once')
  assert(same(tokens('  '), []) && same(tokens('?!'), []), 'a text can have no word')
  assert(same(tokens('É é'), ['É', 'é']), 'only A to Z are made small')
  assert(same(strayWords('fast database', 'reliable database', 'Fast ice-cream, fast'), ['ice', 'cream']), 'the stray words are those of neither origin nor destination, in the order they come')
  assert(deviation('fast database', 'reliable database', 'fast ice cream') === 2 / 3, 'the deviation is the stray words over the words')
  assert(deviation('a', 'b', '?!') === 0, 'a heading with no word has no deviation')
  assert(deviation('a', 'b', 'c c c a') === 1 / 2, 'a word said three times counts once')
}

// ---- Arcs -----------------------------------------------------------------

console.log('\n--- arcs ---')
{
  const n = withEvents(4)
  const heard: NarrativeArc[] = []
  n.on('arc:updated', ({ arc }) => heard.push(arc))
  const a = n.trackArc('speed', 'a slow database', 'a fast database')
  assert(a.id === 'arc-1' && a.status === 'active' && a.trajectory === 'a slow database' && same(a.events, []) && a.coherence === 1, 'a new arc is active, heading where it started')
  assert(n.trackArc('other', 'x', 'y').id === 'arc-2', 'the arcs are numbered')
  assert(throws(() => n.trackArc(' ', 'x', 'y')) && throws(() => n.trackArc('n', '', 'y')) && throws(() => n.trackArc('n', 'x', '\n')), 'an empty name, origin or destination is refused')
  const b = n.advanceArc(a.id, 'e1', 'a faster database, cached')
  assert(b.trajectory === 'a faster database, cached' && same(b.events, ['e1']) && b.coherence === 2 / 4, 'advancing gives the arc its event and its heading')
  assert(same(b.steps, [{ eventId: 'e1', trajectory: 'a faster database, cached' }]), 'the steps keep the heading given with each event')
  assert(throws(() => n.advanceArc(a.id, 'e1', 'again')), 'an event already on the arc is refused')
  assert(throws(() => n.advanceArc(a.id, 'nope', 'x')), 'an event that was not chronicled is refused')
  assert(throws(() => n.advanceArc('arc-9', 'e2', 'x')), 'an arc that is not there is refused')
  assert(throws(() => n.advanceArc(a.id, 'e2', '  ')), 'an empty heading is refused')
  assert(same(n.arcs()[0].events, ['e1']), 'a refused call changes nothing')
  n.advanceArc('arc-2', 'e1', 'x y')
  assert(same(n.arcs().map((x) => x.events), [['e1'], ['e1']]), 'one event can be on two arcs')
  const done = n.completeArc(a.id)
  assert(done.status === 'completed' && n.arcs()[0].status === 'completed', 'completeArc closes the arc as completed')
  const count = heard.length
  assert(throws(() => n.completeArc(a.id)) && throws(() => n.abandonArc(a.id)) && throws(() => n.advanceArc(a.id, 'e2', 'x')), 'a closed arc is not closed again and not advanced')
  assert(heard.length === count && same(n.arcs()[0], done), 'and it stays as it was, with no event emitted')
  assert(n.abandonArc('arc-2').status === 'abandoned', 'abandonArc closes the arc as abandoned')
  assert(throws(() => n.completeArc('arc-9')) && throws(() => n.abandonArc('arc-9')), 'closing an arc that is not there is refused')
  assert(heard.length === 6 && heard[0].id === 'arc-1', 'arc:updated is emitted for each arc started, advanced or closed')
}

// ---- Drift ----------------------------------------------------------------

console.log('\n--- drift ---')
{
  const n = withEvents(6)
  const a = n.trackArc('db', 'fast database', 'reliable database')
  assert(same(n.detectDrift(), []), 'a new arc does not drift')
  n.advanceArc(a.id, 'e1', 'Fast, reliable database.')
  assert(same(n.detectDrift(), []), 'punctuation and capitals do not make a drift')
  n.advanceArc(a.id, 'e2', 'selling ice cream')
  const d = n.detectDrift()
  assert(d.length === 1 && d[0].arcId === a.id && d[0].deviation === 1 && d[0].severity === 'high', 'an arc off its mission after one event drifts')
  assert(same(d[0].direction, ['selling', 'ice', 'cream']) && same(d[0].causes, ['e2']), 'a drift names where the arc is heading and since which event')
  n.advanceArc(a.id, 'e3', 'ice cream and a database')
  assert(same(n.detectDrift()[0].causes, ['e2', 'e3']) && n.detectDrift()[0].deviation === 4 / 5, 'the causes are the whole last run of events that are off')
  assert(n.detectDrift()[0].severity === 'medium', 'a deviation of 4/5 is not above 4/5: medium')
  n.detectDrift(); n.detectDrift()
  assert(n.status().arcsDrifting === 1 && n.detectDrift().length === 1, 'detecting twice does not count a drift twice')
  n.advanceArc(a.id, 'e4', 'reliable database')
  assert(same(n.detectDrift(), []) && n.status().arcsDrifting === 0, 'an arc that comes back to its mission drifts no more')
  n.advanceArc(a.id, 'e5', 'database of ice')
  assert(same(n.detectDrift()[0].causes, ['e5']), 'the causes start after the last event that was on the mission')
  const heard: string[] = []
  n.on('drift:detected', ({ drift }) => heard.push(drift.arcId))
  n.detectDrift()
  assert(same(heard, [a.id]), 'drift:detected is emitted for each drift')
  n.completeArc(a.id)
  assert(same(n.detectDrift(), []), 'a closed arc is not among the drifts')
}
{
  const n = withEvents(3)
  n.chronicle(shift('s', 4))
  const a = n.trackArc('db', 'fast database', 'reliable database')
  n.advanceArc(a.id, 's', 'reliable database')
  assert(same(n.detectDrift(), []), 'a shift event on an arc that stays on its mission is no drift')
}
{
  const at = (driftThreshold: unknown, heading: string): number => {
    const n = withEvents(1, { driftThreshold })
    const a = n.trackArc('a', 'one two three', 'four five six seven eight nine ten')
    n.advanceArc(a.id, 'e1', heading)
    return n.detectDrift().length
  }
  assert(at(0.3, 'one two three four five six seven x y z') === 0, 'a deviation of 3/10 is not above a threshold of 0.3')
  assert(at(0.3, 'one two three four five six x y z') === 1, 'a deviation of 3/9 is above 0.3')
  assert(at(0, 'one two three x') === 1 && at(0, 'one two three') === 0, 'with a threshold of 0 one stray word is a drift, none is not')
  assert(at(1, 'x y z') === 0, 'with a threshold of 1 nothing drifts')
  for (const bad of [-0.1, 1.5, NaN, '0.9', null]) {
    assert(at(bad, 'one two three four five six x y z') === 1 && at(bad, 'one two three four five six seven x y z') === 0, `a driftThreshold of ${String(bad)} counts as 0.3`)
  }
  const sev = (heading: string): string => {
    const n = withEvents(1, { driftThreshold: 0 })
    const a = n.trackArc('a', 'one two', 'three four')
    n.advanceArc(a.id, 'e1', heading)
    return n.detectDrift()[0].severity
  }
  assert(sev('one two x y z') === 'low' && sev('one x y') === 'medium' && sev('one two x y z v w') === 'medium' && sev('one a b c d e') === 'high', 'the severity is low to 3/5, medium to 4/5, high above')
}

// ---- Report ---------------------------------------------------------------

console.log('\n--- report ---')
{
  const n = createNarrative()
  const r = n.generateReport('nothing yet', 0, 10)
  assert(r.value === 'unknown' && r.coherenceScore === 0 && r.eventsReviewed === 0, 'an empty period has an unknown value')
  assert(r.valueAssessment.startsWith('Unknown value') && same(r.insights, ['Nothing was chronicled in the period']), 'and says that nothing was chronicled')
  assert(throws(() => n.generateReport('', 0, 1)) && throws(() => n.generateReport(' ', 0, 1)), 'an empty title is refused')
  assert(throws(() => n.generateReport('r', 5, 5)) && throws(() => n.generateReport('r', 6, 5)), 'a start that is not before the end is refused')
  assert(throws(() => n.generateReport('r', NaN, NaN)) && throws(() => n.generateReport('r', 0, NaN)) && throws(() => n.generateReport('r', -Infinity, 0)), 'a period that is not a number is refused')
  assert(n.status().reportsGenerated === 1, 'a refused report is not counted')
}
{
  const n = withEvents(10, { chapterMinEvents: 2 })
  const a = n.trackArc('db', 'fast database', 'reliable database')
  for (const id of ['e1', 'e2', 'e3', 'e4', 'e5', 'e6', 'e7']) n.advanceArc(a.id, id, 'fast database')
  const r = n.generateReport('all', 1, 10)
  assert(r.id === 'rpt-1' && r.title === 'all' && same(r.period, { start: 1, end: 10 }), 'a report has its id, title and period')
  assert(r.eventsReviewed === 10 && r.coherenceScore === 0.7 && r.value === 'high', 'the coherence is the events on an arc over the events; 7 of 10 is high')
  assert(same(r.unaligned, ['e8', 'e9', 'e10']), 'the events on no arc are listed')
  assert(r.chaptersReviewed === 1 && r.arcsTracked === 1 && r.driftsDetected === 0, 'a report counts the chapters without formChapters being called first')
  assert(same(r.insights, ['10 milestone(s) achieved in period', '3 event(s) of the period fit no arc']), 'the insights name the milestones and the events that fit no arc')
  const part = n.generateReport('part', 5, 9)
  assert(part.eventsReviewed === 5 && part.coherenceScore === 3 / 5 && part.value === 'moderate' && part.chaptersReviewed === 0, 'a period counts its two ends; 3 of 5 is moderate; a chapter half outside is not counted')
  assert(n.generateReport('tail', 7.5, 20).value === 'low', 'none of 3 on an arc is low')
  n.abandonArc(a.id)
  const after = n.generateReport('all', 1, 10)
  assert(after.coherenceScore === 0 && after.value === 'low' && after.unaligned.length === 10 && after.arcsTracked === 0, 'an abandoned arc aligns nothing')
  assert(n.status().reportsGenerated === 4 && after.id === 'rpt-4', 'the reports are counted and numbered')
}
{
  const n = withEvents(200)
  const a = n.trackArc('db', 'fast database', 'reliable database')
  for (let i = 1; i < 200; i++) n.advanceArc(a.id, `e${i}`, 'fast database')
  const r = n.generateReport('r', 0, 1000)
  assert(r.coherenceScore < 1 && r.coherenceScore === 199 / 200 && same(r.unaligned, ['e200']), 'one unaligned event of 200 is not a coherence of 1')
}
{
  const n = createNarrative({ chapterMinEvents: 1 })
  n.chronicle(ev('incident', 'i1', 1)); n.chronicle(ev('incident', 'i2', 2, { resolved: true })); n.chronicle(ev('incident', 'i3', 3, { resolved: false }))
  n.chronicle(shift('s', 4)); n.chronicle(ev('discovery', 'd', 5))
  const a = n.trackArc('a', 'fast database', 'reliable database')
  for (const id of ['i1', 'i2', 'i3', 's', 'd']) n.advanceArc(a.id, id, 'ice cream')
  const b = n.trackArc('b', 'x', 'y')
  n.completeArc(b.id)
  const heard: string[] = []
  n.on('report:generated', ({ report }) => heard.push(report.id))
  const r = n.generateReport('r', 0, 9)
  assert(same(r.insights, ['2 unresolved incident(s) require attention', '1 narrative arc(s) completed', '1 arc(s) drifting -- review mission alignment']), 'the insights name the unresolved incidents, the arcs completed and the drifts')
  assert(r.driftsDetected === 1 && r.arcsTracked === 2 && r.chaptersReviewed === 2 && r.value === 'high', 'a report counts the drifts as they are now, without detectDrift being called')
  assert(same(heard, [r.id]), 'report:generated is emitted')
  const calm = createNarrative()
  calm.chronicle(ev('discovery', 'd', 1))
  const arc = calm.trackArc('a', 'x', 'y'); calm.advanceArc(arc.id, 'd', 'x')
  assert(same(calm.generateReport('r', 0, 2).insights, ['System is operating within expected narrative bounds']), 'with nothing to name, the report says so')
}

// ---- Status and destroy ---------------------------------------------------

console.log('\n--- status and destroy ---')
{
  const n = withEvents(3, { chapterMinEvents: 1 })
  n.chronicle(shift('s', 9))
  const a = n.trackArc('a', 'fast database', 'reliable database')
  n.advanceArc(a.id, 'e1', 'ice')
  n.generateReport('r', 0, 1)
  assert(same(n.status(), { eventsChronicled: 4, chaptersFormed: 2, arcsTracked: 1, arcsDrifting: 1, reportsGenerated: 1 }), 'status counts what the narrative holds')
  let heard = 0
  n.on('event:chronicled', () => { heard++ })
  n.destroy()
  assert(same(n.status(), { eventsChronicled: 0, chaptersFormed: 0, arcsTracked: 0, arcsDrifting: 0, reportsGenerated: 0 }), 'destroy forgets everything')
  n.destroy()
  n.chronicle(milestone('e1', 1))
  assert(heard === 0 && n.events().length === 1, 'the narrative can be used again, and the listeners are gone')
  assert(n.trackArc('b', 'x', 'y').id === 'arc-2' && n.generateReport('r', 0, 1).id === 'rpt-2', 'an id is not given twice, also after destroy')
  const two = createNarrative()
  assert(two.trackArc('a', 'x', 'y').id === 'arc-1', 'each narrative numbers its own arcs')
}

// ---- The rules, on generated stories --------------------------------------

console.log('\n--- the rules on generated stories ---')
{
  let seed = 20261207
  const rnd = (k: number): number => {
    seed = (seed * 1103515245 + 12345) % 2147483648
    return Math.floor(seed / 65536) % k
  }
  const words = (top: number): string => {
    const out: string[] = []
    for (let i = rnd(5); i >= 0; i--) out.push(`w${rnd(top) + 1}`)
    return out.join(' ')
  }
  const ok: Record<string, boolean> = {
    'the chapters hold every event, in the order of time': true,
    'no chapter is empty and only the last is open': true,
    'every chapter after the first starts with a shift': true,
    'every chapter but the last is long enough': true,
    'a shift inside a chapter came when the chapter was too short': true,
    'an event is on an arc once, and was chronicled': true,
    'a closed arc is changed by no call': true,
    'the drifts are exactly the active arcs above the threshold': true,
    'the causes are the whole last run of events that are off': true,
    'a deviation and a coherence are from 0 to 1 and add up to 1': true,
    'every event of the period is aligned or listed, never both': true,
    'the value follows the coherence': true,
  }
  const fail = (rule: string): void => { if (!(rule in ok)) throw new Error(rule); ok[rule] = false }
  for (let round = 0; round < 300; round++) {
    const min = 1 + rnd(4)
    const threshold = [0, 0.1, 0.3, 1 / 3, 0.5, 0.8, 1][rnd(7)]
    const n = createNarrative({ chapterMinEvents: min, driftThreshold: threshold })
    const closed = new Map<string, string>()
    let events = 0
    let arcs = 0
    for (let step = rnd(40); step > 0; step--) {
      const what = rnd(10)
      try {
        if (what < 4) n.chronicle(ev(['milestone', 'incident', 'shift', 'shift', 'discovery'][rnd(5)], `e${rnd(12) + 1}`, rnd(10)))
        else if (what < 5) { n.trackArc('arc', words(8), words(8)); arcs++ }
        else if (what < 9) n.advanceArc(`arc-${rnd(arcs + 1) + 1}`, `e${rnd(13) + 1}`, words(rnd(2) === 0 ? 8 : 14))
        else if (rnd(2) === 0) n.completeArc(`arc-${rnd(arcs + 1) + 1}`)
        else n.abandonArc(`arc-${rnd(arcs + 1) + 1}`)
      } catch { /* refused */ }
      events = n.events().length
      for (const a of n.arcs()) {
        if (closed.has(a.id) && closed.get(a.id) !== JSON.stringify(a)) fail('a closed arc is changed by no call')
        if (a.status !== 'active') closed.set(a.id, JSON.stringify(a))
      }
    }
    const chapters = n.chapters()
    const flat = chapters.flatMap((c) => c.events)
    if (!same(flat, byTime(n.events())) || flat.length !== events) fail('the chapters hold every event, in the order of time')
    if (flat.some((e, i) => i > 0 && flat[i - 1].timestamp > e.timestamp)) fail('the chapters hold every event, in the order of time')
    if (!same(chapters.map((c) => c.events), splitChapters(byTime(n.events()), min))) fail('the chapters hold every event, in the order of time')
    chapters.forEach((c, i) => {
      if (c.events.length === 0 || c.open !== (i === chapters.length - 1)) fail('no chapter is empty and only the last is open')
      if (i > 0 && c.events[0].kind !== 'shift') fail('every chapter after the first starts with a shift')
      if (i < chapters.length - 1 && c.events.length < min) fail('every chapter but the last is long enough')
      c.events.forEach((e, k) => { if (k >= min && e.kind === 'shift') fail('a shift inside a chapter came when the chapter was too short') })
    })
    const known = new Set(n.events().map((e) => e.id))
    const drifts = n.detectDrift()
    for (const a of n.arcs()) {
      if (new Set(a.events).size !== a.events.length || a.events.some((id) => !known.has(id))) fail('an event is on an arc once, and was chronicled')
      const dev = deviation(a.origin, a.destination, a.trajectory)
      if (dev < 0 || dev > 1 || Math.abs(dev + a.coherence - 1) > 1e-12) fail('a deviation and a coherence are from 0 to 1 and add up to 1')
      const drift = drifts.filter((d) => d.arcId === a.id)
      if (drift.length !== (a.status === 'active' && dev > threshold ? 1 : 0)) fail('the drifts are exactly the active arcs above the threshold')
      if (drift.length === 1) {
        const off = a.steps.map((s) => deviation(a.origin, a.destination, s.trajectory) > threshold)
        const from = off.lastIndexOf(false) + 1
        if (!same(drift[0].causes, a.events.slice(from)) || drift[0].causes.length === 0) fail('the causes are the whole last run of events that are off')
        if (drift[0].deviation !== dev || !same(drift[0].direction, strayWords(a.origin, a.destination, a.trajectory))) fail('the drifts are exactly the active arcs above the threshold')
      }
    }
    const lo = rnd(8)
    const hi = lo + 1 + rnd(8)
    const r = n.generateReport('r', lo, hi)
    const period = n.events().filter((e) => e.timestamp >= lo && e.timestamp <= hi)
    const onArc = new Set(n.arcs().filter((a) => a.status !== 'abandoned').flatMap((a) => a.events))
    if (!same(r.unaligned, period.filter((e) => !onArc.has(e.id)).map((e) => e.id)) || r.eventsReviewed !== period.length) fail('every event of the period is aligned or listed, never both')
    const aligned = period.length - r.unaligned.length
    const value = period.length === 0 ? 'unknown' : 10 * aligned >= 7 * period.length ? 'high' : 10 * aligned >= 4 * period.length ? 'moderate' : 'low'
    if (r.value !== value || r.coherenceScore !== (period.length === 0 ? 0 : aligned / period.length)) fail('the value follows the coherence')
    if (r.driftsDetected !== drifts.length || r.chaptersReviewed !== chapters.filter((c) => c.startTime >= lo && c.endTime <= hi).length) fail('the value follows the coherence')
  }
  for (const [rule, held] of Object.entries(ok)) assert(held, `${rule} (300 stories)`)
}

// ---- Listeners ------------------------------------------------------------

console.log('\n--- listeners ---')

// Added 29 Nov 2026: each subscription is its own. With one function subscribed twice, calling one
// unsubscribe twice leaves the other subscription.
{
  const heard = (twice: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createNarrative(); const E = 'event:chronicled'
    const u = o.on(E, f); if (twice) { o.on(E, f); u(); u() }
    o.chronicle(milestone('e1', 1)); o.destroy(); return n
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
    o.chronicle(milestone('e1', 1)) } catch { return -1 }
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
    o.chronicle(milestone('e1', 1)); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that unsubscribes itself does not make the next one skipped')
}

// ---- Summary --------------------------------------------------------------

console.log(`\n${'='.repeat(50)}`)
console.log(`narrative tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
