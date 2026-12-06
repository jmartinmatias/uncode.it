// The TypeScript record brick on the cases of scripts/record_diff.py.
import { readFileSync } from 'node:fs';
import * as chain from '../implementations/typescript/level-1/chain/index';
import * as record from '../implementations/typescript/level-2/record/index';

type Case = { entries: unknown[]; tamper: [number, unknown] | null; queries: [string, unknown][]; add: unknown };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const plain = (x: unknown): unknown => (x === undefined ? 'undefined' : x);
const attempt = (f: () => unknown): unknown => { try { return f(); } catch { return 'error'; } };
process.stdout.write(JSON.stringify(cases.map((c) => {
  let log = chain.build(c.entries);
  if (c.tamper) log = log.map((l, i) => (i === c.tamper![0] ? { ...l, entry: c.tamper![1] } : l));
  return {
    check: attempt(() => record.check(log)),
    receipt: attempt(() => { const r = record.receipt(log) as any; return { count: r.count, head: r.head, from: plain(r.from), to: plain(r.to), ...(r.records === undefined ? {} : { records: r.records }) }; }),
    by: attempt(() => c.queries.map(([f, v]) => record.by(log, f, v))),
    add: (() => { try { return chain.head(record.add(chain.build(c.entries), c.add)); } catch (e) { return (e as Error).message; } })(),
  };
})));
