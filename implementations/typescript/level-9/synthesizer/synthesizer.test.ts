/**
 * Tests for synthesizer --- Level 9 Primitive
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx synthesizer.test.ts
 */

import {
  createSynthesizer,
  type Synthesizer,
  type Domain,
  type DomainPrimitive,
  type DomainRelationship,
  type Isomorphism,
  type SynthesisGap,
  type HybridAbstraction,
  type SynthesisSnapshot,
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

const makePrimitive = (name: string, properties: readonly string[]): DomainPrimitive => ({
  name,
  description: `Primitive ${name}`,
  properties,
})

const makeRelationship = (
  from: string,
  to: string,
  type: DomainRelationship['type'] = 'composes',
): DomainRelationship => ({
  from,
  to,
  type,
  strength: 0.8,
})

const makeDomain = (
  id: string,
  primitives: readonly DomainPrimitive[],
  relationships: readonly DomainRelationship[] = [],
): Domain => ({
  id,
  name: `Domain ${id}`,
  primitives,
  relationships,
})

// Two domains with structural overlap
const musicDomain = makeDomain('music', [
  makePrimitive('note', ['pitch', 'duration', 'volume']),
  makePrimitive('chord', ['notes', 'harmony', 'duration']),
  makePrimitive('melody', ['sequence', 'tempo', 'key']),
  makePrimitive('rhythm', ['pattern', 'tempo', 'beat']),
], [
  makeRelationship('note', 'chord', 'composes'),
  makeRelationship('chord', 'melody', 'composes'),
  makeRelationship('rhythm', 'melody', 'transforms'),
])

const cookingDomain = makeDomain('cooking', [
  makePrimitive('ingredient', ['flavor', 'texture', 'volume']),
  makePrimitive('mixture', ['ingredients', 'flavor', 'texture']),
  makePrimitive('recipe', ['sequence', 'timing', 'portions']),
  makePrimitive('technique', ['pattern', 'timing', 'method']),
], [
  makeRelationship('ingredient', 'mixture', 'composes'),
  makeRelationship('mixture', 'recipe', 'composes'),
  makeRelationship('technique', 'recipe', 'transforms'),
])

// A third domain with no overlap
const mathDomain = makeDomain('math', [
  makePrimitive('axiom', ['truth', 'irreducible']),
  makePrimitive('theorem', ['proof', 'deduction']),
], [
  makeRelationship('axiom', 'theorem', 'produces'),
])

// ---- Tests ----------------------------------------------------------------

console.log('synthesizer --- Level 9 Primitive Tests\n')

// 1. Factory function returns valid synthesizer
console.log('--- Creation ---')
const syn1 = createSynthesizer()
assert(typeof syn1.synthesize === 'function', 'factory returns synthesizer with synthesize()')
assert(typeof syn1.on === 'function', 'factory returns synthesizer with on()')
syn1.destroy()

// 2. Initial status is clean
const syn2 = createSynthesizer()
const s2 = syn2.status()
assert(s2.domains === 0, 'initial status: zero domains')
assert(s2.totalIsomorphisms === 0, 'initial status: zero isomorphisms')
assert(s2.totalGaps === 0, 'initial status: zero gaps')
assert(s2.totalAbstractions === 0, 'initial status: zero abstractions')
syn2.destroy()

// 3. Add domain
console.log('\n--- Domain management ---')
const syn3 = createSynthesizer()
syn3.addDomain(musicDomain)
assert(syn3.status().domains === 1, 'domain added')
syn3.destroy()

// 4. Duplicate domain throws
const syn4 = createSynthesizer()
syn4.addDomain(musicDomain)
assertThrows(() => syn4.addDomain(musicDomain), 'duplicate domain throws')
syn4.destroy()

// 5. Empty domain id throws
const syn5 = createSynthesizer()
assertThrows(
  () => syn5.addDomain({ id: '', name: 'bad', primitives: [], relationships: [] }),
  'empty domain id throws',
)
syn5.destroy()

// 6. Remove domain
const syn6 = createSynthesizer()
syn6.addDomain(musicDomain)
assert(syn6.removeDomain('music') === true, 'remove existing domain returns true')
assert(syn6.removeDomain('music') === false, 'remove missing domain returns false')
assert(syn6.status().domains === 0, 'domain count is 0 after removal')
syn6.destroy()

// 7. Find isomorphisms between structurally similar domains
console.log('\n--- Isomorphism detection ---')
const syn7 = createSynthesizer({ similarityThreshold: 0.1 })
syn7.addDomain(musicDomain)
syn7.addDomain(cookingDomain)
const isos7 = syn7.findIsomorphisms()
assert(isos7.length > 0, 'isomorphisms found between music and cooking')
assert(isos7[0].domainA === 'music' || isos7[0].domainB === 'music', 'isomorphism references music domain')
syn7.destroy()

// 8. Isomorphism mappings contain shared properties
const syn8 = createSynthesizer({ similarityThreshold: 0.1 })
syn8.addDomain(musicDomain)
syn8.addDomain(cookingDomain)
const isos8 = syn8.findIsomorphisms()
const hasMapping = isos8.some(iso => iso.mappings.length > 0)
assert(hasMapping, 'isomorphisms contain at least one mapping')
const volumeMapping = isos8.flatMap(iso => iso.mappings).find(
  m => m.sharedProperties.includes('volume'),
)
assert(volumeMapping !== undefined, 'note-ingredient mapping shares "volume" property')
syn8.destroy()

// 9. No isomorphisms for completely different domains
const syn9 = createSynthesizer({ similarityThreshold: 0.5 })
syn9.addDomain(musicDomain)
syn9.addDomain(mathDomain)
const isos9 = syn9.findIsomorphisms()
assert(isos9.length === 0, 'no isomorphisms between unrelated domains at high threshold')
syn9.destroy()

// 10. Gap identification
console.log('\n--- Gap identification ---')
const syn10 = createSynthesizer({ similarityThreshold: 0.5 })
syn10.addDomain(musicDomain)
syn10.addDomain(mathDomain)
const gaps10 = syn10.identifyGaps()
assert(gaps10.length > 0, 'gaps identified between music and math')
const musicGap = gaps10.find(g => g.sourceDomain === 'music' && g.targetDomain === 'math')
assert(musicGap !== undefined, 'gap found: music concept missing in math domain')
syn10.destroy()

// 11. Generate abstractions -- fusion type
console.log('\n--- Abstraction generation ---')
const syn11 = createSynthesizer({ similarityThreshold: 0.1, noveltyThreshold: 0.1 })
syn11.addDomain(musicDomain)
syn11.addDomain(cookingDomain)
syn11.findIsomorphisms()
syn11.identifyGaps()
const abs11 = syn11.generateAbstractions()
assert(abs11.length > 0, 'abstractions generated')
const hasFusion = abs11.some(a => a.kind === 'fusion')
const hasTranspose = abs11.some(a => a.kind === 'transpose')
assert(hasFusion || hasTranspose, 'fusion or transpose abstractions present')
syn11.destroy()

// 12. Abstractions have valid scores
const syn12 = createSynthesizer({ similarityThreshold: 0.1, noveltyThreshold: 0.1 })
syn12.addDomain(musicDomain)
syn12.addDomain(cookingDomain)
syn12.findIsomorphisms()
syn12.identifyGaps()
const abs12 = syn12.generateAbstractions()
const allValidScores = abs12.every(a => {
  const scores = a.kind === 'fusion'
    ? [a.novelty, a.utility, a.feasibility]
    : a.kind === 'bridge'
    ? [a.novelty, a.utility, a.feasibility]
    : [a.novelty, a.utility, a.feasibility]
  return scores.every(s => s >= 0 && s <= 1)
})
assert(allValidScores, 'all abstraction scores are between 0 and 1')
syn12.destroy()

// 13. Full synthesis pipeline
console.log('\n--- Full synthesis ---')
const syn13 = createSynthesizer({ similarityThreshold: 0.1, noveltyThreshold: 0.1 })
syn13.addDomain(musicDomain)
syn13.addDomain(cookingDomain)
const snap13 = syn13.synthesize()
assert(snap13.domainsAnalyzed === 2, 'synthesis snapshot has correct domain count')
assert(snap13.isomorphisms.length > 0, 'synthesis snapshot contains isomorphisms')
assert(snap13.abstractions.length > 0, 'synthesis snapshot contains abstractions')
assert(typeof snap13.timestamp === 'number', 'snapshot has a timestamp')
syn13.destroy()

// 14. Snapshots are retained
const syn14 = createSynthesizer({ maxSnapshots: 2, similarityThreshold: 0.1 })
syn14.addDomain(musicDomain)
syn14.addDomain(cookingDomain)
syn14.synthesize()
syn14.synthesize()
syn14.synthesize()
assert(syn14.snapshots().length === 2, 'snapshots capped at maxSnapshots')
syn14.destroy()

// 15. Event: isomorphism:found
console.log('\n--- Events ---')
const syn15 = createSynthesizer({ similarityThreshold: 0.1 })
const foundIsos: Isomorphism[] = []
syn15.on('isomorphism:found', ({ isomorphism }) => { foundIsos.push(isomorphism) })
syn15.addDomain(musicDomain)
syn15.addDomain(cookingDomain)
syn15.findIsomorphisms()
assert(foundIsos.length > 0, 'isomorphism:found event emitted')
syn15.destroy()

// 16. Event: gap:identified
const syn16 = createSynthesizer({ similarityThreshold: 0.5 })
const foundGaps: SynthesisGap[] = []
syn16.on('gap:identified', ({ gap }) => { foundGaps.push(gap) })
syn16.addDomain(musicDomain)
syn16.addDomain(mathDomain)
syn16.identifyGaps()
assert(foundGaps.length > 0, 'gap:identified event emitted')
syn16.destroy()

// 17. Event: synthesis:complete
const syn17 = createSynthesizer({ similarityThreshold: 0.1 })
let synthCompleteCount = 0
syn17.on('synthesis:complete', () => { synthCompleteCount++ })
syn17.addDomain(musicDomain)
syn17.addDomain(cookingDomain)
syn17.synthesize()
assert(synthCompleteCount === 1, 'synthesis:complete event emitted')
syn17.destroy()

// 18. Unsubscribe works
const syn18 = createSynthesizer({ similarityThreshold: 0.1 })
let eventCount = 0
const unsub = syn18.on('synthesis:complete', () => { eventCount++ })
syn18.addDomain(musicDomain)
syn18.addDomain(cookingDomain)
syn18.synthesize()
assert(eventCount === 1, 'event received before unsubscribe')
unsub()
syn18.synthesize()
assert(eventCount === 1, 'no event after unsubscribe')
syn18.destroy()

// 19. Destroy clears all state
console.log('\n--- Lifecycle ---')
const syn19 = createSynthesizer({ similarityThreshold: 0.1 })
syn19.addDomain(musicDomain)
syn19.addDomain(cookingDomain)
syn19.synthesize()
syn19.destroy()
const s19 = syn19.status()
assert(s19.domains === 0, 'destroy clears domains')
assert(s19.snapshots === 0, 'destroy clears snapshots')
assert(s19.totalIsomorphisms === 0, 'destroy clears isomorphisms')

// 20. Three-domain synthesis
const syn20 = createSynthesizer({ similarityThreshold: 0.1, noveltyThreshold: 0.1 })
syn20.addDomain(musicDomain)
syn20.addDomain(cookingDomain)
syn20.addDomain(mathDomain)
const snap20 = syn20.synthesize()
assert(snap20.domainsAnalyzed === 3, 'three-domain synthesis analyses all domains')
assert(snap20.isomorphisms.length >= 1, 'three-domain synthesis finds isomorphisms')
assert(snap20.gaps.length > 0, 'three-domain synthesis finds gaps')
syn20.destroy()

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
