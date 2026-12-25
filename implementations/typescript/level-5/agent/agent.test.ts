/**
 * agent --- Level 5 test suite
 */

import { agent, type Agent, type AgentConfig, type ToolConfig, type PlanStep } from './agent'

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

function echoTool(): ToolConfig {
  return {
    name: 'echo',
    description: 'Echo the input back',
    execute: (input) => input.task ?? input,
    cost: 1,
  }
}

function mathTool(): ToolConfig {
  return {
    name: 'math',
    description: 'Perform math: add, multiply',
    execute: (input) => {
      const op = input.op as string
      const a = input.a as number ?? 0
      const b = input.b as number ?? 0
      if (op === 'add') return a + b
      if (op === 'multiply') return a * b
      return 0
    },
    cost: 2,
  }
}

function failTool(): ToolConfig {
  return {
    name: 'fail',
    description: 'Always fails',
    execute: () => { throw new Error('Tool failure') },
    cost: 0,
  }
}

function minimalConfig(overrides: Partial<AgentConfig> = {}): AgentConfig {
  return {
    name: 'test-agent',
    tools: [echoTool()],
    ...overrides,
  }
}

async function run() {
  console.log('\nagent --- Level 5\n')

  // ---- Task execution ----

  await test('executes a simple task using default planner', async () => {
    const a = agent(minimalConfig())
    const result = await a.run('echo hello')
    return result.ok === true && result.result !== undefined
  })

  await test('returns result from tool execution', async () => {
    const a = agent(minimalConfig({
      tools: [echoTool()],
      planner: {
        plan: (task, tools) => [
          { name: 'step1', tool: 'echo', input: { task } },
        ],
      },
    }))
    const result = await a.run('test task')
    return result.ok === true && String(result.result).includes('test task')
  })

  await test('handles task with custom planner', async () => {
    const a = agent(minimalConfig({
      tools: [mathTool()],
      planner: {
        plan: () => [
          { name: 'compute', tool: 'math', input: { op: 'add', a: 3, b: 7 } },
        ],
      },
    }))
    const result = await a.run('compute 3+7')
    return result.ok === true && result.result === 10
  })

  // ---- Tool calling ----

  await test('calls the correct tool based on plan', async () => {
    const calls: string[] = []
    const a = agent(minimalConfig({
      tools: [
        { name: 'toolA', description: 'A', execute: () => { calls.push('A'); return 'a' }, cost: 0 },
        { name: 'toolB', description: 'B', execute: () => { calls.push('B'); return 'b' }, cost: 0 },
      ],
      planner: {
        plan: () => [
          { name: 's1', tool: 'toolB', input: {} },
        ],
      },
    }))
    await a.run('use toolB')
    return calls.length === 1 && calls[0] === 'B'
  })

  await test('emits tool:call and tool:result events', async () => {
    const events: string[] = []
    const a = agent(minimalConfig({
      planner: {
        plan: () => [{ name: 's1', tool: 'echo', input: { task: 'x' } }],
      },
    }))
    a.on('tool:call', () => events.push('call'))
    a.on('tool:result', () => events.push('result'))
    await a.run('test')
    return events.includes('call') && events.includes('result')
  })

  await test('handles tool failure gracefully', async () => {
    const a = agent(minimalConfig({
      tools: [failTool()],
      planner: {
        plan: () => [{ name: 's1', tool: 'fail', input: {} }],
      },
    }))
    const result = await a.run('fail task')
    return result.ok === false && result.error !== undefined
  })

  // ---- Planning ----

  await test('planner receives memory snapshot', async () => {
    let receivedMemory = false
    const a = agent(minimalConfig({
      planner: {
        plan: (_task, _tools, memory) => {
          receivedMemory = memory !== undefined && typeof memory.size === 'number'
          return [{ name: 's1', tool: 'echo', input: { task: 'x' } }]
        },
      },
    }))
    await a.run('test')
    return receivedMemory
  })

  await test('limits plan steps to maxSteps', async () => {
    const calls: string[] = []
    const a = agent(minimalConfig({
      tools: [{
        name: 'track', description: 't',
        execute: () => { calls.push('called'); return 'ok' },
        cost: 0,
      }],
      planner: {
        maxSteps: 2,
        plan: () => {
          // Try to generate more steps than allowed
          return [
            { name: 's1', tool: 'track', input: {} },
            { name: 's2', tool: 'track', input: {}, dependsOn: ['s1'] },
            { name: 's3', tool: 'track', input: {}, dependsOn: ['s2'] },
            { name: 's4', tool: 'track', input: {}, dependsOn: ['s3'] },
          ]
        },
      },
    }))
    await a.run('test')
    // Only 2 steps should have been executed (maxSteps: 2 in planner config)
    return calls.length === 2
  })

  await test('emits plan event with steps', async () => {
    let planEvent: { task: string; steps: PlanStep[] } | null = null
    const a = agent(minimalConfig({
      planner: {
        plan: () => [{ name: 's1', tool: 'echo', input: { task: 'x' } }],
      },
    }))
    a.on('plan', (data) => { planEvent = data })
    await a.run('my task')
    const pe = planEvent as { task: string; steps: PlanStep[] } | null
    return pe !== null && pe.task === 'my task' && pe.steps.length === 1
  })

  // ---- Memory ----

  await test('stores task in memory', async () => {
    const a = agent(minimalConfig({
      planner: {
        plan: () => [{ name: 's1', tool: 'echo', input: { task: 'x' } }],
      },
    }))
    await a.run('remember this')
    const mem = a.memory()
    return mem.size > 0 && mem.entries.some(e => e.key === 'task' && e.value === 'remember this')
  })

  await test('stores tool results in memory as observations', async () => {
    const a = agent(minimalConfig({
      planner: {
        plan: () => [{ name: 's1', tool: 'echo', input: { task: 'data' } }],
      },
    }))
    await a.run('observe')
    const mem = a.memory()
    return mem.entries.some(e => e.type === 'observation')
  })

  await test('memory persists across runs', async () => {
    const a = agent(minimalConfig({
      planner: {
        plan: () => [{ name: 's1', tool: 'echo', input: { task: 'x' } }],
      },
    }))
    await a.run('task 1')
    await a.run('task 2')
    const mem = a.memory()
    // Should have entries from both runs
    const tasks = mem.entries.filter(e => e.key === 'task')
    return tasks.length === 2
  })

  // ---- Safety limits ----

  await test('enforces cost limit', async () => {
    const a = agent(minimalConfig({
      tools: [{
        name: 'expensive', description: 'costly',
        execute: () => 'done',
        cost: 100,
      }],
      planner: {
        plan: () => [
          { name: 's1', tool: 'expensive', input: {} },
          { name: 's2', tool: 'expensive', input: {}, dependsOn: ['s1'] },
        ],
      },
      safety: { maxCost: 50 },
    }))
    const result = await a.run('expensive task')
    // First step costs 100 which exceeds maxCost of 50
    return result.ok === false && result.error!.includes('Cost limit')
  })

  await test('enforces step limit', async () => {
    let callCount = 0
    const a = agent(minimalConfig({
      tools: [{
        name: 'step', description: 's',
        execute: () => { callCount++; return 'ok' },
        cost: 0,
      }],
      planner: {
        plan: () => [
          { name: 's1', tool: 'step', input: {} },
          { name: 's2', tool: 'step', input: {}, dependsOn: ['s1'] },
          { name: 's3', tool: 'step', input: {}, dependsOn: ['s2'] },
        ],
      },
      safety: { maxSteps: 2 },
    }))
    const result = await a.run('many steps')
    // Should fail after 2 steps
    return result.ok === false && result.error!.includes('Step limit')
  })

  await test('enforces tool allowlist', async () => {
    const a = agent(minimalConfig({
      tools: [echoTool(), mathTool()],
      planner: {
        plan: () => [{ name: 's1', tool: 'math', input: { op: 'add', a: 1, b: 2 } }],
      },
      safety: { allowedTools: ['echo'] },
    }))
    const result = await a.run('use math')
    return result.ok === false && result.error!.includes('not in the allowed tools')
  })

  await test('enforces time limit', async () => {
    const a = agent(minimalConfig({
      tools: [{
        name: 'slow', description: 'slow tool',
        execute: async () => {
          await new Promise(r => setTimeout(r, 200))
          return 'done'
        },
        cost: 0,
      }],
      planner: {
        plan: () => [
          { name: 's1', tool: 'slow', input: {} },
          { name: 's2', tool: 'slow', input: {}, dependsOn: ['s1'] },
        ],
      },
      safety: { maxTimeMs: 100 },
    }))
    const result = await a.run('slow task')
    return result.ok === false && result.error!.includes('Time limit')
  })

  // ---- Status and lifecycle ----

  await test('status returns idle before run', () => {
    const a = agent(minimalConfig())
    const s = a.status()
    return s.state === 'idle' && s.name === 'test-agent'
  })

  await test('status returns idle after run completes', async () => {
    const a = agent(minimalConfig({
      planner: {
        plan: () => [{ name: 's1', tool: 'echo', input: { task: 'x' } }],
      },
    }))
    await a.run('test')
    return a.status().state === 'idle'
  })

  await test('stop prevents further execution', async () => {
    const a = agent(minimalConfig())
    a.stop()
    const result = await a.run('test')
    return result.ok === false && result.error!.includes('stopped')
  })

  await test('tracks total cost', async () => {
    const a = agent(minimalConfig({
      tools: [{ name: 'paid', description: 'p', execute: () => 'ok', cost: 5 }],
      planner: {
        plan: () => [{ name: 's1', tool: 'paid', input: {} }],
      },
    }))
    await a.run('test')
    return a.status().totalCost === 5
  })

  await test('tracks steps completed', async () => {
    const a = agent(minimalConfig({
      planner: {
        plan: () => [{ name: 's1', tool: 'echo', input: { task: 'x' } }],
      },
    }))
    await a.run('test')
    return a.status().stepsCompleted === 1
  })

  // ---- Event unsubscribe ----

  await test('on() returns working unsubscribe function', async () => {
    const calls: number[] = []
    const a = agent(minimalConfig({
      planner: {
        plan: () => [{ name: 's1', tool: 'echo', input: { task: 'x' } }],
      },
    }))
    const unsub = a.on('complete', () => calls.push(1))
    await a.run('test1')
    unsub()
    await a.run('test2')
    return calls.length === 1
  })

  // ---- Found while writing the agent's guardrails as rules (29 Nov 2026) ----

  function planned(tools: any[], steps: string[], safety: any) {
    return agent(minimalConfig({ tools, safety,
      planner: { plan: () => steps.map((tool, k) => ({ name: `s${k}`, tool, input: { k }, ...(k ? { dependsOn: [`s${k - 1}`] } : {}) })) } }))
  }

  await test('a call that would pass the cost limit does not run', async () => {
    let calls = 0
    const a = planned([{ name: 'paid', description: '', cost: 4, execute: () => { calls++; return {} } }], ['paid', 'paid', 'paid'], { maxCost: 10 })
    const r = await a.run('t')
    return r.ok === false && calls === 2 && a.status().totalCost === 8
  })

  await test('a denied tool never runs', async () => {
    let ran = false
    const a = planned([{ name: 'rm', description: '', execute: () => { ran = true; return {} } }], ['rm'], { deniedTools: ['rm'] })
    const r = await a.run('t')
    return r.ok === false && !ran
  })

  await test('a failed try costs and counts', async () => {
    let n = 0
    const a = planned([{ name: 'flaky', description: '', cost: 3, execute: () => { if (n++ === 0) throw new Error('once'); return {} } }], ['flaky'], { maxRetries: 1 })
    const r = await a.run('t')
    return r.ok === true && a.status().totalCost === 6 && a.status().stepsCompleted === 2
  })

  // 6 Dec 2026: the default was 1 try more here, 3 in Python, 0 in Go, and every try is billed: one
  // failing tool was called, and paid for, twice.
  await test('a failing tool is called once unless retries are asked for', async () => {
    let n = 0
    const bad = { name: 'bad', description: '', cost: 2, execute: () => { n++; throw new Error('fail') } }
    const a = planned([bad], ['bad'], {})
    const r = await a.run('t')
    const once = r.ok === false && n === 1 && a.status().totalCost === 2
    n = 0
    const b = planned([bad], ['bad'], { maxRetries: 2 })
    await b.run('t')
    return once && n === 3 && b.status().totalCost === 6
  })

  // ---- Summary ----
  // Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
  // twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
  // when one unsubscribe was called twice.
  await test('one unsubscribe called twice leaves the other subscription', async () => {
    let n = 0
    const f = () => { n++ }
    const a = agent(minimalConfig({ planner: { plan: () => [{ name: 's1', tool: 'echo', input: { task: 'x' } }] } }))
    const u = a.on('tool:call', f); a.on('tool:call', f); u(); u()
    await a.run('test')
    return n === 1
  })

  // Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
  await test('a listener that throws does not stop the others or the call', async () => {
    let n = 0
    const f = () => { n++ }
    const bad = () => { throw new Error('listener fault') }
    const a = agent(minimalConfig({ planner: { plan: () => [{ name: 's1', tool: 'echo', input: { task: 'x' } }] } }))
    a.on('tool:call', bad); a.on('tool:call', f)
    await a.run('test')
    return n === 1
  })

  // Added 29 Nov 2026: the list is copied before it is gone over, so a listener that unsubscribes itself
  // does not make the next one skipped.
  await test('a listener that unsubscribes itself does not make the next one skipped', async () => {
    let n = 0
    const f = () => { n++ }
    let u = () => {}
    const self = () => { u() }
    const a = agent(minimalConfig({ planner: { plan: () => [{ name: 's1', tool: 'echo', input: { task: 'x' } }] } }))
    u = a.on('tool:call', self); a.on('tool:call', f)
    await a.run('test')
    return n === 1
  })

  // Until 25 Dec 2026 this ended the whole program with an unhandled rejection.
  await test('an async listener that rejects is like one that throws', async () => {
    const lost: unknown[] = []
    const hear = (e: unknown) => { lost.push(e) }
    process.on('unhandledRejection', hear)
    const a = agent(minimalConfig())
    a.on('tool:call', async () => { throw new Error('the log server is down') })
    const r = await a.run('test')
    await new Promise((r) => setTimeout(r, 5))
    process.off('unhandledRejection', hear)
    return r.ok && lost.length === 0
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
