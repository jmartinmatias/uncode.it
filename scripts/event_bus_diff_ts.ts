// The TypeScript event bus on the cases of scripts/event_bus_diff.py.
import { readFileSync } from 'node:fs';
import { eventBus } from '../implementations/typescript/level-4/event-bus/event-bus';

type Case = { retries: number; c: number; subs: string[]; topics: string[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    const fails = (j: number, i: number) => (7 * j + 3 * i + c.c) % 4;
    const bus = eventBus({ maxRetries: c.retries, deadLetter: true });
    const tries = new Map<string, number>();
    const order: number[][] = c.subs.map(() => []);
    c.subs.forEach((s, j) => {
      const h = (i: unknown) => {
        const k = `${j}:${i}`;
        if (!tries.has(k)) { tries.set(k, 0); order[j].push(i as number); }
        tries.set(k, tries.get(k)! + 1);
        if (tries.get(k)! <= fails(j, i as number)) throw new Error('not yet');
      };
      if (s.endsWith('!')) bus.subscribeOnce(s.slice(0, -1), h); else bus.subscribe(s, h);
    });
    c.topics.forEach((t, i) => bus.publish(t, i));
    await ((bus as any).flush ? bus.flush() : new Promise((r) => setTimeout(r, 30)));
    out.push(c.subs.map((_, j) => `${j}=${order[j].map((i) => {
      const n = tries.get(`${j}:${i}`)!; return `${i}:${n > fails(j, i) ? 'd' : 'x'}${n}`;
    }).join(',')}`).join(';'));
  }
  process.stdout.write(JSON.stringify(out));
})();
