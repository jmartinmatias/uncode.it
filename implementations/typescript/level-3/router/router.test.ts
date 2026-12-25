/**
 * router — Level 3 test suite
 */

import { router } from './router'

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) {
      console.log(`  ✓ ${name}`)
      passed++
    } else {
      console.error(`  ✗ ${name} — returned false`)
      failed++
    }
  } catch (e) {
    console.error(`  ✗ ${name} — threw: ${e}`)
    failed++
  }
}

async function run() {
  console.log('\nrouter — Level 3\n')

  // ── Exact string match ────────────────────────────────────────────────────
  await test('exact string match routes to correct handler', async () => {
    const r = router<string, string>()
      .route('/users', () => 'users list')
      .route('/home', () => 'home')
      .build()

    const result = await r.handle('/users')
    return result.kind === 'ok' && result.value === 'users list'
  })

  await test('exact string — no match returns error', async () => {
    const r = router<string, string>()
      .route('/users', () => 'users')
      .build()

    const result = await r.handle('/unknown')
    return result.kind === 'err'
  })

  // ── Path params ───────────────────────────────────────────────────────────
  await test('path params extracted and passed to handler', async () => {
    const r = router<string, string>()
      .route('/users/:id', (_, params) => `user-${params.id}`)
      .build()

    const result = await r.handle('/users/42')
    return result.kind === 'ok' && result.value === 'user-42'
  })

  await test('multiple path params extracted', async () => {
    const r = router<string, string>()
      .route('/users/:userId/posts/:postId', (_, params) =>
        `user=${params.userId},post=${params.postId}`,
      )
      .build()

    const result = await r.handle('/users/99/posts/7')
    return result.kind === 'ok' && result.value === 'user=99,post=7'
  })

  await test('path param pattern does not match different structure', async () => {
    const r = router<string, string>()
      .route('/users/:id', () => 'matched')
      .build()

    const result = await r.handle('/users/42/extra')
    return result.kind === 'err'
  })

  // ── match() returns handler and params ────────────────────────────────────
  await test('match() returns Ok with handler and params', () => {
    const r = router<string, string>()
      .route('/items/:id', (_, p) => p.id)
      .build()

    const m = r.match('/items/abc')
    if (m.kind === 'err') return false
    return typeof m.value.handler === 'function' && m.value.params.id === 'abc'
  })

  await test('match() returns Err with NO_MATCH reason when nothing matches', () => {
    const r = router<string, string>()
      .route('/users', () => 'users')
      .build()

    const m = r.match('/nope')
    return m.kind === 'err' && m.error.reason === 'NO_MATCH'
  })

  // ── Regex match ───────────────────────────────────────────────────────────
  await test('regex pattern match', async () => {
    const r = router<string, string>()
      .route(/^\/api\/v\d+\//, () => 'api versioned')
      .build()

    const result = await r.handle('/api/v2/users')
    return result.kind === 'ok' && result.value === 'api versioned'
  })

  await test('regex with capture groups — groups exposed as _0, _1, ...', async () => {
    const r = router<string, string>()
      .route(/^\/items\/(\w+)$/, (_, params) => `item=${params['_0']}`)
      .build()

    const result = await r.handle('/items/foo')
    return result.kind === 'ok' && result.value === 'item=foo'
  })

  // ── Predicate match ───────────────────────────────────────────────────────
  await test('predicate function match', async () => {
    const r = router<number, string>()
      .route((n) => n > 100, () => 'big number')
      .route((n) => n > 0, () => 'small positive')
      .build()

    const r1 = await r.handle(200)
    const r2 = await r.handle(5)
    return r1.kind === 'ok' && r1.value === 'big number' && r2.kind === 'ok' && r2.value === 'small positive'
  })

  // ── Fallback ──────────────────────────────────────────────────────────────
  await test('fallback called when no routes match', async () => {
    const r = router<string, string>()
      .route('/known', () => 'known')
      .fallback(() => 'fallback response')
      .build()

    const result = await r.handle('/unknown')
    return result.kind === 'ok' && result.value === 'fallback response'
  })

  await test('no fallback + no match returns error Result', async () => {
    const r = router<string, string>()
      .route('/a', () => 'a')
      .build()

    const result = await r.handle('/z')
    return result.kind === 'err' && result.error instanceof Error
  })

  // ── First route wins ──────────────────────────────────────────────────────
  await test('first matching route wins', async () => {
    const r = router<string, string>()
      .route('/path', () => 'first')
      .route('/path', () => 'second')
      .build()

    const result = await r.handle('/path')
    return result.kind === 'ok' && result.value === 'first'
  })

  // ── Handler receives params ───────────────────────────────────────────────
  await test('handler receives input and params', async () => {
    const r = router<string, { input: string; id: string }>()
      .route('/users/:id', (input, params) => ({ input, id: params.id }))
      .build()

    const result = await r.handle('/users/777')
    return (
      result.kind === 'ok' &&
      result.value.input === '/users/777' &&
      result.value.id === '777'
    )
  })

  // ── Immutability ──────────────────────────────────────────────────────────
  await test('builder is immutable — adding routes returns new builder', async () => {
    const base = router<string, string>().route('/a', () => 'a')
    const extended = base.route('/b', () => 'b')

    const r1 = base.build()
    const r2 = extended.build()

    const res1 = await r1.handle('/b')
    const res2 = await r2.handle('/b')

    // Base builder should NOT see /b
    return res1.kind === 'err' && res2.kind === 'ok' && res2.value === 'b'
  })

  await test('fallback addition is immutable', async () => {
    const base = router<string, string>().route('/a', () => 'a')
    const withFallback = base.fallback(() => 'fallback')

    const r1 = base.build()
    const r2 = withFallback.build()

    const res1 = await r1.handle('/z')
    const res2 = await r2.handle('/z')

    return res1.kind === 'err' && res2.kind === 'ok' && res2.value === 'fallback'
  })

  // ── Handler error propagation ─────────────────────────────────────────────
  await test('handler exception captured as Err Result', async () => {
    const r = router<string, string>()
      .route('/boom', () => {
        throw new Error('handler exploded')
      })
      .build()

    const result = await r.handle('/boom')
    return result.kind === 'err' && result.error.message === 'handler exploded'
  })

  // ── Async handler ─────────────────────────────────────────────────────────
  await test('async handler works', async () => {
    const r = router<string, string>()
      .route('/async', async () => {
        await new Promise((resolve) => setTimeout(resolve, 1))
        return 'async result'
      })
      .build()

    const result = await r.handle('/async')
    return result.kind === 'ok' && result.value === 'async result'
  })

  // ── Summary ───────────────────────────────────────────────────────────────
  // Found while writing the router's rules (29 Nov 2026, BUGS rows 219-226).
  await test('a path pattern matches * as written, and a name may hold _', async () => {
    const r = router<string, string>().route('/a*/:user_id', (_i, p) => p.user_id).build()
    const hit = await r.handle('/a*/9')
    const miss = await r.handle('/aaa/9')
    return hit.kind === 'ok' && hit.value === '9' && miss.kind === 'err'
  })

  await test('a named regex group is given once', async () => {
    const r = router<string, Record<string, string>>().route(/^\/u\/(?<id>\d+)\/(\w+)$/, (_i, p) => p).build()
    const m = await r.handle('/u/7/x')
    return m.kind === 'ok' && JSON.stringify(m.value) === JSON.stringify({ id: '7', _1: 'x' })
  })

  await test('a parameter check that fails passes to the next route', async () => {
    const r = router<string, string>()
      .route('/users/:id', (_i, p) => `by id ${p.id}`, { id: (v) => /^\d+$/.test(v) })
      .route('/users/:name', (_i, p) => `by name ${p.name}`)
      .build()
    const a = await r.handle('/users/42'); const b = await r.handle('/users/me')
    return a.kind === 'ok' && a.value === 'by id 42' && b.kind === 'ok' && b.value === 'by name me'
  })

  await test('a mounted router gets the rest of the path, and its fallback keeps its prefix', async () => {
    const api = router<string, string>().route('/', () => 'api root').route('/users/:id', (_i, p) => `user ${p.id}`)
    const r = router<string, string>().mount('/api', api).route('/apix', () => 'apix').build()
    const vals = await Promise.all(['/api/users/3', '/api', '/apix', '/api/nothing'].map((x) => r.handle(x)))
    const kept = router<string, string>().mount('/api', router<string, string>().fallback(() => 'api 404'))
      .route('/api/late', () => 'late').build()
    const late = await kept.handle('/api/late')
    return vals.map((v) => (v.kind === 'ok' ? v.value : 'err')).join() === 'user 3,api root,apix,err' &&
      late.kind === 'ok' && late.value === 'api 404'
  })

  console.log(`\n${passed} passed, ${failed} failed`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
