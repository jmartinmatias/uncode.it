/**
 * Tests for transcender --- Level 9 Primitive
 *
 * Rewritten 7 Dec 2026 with the brick: the 41 checks before were of the earlier design (concepts
 * taken out of the words of a free text, layers by the look of a word), which the spec does not
 * ask for. These follow the rules proved in Lean on a model (Level9.lean, `transcender_*`). The
 * three checks of the listeners (29 Nov 2026) are kept.
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx transcender.test.ts
 */

import {
  createTranscender,
  tokens,
  similarity,
  type DomainSpec,
  type DomainAnalysis,
  type HierarchyDecomposition,
  type TranscenderConfig,
} from './transcender'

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

/** rels: [a, b] for 'a builds on b', or [a, b, type]. */
const domain = (name: string, ids: string[], rels: string[][] = [], constraints: string[] = []): DomainSpec => ({
  name,
  concepts: ids.map((id) => ({ id })),
  relationships: rels.map(([from, to, type]) => (type === undefined ? { from, to } : { from, to, type })),
  constraints,
})

const cooking = (): DomainSpec => domain(
  'cooking',
  ['menu', 'braise', 'sauce', 'knife-cut', 'heat', 'ingredient'],
  [['knife-cut', 'ingredient'], ['sauce', 'heat'], ['sauce', 'ingredient'],
    ['braise', 'sauce'], ['braise', 'knife-cut'], ['menu', 'braise'], ['menu', 'heat']],
  ['Heat must be controlled', 'a menu has a price'],
)

const layersOf = (spec: DomainSpec): { layers: string[][]; left: string[] } => {
  const t = createTranscender()
  const d = t.decompose(t.analyze(spec))
  return { layers: d.layers.map((l) => [...l.concepts]), left: [...d.unlayered] }
}

// ---- Layers ---------------------------------------------------------------

console.log('\nLayers')
{
  const { layers, left } = layersOf(cooking())
  assert(same(layers, [['heat', 'ingredient'], ['sauce', 'knife-cut'], ['braise'], ['menu']]) && left.length === 0, 'the cooking domain in layers')
}
{
  // Until 7 Dec 2026 a concept was a word of a free text and its layer went by the look of the
  // word: nothing could be said to build on anything.
  const { layers, left } = layersOf(domain('cooking', ['heat', 'sauce', 'stock', 'braise', 'menu'],
    [['sauce', 'heat'], ['stock', 'heat'], ['braise', 'heat'], ['menu', 'heat']]))
  assert(same(layers, [['heat'], ['sauce', 'stock', 'braise', 'menu']]) && left.length === 0, 'what everything builds on is in layer zero')
}
{
  const ids = [0, 1, 2, 3, 4, 5, 6].map((i) => `c${i}`)
  const t = createTranscender()
  const d = t.decompose(t.analyze(domain('chain', ids, [0, 1, 2, 3, 4, 5].map((i) => [ids[i + 1], ids[i]]))))
  assert(same(d.layers.map((l) => l.name), ['axioms', 'molecules', 'organisms', 'systems', 'intelligence', 'layer-5', 'layer-6']), 'layer names')
  assert(same(d.layers.map((l) => l.level), [0, 1, 2, 3, 4, 5, 6]) && d.totalConcepts === 7, 'layer levels and the total')
  assert(d.layers[0].description === 'axioms of the chain domain', 'layer description')
}
{
  const { layers, left } = layersOf(domain('d', ['free', 'a', 'b', 'above', 'self'],
    [['a', 'b'], ['b', 'a'], ['above', 'a'], ['above', 'free'], ['self', 'self']]))
  assert(same(layers, [['free']]) && same(left, ['a', 'b', 'above', 'self']), 'a circle has no layer and neither has what builds on it')
}
{
  const { layers, left } = layersOf(domain('d', ['a', 'b', 'c'], [['a', 'b', 'enables'], ['b', 'a', 'constrains'], ['c', 'a', '']]))
  assert(same(layers, [['a', 'b'], ['c']]) && left.length === 0, 'only builds-on relationships make layers, and an empty type is builds-on')
}
{
  const t = createTranscender()
  const d = t.decompose(t.analyze(domain('nothing', [])))
  assert(d.layers.length === 0 && d.unlayered.length === 0 && d.totalConcepts === 0, 'an empty domain has no layer')
}
{
  const c = (id: string, buildsOn: string[] = []) => ({ id, description: '', kind: 'atomic' as const, buildsOn, constraints: [] })
  const a: DomainAnalysis = { domain: 'd', concepts: [c('x', ['ghost']), c('y'), c('y', ['x']), c('z', ['y'])], relationships: [], dropped: [] }
  const d = createTranscender().decompose(a)
  assert(same(d.layers.map((l) => l.concepts), [['y'], ['z']]) && same(d.unlayered, ['x']) && d.totalConcepts === 3,
    'an analysis made by hand: what builds on an unknown has no layer, an id given twice counts once')
}

const layerRulesHold = (spec: DomainSpec, d: HierarchyDecomposition, a: DomainAnalysis): boolean => {
  const builds = new Map(a.concepts.map((c) => [c.id, c.buildsOn]))
  const level = new Map<string, number>()
  for (const l of d.layers) for (const c of l.concepts) level.set(c, l.level)
  const placed = d.layers.flatMap((l) => l.concepts)
  if (!same([...placed, ...d.unlayered].sort(), spec.concepts.map((c) => c.id).sort())) return false
  if (d.layers.some((l) => l.concepts.length === 0)) return false
  for (const c of placed) {
    const deps = builds.get(c)!
    const at = level.get(c)!
    if (!deps.every((x) => level.has(x) && level.get(x)! < at)) return false
    if (at === 0 ? deps.length !== 0 : !deps.some((x) => level.get(x) === at - 1)) return false
  }
  if (a.concepts.some((c) => c.buildsOn.length === 0 && level.get(c.id) !== 0)) return false
  return d.unlayered.every((c) => builds.get(c)!.some((x) => d.unlayered.includes(x)))
}

{
  // a small generator, so that the cases are the same on every run
  let seed = 9
  const next = (n: number): number => { seed = (seed * 1103515245 + 12345) % 2147483648; return Math.floor(seed / 65536) % n }
  let ok = true
  let ranked = true
  for (let k = 0; k < 400; k++) {
    const n = next(10)
    const ids = Array.from({ length: n }, (_, i) => `c${i}`)
    const ordered = next(2) === 0
    const rels: string[][] = []
    for (let j = next(15); j > 0; j--) {
      const a = next(n + 1), b = next(n + 1)
      if (ordered && a <= b) continue
      rels.push([`c${a}`, `c${b}`, next(3) === 0 ? 'enables' : 'builds-on'])
    }
    const spec = domain('r', ids, rels)
    const t = createTranscender()
    const a = t.analyze(spec)
    const d = t.decompose(a)
    ok = ok && layerRulesHold(spec, d, a)
    if (ordered) ranked = ranked && d.unlayered.length === 0
  }
  assert(ok, 'the layer rules on 400 random domains')
  assert(ranked, 'when nothing builds in a circle every concept has a layer')
}

// ---- Analysis -------------------------------------------------------------

console.log('\nAnalysis')
{
  const a = createTranscender().analyze(cooking())
  const by = new Map(a.concepts.map((c) => [c.id, c]))
  assert(a.domain === 'cooking' && same(a.concepts.map((c) => c.id), ['menu', 'braise', 'sauce', 'knife-cut', 'heat', 'ingredient']), 'the concepts in the order given')
  assert(same(by.get('sauce')!.buildsOn, ['heat', 'ingredient']) && by.get('sauce')!.kind === 'compound', 'what a concept builds on')
  assert(by.get('heat')!.buildsOn.length === 0 && by.get('heat')!.kind === 'atomic', 'a concept that builds on nothing is atomic')
  assert(same(by.get('heat')!.constraints, ['Heat must be controlled']) && same(by.get('menu')!.constraints, ['a menu has a price']) && by.get('sauce')!.constraints.length === 0,
    'the constraints that name a concept, A to Z folded')
}
{
  const a = createTranscender().analyze(domain('d', ['a', 'b'], [['a', 'b'], ['a', 'b'], ['a', 'b', 'enables']]))
  assert(same(a.concepts[0].buildsOn, ['b']) && a.relationships.length === 3, 'a relationship given twice counts once')
}
{
  const a = createTranscender().analyze(domain('d', ['a', 'b'], [['a', 'ghost'], ['ghost', 'b'], ['a', 'b']]))
  assert(same(a.dropped.map((r) => [r.from, r.to]), [['a', 'ghost'], ['ghost', 'b']]) && same(a.relationships.map((r) => [r.from, r.to]), [['a', 'b']]),
    'a relationship to an unknown concept is dropped and listed')
  assert(same(a.concepts[0].buildsOn, ['b']) && a.concepts[1].buildsOn.length === 0, 'and builds nothing')
}
{
  const bad: unknown[] = [
    { name: '', concepts: [] }, { name: ' \t\n', concepts: [] }, null, undefined, 'cooking', { concepts: [] },
    domain('d', ['a', '']), domain('d', ['a', '  ']), domain('d', ['a', 'b', 'a']), { name: 'd', concepts: [null] },
  ]
  const t = createTranscender()
  let heard = 0
  t.on('analysis:complete', () => { heard++ })
  assert(bad.every((s) => throws(() => t.analyze(s as DomainSpec)) && throws(() => t.generateSpec(s as DomainSpec))), 'analyze refuses a spec with no name, and a concept id that is empty or given twice')
  assert(t.status().analyses === 0 && t.status().specs === 0 && heard === 0, 'and keeps nothing of it')
  assert(t.analyze({ name: 'd' } as unknown as DomainSpec).concepts.length === 0, 'a spec with no list of concepts has none')
}

// ---- Primitives and mappings ----------------------------------------------

console.log('\nPrimitives and mappings')
{
  const t = createTranscender()
  t.addPrimitive({ name: 'store', level: 1 })
  assert(throws(() => t.addPrimitive({ name: 'store', level: 2 })), 'a primitive of a name already there is refused')
  assert(throws(() => t.addPrimitive({ name: '', level: 2 })) && throws(() => t.addPrimitive({ name: '  ', level: 2 })), 'a primitive with no name is refused')
  assert(t.status().primitives === 1, 'and none of them is kept')
  assert(t.removePrimitive('store') === true && t.removePrimitive('store') === false && t.status().primitives === 0, 'remove is true exactly when it was there')
}
{
  assert(same(tokens('Knife-Cut_2 x/knife'), ['knife', 'cut', '2', 'x']), 'the words of a text')
  assert(tokens('--  ').length === 0, 'a text with no word')
  assert(same(tokens('crème brûlée'), ['crème', 'brûlée']) && same(tokens('É-é'), ['É', 'é']), 'only A to Z are made small')
}
{
  const p = { name: 'heat-source', level: 1, tags: ['Fire', 'heat control'] }
  assert(similarity('heat', p) === 1 / 4 && similarity('HEAT_fire', p) === 2 / 4, 'similarity is shared words over all words')
  assert(similarity('stock', p) === 0 && similarity('--', { name: '__', level: 1 }) === 0, 'nothing shared is 0, and so is no word at all')
  assert(similarity('heat source fire control', p) === 1, 'the same words is 1')
}
{
  const t = createTranscender({ mappingStrictness: 0 })
  t.addPrimitive({ name: 'map', level: 1 })
  const out = t.generateSpec(domain('d', ['roadmap', 'road-map']))
  assert(same(out.mappings.map((m) => [m.concept, m.primitive, m.similarity]), [['road-map', 'map', 0.5]]) && same(out.unmapped, ['roadmap']), 'a name inside another is no match')
}
{
  // Until 7 Dec 2026 a tag named after the kind of the concept added 0.2: one shared word out of
  // one, with such a tag, gave a confidence of 1.2.
  const t = createTranscender({ mappingStrictness: 0 })
  t.addPrimitive({ name: 'process', level: 1, tags: ['process'] })
  const found = t.mapToPrimitives(t.analyze(domain('d', ['process'])))
  assert(found.length === 1 && found[0].similarity === 1, 'a similarity is never above 1')
}
{
  const t = createTranscender({ mappingStrictness: 0.2 })
  t.addPrimitive({ name: 'reducer', level: 3, tags: ['stock', 'liquid'] })
  t.addPrimitive({ name: 'stock', level: 5 })
  t.addPrimitive({ name: 'stock-twin', level: 6 })
  t.addPrimitive({ name: 'pan', level: 1, tags: ['sauce'] })
  t.addPrimitive({ name: 'pot', level: 2, tags: ['sauce'] })
  const a = t.analyze(domain('d', ['sauce', 'stock', 'menu']))
  assert(same(t.mapToPrimitives(a), [
    { concept: 'stock', primitive: 'stock', primitiveLevel: 5, similarity: 1 },
    { concept: 'sauce', primitive: 'pan', primitiveLevel: 1, similarity: 0.5 }]), 'the most similar primitive, and the first registered among equals')
  t.removePrimitive('pan')
  assert(same(t.mapToPrimitives(a).map((m) => [m.concept, m.primitive]), [['stock', 'stock'], ['sauce', 'pot']]), 'a removed primitive is mapped to no more')
}
{
  const t = createTranscender({ mappingStrictness: 0 })
  t.addPrimitive({ name: 'a b c d', level: 1 })
  const found = t.mapToPrimitives(t.analyze(domain('d', ['a x', 'b', 'a b', 'c', 'zzz'])))
  assert(same(found.map((m) => m.concept), ['a b', 'b', 'c', 'a x']) && same(found.map((m) => m.similarity), [0.5, 0.25, 0.25, 0.2]),
    'mappings come most similar first, equals in the order of the concepts')
}
{
  const mapped = (strict: unknown): string[] => {
    const t = createTranscender({ mappingStrictness: strict } as TranscenderConfig)
    t.addPrimitive({ name: 'a b c d', level: 1 })
    return t.mapToPrimitives(t.analyze(domain('d', ['a', 'a b', 'q']))).map((m) => m.concept)
  }
  assert(same(mapped(0), ['a b', 'a']), 'nothing shared is never a mapping, even with strictness 0')
  assert(same(mapped(0.25), ['a b', 'a']) && same(mapped(0.26), ['a b']) && mapped(1).length === 0, 'a mapping needs at least the strictness')
  assert([NaN, -0.1, 1.5, 'high', null, true, undefined].every((bad) => same(mapped(bad), ['a b'])), 'a strictness that is no number from 0 to 1 counts as 0.3')
  assert(same(createTranscender(null as unknown as TranscenderConfig).status(), { primitives: 0, analyses: 0, decompositions: 0, specs: 0 }), 'no config at all is the default')
}
{
  const out = createTranscender().generateSpec(cooking())
  assert(out.mappings.length === 0 && out.unmapped.length === 6, 'no primitive, no mapping')
}

// ---- Spec -----------------------------------------------------------------

console.log('\nSpec')
{
  const t = createTranscender()
  t.addPrimitive({ name: 'heat', level: 0, tags: ['energy'] })
  const spec = domain('cooking', ['menu', 'sauce', 'heat', 'a', 'b'], [['sauce', 'heat'], ['menu', 'sauce'], ['a', 'b'], ['b', 'a']], ['Heat must be controlled'])
  const before = Date.now()
  const out = t.generateSpec(spec)
  assert(same(out.items.map((i) => [i.concept, i.layer, i.layerName, i.composedFrom, i.mapsTo]), [
    ['heat', 0, 'axioms', [], 'heat'], ['sauce', 1, 'molecules', ['heat'], null], ['menu', 2, 'organisms', ['sauce'], null]]), 'one item for each layered concept')
  assert(same(out.items[0].constraints, ['Heat must be controlled']) && out.items[1].description === "Concept 'sauce' in the molecules of the cooking domain", 'an item has its constraints and a description')
  assert(same(out.decomposition.unlayered, ['a', 'b']) && same(out.unmapped, ['menu', 'sauce', 'a', 'b']) && out.domain === 'cooking', 'the unlayered and the unmapped are listed')
  assert(out.timestamp >= before && out.timestamp <= Date.now(), 'the time it was made')
  const level = new Map(out.items.map((i) => [i.concept, i.layer]))
  assert(out.items.every((i) => i.composedFrom.every((d) => level.get(d)! < i.layer)), 'an item is composed from lower layers only')
  assert(same(t.specs(), [out]) && same(t.analyses(), [out.analysis]) && same(t.decompositions(), [out.decomposition]), 'the spec, its analysis and its decomposition are kept')
  assert(createTranscender().generateSpec({ name: 'd', concepts: [{ id: 'heat', description: 'What cooks' }] }).items[0].description === 'What cooks', 'a description given is kept')
}
{
  const t = createTranscender({ mappingStrictness: 0 })
  t.addPrimitive({ name: 'heat', level: 0 })
  const heard: string[] = []
  t.on('analysis:complete', (d) => heard.push(`analysis ${d.analysis.domain}`))
  t.on('decomposition:complete', (d) => heard.push(`decomposition ${d.decomposition.layers.length}`))
  t.on('mapping:found', (d) => heard.push(`mapping ${d.mapping.concept}`))
  t.on('spec:generated', (d) => heard.push(`spec ${d.spec.items.length}`))
  t.generateSpec(domain('d', ['heat', 'heat lamp']))
  assert(same(heard, ['analysis d', 'decomposition 1', 'mapping heat', 'mapping heat lamp', 'spec 2']), 'the events in order')
}
{
  const t = createTranscender()
  t.addPrimitive({ name: 'heat', level: 0 })
  let heard = 0
  t.on('analysis:complete', () => { heard++ })
  const a = t.analyze(cooking())
  t.decompose(a)
  t.decompose(a)
  t.generateSpec(cooking())
  assert(same(t.status(), { primitives: 1, analyses: 2, decompositions: 3, specs: 1 }) && heard === 2, 'status counts')
  const list = t.analyses() as DomainAnalysis[]
  list.length = 0
  assert(t.analyses().length === 2, 'the lists handed out are copies')
  t.destroy()
  t.destroy()
  assert(same(t.status(), { primitives: 0, analyses: 0, decompositions: 0, specs: 0 }) && t.specs().length === 0, 'destroy forgets everything, and twice is no fault')
  assert(t.generateSpec(cooking()).mappings.length === 0 && heard === 2, 'after destroy it works again, without the primitives and the listeners')
}

// ---- Listeners ------------------------------------------------------------

const kitchenSpec = cooking()

// Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
// twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
// when one unsubscribe was called twice. Two subscriptions with one removed (twice) hear what one hears.
{
  const heard = (twice: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createTranscender(); const E = 'analysis:complete'
    const u = o.on(E, f); if (twice) { o.on(E, f); u(); u() }
    o.analyze(kitchenSpec); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'one unsubscribe called twice leaves the other subscription')
}

// Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
// With a throwing listener first, the call does not throw and the next listener hears what it hears alone.
{
  const heard = (bad: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createTranscender(); const E = 'analysis:complete'
    if (bad) o.on(E, () => { throw new Error("listener fault") }); o.on(E, f)
    try {
    o.analyze(kitchenSpec) } catch { return -1 }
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
    const o = createTranscender(); const E = 'analysis:complete'
    if (selfFirst) { const u = o.on(E, () => { u() }) }; o.on(E, f)
    o.analyze(kitchenSpec); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that unsubscribes itself does not make the next one skipped')
}

// ---- Summary --------------------------------------------------------------

console.log(`\n${'='.repeat(50)}`)
console.log(`transcender tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
