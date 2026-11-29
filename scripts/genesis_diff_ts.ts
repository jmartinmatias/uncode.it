// The TypeScript genesis on the cases of scripts/genesis_diff.py.
import { readFileSync } from 'node:fs';
import { genesis, initialPrimitives } from '../implementations/typescript/level-7/genesis/genesis';

const WORDS = ['the', 'with', 'build', 'and', 'ledger', 'invoice', 'payment', 'audit', 'report', 'account',
  'queue', 'cache', 'retry', 'stream', 'signal', 'budget'];
type Case = { max: number; names: string[]; texts: string[]; ops: any[][] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const num = (w: string) => (w === 'domain-core' ? 'dc' : String(WORDS.indexOf(w.toLowerCase())));

function show(a: any): string {
  const subs: string[][] = a.subsystems.map((s: any) => s.mappedPrimitives);
  const mapped = subs.map((s) => s.map(num).join('.') || '-').join(',');
  const covered = subs.filter((s) => s.length > 0).length;
  return `${mapped} ${covered}/${subs.length} ${a.gaps.length} ${initialPrimitives(a).map(num).join('.') || '-'}`;
}

async function main() {
  const out: string[] = [];
  for (const c of cases) {
    const g = genesis({ knownPrimitives: c.names, maxSpawned: c.max });
    const said: string[] = [];
    for (let k = 0; k < c.ops.length; k++) {
      const op = c.ops[k];
      if (op[0] === 's') {
        const s = g.status();
        said.push(`${s.spawned} ${s.totalSubsystems} ${s.totalGaps}`);
        continue;
      }
      try {
        const a = op[0] === 'a' ? g.analyze(c.texts[k]) : (await g.spawn(c.texts[k])).analysis;
        said.push(a.subsystems.length === 0 ? 'bad' : show(a));
      } catch {
        said.push('bad');
      }
    }
    out.push(said.join(' ; '));
  }
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
}
main();
