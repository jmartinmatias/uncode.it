// The TypeScript transcender on the cases of scripts/transcender_diff.py.
import { readFileSync } from 'node:fs';
import { createTranscender } from '../implementations/typescript/level-9/transcender/transcender';

type Prim = { name: string; level: number; tags: string[] };
type Case = { strict: number; concepts: string[]; rels: [string, string, string][]; prims: Record<string, Prim>; ops: [string, number][] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
// the number in a name: 'c12-t3' is 12, 'p4' is 4
const num = (s: string) => /^.(\d*)/.exec(s)![1];
const dots = (xs: readonly string[]) => xs.map(num).join('.') || '-';

const out: string[] = [];
for (const c of cases) {
  const t = createTranscender({ mappingStrictness: c.strict });
  for (const [op, n] of c.ops) {
    const p = c.prims[String(n)];
    if (op === 'a') {
      try { t.addPrimitive(p); } catch { /* already there */ }
    } else {
      t.removePrimitive(p.name);
    }
  }
  const o = t.generateSpec({
    name: 'd',
    concepts: c.concepts.map((id) => ({ id })),
    relationships: c.rels.map(([from, to, type]) => ({ from, to, type })),
  });
  out.push([
    'L ' + (o.decomposition.layers.map((l) => dots(l.concepts)).join('|') || '-'),
    'U ' + dots(o.decomposition.unlayered),
    `D ${o.analysis.dropped.length}`,
    'B ' + (o.analysis.concepts.map((x) => `${num(x.id)}=${dots(x.buildsOn)}`).join(',') || '-'),
    'M ' + (o.mappings.map((m) => `${num(m.concept)}>${num(m.primitive)}:${Math.floor(m.similarity * 1e6 + 0.5)}`).join(',') || '-'),
    'N ' + dots(o.unmapped),
    'I ' + (o.items.map((i) => `${num(i.concept)}@${i.layer}<${dots(i.composedFrom)}>${i.mapsTo === null ? '-' : num(i.mapsTo)}`).join(',') || '-'),
  ].join(' ; '));
}
process.stdout.write(JSON.stringify(out), () => process.exit(0));
