// The TypeScript federation on the cases of scripts/federation_diff.py.
import { readFileSync } from 'node:fs';
import { federation } from '../implementations/typescript/level-7/federation/federation';

type Case = { strategy: number; max: number; ops: any[][] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const strategies = ['capability', 'load', 'domain'] as const;
const nameOf = (n: number) => (n === 0 ? '' : `f${n}`);
const out: string[] = [];

function fake() {
  const f: any = {
    sick: false,
    async build(lang: string, level: number, primitive: string) {
      if (primitive === 'bad') throw new Error('build failed');
      return { ok: true, lang, level, primitive, attempts: 1 };
    },
    status() { if (f.sick) throw new Error('not answering'); return {}; },
  };
  return f;
}

async function main() {
  for (const c of cases) {
    const fed = federation({ routingStrategy: strategies[c.strategy], maxFactories: c.max });
    const fakes = new Map<string, any>();
    const said: string[] = [];
    for (const op of c.ops) {
      switch (op[0]) {
        case 'a': {
          const f = fake();
          try {
            fed.addFactory(nameOf(op[1]), f, { languages: op[2].map((l: number) => `L${l}`), levels: op[3], ...(op[4] ? { domain: `D${op[4]}` } : {}) });
            fakes.set(nameOf(op[1]), f);
            said.push('ok');
          } catch { said.push('bad'); }
          break;
        }
        case 'd': said.push(String(fed.removeFactory(nameOf(op[1])))); break;
        case 'r': {
          let chosen = '-';
          const unsub = fed.on('request:routed', (e) => { chosen = e.factory.slice(1); });
          await fed.route({ lang: `L${op[1]}`, level: op[2], primitive: op[4] ? 'bad' : 'p', ...(op[3] ? { domain: `D${op[3]}` } : {}) });
          unsub();
          said.push(chosen);
          break;
        }
        case 'h': case 'u': {
          for (const [n, f] of fakes) f.sick = op[0] === 'h' && op[1].map(nameOf).includes(n);
          const res = await fed.broadcast({ type: op[0] === 'h' ? 'health-check' : 'config-change', payload: {} });
          said.push(res.map((r) => `${r.factory.slice(1)}:${r.applied ? 1 : 0}`).join(',') || '-');
          break;
        }
        case 's': { const s = fed.status(); said.push(`${s.factories} ${s.healthy} ${s.degraded} ${s.offline} ${s.totalBuilds}`); break; }
        default: said.push(fed.factories().map((n) => n.slice(1)).join(',') || '-');
      }
    }
    out.push(said.join(' ; '));
  }
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
}
main();
