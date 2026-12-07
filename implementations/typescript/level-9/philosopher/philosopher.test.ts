/**
 * Tests for philosopher --- Level 9 Primitive
 *
 * Rewritten 8 Dec 2026 with the module: the 48 checks before were of the design before (two
 * dependency graphs, questions and proposals that pile up, proposals the philosopher made up
 * itself). These follow the rules proved in Lean on a model (Level9.lean, philosopher_*) and the
 * Python and Go tests. A check whose comment says "until 8 Dec 2026" fails on the code before.
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx philosopher.test.ts
 */

import {
  createPhilosopher,
  cascadeLayers,
  candidateQuestions,
  impactLevel,
  recommend,
  worstImpact,
  type Change,
  type ImpactLevel,
  type Philosopher,
  type PhilosopherConfig,
  type Simulation,
  type SystemDescription,
  type SystemPrimitive,
  type SystemRule,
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

const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b)

// ---- Helpers --------------------------------------------------------------

const P = (name: string, level = 0, dependsOn: string[] = [], essential = false): SystemPrimitive =>
  ({ name, level, dependsOn, essential })
const R = (name: string, ...appliesTo: string[]): SystemRule => ({ name, appliesTo })
const sys = (primitives: SystemPrimitive[], rules: SystemRule[] = []): SystemDescription =>
  ({ name: 's', primitives, rules })
const phil = (primitives: SystemPrimitive[], rules: SystemRule[] = [], config: PhilosopherConfig = {}): Philosopher => {
  const ph = createPhilosopher(config)
  ph.loadSystem(sys(primitives, rules))
  return ph
}

const sample = (): SystemPrimitive[] => [
  P('identity', 0, [], true),
  P('compose', 0),
  P('pipe', 1, ['identity', 'compose']),
  P('map', 1, ['identity', 'compose']),
  P('filter', 1, ['identity']),
  P('router', 2, ['pipe']),
  P('pipeline', 2, ['map']),
  P('orphan', 3),
]
const sampleRules = [R('no-orphans', 'orphan'), R('valid-deps', 'ghost')]
const sampleSystem = sys(sample(), sampleRules)
const chain = (n: number): SystemPrimitive[] =>
  Array.from({ length: n }, (_, i) => P(`n${i}`, i, i ? [`n${i - 1}`] : []))

// ---- Tests ----------------------------------------------------------------

console.log('philosopher --- Level 9 Primitive Tests\n')

console.log('--- Loading ---')
{
  const ph = createPhilosopher()
  const s = ph.status()
  assert(!s.loaded && s.systemName === '' && s.primitives === 0 && s.questions === 0 && s.simulations === 0 && s.proposals === 0, 'initial status is empty')
  const seen: unknown[] = []
  ph.on('system:loaded', e => seen.push(e))
  ph.loadSystem(sampleSystem)
  const t = ph.status()
  assert(t.loaded && t.systemName === 's' && t.primitives === 8 && t.rules === 2, 'load counts the primitives and the rules')
  assert(same(seen, [{ name: 's', primitives: 8, rules: 2 }]), 'system:loaded is emitted')
}
{
  const ph = createPhilosopher()
  assertThrows(() => ph.generateQuestions(), 'generateQuestions without a system throws')
  assertThrows(() => ph.simulateRemoval('a'), 'simulateRemoval without a system throws')
  assertThrows(() => ph.simulateMerge('a', 'b'), 'simulateMerge without a system throws')
  assertThrows(() => ph.simulateRestructure('a', 1), 'simulateRestructure without a system throws')
  assertThrows(() => ph.propose('t', [{ kind: 'removal', target: 'a' }]), 'propose without a system throws')
}
{
  const ph = createPhilosopher()
  assertThrows(() => ph.loadSystem({ ...sampleSystem, name: '' }), 'empty system name throws')
  // until 8 Dec 2026 a name of spaces was a name, and two primitives of one name were both loaded
  assertThrows(() => ph.loadSystem({ ...sampleSystem, name: '   ' }), 'blank system name throws')
  assertThrows(() => ph.loadSystem(null as unknown as SystemDescription), 'no system throws')
  assertThrows(() => ph.loadSystem(sys([P('')])), 'empty primitive name throws')
  assert(!ph.status().loaded, 'a refused load loads nothing')
  ph.loadSystem(sys([P('a')]))
  assertThrows(() => ph.loadSystem({ name: 'other', primitives: [P('a', 0), P('a', 3, ['zz'])] }), 'two primitives of one name are refused')
  assert(ph.status().systemName === 's', 'after a refused load the system before is still the one loaded')
  for (const level of [-1, 1.5, NaN, Infinity, '2', null]) {
    assertThrows(() => ph.loadSystem(sys([P('a', level as number)])), `level ${String(level)} is refused`)
  }
}
{
  const ph = phil([P('a'), P('b', 1, ['a'])])
  ph.loadSystem(sys([P('c')]))
  assertThrows(() => ph.simulateRemoval('a'), 'a reload replaces the system')
  assert(ph.simulateRemoval('c').affected.length === 0, 'the new system is the one looked at')
}
{
  // until 8 Dec 2026 the philosopher kept the caller's own object: emptying an array changed its answers
  const deps = ['a']
  const mine = { name: 's', primitives: [P('a'), { name: 'b', level: 1, dependsOn: deps }], rules: [] }
  const ph = createPhilosopher()
  ph.loadSystem(mine)
  deps.length = 0
  mine.primitives.pop()
  assert(same(ph.simulateRemoval('a').affected, ['b']) && ph.status().primitives === 2, 'the philosopher keeps its own copy of the system')
}

console.log('\n--- Removal ---')
{
  const ph = phil(sample())
  const sim = ph.simulateRemoval('identity')
  assert(sim.kind === 'removal' && sim.target === 'identity', 'removal kind and target')
  assert(same(sim.affected, ['pipe', 'map', 'filter', 'router', 'pipeline']), 'removal follows the dependents, nearest first')
  assert(sim.cascadeDepth === 2 && sim.brokenDependencies === 3, 'cascade depth and direct dependents')
  assert(sim.impact === 'critical', '5 of 8 is critical')
  const leaf = ph.simulateRemoval('orphan')
  assert(leaf.affected.length === 0 && leaf.cascadeDepth === 0 && leaf.brokenDependencies === 0 && leaf.impact === 'none', 'a leaf removal affects nothing')
  assertThrows(() => ph.simulateRemoval('ghost'), 'removal of an unknown primitive throws')
  assert(ph.simulations().length === 2, 'a refused simulation is not kept')
}
{
  // until 8 Dec 2026 a removal had no depth limit: a chain of 30 gave a cascade 29 deep
  assert(same(phil(chain(30)).simulateRemoval('n0').affected, ['n1', 'n2', 'n3', 'n4', 'n5']), 'the cascade stops at the depth (default 5)')
  const two = phil(chain(9), [], { maxSimulationDepth: 2 }).simulateRemoval('n0')
  assert(same(two.affected, ['n1', 'n2']) && two.cascadeDepth === 2, 'maxSimulationDepth is respected')
  assert(phil(chain(9), [], { maxSimulationDepth: 50 }).simulateRemoval('n0').cascadeDepth === 8, 'a cascade ends when nothing more rests on it')
  for (const bad of [0, -3, 2.5, NaN, '4' as unknown as number]) {
    assert(phil(chain(9), [], { maxSimulationDepth: bad }).simulateRemoval('n0').cascadeDepth === 5, `depth ${String(bad)} counts as 5`)
  }
}
{
  // until 8 Dec 2026 a primitive in a cycle was among those its own removal affects
  const ph = phil([P('a', 0, ['b', 'a']), P('b', 0, ['a']), P('c', 1, ['b'])])
  assert(same(ph.simulateRemoval('a').affected, ['b', 'c']), 'the target is never among the affected')
  assert(same(ph.simulateRemoval('b').affected, ['a', 'c']), 'a cycle is gone round once')
}
{
  // until 8 Dec 2026 the impact came from the depth alone: removing what all the rest stands on was "low"
  assert(phil([P('a'), P('b', 1, ['a'])]).simulateRemoval('a').impact === 'high', 'the impact is the share of the system affected')
  const level = (a: number) => impactLevel(a, 10)
  assert(same([0, 1, 2, 3, 5, 6, 9].map(level), ['none', 'medium', 'medium', 'high', 'high', 'critical', 'critical']), 'the lines of the impact')
  assert(impactLevel(1, 11) === 'low' && impactLevel(0, 0) === 'none' && impactLevel(1, 2) === 'high', 'the lines are drawn in whole numbers')
  assert(same(cascadeLayers(sample(), 'compose', 5), [['pipe', 'map'], ['router', 'pipeline']]), 'cascadeLayers gives the steps')
}

console.log('\n--- Merge ---')
{
  const ph = phil(sample())
  const sim = ph.simulateMerge('pipe', 'map')
  assert(sim.kind === 'merge' && sim.target === 'pipe' && sim.other === 'map' && sim.mergedName === 'pipe-map', 'merge kind, targets and name')
  assert(same(sim.affected, ['router', 'pipeline']), 'merge names who refers to one of the two')
  // until 8 Dec 2026 what the merged primitive would depend on was a sum: a dependency of both counted twice
  assert(same(sim.dependsOn, ['identity', 'compose']) && sim.eliminatedDependencies === 0, 'the merged primitive depends on what either does, each once')
  assert(sim.impact === 'medium', '2 of 8 is medium')
  // until 8 Dec 2026 a primitive could be merged with itself
  assertThrows(() => ph.simulateMerge('pipe', 'pipe'), 'merge of a primitive with itself throws')
  assertThrows(() => ph.simulateMerge('pipe', 'ghost'), 'merge with an unknown primitive throws')
  assertThrows(() => ph.simulateMerge('ghost', 'pipe'), 'merge of an unknown primitive throws')
  assert(ph.simulations().length === 1, 'a refused merge is not kept')
}
{
  const ph = phil([P('a'), P('b', 1, ['a']), P('c', 2, ['b']), P('d', 3, ['c'])])
  const sim = ph.simulateMerge('a', 'b')
  assert(same(sim.affected, ['c']) && sim.dependsOn.length === 0 && sim.eliminatedDependencies === 1, 'a merge touches those that refer to the two and no others')
  const big = phil([...sample(), P('x', 2, ['pipe', 'map', 'orphan'])])
  const ab = big.simulateMerge('pipe', 'x')
  const ba = big.simulateMerge('x', 'pipe')
  assert(same(ab.affected, ba.affected) && same([...ab.dependsOn].sort(), [...ba.dependsOn].sort()) && ab.eliminatedDependencies === 1 && ba.eliminatedDependencies === 1, 'a merge is the same whichever is named first')
  assert(!ab.dependsOn.includes('pipe') && !ab.dependsOn.includes('x'), 'the merged primitive does not depend on the two')
}

console.log('\n--- Restructure ---')
{
  const ph = phil(sample(), sampleRules)
  // until 8 Dec 2026 a move looked at the dependents only: moving a primitive below what it depends on broke nothing
  const down = ph.simulateRestructure('router', 1)
  assert(down.kind === 'restructure' && same(down.affected, ['pipe']) && down.impact === 'high', 'a move names the dependencies it would not be above')
  assert(down.fromLevel === 2 && down.toLevel === 1, 'from and to level')
  assert(same(ph.simulateRestructure('pipe', 0).affected, ['identity', 'compose']), 'a move to the level of its dependencies breaks the order with them')
  assert(same(ph.simulateRestructure('pipe', 2).affected, ['router']), 'a move names the dependents it would not be below')
  assert(ph.simulateRestructure('pipe', 1).affected.length === 0, 'the level it has breaks nothing')
  assert(ph.simulateRestructure('orphan', 0).impact === 'low' && ph.simulateRestructure('orphan', 3).impact === 'none', 'a clean move is low, no move is none')
  assert(same(ph.simulateRestructure('orphan', 1).rules, ['no-orphans']) && ph.simulateRestructure('pipe', 1).rules.length === 0, 'a move lists the rules about the primitive')
  const before = ph.simulations().length
  // until 8 Dec 2026 a primitive could be moved to level NaN or 1.5
  for (const level of [NaN, 1.5, -1, Infinity, '2' as unknown as number]) {
    assertThrows(() => ph.simulateRestructure('pipe', level), `a move to level ${String(level)} throws`)
  }
  assertThrows(() => ph.simulateRestructure('ghost', 1), 'a move of an unknown primitive throws')
  assert(ph.simulations().length === before, 'a refused move is not kept')
}

console.log('\n--- Questions ---')
{
  const ph = phil([...sample(), P('lost', 2, ['ghost'])], sampleRules, { maxQuestions: 50 })
  const qs = ph.generateQuestions()
  const by = (kind: string) => qs.filter(q => q.kind === kind).map(q => [q.target, q.other, q.weight])
  assert(same(by('foundation'), [['identity', '', 5], ['compose', '', 4], ['pipe', '', 1], ['map', '', 1]]), 'what rests on each primitive, weighing its cascade')
  assert(same(by('necessity'), [['filter', '', 1], ['router', '', 1], ['pipeline', '', 1], ['orphan', '', 1], ['lost', '', 1]]), 'each primitive nothing depends on')
  assert(same(by('redundancy'), [['pipe', 'map', 2]]), 'each pair of one level sharing two dependencies, once')
  assert(same(by('missing'), [['lost', 'ghost', 1]]), 'each dependency that is not in the system')
  assert(same(by('coherence'), [['valid-deps', 'ghost', 1]]), 'each rule about a name that is not in the system')
  const said = qs.map(q => q.text)
  assert([
    'What would break if identity were removed? 5 of 9 primitives rest on it.',
    'Are pipe and map redundant? They share 2 dependencies.',
    'Is filter necessary? Nothing depends on it.',
    'lost depends on ghost, which is not in the system.',
    'Rule "valid-deps" applies to ghost, which is not in the system.',
  ].every(text => said.includes(text)), 'the words of a question are the same in every language')
}
{
  // until 8 Dec 2026 there was no budget: 41 primitives gave 42 questions
  const big = [P('r'), ...Array.from({ length: 40 }, (_, i) => P(`n${i}`, 1, ['r']))]
  const qs = phil(big).generateQuestions()
  assert(qs.length === 10, 'at most maxQuestions questions (default 10)')
  assert(qs[0].kind === 'foundation' && qs[0].target === 'r' && qs[0].weight === 40, 'the heaviest question comes first')
  assert(qs.every((q, i) => i === 0 || qs[i - 1].weight >= q.weight), 'the questions come heaviest first')
  assert(phil(big, [], { maxQuestions: 3 }).generateQuestions().length === 3, 'maxQuestions is respected')
  assert(phil(big, [], { maxQuestions: 0 }).generateQuestions().length === 10, 'a budget of 0 counts as 10')
  const four = phil(sample(), [], { maxQuestions: 4 }).generateQuestions()
  assert(same(four.map(q => [q.kind, q.target]), [['foundation', 'identity'], ['foundation', 'compose'], ['redundancy', 'pipe'], ['foundation', 'pipe']]), 'questions of one weight keep their order')
}
{
  // until 8 Dec 2026 questions() held every question of every call
  const ph = phil([P('x'), P('y'), P('a', 1, ['x', 'y']), P('b', 1, ['x', 'y'])])
  let events = 0
  ph.on('question:generated', () => { events++ })
  const first = ph.generateQuestions()
  ph.generateQuestions()
  assert(same(ph.questions(), first), 'asking twice does not pile the questions up')
  assert(events === 2 * first.length, 'question:generated is emitted for each question')
  const quiet = phil([P('a', 0, [], true), P('b')]).generateQuestions()
  assert(same(quiet.map(q => [q.kind, q.target]), [['necessity', 'b']]), 'an essential primitive is not asked whether it is necessary')
  const lost = phil([P('a', 0, ['ghost', 'ghost']), P('b', 1, ['a']), P('c', 2, ['b'])]).generateQuestions()
  assert(same(lost.slice(0, 2).map(q => [q.kind, q.target, q.other, q.weight]), [['missing', 'a', 'ghost', 3], ['foundation', 'a', '', 2]]), 'a missing dependency weighs what rests on it')
}

console.log('\n--- Proposals ---')
{
  const ph = phil(sample())
  const seen: string[] = []
  ph.on('simulation:complete', ({ simulation }) => { seen.push(`sim ${simulation.kind} ${simulation.impact}`) })
  ph.on('proposal:created', ({ proposal }) => { seen.push(`prop ${proposal.id} ${proposal.recommendation}`) })
  const p = ph.propose('tidy', [
    { kind: 'removal', target: 'orphan' },
    { kind: 'merge', target: 'pipe', other: 'map' },
    { kind: 'restructure', target: 'orphan', toLevel: 0 },
  ])
  assert(p.id === 'proposal-1' && p.title === 'tidy', 'a proposal has an id and its title')
  assert(same(p.simulations.map(s => s.impact), ['none', 'medium', 'low']), 'each change is simulated')
  assert(p.impact === 'medium' && p.recommendation === 'defer', 'a proposal is as bad as its worst change')
  assert(same(ph.simulations(), p.simulations) && same(ph.proposals(), [p]), 'the simulations and the proposal are kept')
  assert(same(seen, ['sim removal none', 'sim merge medium', 'sim restructure low', 'prop proposal-1 defer']), 'events of a proposal')
}
{
  const ph = phil(sample())
  const rec = (c: Change) => ph.propose('t', [c]).recommendation
  assert(rec({ kind: 'removal', target: 'orphan' }) === 'proceed', 'no impact: proceed')
  assert(rec({ kind: 'restructure', target: 'orphan', toLevel: 1 }) === 'proceed', 'low impact: proceed')
  assert(rec({ kind: 'merge', target: 'pipe', other: 'map' }) === 'defer', 'medium impact: defer')
  assert(rec({ kind: 'restructure', target: 'router', toLevel: 0 }) === 'reject', 'high impact: reject')
  assert(rec({ kind: 'removal', target: 'identity' }) === 'reject', 'critical impact: reject')
  assert(same(ph.proposals().map(p => p.id), [1, 2, 3, 4, 5].map(i => `proposal-${i}`)), 'proposals are numbered, oldest first')
  const all: ImpactLevel[] = ['none', 'low', 'medium', 'high', 'critical']
  assert(same(all.map(recommend), ['proceed', 'proceed', 'defer', 'reject', 'reject']), 'the recommendation follows the impact')
  assert(worstImpact([]) === 'none' && worstImpact(['low', 'high', 'medium']) === 'high', 'the worst impact')
  // until 8 Dec 2026 the id carried a number shared by every philosopher and the time
  assert(phil(sample()).propose('t', [{ kind: 'removal', target: 'orphan' }]).id === 'proposal-1', 'proposals are numbered in each philosopher')
}
{
  const ph = phil(sample())
  const bad: Change[][] = [
    [],
    [{ kind: 'removal', target: 'orphan' }, { kind: 'removal', target: 'ghost' }],
    [{ kind: 'merge', target: 'pipe', other: 'pipe' }],
    [{ kind: 'restructure', target: 'pipe', toLevel: -1 }],
    [{ kind: 'rename', target: 'pipe' } as unknown as Change],
  ]
  bad.forEach((changes, i) => assertThrows(() => ph.propose('t', changes), `a proposal that cannot be made throws (${i})`))
  assertThrows(() => ph.propose('', [{ kind: 'removal', target: 'orphan' }]), 'a proposal with no title throws')
  assertThrows(() => ph.propose('   ', [{ kind: 'removal', target: 'orphan' }]), 'a proposal with a blank title throws')
  assert(ph.simulations().length === 0 && ph.proposals().length === 0, 'a proposal that cannot be made keeps nothing')
}

console.log('\n--- Lifecycle ---')
{
  const ph = phil(sample())
  let evtCount = 0
  const unsub = ph.on('simulation:complete', () => { evtCount++ })
  ph.simulateRemoval('identity')
  unsub()
  ph.simulateRemoval('compose')
  assert(evtCount === 1, 'no event after unsubscribe')
  let heard = 0
  ph.on('simulation:complete', () => { heard++ })
  ph.generateQuestions()
  ph.propose('t', [{ kind: 'removal', target: 'orphan' }])
  ph.destroy()
  const s = ph.status()
  assert(!s.loaded && s.questions === 0 && s.simulations === 0 && s.proposals === 0, 'destroy forgets the system, questions, simulations and proposals')
  assertThrows(() => ph.simulateRemoval('identity'), 'after destroy there is no system')
  ph.loadSystem(sampleSystem)
  ph.simulateRemoval('identity')
  assert(heard === 1, 'destroy forgets the listeners')
  assert(ph.propose('t', [{ kind: 'removal', target: 'orphan' }]).id === 'proposal-2', 'a proposal number is not used twice')
}

console.log('\n--- The rules, on random systems ---')
{
  let seed = 9
  const rnd = (n: number): number => { seed = (seed * 1103515245 + 12345) % 2147483648; return Math.floor(seed / 65536) % n }
  const order: ImpactLevel[] = ['none', 'low', 'medium', 'high', 'critical']
  let ok = true
  const check = (cond: boolean, what: string): void => { if (!cond && ok) { ok = false; console.error(`    broken: ${what}`) } }
  for (let round = 0; round < 300; round++) {
    const n = rnd(10)
    const names = Array.from({ length: n }, (_, i) => `p${i}`)
    const prims = names.map(name => P(name, rnd(4), Array.from({ length: rnd(4) }, () => [...names, 'ghost'][rnd(n + 1)]), rnd(5) === 0))
    const depth = [1, 2, 5][rnd(3)]
    const budget = [1, 3, 10][rnd(3)]
    const ph = phil(prims, [R('r', 'p0', 'ghost')], { maxSimulationDepth: depth, maxQuestions: budget })
    const deps = new Map(prims.map(p => [p.name, p.dependsOn]))
    const sims: Simulation[] = []
    for (const p of prims) {
      const t = p.name
      const sim = ph.simulateRemoval(t)
      sims.push(sim)
      const got = new Set(sim.affected)
      const rests = (x: string) => deps.get(x)!.some(d => d === t || got.has(d))
      check(!got.has(t) && got.size === sim.affected.length, 'cascade_without_target')
      check(sim.affected.every(rests), 'cascade_sound')
      check(prims.every(q => q.name === t || !q.dependsOn.includes(t) || got.has(q.name)), 'cascade_direct')
      check(sim.cascadeDepth <= depth, 'cascade_depth_bounded')
      if (sim.cascadeDepth < depth) check(prims.every(q => !rests(q.name) || q.name === t || got.has(q.name)), 'cascade_complete')
      check((sim.impact === 'none') === (got.size === 0), 'impact_none_iff')
      const lvl = rnd(4)
      const mv = ph.simulateRestructure(t, lvl)
      sims.push(mv)
      const want = prims.filter(q => q.name !== t && ((p.dependsOn.includes(q.name) && q.level >= lvl) || (q.dependsOn.includes(t) && q.level <= lvl))).map(q => q.name)
      check(same(mv.affected, want), 'restructure_exact')
      check(mv.impact === (want.length ? 'high' : lvl !== p.level ? 'low' : 'none'), 'restructure_impact')
    }
    if (n >= 2) {
      const a = names[rnd(n)]
      const b = names[(names.indexOf(a) + 1 + rnd(n - 1)) % n]
      const m = ph.simulateMerge(a, b)
      check(same(m.affected, prims.filter(q => q.name !== a && q.name !== b && (q.dependsOn.includes(a) || q.dependsOn.includes(b))).map(q => q.name)), 'merge_affected_exact')
      const union = new Set([...deps.get(a)!, ...deps.get(b)!].filter(d => d !== a && d !== b))
      check(m.dependsOn.length === union.size && m.dependsOn.every(d => union.has(d)), 'merge_deps_exact')
    }
    const cands = candidateQuestions(sys(prims, [R('r', 'p0', 'ghost')]), depth)
    const asked = ph.generateQuestions()
    const key = (q: { kind: string; target: string; other: string }) => `${q.kind}|${q.target}|${q.other}`
    const askedKeys = new Set(asked.map(key))
    check(asked.length === Math.min(cands.length, budget), 'questions_count')
    check(asked.every((q, i) => i === 0 || asked[i - 1].weight >= q.weight), 'questions_ranked')
    check(asked.every(q => q.weight >= 1 && cands.some(c => same(c, q))), 'questions_are_candidates')
    check(cands.every(c => askedKeys.has(key(c)) || asked.every(q => c.weight <= q.weight)), 'questions_keep_heaviest')
    if (sims.length > 0) {
      const picked = Array.from({ length: 1 + rnd(4) }, () => sims[rnd(sims.length)].impact)
      const ranks = picked.map(i => order.indexOf(i))
      const worst = worstImpact(picked)
      check(order.indexOf(worst) === Math.max(...ranks), 'worst_is_upper, worst_is_one')
      check((recommend(worst) === 'proceed') === ranks.every(r => r <= 1), 'proceed_iff')
      check((recommend(worst) === 'reject') === ranks.some(r => r >= 3), 'reject_iff')
    }
  }
  assert(ok, 'the rules of Level9.lean hold on 300 random systems')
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
