/**
 * Tests for transcender --- Level 9 Primitive
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx transcender.test.ts
 */

import {
  createTranscender,
  type Transcender,
  type DomainSpec,
  type DomainAnalysis,
  type DomainConcept,
  type ConceptRelationship,
  type HierarchyDecomposition,
  type PrimitiveMapping,
  type KnownPrimitive,
  type DomainSpecOutput,
  type SpecItem,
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

const kitchenSpec: DomainSpec = {
  name: 'restaurant-kitchen',
  description: 'A restaurant kitchen with stations, ingredients, recipes, and cooking processes',
  keywords: ['ingredient', 'recipe', 'cook', 'station', 'temperature', 'timing', 'serve', 'quality'],
}

const musicSpec: DomainSpec = {
  name: 'music-composition',
  description: 'Music composition with notes, chords, melody creation and tempo management',
  keywords: ['note', 'chord', 'compose', 'tempo', 'volume', 'harmony', 'perform', 'balance'],
}

const makeKnownPrimitive = (
  name: string,
  level: number,
  tags: readonly string[],
  description: string = '',
): KnownPrimitive => ({
  name,
  level,
  description: description || `Primitive ${name}`,
  tags,
})

// ---- Tests ----------------------------------------------------------------

console.log('transcender --- Level 9 Primitive Tests\n')

// 1. Factory function returns valid transcender
console.log('--- Creation ---')
const tr1 = createTranscender()
assert(typeof tr1.analyze === 'function', 'factory returns transcender with analyze()')
assert(typeof tr1.generateSpec === 'function', 'factory returns transcender with generateSpec()')
assert(typeof tr1.on === 'function', 'factory returns transcender with on()')
tr1.destroy()

// 2. Initial status is clean
const tr2 = createTranscender()
const s2 = tr2.status()
assert(s2.knownPrimitives === 0, 'initial status: zero known primitives')
assert(s2.analysesPerformed === 0, 'initial status: zero analyses')
assert(s2.specsGenerated === 0, 'initial status: zero specs')
tr2.destroy()

// 3. Add known primitive
console.log('\n--- Primitive management ---')
const tr3 = createTranscender()
tr3.addPrimitive(makeKnownPrimitive('pipe', 1, ['flow', 'process']))
assert(tr3.status().knownPrimitives === 1, 'primitive added')
tr3.destroy()

// 4. Duplicate primitive throws
const tr4 = createTranscender()
tr4.addPrimitive(makeKnownPrimitive('pipe', 1, ['flow']))
assertThrows(
  () => tr4.addPrimitive(makeKnownPrimitive('pipe', 1, ['flow'])),
  'duplicate primitive throws',
)
tr4.destroy()

// 5. Empty primitive name throws
const tr5 = createTranscender()
assertThrows(
  () => tr5.addPrimitive({ name: '', level: 0, description: 'bad', tags: [] }),
  'empty primitive name throws',
)
tr5.destroy()

// 6. Remove primitive
const tr6 = createTranscender()
tr6.addPrimitive(makeKnownPrimitive('pipe', 1, ['flow']))
assert(tr6.removePrimitive('pipe') === true, 'remove existing primitive returns true')
assert(tr6.removePrimitive('pipe') === false, 'remove missing primitive returns false')
assert(tr6.status().knownPrimitives === 0, 'primitive count is 0 after removal')
tr6.destroy()

// 7. Analyze a domain spec extracts concepts
console.log('\n--- Domain analysis ---')
const tr7 = createTranscender()
const analysis7 = tr7.analyze(kitchenSpec)
assert(analysis7.domain === 'restaurant-kitchen', 'analysis domain name correct')
assert(analysis7.concepts.length > 0, 'concepts extracted from kitchen spec')
const hasIngredient = analysis7.concepts.some(c => c.name === 'ingredient')
assert(hasIngredient, 'ingredient concept extracted')
tr7.destroy()

// 8. Analysis extracts relationships
const tr8 = createTranscender()
const analysis8 = tr8.analyze(kitchenSpec)
assert(analysis8.relationships.length > 0, 'relationships inferred from kitchen spec')
const hasTransforms = analysis8.relationships.some(r => r.type === 'transforms')
assert(hasTransforms, 'transforms relationships inferred')
tr8.destroy()

// 9. Empty domain name throws
const tr9 = createTranscender()
assertThrows(
  () => tr9.analyze({ name: '', description: 'bad', keywords: [] }),
  'empty domain name throws',
)
tr9.destroy()

// 10. Concepts have correct categories
const tr10 = createTranscender()
const analysis10 = tr10.analyze(kitchenSpec)
const cookConcept = analysis10.concepts.find(c => c.name === 'cook')
assert(cookConcept !== undefined && cookConcept.category === 'process', 'cook categorised as process')
const timingConcept = analysis10.concepts.find(c => c.name === 'timing')
assert(timingConcept !== undefined && timingConcept.category === 'constraint', 'timing categorised as constraint')
tr10.destroy()

// 11. Decompose into hierarchy layers
console.log('\n--- Hierarchical decomposition ---')
const tr11 = createTranscender()
const analysis11 = tr11.analyze(kitchenSpec)
const decomp11 = tr11.decompose(analysis11)
assert(decomp11.domain === 'restaurant-kitchen', 'decomposition domain correct')
assert(decomp11.layers.length === 5, 'decomposition has 5 hierarchy layers')
assert(decomp11.layers[0].name === 'axioms', 'first layer is axioms')
assert(decomp11.layers[4].name === 'intelligence', 'last layer is intelligence')
tr11.destroy()

// 12. Decomposition assigns concepts to layers
const tr12 = createTranscender()
const analysis12 = tr12.analyze(kitchenSpec)
const decomp12 = tr12.decompose(analysis12)
const allLayerConcepts = decomp12.layers.flatMap(l => l.concepts)
assert(allLayerConcepts.length === decomp12.totalConcepts, 'all concepts assigned to layers')
assert(decomp12.totalConcepts > 0, 'total concepts count is positive')
tr12.destroy()

// 13. Map to known primitives
console.log('\n--- Primitive mapping ---')
const tr13 = createTranscender({ mappingConfidenceThreshold: 0.01 })
tr13.addPrimitive(makeKnownPrimitive('pipe', 1, ['flow', 'process', 'cook'], 'Sequential processing pipeline'))
tr13.addPrimitive(makeKnownPrimitive('validator', 2, ['quality', 'check'], 'Validation engine'))
const analysis13 = tr13.analyze(kitchenSpec)
const mappings13 = tr13.mapToPrimitives(analysis13)
assert(mappings13.length > 0, 'primitive mappings found')
const hasPipeMapping = mappings13.some(m => m.primitiveName === 'pipe')
assert(hasPipeMapping, 'cook concept maps to pipe primitive')
tr13.destroy()

// 14. Mappings have confidence scores
const tr14 = createTranscender({ mappingConfidenceThreshold: 0.01 })
tr14.addPrimitive(makeKnownPrimitive('pipe', 1, ['flow', 'process', 'cook'], 'Process flow'))
const analysis14 = tr14.analyze(kitchenSpec)
const mappings14 = tr14.mapToPrimitives(analysis14)
const allConfValid = mappings14.every(m => m.confidence > 0 && m.confidence <= 1)
assert(allConfValid, 'all mapping confidences are valid')
tr14.destroy()

// 15. Generate full spec
console.log('\n--- Spec generation ---')
const tr15 = createTranscender({ mappingConfidenceThreshold: 0.01 })
tr15.addPrimitive(makeKnownPrimitive('pipe', 1, ['flow', 'process', 'cook'], 'Process flow'))
const specOut15 = tr15.generateSpec(kitchenSpec)
assert(specOut15.domain === 'restaurant-kitchen', 'spec output domain correct')
assert(specOut15.analysis.concepts.length > 0, 'spec output contains analysis')
assert(specOut15.decomposition.layers.length === 5, 'spec output contains decomposition')
assert(specOut15.spec.length > 0, 'spec output contains spec items')
assert(typeof specOut15.timestamp === 'number', 'spec output has timestamp')
tr15.destroy()

// 16. Spec contains primitives, compositions, and constraints
const tr16 = createTranscender()
const specOut16 = tr16.generateSpec(kitchenSpec)
const hasPrimItem = specOut16.spec.some(s => s.kind === 'primitive')
const hasCompItem = specOut16.spec.some(s => s.kind === 'composition')
const hasConstItem = specOut16.spec.some(s => s.kind === 'constraint')
assert(hasPrimItem, 'spec contains primitive items')
assert(hasCompItem, 'spec contains composition items')
assert(hasConstItem, 'spec contains constraint items')
tr16.destroy()

// 17. Event: analysis:complete
console.log('\n--- Events ---')
const tr17 = createTranscender()
let analysisEventCount = 0
tr17.on('analysis:complete', () => { analysisEventCount++ })
tr17.analyze(kitchenSpec)
assert(analysisEventCount === 1, 'analysis:complete event emitted')
tr17.destroy()

// 18. Event: spec:generated
const tr18 = createTranscender()
let specEventCount = 0
tr18.on('spec:generated', () => { specEventCount++ })
tr18.generateSpec(kitchenSpec)
assert(specEventCount === 1, 'spec:generated event emitted')
tr18.destroy()

// 19. Unsubscribe works
const tr19 = createTranscender()
let evtCount = 0
const unsub = tr19.on('analysis:complete', () => { evtCount++ })
tr19.analyze(kitchenSpec)
assert(evtCount === 1, 'event received before unsubscribe')
unsub()
tr19.analyze(musicSpec)
assert(evtCount === 1, 'no event after unsubscribe')
tr19.destroy()

// 20. Destroy clears all state
console.log('\n--- Lifecycle ---')
const tr20 = createTranscender()
tr20.addPrimitive(makeKnownPrimitive('pipe', 1, ['flow']))
tr20.generateSpec(kitchenSpec)
tr20.destroy()
const s20 = tr20.status()
assert(s20.knownPrimitives === 0, 'destroy clears known primitives')
assert(s20.analysesPerformed === 0, 'destroy clears analyses')
assert(s20.specsGenerated === 0, 'destroy clears specs')

// ---- Summary --------------------------------------------------------------

console.log(`\n${'='.repeat(50)}`)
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

console.log(`transcender tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
