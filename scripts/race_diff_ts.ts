// The TypeScript race on the cases of scripts/race_diff.py.
import { TICK_MS, now, reset, runOut, runTo } from './diff_clock';
import { readFileSync } from 'node:fs';
import { race } from '../implementations/typescript/level-1/race/index';

type Case = { settled: boolean; makes: string; uses: { start: number; work: string[] }[] };

let unhandled = ''; // failures nobody took, of the case being played
process.on('unhandledRejection', (why) => { unhandled += ` unhandled: ${why}`; });

(async () => {
  const rows: string[] = [];
  for (const c of JSON.parse(readFileSync(0, 'utf8')) as Case[]) {
    reset();
    unhandled = '';
    const out = c.uses.map((): string[] => []);
    const called = c.uses.map((): string[] => []);
    const ended = c.uses.map((): string[] => []); // by place, so holes where nothing finished
    const functions = [...c.makes].map((make, i) => {
      // A failure throws the bare number, 0 too: what was thrown must come out as it is.
      const end = (u: number): number => {
        const kind = c.uses[u].work[i].slice(0, 2);
        ended[u][i] = `${ended[u][i] ?? ''}${kind}${i}@${now() - c.uses[u].start}`;
        if (kind === 'er') throw i;
        return i;
      };
      const wait = (u: number): Promise<void> => new Promise((r) => { if (c.uses[u].work[i] !== '-') setTimeout(r, Number(c.uses[u].work[i].slice(2)) * TICK_MS); });
      const call = (u: number): boolean => { called[u].push(`${i}@${now()}`); return c.uses[u].work[i].slice(2) === '0'; };
      if (make === 't') { // something to wait for that is no Promise
        return (u: number): Promise<number> => {
          const work = (call(u) ? Promise.resolve() : wait(u)).then(() => end(u));
          return { then: (ok: () => void, not: () => void) => work.then(ok, not) } as unknown as Promise<number>;
        };
      }
      return make === 'p'
        ? (u: number): number | Promise<number> => (call(u) ? end(u) : wait(u).then(() => end(u)))
        : async (u: number): Promise<number> => { if (!call(u)) await wait(u); return end(u); };
    });
    const raced = c.settled ? race.settled(...functions) : race(...functions);
    for (const [u, { start }] of c.uses.entries()) {
      await runTo(start);
      const end = (said: string): void => { out[u].push(said === 'refused' ? said : `${said}@${now() - start}`); };
      try {
        raced(u).then((v) => end(`ok${v}`), (e) => end(typeof e === 'number' ? `er${e}` : e instanceof TypeError ? 'refused' : String(e)));
      } catch (e) {
        end(`thrown at the caller: ${e}`);
      }
    }
    await runOut();
    rows.push((c.makes === '' ? out[0].join(' ') || '-' : c.uses.map(({ start, work }, u) => {
      const fault = [...called[u]].sort().join() === work.map((_, i) => `${i}@${start}`).join() ? '' : ` called ${called[u]}`;
      return `${out[u].join(' ') || '-'} | ${ended[u].filter(Boolean).join(' ')}${fault}`;
    }).join(' ; ')) + unhandled);
  }
  process.stdout.write(JSON.stringify(rows));
})();
