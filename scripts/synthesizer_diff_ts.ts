// The TypeScript synthesizer on the cases of scripts/synthesizer_diff.py.
import { readFileSync } from 'node:fs';
import { createSynthesizer } from '../implementations/typescript/level-9/synthesizer/synthesizer';
import type { HybridAbstraction, Isomorphism, SynthesisGap } from '../implementations/typescript/level-9/synthesizer/synthesizer';

type D = { id: number; prims: { name: number; props: number[] }[]; rels: number[][] };
type Case = { th: number; nv: number; cap: number; snaps: number; doms: D[]; ops: any[][] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const n = (s: string) => s.slice(1);
const th = (x: number) => Math.round(x * 1000);

const showIsos = (isos: readonly Isomorphism[]) =>
  isos.map((i) => `${n(i.domainA)}>${n(i.domainB)}[${i.mappings.map((m) => `${n(m.primitiveA)}=${n(m.primitiveB)}:${th(m.structuralSimilarity)}`).join(',')}]c${th(i.confidence)}p${i.preserved}e${i.exact ? 1 : 0}`).join('+') || '-';
const showGaps = (gaps: readonly SynthesisGap[]) =>
  gaps.map((g) => `${n(g.sourceDomain)}>${n(g.targetDomain)}:${n(g.analogousConcept)}`).join(',') || '-';
const showAbs = (abs: readonly HybridAbstraction[]) =>
  abs.map((a) => {
    const [from, to, concepts] =
      a.kind === 'fusion' ? [a.sourceDomains[0], a.sourceDomains[1], `${n(a.sourceConcepts[0])}=${n(a.sourceConcepts[1])}`]
      : a.kind === 'bridge' ? [a.fromDomain, a.toDomain, `${n(a.fromConcept)}=${n(a.toConcept)}`]
      : [a.originalDomain, a.targetDomain, n(a.originalConcept)];
    return `${a.kind[0]}:${n(from)}>${n(to)}:${concepts}:${th(a.novelty)}:${th(a.utility)}:${th(a.feasibility)}`;
  }).join(',') || '-';

const out: string[] = [];
for (const c of cases) {
  const s = createSynthesizer({ similarityThreshold: c.th / 1000, noveltyThreshold: c.nv / 1000, maxAbstractions: c.cap, maxSnapshots: c.snaps });
  const said: string[] = [];
  for (const op of c.ops) {
    if (op[0] === 'a') {
      const d = c.doms[op[1]];
      try {
        s.addDomain({
          id: `d${d.id}`, name: 'D',
          primitives: d.prims.map((p) => ({ name: `p${p.name}`, properties: p.props.map((x) => `q${x}`) })),
          relationships: d.rels.map(([a, b, k]) => ({ from: `p${a}`, to: `p${b}`, type: `k${k}` })),
        });
        said.push('ok');
      } catch { said.push('refused'); }
    } else if (op[0] === 'r') {
      said.push(String(s.removeDomain(`d${op[1]}`)));
    } else if (op[0] === 'i') {
      said.push(showIsos(s.findIsomorphisms()));
    } else if (op[0] === 'g') {
      said.push(showGaps(s.identifyGaps()));
    } else if (op[0] === 'x') {
      said.push(showAbs(s.generateAbstractions()));
    } else {
      const snap = s.synthesize();
      said.push(`${showIsos(snap.isomorphisms)} | ${showGaps(snap.gaps)} | ${showAbs(snap.abstractions)} | ${s.snapshots().length}`);
    }
  }
  out.push(said.join(' ; '));
}
process.stdout.write(JSON.stringify(out), () => process.exit(0));
