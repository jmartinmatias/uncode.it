// The TypeScript monitor on the cases of scripts/monitor_diff.py.
import { readFileSync } from 'node:fs';
import { monitor, type Threshold } from '../implementations/typescript/level-3/monitor/monitor';

type Case = { cooldown: number; window: number; thresholds: string[]; readings: string[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const checkOf = (th: string) => {
  const k = Number(th.replace(/[<>!]/g, ''));
  return th[0] === '>' ? (v: unknown) => (v as number) > k : (v: unknown) => (v as number) < k;
};
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    let clock = 0; let v: number | null = null;
    const ths: Record<string, Threshold> = {};
    c.thresholds.forEach((th, i) => { ths[`t${i}`] = { check: checkOf(th), severity: th.endsWith('!') ? 'critical' : 'warning' }; });
    const m = monitor(() => { if (v === null) throw new Error('down'); return v; },
      { thresholds: ths, cooldownMs: c.cooldown, windowSize: c.window, now: () => clock });
    const evs: string[] = [];
    m.on('reading', (r) => { evs.push(`r${r.timestamp}`); });
    m.on('alert', (a) => { evs.push(`a${a.name.slice(1)}@${a.reading.timestamp}`); });
    m.on('recovery', (a) => { evs.push(`v${a.name.slice(1)}`); });
    m.on('error', () => { evs.push(`e${clock}`); });
    for (const o of c.readings) {
      const [t, x] = o.split(':');
      clock = Number(t); v = x === 'x' ? null : Number(x);
      await m.check();
    }
    const hist = m.history().map((r) => `${r.timestamp}:${r.error ? 'x' : r.value}`).join(',');
    out.push(`${evs.join(',')}/${m.status()[0]}/${hist}`);
  }
  process.stdout.write(JSON.stringify(out));
})();
