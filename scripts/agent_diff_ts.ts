// The TypeScript agent on the cases of scripts/agent_diff.py.
import { readFileSync } from 'node:fs';
import { agent } from '../implementations/typescript/level-5/agent/agent';

type Tool = { cost: number; allowed: boolean; fails: string };
type Case = { maxCost: number; maxSteps: number; tries: number; tools: Tool[]; plan: number[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    const calls: number[] = [];
    const seen = new Map<number, number>();
    const tools = c.tools.map((t, i) => ({
      name: `t${i}`, description: '', cost: t.cost,
      execute: () => {
        const n = seen.get(i) ?? 0;
        seen.set(i, n + 1);
        calls.push(i);
        if (t.fails[n] === '1') throw new Error(`fail:${i}`);
        return {};
      },
    }));
    const a = agent({
      name: 'diff', tools,
      planner: { maxSteps: 100, plan: () => c.plan.map((t, k) => ({ name: `s${k}`, tool: `t${t}`, input: { k }, ...(k ? { dependsOn: [`s${k - 1}`] } : {}) })) },
      safety: { maxCost: c.maxCost, maxSteps: c.maxSteps, maxRetries: c.tries - 1, maxTimeMs: 1e9,
                allowedTools: c.tools.flatMap((t, i) => (t.allowed ? [`t${i}`] : [])) },
    } as any);
    const r = await a.run('task');
    const end = r.ok ? 'ok'
      : r.safety ? (r.safety.reason === 'denied' ? `denied:${r.safety.tool.slice(1)}` : r.safety.reason)
      : /fail:(\d+)/.test(r.error ?? '') ? `failed:${/fail:(\d+)/.exec(r.error!)![1]}` : `?${r.error}`;
    out.push(`${calls.join(',')} | ${a.status().totalCost} | ${end}`);
  }
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
})();
