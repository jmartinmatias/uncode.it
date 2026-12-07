// The TypeScript registry on the cases of scripts/registry_diff.py.
import { readFileSync } from 'node:fs';
import { registry } from '../implementations/typescript/level-7/registry/registry';

type Case = { max: number; ops: any[][] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const nameOf = (n: number) => (n === 0 ? '' : n >= 90 && n < 100 ? `c:${n}` : String(n));
const num = (s: string) => Number(s);
const show = (e: any) => `${num(e.primitive.name)}/${e.primitive.lang.slice(1)}`;
const showAll = (es: any[]) => es.map(show).join(',') || '-';
const showNums = (xs: string[]) => xs.map(num).join(',') || '-';
const out: string[] = [];
for (const c of cases) {
  const reg = registry({ maxResults: c.max });
  const said: string[] = [];
  for (const op of c.ops) {
    switch (op[0]) {
      case 'p':
        try {
          reg.publish({ name: nameOf(op[1]), level: op[3], lang: `L${op[2]}`, version: 1, composesFrom: op[4].map(nameOf),
            tags: op[5].map((t: number) => String(t)), description: '' });
          said.push('ok');
        } catch { said.push('bad'); }
        break;
      case 'f': said.push(showAll(reg.find(op.slice(1).join(' ')))); break;
      case 'r': { const e = reg.resolve(nameOf(op[1]), op[2] === '-' ? undefined : `L${op[2]}`); said.push(e ? show(e) : '-'); break; }
      case 'x': said.push(String(reg.deprecate(nameOf(op[1])))); break;
      case 'k': said.push(showNums(reg.checkBreaking(nameOf(op[1]), op[2].map(nameOf)).map((b) => b.dependent))); break;
      case 'e': said.push(showNums(reg.dependents(nameOf(op[1])))); break;
      case 'l': said.push(showAll(reg.list())); break;
      default: { const s = reg.status(); said.push(`${s.totalPrimitives} ${s.deprecated} ${s.totalDependencies}`); }
    }
  }
  out.push(said.join(' ; '));
}
process.stdout.write(JSON.stringify(out), () => process.exit(0));
