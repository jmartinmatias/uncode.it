/**
 * Tests for synthesizer --- Level 9 Primitive
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx synthesizer.test.ts
 *
 * Rewritten 7 Dec 2026 with the brick: of the 41 checks before, 38 were of the
 * design as it stood (one partner for many, gaps found apart from the mapping,
 * results that piled up from call to call); the 3 of 29 Nov 2026 on listeners
 * are kept at the end. These follow the rules proved in Lean on a model
 * (Level9.lean, synthesizer_*), the same as the Python and Go tests.
 */

import {
  createSynthesizer,
  analyze,
  type Synthesizer,
  type SynthesizerConfig,
  type Domain,
  type DomainPrimitive,
  type DomainRelationship,
  type Isomorphism,
  type HybridAbstraction,
} from './synthesizer'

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

const same = (got: unknown, want: unknown, msg: string): void => {
  const g = JSON.stringify(got)
  const w = JSON.stringify(want)
  assert(g === w, g === w ? msg : `${msg}\n      got  ${g}\n      want ${w}`)
}

const assertThrows = (fn: () => void, msg: string): void => {
  try {
    fn()
    failed++
    console.error(`  FAIL: ${msg} (did not throw)`)
  } catch (e) {
    assert(e instanceof Error && !(e instanceof TypeError), msg)
  }
}

// ---- Helpers --------------------------------------------------------------

const P = (name: string, ...properties: string[]): DomainPrimitive => ({ name, description: `Primitive ${name}`, properties })
const R = (from: string, to: string, type = 'composes'): DomainRelationship => ({ from, to, type, strength: 1 })
const D = (id: string, primitives: DomainPrimitive[], relationships: DomainRelationship[] = []): Domain =>
  ({ id, name: id.toUpperCase(), primitives, relationships })

const musicDomain = D('music', [
  P('melody', 'temporal', 'sequential', 'expressive'),
  P('harmony', 'simultaneous', 'layered', 'expressive'),
  P('rhythm', 'temporal', 'periodic', 'structural'),
], [R('melody', 'harmony'), R('rhythm', 'melody', 'constrains')])

const cookingDomain = D('cooking', [
  P('recipe', 'sequential', 'temporal', 'procedural'),
  P('flavor', 'layered', 'simultaneous', 'sensory'),
  P('timing', 'temporal', 'periodic', 'critical'),
], [R('recipe', 'flavor'), R('timing', 'recipe', 'constrains')])

// a fusion (x with u), a bridge (y with v) and a gap (z)
const left = D('left', [P('x', 'p', 'q'), P('y', 'r', 's'), P('z', 'zz')])
const right = D('right', [P('u', 'p', 'q'), P('v', 'r', 's', 'm')])

const syn = (domains: Domain[], config: SynthesizerConfig = {}): Synthesizer => {
  const s = createSynthesizer(config)
  for (const d of domains) s.addDomain(d)
  return s
}

const pairs = (iso: Isomorphism): unknown[] => iso.mappings.map(m => [m.primitiveA, m.primitiveB, m.structuralSimilarity])
const concepts = (a: HybridAbstraction): string[] =>
  a.kind === 'fusion' ? [...a.sourceConcepts] : a.kind === 'bridge' ? [a.fromConcept, a.toConcept] : [a.originalConcept]
const kinds = (abs: readonly HybridAbstraction[]): unknown[] => abs.map(a => [a.kind, concepts(a), a.novelty])

// ---- Tests ----------------------------------------------------------------

console.log('synthesizer --- Level 9 Primitive Tests\n')

console.log('--- The worked example ---')
{
  const snap = syn([musicDomain, cookingDomain]).synthesize()
  const iso = snap.isomorphisms[0]
  same([snap.isomorphisms.length, iso.domainA, iso.domainB], [1, 'music', 'cooking'], 'one isomorphism, music to cooking')
  same(pairs(iso), [['melody', 'recipe', 0.7], ['harmony', 'flavor', 0.7], ['rhythm', 'timing', 0.7]], 'each primitive has its partner, at 0.7')
  same(iso.mappings[0].sharedProperties, ['temporal', 'sequential'], 'the shared properties are listed')
  same([iso.confidence, iso.preserved, iso.exact], [0.7, 2, true], 'it carries both relationships and is exact')
  same(snap.gaps, [], 'an exact isomorphism leaves no gap')
  same(snap.abstractions.map(a => [a.kind, a.name, a.novelty, a.utility, a.feasibility]), [
    ['fusion', 'melody-recipe-fusion', 0.65, 0.7, 0.85],
    ['fusion', 'harmony-flavor-fusion', 0.65, 0.7, 0.85],
    ['fusion', 'rhythm-timing-fusion', 0.65, 0.7, 0.85]], 'three fusions with their scores')

  const turned = D('cooking', [...cookingDomain.primitives], [R('flavor', 'recipe'), R('timing', 'recipe', 'constrains')])
  const iso2 = syn([musicDomain, turned]).findIsomorphisms()[0]
  same([iso2.mappings.length, iso2.preserved, iso2.exact], [3, 1, false], 'a relationship that is not carried makes it not exact')

  const more = D('cooking', [...cookingDomain.primitives, P('garnish', 'visual')], [...cookingDomain.relationships])
  const s3 = syn([musicDomain, more])
  same([s3.findIsomorphisms()[0].exact, s3.identifyGaps().map(g => [g.sourceDomain, g.targetDomain, g.analogousConcept])],
    [false, [['cooking', 'music', 'garnish']]], 'a primitive left out makes it not exact, and is a gap')
}

console.log('\n--- The mapping ---')
{
  // Until 7 Dec 2026 x and y were both given the partner u.
  const s = syn([D('a', [P('x', 'p', 'q'), P('y', 'p', 'q')]), D('b', [P('u', 'p', 'q'), P('w', 'zz')])])
  same(pairs(s.findIsomorphisms()[0]), [['x', 'u', 0.6]], 'no primitive is the partner of two')
  same(s.identifyGaps().map(g => [g.sourceDomain, g.analogousConcept]), [['a', 'y'], ['b', 'w']], 'the one left without a partner is a gap')
}
{
  // Until 7 Dec 2026 ['p', 'p', 'q'] against ['p', 'q'] shared three of two: a similarity of 0.9, 1.5 for the properties.
  const m = syn([D('a', [P('x', 'p', 'p', 'q')]), D('b', [P('u', 'p', 'q')])]).findIsomorphisms()[0].mappings[0]
  same([m.structuralSimilarity, m.sharedProperties], [0.6, ['p', 'q']], 'a property listed twice counts once')
}
{
  // Until 7 Dec 2026 the gaps were found by the properties alone and the mapping by properties and
  // connections, so x was mapped to u and also a gap, and gave a bridge and two transpositions.
  const a = D('a', [P('x', 'p', 'q', 'r', 's', 't')], [R('x', 'x')])
  const b = D('b', [P('u', 'p', 'z1', 'z2', 'z3', 'z4', 'z5')], [R('u', 'u')])
  const snap = syn([a, b]).synthesize()
  same(pairs(snap.isomorphisms[0]), [['x', 'u', 0.46]], 'x is mapped to u on its connections')
  same(snap.gaps, [], 'a mapped primitive is no gap')
  same(snap.abstractions.map(q => [q.kind, q.novelty, q.utility, q.feasibility]), [['bridge', 0.74, 0.638, 0.76]], 'and gives a bridge and nothing else')
}
{
  const snap = syn([left, right]).synthesize()
  const mappedLeft = snap.isomorphisms[0].mappings.map(m => m.primitiveA)
  const gapsLeft = snap.gaps.filter(g => g.sourceDomain === 'left').map(g => g.analogousConcept)
  same([...mappedLeft, ...gapsLeft].sort(), ['x', 'y', 'z'], 'every primitive is mapped or a gap')
  assert(mappedLeft.every(n => !gapsLeft.includes(n)), 'and never both')
  const g = snap.gaps[0]
  same([g.sourceDomain, g.targetDomain, g.analogousConcept, g.missingConcept], ['left', 'right', 'z', 'z-in-right'], 'a gap says where it is from and where it is missing')
}
{
  const a = D('a', [P('x', 'p', 'q', 'r')])
  const b = D('b', [P('u', 'p', 'm', 'n')]) // one of five: 0.12
  same(syn([a, b]).findIsomorphisms(), [], 'a pair below the threshold is not mapped')
  same(pairs(syn([a, b], { similarityThreshold: 0.12 }).findIsomorphisms()[0]), [['x', 'u', 0.12]], 'a pair at the threshold is')
  same(syn([a, D('b', [P('u', 'm')])], { similarityThreshold: 0 }).findIsomorphisms(), [], 'a score of zero is never mapped')
  const three = D('b', [P('half', 'p'), P('first', 'p', 'q'), P('second', 'p', 'q')])
  same(pairs(syn([D('a', [P('x', 'p', 'q')]), three]).findIsomorphisms()[0]), [['x', 'first', 0.6]], 'the best free partner is taken, the first of equals')
  const s = syn([D('a', [P('x'), P('y')], [R('x', 'y'), R('x', 'y', 'feeds')]), D('b', [P('u'), P('v')], [R('u', 'v')])], { similarityThreshold: 0.1 })
  same(pairs(s.findIsomorphisms()[0]), [['x', 'u', 0.2], ['y', 'v', 0.2]], 'connections count for four tenths')
}

console.log('\n--- The abstractions ---')
{
  // Until 7 Dec 2026 they came fusions, then bridges, then transpositions, whatever their novelty, and without a cap.
  const snap = syn([left, right]).synthesize()
  same(pairs(snap.isomorphisms[0]), [['x', 'u', 0.6], ['y', 'v', 0.4]], 'left and right: one strong pair, one weak')
  same(kinds(snap.abstractions), [['bridge', ['y', 'v'], 0.8], ['transpose', ['z'], 0.8], ['fusion', ['x', 'u'], 0.7]],
    'abstractions come most novel first, equals in their order')
  const t = snap.abstractions[1]
  same(t.kind === 'transpose' && [t.name, t.originalDomain, t.targetDomain, t.utility, t.feasibility],
    ['z-transposed-to-right', 'left', 'right', 0.6, 0.5], 'a gap is transposed into the other domain')
  same(kinds(syn([left, right], { maxAbstractions: 2 }).generateAbstractions()), [['bridge', ['y', 'v'], 0.8], ['transpose', ['z'], 0.8]],
    'no more than the cap, and the most novel are kept')
  same(kinds(syn([left, right], { maxAbstractions: 1 }).generateAbstractions()), [['bridge', ['y', 'v'], 0.8]], 'a cap of one keeps the first')
  same(syn([left, right], { noveltyThreshold: 0.7 }).generateAbstractions().length, 3, 'novelty at the threshold is kept')
  same(kinds(syn([left, right], { noveltyThreshold: 0.75 }).generateAbstractions()), [['bridge', ['y', 'v'], 0.8], ['transpose', ['z'], 0.8]],
    'an abstraction below the novelty threshold is left out')
  same(syn([left, right], { noveltyThreshold: 0.81 }).generateAbstractions(), [], 'and all of them when none is novel enough')
  const weak = syn([D('a', [P('x', 'p', 'q')]), D('b', [P('u', 'p', 'm')])], { similarityThreshold: 0.1 }).synthesize()
  same([pairs(weak.isomorphisms[0]), weak.gaps, weak.abstractions], [[['x', 'u', 0.2]], [], []], 'a pair scoring two tenths or less gives no abstraction')
  const all = syn([musicDomain, cookingDomain, left, right], { similarityThreshold: 0.05, maxAbstractions: 500 }).synthesize().abstractions
  assert(all.length > 10 && all.every(a => [a.novelty, a.utility, a.feasibility].every(v => v >= 0 && v <= 1)), 'scores stay between 0 and 1')
}

console.log('\n--- Calls do not pile up ---')
{
  // Until 7 Dec 2026 every call went over what the calls before had found as well: 3, 6, 9 abstractions.
  const s = syn([left, right])
  const runs = [s.synthesize(), s.synthesize(), s.synthesize()]
  same(runs.map(r => r.abstractions.length), [3, 3, 3], 'synthesizing twice finds the same and no more')
  same(runs[1], { ...runs[0], timestamp: runs[1].timestamp }, 'the second snapshot holds what the first held')
  same(s.status(), { domains: 2, isomorphisms: 1, gaps: 1, abstractions: 3, snapshots: 3 }, 'the status counts what the last call found')
}
{
  const s = syn([left, right])
  same([s.identifyGaps().length, s.generateAbstractions().length, s.isomorphisms().length, s.gaps().length, s.abstractions().length],
    [1, 3, 0, 1, 3], 'each step keeps what it found')
  s.removeDomain('right')
  same([s.generateAbstractions(), s.abstractions(), s.gaps().length], [[], [], 1], 'each step looks at the domains as they are now')
  same([s.identifyGaps(), s.findIsomorphisms()], [[], []], 'one domain alone has no gap and no isomorphism')
}
{
  const s = syn([D('a', [P('x', 'p')]), D('b', [P('y', 'p')]), D('c', [P('z', 'p'), P('w', 'other')])])
  same(s.findIsomorphisms().map(i => [i.domainA, i.domainB]), [['a', 'b'], ['a', 'c'], ['b', 'c']], 'three domains are taken two by two in order')
  same(s.identifyGaps().map(g => [g.sourceDomain, g.targetDomain, g.analogousConcept]), [['c', 'a', 'w'], ['c', 'b', 'w']], 'a gap is of one domain towards another')
}

console.log('\n--- Domains ---')
{
  // The earlier spec asked for this; until 7 Dec 2026 a second domain of one id made addDomain throw.
  const s = syn([D('a', [P('x', 'p')]), D('b', [P('y', 'p')])])
  let threw = false
  try { s.addDomain(D('a', [P('x2', 'p'), P('extra', 'e')])) } catch { threw = true }
  const iso = s.findIsomorphisms()[0]
  same([threw, s.status().domains, iso?.domainA, iso?.domainB, iso && pairs(iso)], [false, 2, 'a', 'b', [['x2', 'y', 0.6]]],
    'a domain of the same id is replaced and keeps its place')
}
{
  const s = createSynthesizer()
  assertThrows(() => s.addDomain(null as unknown as Domain), 'a null domain is refused, with an error that says so')
  assertThrows(() => s.addDomain({ ...D('a', []), id: '' }), 'a domain needs an id')
  assertThrows(() => s.addDomain({ ...D('a', []), name: '' }), 'a domain needs a name')
  same(s.status().domains, 0, 'a refused domain is not kept')
}
{
  const s = syn([D('a', [P('x', 'p')])])
  let heard = 0
  s.on('domain:added', () => { heard++ })
  assertThrows(() => s.addDomain(D('a', [P('x', 'p'), P('x', 'q')])), 'two primitives of one name are refused')
  assertThrows(() => s.addDomain(D('b', [P('', 'p')])), 'a primitive needs a name')
  assertThrows(() => s.addDomain(D('b', [P('x', 'p')], [R('ghost', 'x')])), 'a relationship from a stranger is refused')
  assertThrows(() => s.addDomain(D('b', [P('x', 'p')], [R('x', 'ghost')])), 'a relationship to a stranger is refused')
  same([heard, s.status().domains], [0, 1], 'and nothing changes')
}
{
  const s = syn([D('a', [P('x'), P('y')], [R('x', 'y'), R('x', 'y')]), D('b', [P('u'), P('v')], [R('u', 'v')])])
  const iso = s.findIsomorphisms()[0]
  same([pairs(iso), iso.preserved, iso.exact], [[['x', 'u', 0.4], ['y', 'v', 0.4]], 1, true], 'a relationship given twice counts once')
}
{
  // Until 7 Dec 2026 the synthesizer kept the caller's object, so a later change by the caller changed what it found.
  const prims = [P('x', 'p')]
  const s = syn([D('a', prims), D('b', [P('u', 'p'), P('w', 'zz')])])
  prims.push(P('late', 'zz'))
  same(pairs(s.findIsomorphisms()[0]), [['x', 'u', 0.6]], 'the domain is kept as it was given')
}
{
  const s = syn([left])
  const heard: string[] = []
  s.on('domain:removed', d => heard.push(d.id))
  s.on('domain:added', d => heard.push(`+${d.id}`))
  same([s.removeDomain('left'), s.removeDomain('left')], [true, false], 'remove says whether the domain was there')
  s.addDomain(right)
  same(heard, ['left', '+right'], 'adding and removing are announced')
}

console.log('\n--- Config ---')
{
  // Until 7 Dec 2026 a maxSnapshots of NaN kept every snapshot, and a similarityThreshold of NaN found nothing.
  const bad = [NaN, -0.1, 1.5, 'x', null, true] as unknown as number[]
  assert(bad.every(v => {
    const s = syn([left, right], { similarityThreshold: v, noveltyThreshold: v })
    return s.findIsomorphisms()[0]?.mappings.length === 2 && s.generateAbstractions().length === 3
  }), 'a threshold that makes no sense counts as the default')
  const worse = [0, -1, 2.5, NaN, 'x', null, true] as unknown as number[]
  assert(worse.every(v => {
    const s = syn([left, right], { maxAbstractions: v, maxSnapshots: v })
    for (let i = 0; i < 60; i++) s.synthesize()
    return s.abstractions().length === 3 && s.snapshots().length === 50
  }), 'a cap that makes no sense counts as the default')
}

console.log('\n--- Snapshots, events, destroy ---')
{
  const s = syn([left], { maxSnapshots: 3 })
  const made = [0, 1, 2, 3, 4].map(k => { if (k === 3) s.addDomain(right); return s.synthesize() })
  const kept = s.snapshots()
  assert(kept.length === 3 && kept.every((x, i) => x === made[i + 2]), 'the newest snapshots are kept')
  same(kept.map(x => x.domainsAnalyzed), [1, 2, 2], 'a snapshot says how many domains it looked at')
  assert(kept[0].timestamp > 0, 'snapshot has a timestamp')
}
{
  const s = syn([left, right])
  const heard: unknown[] = []
  for (const e of ['isomorphism:found', 'gap:identified', 'abstraction:generated', 'synthesis:complete'] as const) {
    s.on(e, () => heard.push([e, s.status().abstractions, s.status().snapshots]))
  }
  let told: unknown = null
  s.on('synthesis:complete', d => { told = d.snapshot })
  const snap = s.synthesize()
  same(heard.map(h => (h as unknown[])[0]),
    ['isomorphism:found', 'gap:identified', 'abstraction:generated', 'abstraction:generated', 'abstraction:generated', 'synthesis:complete'],
    'events come in order, the snapshot last')
  assert(heard.every(h => (h as unknown[])[1] === 3 && (h as unknown[])[2] === 1), 'once everything is in place')
  assert(told === snap, 'synthesis:complete carries the snapshot')
  let n = 0
  const stop = s.on('gap:identified', () => { n++ })
  s.identifyGaps(); stop(); s.identifyGaps()
  same(n, 1, 'unsubscribe stops the listener')
}
{
  const s = syn([left, right])
  let heard = 0
  s.on('synthesis:complete', () => { heard++ })
  s.synthesize()
  s.destroy()
  same(s.status(), { domains: 0, isomorphisms: 0, gaps: 0, abstractions: 0, snapshots: 0 }, 'destroy forgets everything')
  s.addDomain(left); s.synthesize()
  same([heard, s.status().snapshots], [1, 1], 'the listeners too, and the synthesizer can be used again')
}

console.log('\n--- The rules on many domains (Level9.lean) ---')
{
  const someDomains = (seed: number): Domain[] => {
    let x = (seed * 2654435761 + 40503) % 4294967296
    const nxt = (n: number): number => { x = (x * 1103515245 + 12345) % 2147483648; return Math.floor(x / 256) % n }
    const out: Domain[] = []
    const count = 2 + nxt(2)
    for (let d = 0; d < count; d++) {
      const names = Array.from({ length: nxt(5) }, (_, k) => `p${k}`)
      const prims = names.map(nm => P(nm, ...Array.from({ length: nxt(4) }, () => `q${nxt(4)}`)))
      const rels = names.length ? Array.from({ length: nxt(5) }, () => R(names[nxt(names.length)], names[nxt(names.length)], `k${nxt(2)}`)) : []
      out.push(D(`d${d}`, prims, rels))
    }
    return out
  }
  let oneToOne = true, within = true, mappedOrGap = true, exactIsIso = true, ranked = true, mostNovel = true, inRange = true
  let exacts = 0
  for (let seed = 0; seed < 400; seed++) {
    const doms = someDomains(seed)
    const threshold = [0, 0.1, 0.3, 0.5][seed % 4]
    const cap = [1, 2, 5, 50][Math.floor(seed / 4) % 4]
    const novelty = [0.2, 0.75][seed % 2]
    const snap = syn(doms, { similarityThreshold: threshold, noveltyThreshold: novelty, maxAbstractions: cap }).synthesize()
    const byId = new Map(doms.map(d => [d.id, d]))
    for (const iso of snap.isomorphisms) {
      const a = byId.get(iso.domainA)!, b = byId.get(iso.domainB)!
      const l = iso.mappings.map(m => m.primitiveA), r = iso.mappings.map(m => m.primitiveB)
      oneToOne &&= new Set(l).size === l.length && new Set(r).size === r.length
      within &&= iso.mappings.every(m => m.structuralSimilarity > 0 && m.structuralSimilarity <= 1 && m.structuralSimilarity >= threshold)
      const gapsA = snap.gaps.filter(g => g.sourceDomain === a.id && g.targetDomain === b.id).map(g => g.analogousConcept)
      const gapsB = snap.gaps.filter(g => g.sourceDomain === b.id && g.targetDomain === a.id).map(g => g.analogousConcept)
      mappedOrGap &&= JSON.stringify([...l, ...gapsA].sort()) === JSON.stringify(a.primitives.map(p => p.name).sort()) &&
        JSON.stringify([...r, ...gapsB].sort()) === JSON.stringify(b.primitives.map(p => p.name).sort())
      if (iso.exact) {
        exacts++
        const toB = new Map(l.map((n, i) => [n, r[i]]))
        const key = (f: string, t: string, k: string) => `${f}>${t}>${k}`
        const image = new Set(a.relationships.map(q => key(toB.get(q.from)!, toB.get(q.to)!, q.type)))
        const relsB = new Set(b.relationships.map(q => key(q.from, q.to, q.type)))
        exactIsIso &&= gapsA.length === 0 && gapsB.length === 0 && image.size === relsB.size && [...image].every(q => relsB.has(q))
      }
    }
    const nov = snap.abstractions.map(q => q.novelty)
    ranked &&= nov.every((v, i) => i === 0 || nov[i - 1] >= v) && nov.length <= cap && nov.every(v => v >= novelty)
    const everything = analyze(doms.map(d => ({ ...d, primitives: d.primitives.map(p => ({ ...p, properties: [...new Set(p.properties)] })),
      relationships: d.relationships.filter((q, i) => d.relationships.findIndex(z => z.from === q.from && z.to === q.to && z.type === q.type) === i) })),
      threshold, novelty, 1e6).abstractions
    mostNovel &&= JSON.stringify(snap.abstractions) === JSON.stringify(everything.slice(0, cap))
    inRange &&= everything.every(q => [q.novelty, q.utility, q.feasibility].every(v => v >= 0 && v <= 1))
  }
  assert(oneToOne, 'synthesizer_mapping_one_to_one_left, _right: no primitive is mapped twice, none is the partner of two')
  assert(within, 'synthesizer_mapping_within: every pair reaches the threshold and is above zero')
  assert(mappedOrGap, 'synthesizer_mapped_or_gap: every primitive is mapped or a gap, never both')
  assert(exactIsIso && exacts > 0, 'synthesizer_exact_is_isomorphism: an exact mapping carries the relationships of each domain onto the other')
  assert(ranked, 'synthesizer_abstractions_ranked, _capped, synthesizer_kept_is_novel_candidate')
  assert(mostNovel, 'synthesizer_most_novel_kept: what is kept is the head of what there is')
  assert(inRange, 'synthesizer_scores_in_range')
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
    const o = createSynthesizer({ similarityThreshold: 0.1 }); const E = 'isomorphism:found'
    const u = o.on(E, f); if (twice) { o.on(E, f); u(); u() }
    o.addDomain(musicDomain); o.addDomain(cookingDomain); o.findIsomorphisms(); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'one unsubscribe called twice leaves the other subscription')
}

// Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
// With a throwing listener first, the call does not throw and the next listener hears what it hears alone.
{
  const heard = (bad: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createSynthesizer({ similarityThreshold: 0.1 }); const E = 'isomorphism:found'
    if (bad) o.on(E, () => { throw new Error("listener fault") }); o.on(E, f)
    try {
    o.addDomain(musicDomain); o.addDomain(cookingDomain); o.findIsomorphisms() } catch { return -1 }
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
    const o = createSynthesizer({ similarityThreshold: 0.1 }); const E = 'isomorphism:found'
    if (selfFirst) { const u = o.on(E, () => { u() }) }; o.on(E, f)
    o.addDomain(musicDomain); o.addDomain(cookingDomain); o.findIsomorphisms(); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that unsubscribes itself does not make the next one skipped')
}

console.log(`synthesizer tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
