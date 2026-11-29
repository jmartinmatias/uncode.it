// The TypeScript bug-detector on the cases of scripts/bug_detector_diff.py.
import { readFileSync } from 'node:fs';
import { bugDetector } from '../implementations/typescript/level-4/bug-detector/bug-detector';

type Case = { cooldown: number; threshold: number; reset: number; recover: number; rules: string[]; probes: string[] };
const SEV: Record<string, 'info' | 'warn' | 'critical'> = { i: 'info', w: 'warn', c: 'critical' };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const mode = (r: string) => {
  const m = r.slice(1);
  if (m[0] === 'c') return { consecutive: Number(m.slice(1)) };
  if (m[0] === 'w') { const [s, t] = m.slice(1).split('.').map(Number); return { window: { size: s!, threshold: t! } }; }
  return {};
};
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    let clock = 0, cur = '';
    let alerts: number[] = [], recov: number[] = [];
    const d = bugDetector(
      { type: 'function', fn: () => { if (cur === 'e') throw new Error('down'); return cur; } },
      c.rules.map((r, i) => ({ name: String(i), severity: SEV[r[0]!]!, check: (rd: any) => typeof rd.value === 'string' && rd.value[i] === '1', ...mode(r) })),
      (a) => alerts.push(Number(a.rule)),
      { cooldownMs: c.cooldown, circuitBreaker: { threshold: c.threshold, resetMs: c.reset }, recoveryReadings: c.recover, now: () => clock },
    );
    d.on('recovery', (a) => recov.push(Number(a.rule)));
    const said: string[] = [];
    for (const p of c.probes) {
      const [t, r] = p.split(':');
      clock = Number(t); cur = r!;
      alerts = []; recov = [];
      const reading = await d.check();
      said.push(reading.error?.message === 'circuit open' ? '-' : `${alerts.join(',')}/${recov.join(',')}/${d.state()}`);
    }
    out.push(said.join(' '));
  }
  // Exit only once the output is written: a pipe takes 64 KB at a time.
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
})();
