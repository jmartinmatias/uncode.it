/**
 * Tests for philosopher --- Level 9 Primitive
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx philosopher.test.ts
 */

import {
  createPhilosopher,
  type Philosopher,
  type SystemDescription,
  type SystemPrimitive,
  type SystemRule,
  type SystemDependency,
  type HierarchyLevel,
  type Question,
  type Simulation,
  type RemovalSimulation,
  type MergeSimulation,
  type RestructureSimulation,
  type PhilosophyProposal,
} from './philosopher'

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

const sampleSystem: SystemDescription = {
  name: 'uncode-core',
  primitives: [
    { name: 'identity', level: 0, description: 'Returns input', composesFrom: [], tags: ['core'] },
    { name: 'compose', level: 0, description: 'Function composition', composesFrom: [], tags: ['core'] },
    { name: 'pipe', level: 1, description: 'Sequential pipe', composesFrom: ['identity', 'compose'], tags: ['flow'] },
    { name: 'guard', level: 1, description: 'Conditional execution', composesFrom: ['identity', 'compose'], tags: ['control'] },
    { name: 'retry', level: 1, description: 'Retry with backoff', composesFrom: ['identity', 'compose'], tags: ['resilience'] },
    { name: 'cache', level: 2, description: 'Caching layer', composesFrom: ['pipe', 'guard'], tags: ['performance'] },
    { name: 'store', level: 2, description: 'State store', composesFrom: ['pipe'], tags: ['state'] },
    { name: 'pipeline', level: 3, description: 'Data pipeline', composesFrom: ['pipe', 'cache', 'retry'], tags: ['data'] },
    { name: 'orphan', level: 2, description: 'Unused primitive', composesFrom: [], tags: ['misc'] },
  ],
  rules: [
    { id: 'r1', name: 'level-order', description: 'Higher levels compose from lower levels only', appliesTo: ['pipe', 'guard', 'cache'] },
    { id: 'r2', name: 'single-responsibility', description: 'Each primitive has one purpose', appliesTo: ['identity', 'compose'] },
  ],
  dependencies: [
    { from: 'pipe', to: 'identity', type: 'composition' },
    { from: 'pipe', to: 'compose', type: 'composition' },
    { from: 'guard', to: 'identity', type: 'composition' },
    { from: 'guard', to: 'compose', type: 'composition' },
    { from: 'retry', to: 'identity', type: 'composition' },
    { from: 'retry', to: 'compose', type: 'composition' },
    { from: 'cache', to: 'pipe', type: 'composition' },
    { from: 'cache', to: 'guard', type: 'composition' },
    { from: 'store', to: 'pipe', type: 'composition' },
    { from: 'pipeline', to: 'pipe', type: 'composition' },
    { from: 'pipeline', to: 'cache', type: 'composition' },
    { from: 'pipeline', to: 'retry', type: 'composition' },
  ],
  hierarchy: [
    { level: 0, name: 'Axioms', primitiveCount: 2 },
    { level: 1, name: 'Molecules', primitiveCount: 3 },
    { level: 2, name: 'Organisms', primitiveCount: 3 },
    { level: 3, name: 'Systems', primitiveCount: 1 },
  ],
}

// ---- Tests ----------------------------------------------------------------

console.log('philosopher --- Level 9 Primitive Tests\n')

// 1. Factory function returns valid philosopher
console.log('--- Creation ---')
const phil1 = createPhilosopher()
assert(typeof phil1.loadSystem === 'function', 'factory returns philosopher with loadSystem()')
assert(typeof phil1.generateQuestions === 'function', 'factory returns philosopher with generateQuestions()')
phil1.destroy()

// 2. Initial status is clean
const phil2 = createPhilosopher()
const s2 = phil2.status()
assert(s2.loaded === false, 'initial status: not loaded')
assert(s2.systemName === '', 'initial status: empty system name')
assert(s2.questionsGenerated === 0, 'initial status: zero questions')
phil2.destroy()

// 3. Load system
console.log('\n--- System loading ---')
const phil3 = createPhilosopher()
phil3.loadSystem(sampleSystem)
const s3 = phil3.status()
assert(s3.loaded === true, 'system loaded')
assert(s3.systemName === 'uncode-core', 'system name stored')
assert(s3.primitives === 9, 'primitive count correct')
phil3.destroy()

// 4. Empty system name throws
const phil4 = createPhilosopher()
assertThrows(
  () => phil4.loadSystem({ ...sampleSystem, name: '' }),
  'empty system name throws',
)
phil4.destroy()

// 5. Operations before loading throw
const phil5 = createPhilosopher()
assertThrows(() => phil5.generateQuestions(), 'generateQuestions without load throws')
assertThrows(() => phil5.simulateRemoval('identity'), 'simulateRemoval without load throws')
phil5.destroy()

// 6. Generate questions produces various types
console.log('\n--- Question generation ---')
const phil6 = createPhilosopher()
phil6.loadSystem(sampleSystem)
const q6 = phil6.generateQuestions()
assert(q6.length > 0, 'questions generated')
const hasExistence = q6.some(q => q.kind === 'existence')
const hasStructure = q6.some(q => q.kind === 'structure')
const hasNecessity = q6.some(q => q.kind === 'necessity')
assert(hasExistence, 'existence questions generated')
assert(hasStructure, 'structure questions generated')
assert(hasNecessity, 'necessity questions generated')
phil6.destroy()

// 7. Questions have depth levels
const phil7 = createPhilosopher()
phil7.loadSystem(sampleSystem)
const q7 = phil7.generateQuestions()
const hasFoundational = q7.some(q => q.depth === 'foundational')
const hasDeep = q7.some(q => q.depth === 'deep')
assert(hasFoundational, 'foundational depth questions for L0 primitives')
assert(hasDeep, 'deep depth questions present')
phil7.destroy()

// 8. Simulate removal -- basic
console.log('\n--- Removal simulation ---')
const phil8 = createPhilosopher()
phil8.loadSystem(sampleSystem)
const rem8 = phil8.simulateRemoval('identity')
assert(rem8.kind === 'removal', 'removal simulation kind is correct')
assert(rem8.target === 'identity', 'removal target is correct')
assert(rem8.affectedPrimitives.length > 0, 'removing identity affects other primitives')
assert(rem8.cascadeDepth >= 1, 'cascade depth is at least 1')
phil8.destroy()

// 9. Simulate removal -- high cascade triggers critical severity
const phil9 = createPhilosopher({ criticalCascadeDepth: 2 })
phil9.loadSystem(sampleSystem)
const rem9 = phil9.simulateRemoval('compose')
assert(rem9.severity === 'critical' || rem9.severity === 'high', 'removing foundational primitive is high/critical severity')
phil9.destroy()

// 10. Simulate removal -- nonexistent primitive throws
const phil10 = createPhilosopher()
phil10.loadSystem(sampleSystem)
assertThrows(() => phil10.simulateRemoval('nonexistent'), 'removal of nonexistent primitive throws')
phil10.destroy()

// 11. Simulate merge
console.log('\n--- Merge simulation ---')
const phil11 = createPhilosopher()
phil11.loadSystem(sampleSystem)
const merge11 = phil11.simulateMerge('pipe', 'guard')
assert(merge11.kind === 'merge', 'merge simulation kind is correct')
assert(merge11.targets[0] === 'pipe' && merge11.targets[1] === 'guard', 'merge targets correct')
assert(merge11.mergedName === 'pipe-guard', 'merged name is correct')
assert(typeof merge11.complexity === 'string', 'complexity level assigned')
phil11.destroy()

// 12. Simulate merge -- nonexistent throws
const phil12 = createPhilosopher()
phil12.loadSystem(sampleSystem)
assertThrows(() => phil12.simulateMerge('pipe', 'nonexistent'), 'merge with nonexistent throws')
phil12.destroy()

// 13. Simulate restructure
console.log('\n--- Restructure simulation ---')
const phil13 = createPhilosopher()
phil13.loadSystem(sampleSystem)
const rest13 = phil13.simulateRestructure('pipe', 3)
assert(rest13.kind === 'restructure', 'restructure simulation kind is correct')
assert(rest13.target === 'pipe', 'restructure target is correct')
assert(rest13.fromLevel === 1, 'from level is correct')
assert(rest13.toLevel === 3, 'to level is correct')
phil13.destroy()

// 14. Restructure finds broken rules
const phil14 = createPhilosopher()
phil14.loadSystem(sampleSystem)
const rest14 = phil14.simulateRestructure('pipe', 5)
assert(rest14.brokenRules.length > 0, 'restructure finds rules that reference the target')
assert(rest14.brokenRules.includes('r1'), 'rule r1 is broken by restructuring pipe')
phil14.destroy()

// 15. Generate proposals
console.log('\n--- Proposal generation ---')
const phil15 = createPhilosopher()
phil15.loadSystem(sampleSystem)
phil15.generateQuestions()
const props15 = phil15.generateProposals()
assert(props15.length > 0, 'proposals generated')
const hasRemovalProposal = props15.some(p => p.simulation.kind === 'removal')
assert(hasRemovalProposal, 'removal proposal generated for orphan primitive')
phil15.destroy()

// 16. Proposals have impact scores
const phil16 = createPhilosopher()
phil16.loadSystem(sampleSystem)
phil16.generateQuestions()
const props16 = phil16.generateProposals()
const allScoresValid = props16.every(
  p => p.impactScore >= 0 && p.impactScore <= 1 &&
       p.riskScore >= 0 && p.riskScore <= 1 &&
       p.benefitScore >= 0 && p.benefitScore <= 1,
)
assert(allScoresValid, 'all proposal scores are between 0 and 1')
phil16.destroy()

// 17. Event: simulation:complete
console.log('\n--- Events ---')
const phil17 = createPhilosopher()
const simEvents: Simulation[] = []
phil17.on('simulation:complete', ({ simulation }) => { simEvents.push(simulation) })
phil17.loadSystem(sampleSystem)
phil17.simulateRemoval('identity')
assert(simEvents.length === 1, 'simulation:complete event emitted on removal')
phil17.simulateMerge('pipe', 'guard')
assert(simEvents.length === 2, 'simulation:complete event emitted on merge')
phil17.destroy()

// 18. Event: question:generated
const phil18 = createPhilosopher()
let questionEventCount = 0
phil18.on('question:generated', () => { questionEventCount++ })
phil18.loadSystem(sampleSystem)
const q18 = phil18.generateQuestions()
assert(questionEventCount === q18.length, 'question:generated event emitted for each question')
phil18.destroy()

// 19. Unsubscribe works
const phil19 = createPhilosopher()
let evtCount = 0
const unsub = phil19.on('simulation:complete', () => { evtCount++ })
phil19.loadSystem(sampleSystem)
phil19.simulateRemoval('identity')
assert(evtCount === 1, 'event received before unsubscribe')
unsub()
phil19.simulateRemoval('compose')
assert(evtCount === 1, 'no event after unsubscribe')
phil19.destroy()

// 20. Destroy clears all state
console.log('\n--- Lifecycle ---')
const phil20 = createPhilosopher()
phil20.loadSystem(sampleSystem)
phil20.generateQuestions()
phil20.simulateRemoval('identity')
phil20.destroy()
const s20 = phil20.status()
assert(s20.loaded === false, 'destroy clears loaded state')
assert(s20.questionsGenerated === 0, 'destroy clears questions')
assert(s20.simulationsRun === 0, 'destroy clears simulations')

// ---- Summary --------------------------------------------------------------

console.log(`\n${'='.repeat(50)}`)
// Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
// twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
// when one unsubscribe was called twice. Two subscriptions with one removed (twice) hear what one hears.
{
  const heard = (twice: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createPhilosopher(); const E = 'simulation:complete'
    const u = o.on(E, f); if (twice) { o.on(E, f); u(); u() }
    o.loadSystem(sampleSystem); o.simulateRemoval('identity'); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'one unsubscribe called twice leaves the other subscription')
}

// Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
// With a throwing listener first, the call does not throw and the next listener hears what it hears alone.
{
  const heard = (bad: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = createPhilosopher(); const E = 'simulation:complete'
    if (bad) o.on(E, () => { throw new Error("listener fault") }); o.on(E, f)
    try {
    o.loadSystem(sampleSystem); o.simulateRemoval('identity') } catch { return -1 }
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
    const o = createPhilosopher(); const E = 'simulation:complete'
    if (selfFirst) { const u = o.on(E, () => { u() }) }; o.on(E, f)
    o.loadSystem(sampleSystem); o.simulateRemoval('identity'); o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that unsubscribes itself does not make the next one skipped')
}

console.log(`philosopher tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
