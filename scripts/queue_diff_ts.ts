// The TypeScript queue on the cases of scripts/queue_diff.py: one consumer whose every message the test ends by hand.
import { readFileSync } from 'node:fs';
import { queue } from '../implementations/typescript/level-3/queue/queue';

type Case = { cap: number; retries: number; events: string[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const settle = async (): Promise<void> => { for (let i = 0; i < 6; i++) await new Promise((r) => setTimeout(r, 0)); };
const show = (xs: unknown[]): string => xs.join(',') || '-';

async function one(c: Case): Promise<string[]> {
  const q = queue<number>({ maxSize: c.cap, maxRetries: c.retries, retryDelayMs: 0 });
  let out: { m: number; ok: () => void; fail: () => void } | null = null;
  const consumed: number[] = [];
  q.consume((m) => new Promise<void>((resolve, reject) => {
    out = { m, ok: () => { out = null; resolve(); }, fail: () => { out = null; reject(new Error('no')); } };
  }));
  q.on('consume', (m) => { consumed.push(m as number); });
  const row: string[] = [];
  for (const e of c.events) {
    try {
      if (e[0] === 'p') q.push(Number(e.slice(1)));
      else if (e[0] === 'b') q.pushBatch(e.slice(1).split(',').map(Number));
      else if (e === 'ok' && out) (out as { ok: () => void }).ok();
      else if (e === 'fail' && out) (out as { fail: () => void }).fail();
      else if (e === 'clear') {
        q.clear();
        if (out) { await settle(); if (out) (out as { ok: () => void }).ok(); } // the handler that was out comes back; the queue ignores it
      }
    } catch { /* full: refused */ }
    await settle();
    const o = out as { m: number } | null;
    row.push(`${q.size()}:${q.peek() ?? '-'}/${o ? o.m : '-'}/${show(consumed)}/${show(q.deadLetter())}`);
  }
  if (out) { (out as { ok: () => void }).ok(); await settle(); }
  return row;
}

(async () => {
  const rows: string[][] = [];
  for (const c of cases) rows.push(await one(c));
  process.stdout.write(JSON.stringify(rows));
})();
