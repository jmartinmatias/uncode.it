// The TypeScript pipeline on the cases of scripts/pipeline_diff.py.
import { readFileSync } from 'node:fs';
import { pipeline } from '../implementations/typescript/level-3/pipeline/pipeline';

type Case = { input: number; stages: string[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const pass = { kind: 'ok', isOk: () => true, getOrElse: (v: unknown) => v, getErrors: () => [] } as any;
const fail = { kind: 'err', isOk: () => false, getOrElse: (v: unknown) => v, getErrors: () => ['invalid'] } as any;
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    const marks: string[] = [];
    let b: any = pipeline<number>();
    c.stages.forEach((w, i) => {
      const [f, a, r, v, rb] = w.split(',');
      const fails = Number(f), add = Number(a);
      let count = 0;
      b = b.stage(`s${i}`, (x: unknown) => {
        marks.push(`t${i}`); count++;
        if (count <= fails) throw new Error('not yet');
        return (x as number) + add;
      }, {
        retry: Number(r),
        validate: () => (v === 'v' ? pass : fail),
        ...(rb === 'r' ? { rollback: () => { marks.push(`u${i}`); } } : {}),
      });
    });
    const p = b.build();
    p.on('stage:start', (d: any) => { marks.push(`s${d.stage.slice(1)}`); });
    p.on('stage:complete', (d: any) => { marks.push(`d${d.stage.slice(1)}`); });
    const res: any = await p.run(c.input);
    const said = res.kind === 'ok' ? `ok${res.value}` : `err${res.error.stage.slice(1)}@${res.error.input}`;
    out.push(`${said}/${marks.join(',')}`);
  }
  process.stdout.write(JSON.stringify(out));
})();
