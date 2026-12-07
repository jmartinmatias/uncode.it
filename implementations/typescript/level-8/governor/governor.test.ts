/**
 * Tests for governor --- Level 8 Primitive
 *
 * Self-contained test runner with passed/failed counters.
 * Run: npx tsx governor.test.ts
 */

import {
  governor,
  type Governor,
  type GovernedFactory,
  type GovernedEcosystem,
  type GovernedPrimitive,
  type EvaluationRule,
  type RuleOutcome,
  type Conflict,
  type AuditReport,
  type CascadeBreakage,
} from './governor'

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

const makeFactory = (overrides: Partial<GovernedFactory> = {}): GovernedFactory => ({
  id: 'fac-1',
  name: 'Test Factory',
  ecosystemId: 'eco-1',
  languages: ['typescript'],
  levels: [0, 1, 2],
  ...overrides,
})

const makePrimitive = (overrides: Partial<GovernedPrimitive> = {}): GovernedPrimitive => ({
  name: 'identity',
  level: 0,
  lang: 'typescript',
  composesFrom: [],
  score: 0.9,
  ecosystemId: 'eco-1',
  ...overrides,
})

const makeEcosystem = (id: string, primitives: GovernedPrimitive[]): GovernedEcosystem => ({
  id,
  name: `Ecosystem ${id}`,
  list: () => [...primitives],
})

const makeRule = (overrides: Partial<EvaluationRule> = {}): EvaluationRule => ({
  id: 'rule-1',
  name: 'correctness',
  description: 'Code correctness check',
  weight: 0.5,
  minWeight: 0.1,
  maxWeight: 1.0,
  dimension: 'correctness',
  successCount: 0,
  failureCount: 0,
  createdAt: Date.now(),
  evolvedAt: Date.now(),
  ...overrides,
})

// ---- Tests ----------------------------------------------------------------

console.log('governor --- Level 8 Primitive Tests\n')

// 1. Factory function returns valid governor
console.log('--- Creation ---')
const g1 = governor()
assert(typeof g1.audit === 'function', 'factory returns governor with audit()')
assert(typeof g1.evolveRules === 'function', 'factory returns governor with evolveRules()')
g1.destroy()

// 2. Initial status
const g2 = governor()
const s2 = g2.status()
assert(s2.factories === 0, 'initial status: zero factories')
assert(s2.ecosystems === 0, 'initial status: zero ecosystems')
assert(s2.rules === 0, 'initial status: zero rules')
assert(s2.conflicts === 0, 'initial status: zero conflicts')
g2.destroy()

// 3. Register factory
console.log('\n--- Factory management ---')
const g3 = governor()
g3.registerFactory(makeFactory())
assert(g3.status().factories === 1, 'factory registered')
g3.destroy()

// 4. Duplicate factory throws
const g4 = governor()
g4.registerFactory(makeFactory({ id: 'fac-dup' }))
assertThrows(() => g4.registerFactory(makeFactory({ id: 'fac-dup' })), 'duplicate factory throws')
g4.destroy()

// 5. Remove factory
const g5 = governor()
g5.registerFactory(makeFactory({ id: 'fac-rm' }))
assert(g5.removeFactory('fac-rm') === true, 'remove existing factory returns true')
assert(g5.removeFactory('fac-rm') === false, 'remove missing factory returns false')
g5.destroy()

// 6. Add/remove ecosystem
console.log('\n--- Ecosystem management ---')
const g6 = governor()
g6.addEcosystem(makeEcosystem('eco-1', []))
assert(g6.status().ecosystems === 1, 'ecosystem added')
g6.removeEcosystem('eco-1')
assert(g6.status().ecosystems === 0, 'ecosystem removed')
g6.destroy()

// 7. Rule management
console.log('\n--- Rule management ---')
const g7 = governor()
g7.addRule(makeRule({ id: 'r1' }))
g7.addRule(makeRule({ id: 'r2', name: 'elegance' }))
assert(g7.rules().length === 2, 'rules added')
assertThrows(() => g7.addRule(makeRule({ id: 'r1' })), 'duplicate rule throws')
g7.destroy()

// 8. Rule evolution -- success increases weight
console.log('\n--- Rule evolution ---')
const g8 = governor({ learningRate: 0.1 })
g8.addRule(makeRule({ id: 'evolve-1', weight: 0.5, minWeight: 0.0, maxWeight: 1.0 }))
const evolved8 = g8.evolveRules([{ ruleId: 'evolve-1', success: true }])
assert(evolved8.length === 1, 'one rule evolved')
assert(evolved8[0].weight > 0.5, 'success increases weight')
assert(evolved8[0].successCount === 1, 'success count incremented')
g8.destroy()

// 9. Rule evolution -- failure decreases weight
const g9 = governor({ learningRate: 0.1 })
g9.addRule(makeRule({ id: 'evolve-2', weight: 0.5, minWeight: 0.0, maxWeight: 1.0 }))
g9.evolveRules([{ ruleId: 'evolve-2', success: false }])
const rules9 = g9.rules()
assert(rules9[0].weight < 0.5, 'failure decreases weight')
assert(rules9[0].failureCount === 1, 'failure count incremented')
g9.destroy()

// 10. Rule evolution respects bounds
const g10 = governor({ learningRate: 1.0 })
g10.addRule(makeRule({ id: 'bound', weight: 0.9, minWeight: 0.2, maxWeight: 1.0 }))
g10.evolveRules([{ ruleId: 'bound', success: true }])
assert(g10.rules()[0].weight <= 1.0, 'weight does not exceed maxWeight')
g10.destroy()

// 11. Conflict detection -- level mismatch
console.log('\n--- Conflict detection ---')
const g11 = governor()
g11.addEcosystem(makeEcosystem('eco-a', [
  makePrimitive({ name: 'pipe', level: 1, ecosystemId: 'eco-a' }),
]))
g11.addEcosystem(makeEcosystem('eco-b', [
  makePrimitive({ name: 'pipe', level: 3, ecosystemId: 'eco-b' }),
]))
const conflicts11 = g11.detectConflicts()
assert(conflicts11.length > 0, 'level-assignment conflict detected')
const levelConflict = conflicts11.find(c => c.type === 'level-assignment')
assert(levelConflict !== undefined, 'conflict type is level-assignment')
g11.destroy()

// 12. Conflict detection -- composition overlap
const g12 = governor()
g12.addEcosystem(makeEcosystem('eco-x', [
  makePrimitive({ name: 'guard', level: 1, composesFrom: ['identity', 'compose'], ecosystemId: 'eco-x' }),
]))
g12.addEcosystem(makeEcosystem('eco-y', [
  makePrimitive({ name: 'guard', level: 1, composesFrom: ['filter', 'map'], ecosystemId: 'eco-y' }),
]))
const conflicts12 = g12.detectConflicts()
const overlapConflict = conflicts12.find(c => c.type === 'composition-overlap')
assert(overlapConflict !== undefined, 'composition-overlap conflict detected')
g12.destroy()

// 13. Resolve conflict
const g13 = governor()
g13.addEcosystem(makeEcosystem('eco-c1', [
  makePrimitive({ name: 'store', level: 2, ecosystemId: 'eco-c1' }),
]))
g13.addEcosystem(makeEcosystem('eco-c2', [
  makePrimitive({ name: 'store', level: 4, ecosystemId: 'eco-c2' }),
]))
const conflicts13 = g13.detectConflicts()
const resolved13 = g13.resolveConflict(conflicts13[0].id, 'Standardize to L3')
assert(resolved13.resolved === true, 'conflict marked as resolved')
assert(resolved13.resolution === 'Standardize to L3', 'resolution description stored')
g13.destroy()

// 14. Resolve unknown conflict throws
const g14 = governor()
assertThrows(() => g14.resolveConflict('nonexistent', 'fix'), 'resolve unknown conflict throws')
g14.destroy()

// 15. Audit detects quality issues
console.log('\n--- Auditing ---')
const g15 = governor()
g15.addEcosystem(makeEcosystem('eco-audit', [
  makePrimitive({ name: 'bad', score: 0.1, ecosystemId: 'eco-audit' }),
  makePrimitive({ name: 'self-ref', composesFrom: ['self-ref'], ecosystemId: 'eco-audit' }),
  makePrimitive({ name: 'no-compose', level: 3, composesFrom: [], ecosystemId: 'eco-audit' }),
]))
const report15 = g15.audit()
assert(report15.findings.length > 0, 'audit produces findings')
const qualityFinding = report15.findings.find(f => f.category === 'quality')
assert(qualityFinding !== undefined, 'low-score finding detected')
const selfRefFinding = report15.findings.find(f => f.description.includes('composes from itself'))
assert(selfRefFinding !== undefined, 'self-composition finding detected')
assert(report15.score < 1.0, 'audit score reduced by findings')
g15.destroy()

// 16. Audit detects missing dependency references
const g16 = governor()
g16.addEcosystem(makeEcosystem('eco-dep', [
  makePrimitive({ name: 'consumer', composesFrom: ['nonexistent-dep'], ecosystemId: 'eco-dep' }),
]))
const report16 = g16.audit()
const depFinding = report16.findings.find(f => f.category === 'dependency')
assert(depFinding !== undefined, 'missing dependency reference detected')
g16.destroy()

// 17. Cascade detection
console.log('\n--- Cascade detection ---')
const g17 = governor()
g17.addEcosystem(makeEcosystem('eco-cascade', [
  makePrimitive({ name: 'identity', level: 0, ecosystemId: 'eco-cascade' }),
  makePrimitive({ name: 'pipe', level: 1, composesFrom: ['identity'], ecosystemId: 'eco-cascade' }),
  makePrimitive({ name: 'pipeline', level: 3, composesFrom: ['pipe'], ecosystemId: 'eco-cascade' }),
  makePrimitive({ name: 'factory', level: 6, composesFrom: ['pipeline'], ecosystemId: 'eco-cascade' }),
]))
const cascade17 = g17.detectCascade('identity')
assert(cascade17.source === 'identity', 'cascade source is correct')
assert(cascade17.totalImpact === 3, 'cascade impacts 3 primitives')
assert(cascade17.affected.some(a => a.name === 'pipe' && a.distance === 1), 'pipe affected at distance 1')
assert(cascade17.affected.some(a => a.name === 'factory' && a.distance === 3), 'factory affected at distance 3')
g17.destroy()

// 18. Cascade with no impact
const g18 = governor()
g18.addEcosystem(makeEcosystem('eco-no-cascade', [
  makePrimitive({ name: 'leaf', level: 5, ecosystemId: 'eco-no-cascade' }),
]))
const cascade18 = g18.detectCascade('leaf')
assert(cascade18.totalImpact === 0, 'leaf primitive has no cascade impact')
g18.destroy()

// 19. Event emission
console.log('\n--- Events ---')
const g19 = governor()
const ruleEvents: Array<{ oldWeight: number; newWeight: number }> = []
const auditEvents: AuditReport[] = []
const cascadeEvents: CascadeBreakage[] = []
g19.on('rule:evolved', (data) => { ruleEvents.push(data) })
g19.on('audit:complete', ({ report }) => { auditEvents.push(report) })
g19.on('cascade:detected', ({ breakage }) => { cascadeEvents.push(breakage) })

g19.addRule(makeRule({ id: 'ev-rule', weight: 0.5 }))
g19.evolveRules([{ ruleId: 'ev-rule', success: true }])
assert(ruleEvents.length === 1, 'rule:evolved event emitted')

g19.addEcosystem(makeEcosystem('eco-ev', [
  makePrimitive({ name: 'a', level: 0, ecosystemId: 'eco-ev' }),
  makePrimitive({ name: 'b', level: 1, composesFrom: ['a'], ecosystemId: 'eco-ev' }),
]))
g19.audit()
assert(auditEvents.length === 1, 'audit:complete event emitted')

g19.detectCascade('a')
assert(cascadeEvents.length === 1, 'cascade:detected event emitted')
g19.destroy()

// 20. Unsubscribe and destroy
console.log('\n--- Lifecycle ---')
const g20 = governor()
let evCount = 0
const unsub = g20.on('audit:complete', () => { evCount++ })
g20.addEcosystem(makeEcosystem('eco-lc', []))
g20.audit()
assert(evCount === 1, 'event received before unsubscribe')
unsub()
g20.audit()
assert(evCount === 1, 'no event after unsubscribe')

g20.addRule(makeRule({ id: 'lc-rule' }))
g20.destroy()
assert(g20.status().factories === 0, 'destroy clears factories')
assert(g20.status().ecosystems === 0, 'destroy clears ecosystems')
assert(g20.status().rules === 0, 'destroy clears rules')

// ---- Found while writing the governor's cascade rules (29 Nov 2026) ----
{
  const chain = Array.from({ length: 6 }, (_, k) => ({ name: `p${k}`, level: k, lang: 'ts', composesFrom: k ? [`p${k - 1}`] : [], ecosystemId: 'e' }))
  const g = governor()
  g.addEcosystem({ id: 'e', name: 'e', list: () => chain })
  const c = g.detectCascade('p0')
  assert(c.affected.map((a) => `${a.name}:${a.distance}`).join() === 'p1:1,p2:2,p3:3', 'a cascade goes three steps by default')
}
{
  const loop = [{ name: 'a', level: 0, lang: 'ts', composesFrom: ['b'], ecosystemId: 'e' }, { name: 'b', level: 0, lang: 'ts', composesFrom: ['a'], ecosystemId: 'e' }]
  const g = governor()
  g.addEcosystem({ id: 'e', name: 'e', list: () => loop })
  assert(g.detectCascade('a').affected.map((x) => x.name).join() === 'b', 'a loop back does not count the changed primitive')
}
{
  const g = governor()
  const user = { name: 'u', level: 1, lang: 'ts', composesFrom: ['base'], ecosystemId: '' }
  g.addEcosystem({ id: 'e1', name: 'e1', list: () => [{ ...user, ecosystemId: 'e1' }, { name: 'base', level: 0, lang: 'ts', composesFrom: [], ecosystemId: 'e1' }] })
  g.addEcosystem({ id: 'e2', name: 'e2', list: () => [{ ...user, ecosystemId: 'e2' }] })
  assert(g.detectCascade('base').affected.length === 1, 'a primitive in two ecosystems is affected once')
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
    const o = governor(); const E = 'rule:evolved'
    const u = o.on(E, f); if (twice) { o.on(E, f); u(); u() }
    o.addRule(makeRule({ id: 'unsub-rule', weight: 0.5 })); o.evolveRules([{ ruleId: 'unsub-rule', success: true }])
    o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'one unsubscribe called twice leaves the other subscription')
}

// Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
// With a throwing listener first, the call does not throw and the next listener hears what it hears alone.
{
  const heard = (bad: boolean): number => {
    let n = 0
    const f = () => { n++ }
    const o = governor(); const E = 'rule:evolved'
    if (bad) o.on(E, () => { throw new Error("listener fault") }); o.on(E, f)
    try {
    o.addRule(makeRule({ id: 'bad-rule', weight: 0.5 })); o.evolveRules([{ ruleId: 'bad-rule', success: true }]) } catch { return -1 }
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
    const o = governor(); const E = 'rule:evolved'
    if (selfFirst) { const u = o.on(E, () => { u() }) }; o.on(E, f)
    o.addRule(makeRule({ id: 'self-rule', weight: 0.5 })); o.evolveRules([{ ruleId: 'self-rule', success: true }])
    o.destroy(); return n
  }
  assert(heard(false) > 0 && heard(true) === heard(false), 'a listener that unsubscribes itself does not make the next one skipped')
}

// ---- Added 7 Dec 2026: governance rules, registered conflicts, rule audits and status, the part
// that is the same in Python, TypeScript and Go (Level8.lean, `governor_*`). Until that day this
// governor had none of it, so each test below fails on the code as it was.
{
  const ok = () => null
  const fails = () => ({ description: 'no', severity: 'warning' as const })
  const pv = (name: string) => ({ name, level: 0, lang: 'typescript' })
  const heard = (g: Governor, ...events: string[]): string[] => {
    const said: string[] = []
    for (const e of events) g.on(e as 'rule:added', () => { said.push(e) })
    return said
  }
  const statuses = (g: Governor) => g.governanceRules().map((r) => r.status).join(',')

  { // a deprecated rule does not evolve
    const g = governor()
    const rule = g.addGovernanceRule('a', 'd', fails)
    g.deprecateRule(rule.id)
    const said = heard(g, 'rule:superseded')
    assertThrows(() => g.evolveRule(rule.id, fails), 'a deprecated rule does not evolve')
    assert(g.status().rulesActive === 0 && g.status().rulesTotal === 1 && said.length === 0
      && g.auditRules([pv('p')]).findings.length === 0, 'and it stays deprecated, and no audit applies it')
  }
  { // a superseded rule does not evolve again
    const g = governor()
    const first = g.addGovernanceRule('a', 'd', ok)
    const second = g.evolveRule(first.id, ok)
    assertThrows(() => g.evolveRule(first.id, ok), 'a superseded rule does not evolve again')
    assert(g.governanceRules(true).map((r) => r.id).join() === second.id && g.status().rulesTotal === 2, 'and one version stays active')
  }
  { // only an active rule is deprecated
    const g = governor()
    const first = g.addGovernanceRule('a', 'd', ok)
    g.evolveRule(first.id, ok)
    const other = g.addGovernanceRule('b', 'd', ok)
    g.deprecateRule(other.id)
    const said = heard(g, 'rule:deprecated')
    assertThrows(() => g.deprecateRule(first.id), 'a superseded rule is not deprecated')
    assertThrows(() => g.deprecateRule(other.id), 'a deprecated rule is not deprecated again')
    assertThrows(() => g.deprecateRule('rule-none'), 'an unknown rule is not deprecated')
    assert(statuses(g) === 'superseded,active,deprecated' && said.length === 0, 'and nothing changed or was announced')
  }
  { // a rule handed out is a copy
    const g = governor()
    const rule = g.addGovernanceRule('a', 'd', fails)
    g.deprecateRule(rule.id)
    for (const held of [rule, g.governanceRules()[0]]) {
      try { (held as { status: string }).status = 'active' } catch { /* frozen */ }
    }
    assert(g.status().rulesActive === 0 && g.auditRules([pv('p')]).findings.length === 0, 'a rule handed out cannot be set back to active')
  }
  { // a rule check must be a function, a name must not be blank
    const g = governor()
    assertThrows(() => g.addGovernanceRule('a', 'd', 5 as unknown as () => null), 'a rule check must be a function')
    assertThrows(() => g.addGovernanceRule('  ', 'd', ok), 'a rule name must not be blank')
    const rule = g.addGovernanceRule('a', 'd', ok)
    assertThrows(() => g.evolveRule(rule.id, 'no' as unknown as () => null), 'an evolved check must be a function')
    assert(statuses(g) === 'active', 'and the rule is still active')
  }
  { // evolving gives a new id and the next version
    const g = governor()
    const said = heard(g, 'rule:added', 'rule:superseded')
    const first = g.addGovernanceRule('a', 'first', ok)
    const second = g.evolveRule(first.id, ok)
    const third = g.evolveRule(second.id, ok, 'third')
    assert(new Set([first.id, second.id, third.id]).size === 3 && /^rule-\d{4,}$/.test(third.id), 'each version has its own id')
    assert(g.governanceRules().map((r) => `${r.version}${r.status}${r.name}${r.description}`).join() ===
      '1supersededafirst,2supersededafirst,3activeathird', 'evolving gives the next version, the same name, and supersedes the old one')
    assert(said.join() === 'rule:added,rule:superseded,rule:superseded', 'adding and evolving are announced')
  }
  { // conflicts
    const g = governor()
    assertThrows(() => g.registerConflict(['a', 'a'], 'd'), 'a conflict needs two different primitives')
    assertThrows(() => g.registerConflict(['a'], 'd'), 'a conflict needs two primitives')
    assertThrows(() => g.registerConflict(['a', 'b'], '  '), 'a conflict needs a description')
    assertThrows(() => g.registerConflict(['a', 'b'], 'd', 'bogus' as 'low'), 'an unknown severity registers nothing')
    assert(g.status().conflictsTotal === 0, 'none of them was registered')
    const said = heard(g, 'conflict:registered', 'conflict:resolved')
    const c = g.registerConflict(['a', 'b'], 'd')
    g.registerConflict(['a', 'c'], 'd', 'high')
    assert(c.severity === 'medium' && !c.resolved && /^conflict-\d{4,}$/.test(c.id), 'a conflict is registered, medium by default')
    assertThrows(() => g.resolveConflict(c.id, ''), 'a resolution needs words')
    const done = g.resolveConflict(c.id, 'first')
    assert(done.resolved && done.resolution === 'first', 'a conflict is resolved')
    assertThrows(() => g.resolveConflict(c.id, 'second'), 'resolving a conflict is final')
    assert(g.registeredConflicts()[0].resolution === 'first' && g.registeredConflicts(true).length === 1, 'the first resolution stays')
    assert(g.status().conflictsTotal === 2 && g.status().conflictsResolved === 1, 'status counts the conflicts')
    assert(said.join() === 'conflict:registered,conflict:registered,conflict:resolved', 'only what happened is announced')
  }
  { // a detected conflict also needs words to be resolved (it took none until 7 Dec 2026)
    const g = governor()
    g.addEcosystem(makeEcosystem('eco-a', [makePrimitive({ name: 'x', level: 1, ecosystemId: 'eco-a' })]))
    g.addEcosystem(makeEcosystem('eco-b', [makePrimitive({ name: 'x', level: 2, ecosystemId: 'eco-b' })]))
    const found = g.detectConflicts()
    assertThrows(() => g.resolveConflict(found[0].id, ' '), 'a detected conflict is not resolved with no words')
    assert(g.status().resolvedConflicts === 0, 'and it stays unresolved')
  }
  { // audit
    const g = governor()
    const bad = g.addGovernanceRule('boom', 'd', () => { throw new Error('broken check') })
    g.addGovernanceRule('ok', 'd', ok)
    const report = g.auditRules([pv('p'), pv('q')])
    assert(report.findings.map((f) => `${f.ruleId === bad.id}${f.primitive}${f.severity}`).join() === 'truep' + 'error,trueq' + 'error',
      'a check that throws is a finding and the audit goes on')
    assert(report.passed === 2 && report.failed === 2 && g.status().auditsRun === 1, 'and the audit is counted')
  }
  {
    const g = governor()
    g.addGovernanceRule('yes', 'd', (() => true) as unknown as () => null)
    g.addGovernanceRule('sev', 'd', (() => ({ description: 'd', severity: 'loud' })) as unknown as () => null)
    const said = heard(g, 'audit:completed', 'audit:finding')
    const report = g.auditRules([pv('p')])
    assert(report.findings.map((f) => f.severity).join() === 'error,error', 'a check that gives no verdict is a finding')
    assert(said.join() === 'audit:completed,audit:finding,audit:finding', 'an audit announces itself, then each finding')
  }
  {
    const g = governor()
    const a = g.addGovernanceRule('a', 'd', fails)
    const b = g.addGovernanceRule('b', 'd', fails)
    const c = g.addGovernanceRule('c', 'd', (p) => (p.name === 'q' ? fails() : null))
    g.evolveRule(b.id, ok)
    g.deprecateRule(a.id)
    const r = g.auditRules([pv('p'), pv('q')])
    assert(r.findings.length === 1 && r.findings[0].ruleId === c.id && r.findings[0].primitive === 'q', 'an audit applies the active rules only')
    assert(r.rulesChecked === 2 && r.primitivesChecked === 2 && r.passed === 3 && r.failed === 1, 'an audit counts add up')
    assert(g.ruleAuditReports().length === 1, 'the report is kept')
  }
  { // status
    const g = governor()
    const a = g.addGovernanceRule('a', 'd', ok)
    const b = g.addGovernanceRule('b', 'd', ok)
    g.evolveRule(a.id, ok)
    g.deprecateRule(b.id)
    const c1 = g.registerConflict(['a', 'b'], 'd')
    g.registerConflict(['a', 'c'], 'd')
    g.resolveConflict(c1.id, 'merged')
    for (const bad of [() => g.deprecateRule(b.id), () => g.resolveConflict(c1.id, 'again'), () => g.evolveRule(a.id, ok)]) {
      try { bad() } catch { /* refused */ }
    }
    g.auditRules([])
    const s = g.status()
    assert([s.rulesActive, s.rulesTotal, s.conflictsTotal, s.conflictsResolved, s.auditsRun].join() === '1,3,2,1,1', 'status counts add up')
    assert(g.registeredConflicts(true).length + s.conflictsResolved === s.conflictsTotal, 'resolved and unresolved make the total')
  }
  { // cascade
    const prims = [0, 1, 2, 3, 4, 5].map((k) => makePrimitive({ name: `p${k}`, composesFrom: k ? [`p${k - 1}`] : [], ecosystemId: 'e' }))
    for (const depth of [-1, 1.5, NaN]) {
      const g = governor({ cascadeDepth: depth })
      g.addEcosystem(makeEcosystem('e', prims))
      assert(g.detectCascade('p0').affected.map((x) => x.name).join() === 'p1,p2,p3', `a depth of ${depth} is the default, 3`)
    }
  }
}

console.log(`governor tests: ${passed} passed, ${failed} failed, ${passed + failed} total`)
console.log('='.repeat(50))

if (failed > 0) process.exit(1)
