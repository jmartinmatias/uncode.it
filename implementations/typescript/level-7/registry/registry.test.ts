/**
 * registry --- Level 7 test suite
 */

import { registry, type Registry, type PrimitiveMetadata, type RegistryEntry } from './registry'

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) {
      console.log(`  \u2713 ${name}`)
      passed++
    } else {
      console.error(`  \u2717 ${name} --- returned false`)
      failed++
    }
  } catch (e) {
    console.error(`  \u2717 ${name} --- threw: ${e}`)
    failed++
  }
}

function makePrimitive(name: string, overrides: Partial<PrimitiveMetadata> = {}): PrimitiveMetadata {
  return {
    name,
    level: 0,
    lang: 'typescript',
    version: 1,
    composesFrom: [],
    tags: [],
    description: `The ${name} primitive`,
    ...overrides,
  }
}

async function run() {
  console.log('\nregistry --- Level 7\n')

  // ---- Creation ----

  await test('creates a registry', () => {
    const reg = registry()
    return reg !== null && typeof reg.publish === 'function'
  })

  await test('starts empty', () => {
    const reg = registry()
    const s = reg.status()
    return s.totalPrimitives === 0
  })

  // ---- Publish ----

  await test('publish adds a primitive', () => {
    const reg = registry()
    const entry = reg.publish(makePrimitive('identity'))
    return entry.primitive.name === 'identity' && !entry.deprecated
  })

  await test('publish emits primitive:published event', () => {
    let published = false
    const reg = registry()
    reg.on('primitive:published', () => { published = true })
    reg.publish(makePrimitive('identity'))
    return published
  })

  await test('publish tracks dependents', () => {
    const reg = registry()
    reg.publish(makePrimitive('identity'))
    reg.publish(makePrimitive('pipe', { composesFrom: ['identity'] }))
    const deps = reg.dependents('identity')
    return deps.includes('pipe')
  })

  await test('status reflects published count', () => {
    const reg = registry()
    reg.publish(makePrimitive('identity'))
    reg.publish(makePrimitive('compose'))
    return reg.status().totalPrimitives === 2
  })

  // ---- Find (semantic search) ----

  await test('find returns matching primitives', () => {
    const reg = registry()
    reg.publish(makePrimitive('validator', { tags: ['validation', 'financial'], description: 'Validates financial data' }))
    reg.publish(makePrimitive('identity', { tags: ['core'], description: 'Returns input unchanged' }))
    const results = reg.find('financial validation')
    return results.length >= 1 && results[0].primitive.name === 'validator'
  })

  await test('find returns empty for no match', () => {
    const reg = registry()
    reg.publish(makePrimitive('identity'))
    const results = reg.find('quantum entanglement')
    return results.length === 0
  })

  await test('find emits search:hit on match', () => {
    let hit = false
    const reg = registry()
    reg.publish(makePrimitive('identity'))
    reg.on('search:hit', () => { hit = true })
    reg.find('identity')
    return hit
  })

  await test('find emits search:miss on no match', () => {
    let miss = false
    const reg = registry()
    reg.on('search:miss', () => { miss = true })
    reg.find('nonexistent')
    return miss
  })

  await test('find uses cache on repeated queries', () => {
    const reg = registry()
    reg.publish(makePrimitive('identity'))
    reg.find('identity')
    const results = reg.find('identity')
    return results.length === 1
  })

  await test('find excludes deprecated primitives', () => {
    const reg = registry()
    reg.publish(makePrimitive('old-validator', { tags: ['validation'] }))
    reg.deprecate('old-validator')
    const results = reg.find('validation')
    return results.length === 0
  })

  // ---- Resolve ----

  await test('resolve finds by name', () => {
    const reg = registry()
    reg.publish(makePrimitive('identity'))
    const entry = reg.resolve('identity')
    return entry !== null && entry.primitive.name === 'identity'
  })

  await test('resolve finds by name + lang', () => {
    const reg = registry()
    reg.publish(makePrimitive('identity', { lang: 'typescript' }))
    reg.publish(makePrimitive('identity', { lang: 'python' }))
    const entry = reg.resolve('identity', 'python')
    return entry !== null && entry.primitive.lang === 'python'
  })

  await test('resolve returns null for unknown', () => {
    const reg = registry()
    return reg.resolve('nonexistent') === null
  })

  // ---- Breaking changes ----

  await test('checkBreaking detects removed dependencies', () => {
    const reg = registry()
    reg.publish(makePrimitive('identity', { composesFrom: ['core'] }))
    reg.publish(makePrimitive('pipe', { composesFrom: ['identity'] }))
    const changes = reg.checkBreaking('identity', [])
    return changes.length > 0 && changes[0].dependent === 'pipe'
  })

  await test('checkBreaking returns empty when no dependents', () => {
    const reg = registry()
    reg.publish(makePrimitive('identity'))
    const changes = reg.checkBreaking('identity', [])
    return changes.length === 0
  })

  await test('checkBreaking emits breaking:detected', () => {
    let detected = false
    const reg = registry()
    reg.publish(makePrimitive('identity', { composesFrom: ['core'] }))
    reg.publish(makePrimitive('pipe', { composesFrom: ['identity'] }))
    reg.on('breaking:detected', () => { detected = true })
    reg.checkBreaking('identity', [])
    return detected
  })

  // ---- Deprecate ----

  await test('deprecate marks primitive as deprecated', () => {
    const reg = registry()
    reg.publish(makePrimitive('old'))
    const result = reg.deprecate('old')
    return result === true
  })

  await test('deprecate returns false for unknown', () => {
    const reg = registry()
    return reg.deprecate('nope') === false
  })

  // ---- Unsubscribe ----

  await test('on() returns working unsubscribe', () => {
    const events: number[] = []
    const reg = registry()
    const unsub = reg.on('primitive:published', () => events.push(1))
    reg.publish(makePrimitive('a'))
    unsub()
    reg.publish(makePrimitive('b'))
    return events.length === 1
  })

  // ---- Found while writing the registry's rules (29 Nov 2026) ----

  await test('a deprecated entry leaves a cached search', () => {
    const reg = registry()
    reg.publish(makePrimitive('alpha', { tags: ['fast'] }))
    const before = reg.find('fast').length
    reg.deprecate('alpha')
    return before === 1 && reg.find('fast').length === 0
  })

  await test('dependents do not depend on the publish order', () => {
    const reg = registry()
    reg.publish(makePrimitive('pipe', { composesFrom: ['identity'] }))
    reg.publish(makePrimitive('identity'))
    const first = reg.dependents('identity').join()
    reg.publish(makePrimitive('identity', { version: 2 }))
    return first === 'pipe' && reg.resolve('identity')!.dependents.join() === 'pipe'
  })

  await test('the registry hands out copies', () => {
    const reg = registry()
    const e = reg.publish(makePrimitive('alpha', { tags: ['fast'] }))
    e.primitive.tags.push('slow')
    reg.find('fast')[0].primitive.composesFrom.push('x')
    const now = reg.resolve('alpha')!
    return now.primitive.tags.join() === 'fast' && now.primitive.composesFrom.length === 0
  })

  await test('search matches whole words', () => {
    const reg = registry()
    reg.publish(makePrimitive('identity', { description: 'returns its input' }))
    return reg.find('id').length === 0
  })

  await test('list gives the live entries in the order published (untested until 29 Nov 2026)', () => {
    const reg = registry()
    reg.publish(makePrimitive('b'))
    reg.publish(makePrimitive('a'))
    reg.publish(makePrimitive('c'))
    reg.deprecate('a')
    return reg.list().map((e) => e.primitive.name).join() === 'b,c'
  })

  // ---- Summary ----
  // Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
  // twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
  // when one unsubscribe was called twice.
  await test('one unsubscribe called twice leaves the other subscription', async () => {
    let n = 0
    const f = () => { n++ }
    const reg = registry()
    const u = reg.on('primitive:published', f); reg.on('primitive:published', f); u(); u()
    reg.publish(makePrimitive('identity'))
    return n === 1
  })

  // Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
  await test('a listener that throws does not stop the others or the call', async () => {
    let n = 0
    const f = () => { n++ }
    const bad = () => { throw new Error('listener fault') }
    const reg = registry()
    reg.on('primitive:published', bad); reg.on('primitive:published', f)
    reg.publish(makePrimitive('identity'))
    return n === 1
  })

  // Added 29 Nov 2026: the list is copied before it is gone over, so a listener that unsubscribes itself
  // does not make the next one skipped.
  await test('a listener that unsubscribes itself does not make the next one skipped', async () => {
    let n = 0
    const f = () => { n++ }
    let u = () => {}
    const self = () => { u() }
    const reg = registry()
    u = reg.on('primitive:published', self); reg.on('primitive:published', f)
    reg.publish(makePrimitive('identity'))
    return n === 1
  })

  // 7 Dec 2026 (row 662): the limit was 7, from the time level 7 was the top, so the registry
  // refused the bricks of levels 8 to 10 of its own library.
  await test('levels 0 to 10 are taken, 11 and below 0 are refused', async () => {
    const reg = registry()
    for (const level of [0, 7, 8, 9, 10]) reg.publish(makePrimitive('brick' + level, { level }))
    const refused = [11, 12, 99, -1].every((level) => { try { reg.publish(makePrimitive('x', { level })); return false } catch { return true } })
    return reg.list().length === 5 && refused
  })

  // 6 Dec 2026: the cut was at white space and - _ , . : ; only, so "email" was not a word of
  // "(email, url)" nor "key" of "Key/value"; Go cut at the space alone, so a description with a
  // newline or a tab was read differently there.
  await test('words are cut at every character that is not a letter or a digit', async () => {
    const reg = registry()
    reg.publish(makePrimitive('validator', { description: 'Validates input (email, url) against a schema.' }))
    reg.publish(makePrimitive('cache', { description: 'Key/value store with TTL; evicts least-recently-used entries.' }))
    reg.publish(makePrimitive('api-client', { description: 'HTTP\nclient with\tretries "quoted" caf\u00e9+na\u00efve 3x/day [v2]' }))
    const names = (q: string): string => reg.find(q).map((e) => e.primitive.name).join()
    return ['email', 'url', 'EMAIL', '(email)'].every((q) => names(q) === 'validator') &&
      ['key', 'value', 'ttl', 'Recently'].every((q) => names(q) === 'cache') &&
      ['http', 'client', 'retries', 'quoted', 'caf\u00e9', 'na\u00efve', '3x', 'day', 'v2', 'api'].every((q) => names(q) === 'api-client') &&
      names('with') === 'cache,api-client' && names('caf') === '' && names('/') === '' && names('()') === ''
  })

  // ---- The search, 7 Dec 2026: the start of a word, rare words, the name ----
  const namesOf = (reg: Registry, q: string): string => reg.find(q).map((e) => e.primitive.name).join()

  // row 529: "approve" found nothing in a registry whose gate is described with "approval"
  await test('a query word matches a word with the same first five characters', async () => {
    const reg = registry()
    reg.publish(makePrimitive('gate', { description: 'Asks for approval before an action runs' }))
    reg.publish(makePrimitive('validator', { description: 'Checks input against a schema' }))
    reg.publish(makePrimitive('identity', { description: 'Returns its input' }))
    const want: Array<[string, string]> = [['approve', 'gate'], ['approval', 'gate'], ['valid', 'validator'], ['validation', 'validator'],
      ['vali', ''], ['id', ''], ['ident', 'identity'], ['schematic', 'validator'], ['scheme', 'validator'], ['school', ''],
      ['appro', 'gate'], ['apply', '']]
    return want.every(([q, names]) => namesOf(reg, q) === names)
  })

  // "𝒜" is one letter (two units in UTF-16, four bytes in UTF-8): "𝒜bcd" has four characters
  await test('the five characters are counted as characters', async () => {
    const reg = registry()
    reg.publish(makePrimitive('one', { description: '\u{1d49c}bcdxyz' }))
    reg.publish(makePrimitive('two', { description: 'naïveté' }))
    return namesOf(reg, '\u{1d49c}bcd') === '' && namesOf(reg, '\u{1d49c}bcdx') === 'one' &&
      namesOf(reg, 'naïve') === 'two' && namesOf(reg, 'NAÏVE') === 'two'
  })

  // README of examples/catalog-on-registry, point 3: "that" and "a" brought unrelated bricks in
  await test('a rare word weighs more than a common one', async () => {
    const reg = registry()
    reg.publish(makePrimitive('compose', { description: 'a function that applies one function after another' }))
    reg.publish(makePrimitive('constant', { description: 'a function that always gives one value' }))
    reg.publish(makePrimitive('partial', { description: 'a function that has some arguments fixed' }))
    reg.publish(makePrimitive('journal', { description: 'survives crash: every write is on disk first' }))
    // 4 live entries: "that" and "a" are in 3 (weight 1 each), "survives" and "crash" in 1 (weight 4 each)
    return namesOf(reg, 'log that survives a crash') === 'journal,compose,constant,partial' &&
      namesOf(reg, 'that survives a crash') === 'journal,compose,constant,partial' &&  // "log" matches nothing
      namesOf(reg, 'that that that a a a crash').startsWith('journal,')              // a word twice counts once
  })

  // point 4: "retry" listed fallback before retry, both holding the word once
  await test('a search for a name lists that brick first', async () => {
    const reg = registry()
    reg.publish(makePrimitive('fallback', { description: 'what to do when a retry gives up' }))
    reg.publish(makePrimitive('retry', { description: 'tries again after a failure' }))
    reg.publish(makePrimitive('door', { description: 'the gateway of a house, with a retry' }))
    reg.publish(makePrimitive('api-gateway', { description: 'one door for every request' }))
    return namesOf(reg, 'retry') === 'retry,fallback,door' && namesOf(reg, 'gateway') === 'api-gateway,door' &&
      namesOf(reg, 'api gateway').startsWith('api-gateway')
  })

  // the weights are worked out from all live entries, so any change of the catalog changes them
  await test('a publish or a deprecate makes every cached search stale', async () => {
    const reg = registry()
    reg.publish(makePrimitive('a1', { description: 'red' }))
    reg.publish(makePrimitive('b1', { description: 'blue' }))
    const first = namesOf(reg, 'red blue')   // 2 and 2: the order of publishing
    reg.publish(makePrimitive('c1', { description: 'red' }))
    reg.publish(makePrimitive('d1', { description: 'red' }))
    const second = namesOf(reg, 'red blue')  // 4 live: blue weighs 4, red 1
    reg.deprecate('c1'); reg.deprecate('d1')
    return first === 'a1,b1' && second === 'b1,a1,c1,d1' && namesOf(reg, 'red blue') === 'a1,b1'
  })

  console.log(`\n  ${passed} passed, ${failed} failed\n`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 }).catch(e => {
  console.error(e)
  process.exit(1)
})
