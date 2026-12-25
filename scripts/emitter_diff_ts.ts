// The TypeScript emitter on the cases of scripts/emitter_diff.py.
import { readFileSync } from 'node:fs';
import { emit, emitter, off, on, once, type Unsubscribe } from '../implementations/typescript/level-2/emitter/index';

type Case = { budgets: number[]; scripts: string[][]; ops: string[] };
type Events = Record<string, number | null | undefined>;
const NAMES = ['a', '', '__proto__', '*', 'nobody'];

/** Play a case. Its answer is asked for when every case is over: a listener told by the emitter of a later case shows. */
function play(c: Case, i: number): () => string {
  const out: string[] = [], called: number[] = [], offs: Unsubscribe[] = [], left = [...c.budgets];
  const now: string[] = []; // the events being emitted, the innermost last
  let emits = 0, atTheEnd = false;
  const reported = i % 3 !== 0; // one emitter in three has no onError: there the listener writes its error down itself
  const e = emitter<Events>(!reported ? undefined : {
    onError: (error, event) => {
      const f = Number(error instanceof Error ? error.message : error);
      out.push(event === now[now.length - 1] ? `!${f}` : `!${f} at ${event}`);
      if (f % 2) throw new Error('the one who is told of errors fails too');
    },
  });
  const heard = c.scripts.map((script, f) => (d: number | null | undefined): void => {
    if (atTheEnd) { called.push(f); return; }
    out.push(`${f}=${d === undefined ? 'n' : d === null ? 'z' : d}`);
    if (left[f] === 0) return;
    left[f]--;
    for (const s of script) {
      if (s !== '!') { step(s); continue; }
      if (!reported) out.push(`!${f}`);
      throw [f, new Error(String(f)), String(f)][f % 3]; // anything can be thrown, 0 too
    }
  });
  // Every other time the functions the spec names, and between them the methods.
  function step(s: string): void {
    const event = NAMES[Number(s[s.length - 1])], f = heard[Number(s[1])];
    const spec = (offs.length + emits) % 2 === 0;
    switch (s[0]) {
      case '+': offs.push(spec ? on(e, event, f) : e.on(event, f)); break;
      case '1': offs.push(spec ? once(e, event, f) : e.once(event, f)); break;
      case '-': offs[Number(s.slice(1))]?.(); break;
      case 'x': if (spec) off(e, event, f); else e.off(event, f); break;
      case 'X': e.clear(event); break;
      case 'C': e.clear(); break;
      case '?': out.push(`?${s[1]}=${e.listenerCount(event)}`); break;
      default: {
        const data = s[0] === '>' ? emits : s[0] === '~' ? undefined : null;
        emits++;
        now.push(event);
        if (spec) emit(e, event, data); else e.emit(event, data);
        now.pop();
      }
    }
  }
  c.ops.forEach(step);
  atTheEnd = true;
  for (const event of [...NAMES, ...NAMES]) e.emit(event, 0);
  return () => `${out.join(' ')} / ${called.join(' ')}`;
}

process.stdout.write(JSON.stringify((JSON.parse(readFileSync(0, 'utf8')) as Case[]).map(play).map((answer) => answer())));
