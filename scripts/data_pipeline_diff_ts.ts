// The TypeScript data-pipeline on the cases of scripts/data_pipeline_diff.py.
import { readFileSync } from 'node:fs';
import { dataPipeline } from '../implementations/typescript/level-4/data-pipeline/data-pipeline';

type Case = { policy: string; dedup: boolean; loadMod: number; stages: string[]; records: number[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const stage = (s: string) => {
  const k = s[0], n = Number(s.slice(1));
  return { name: s, transform: (v: any) => {
    if (k === 'a') return v + n;
    if (k === 'k') return v % n === 0 ? null : v;
    if (v % n === 0) throw new Error('fail');
    return v;
  } };
};
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    const loaded: number[] = [];
    let given = false;
    const dp = dataPipeline({
      sources: { s: { extract: () => { if (given) return []; given = true; return [...c.records]; } } },
      stages: c.stages.map(stage),
      destinations: { d: { load: (rs: any[]) => { for (const v of rs) { if (v % c.loadMod === 0) throw new Error('load'); loaded.push(v); } } } },
      errorPolicy: (c.policy === 'dead' ? 'dead-letter' : c.policy) as any,
      ...(c.dedup ? { dedupKey: (r: unknown) => String(r) } : {}),
    });
    await dp.start();
    const st = dp.status();
    const dead = dp.deadLetters().map((d) => d.record as number).sort((a, b) => a - b);
    out.push(`${loaded.join(',')} | ${dead.join(',')} | ${st.processed} ${st.failed}`);
  }
  // Exit only once the output is written: a pipe takes 64 KB at a time.
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
})();
