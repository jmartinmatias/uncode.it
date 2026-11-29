// The TypeScript keeper on the cases of scripts/keeper_diff.py: reads them as JSON, writes the answers as JSON.
// A death is what it leaves in the log: the start written and nothing after it (a throw would be recorded as a failure).
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import * as gate from '../implementations/typescript/level-3/gate/index';
import * as keeper from '../implementations/typescript/level-4/keeper/index';

const { work, rules, cases } = JSON.parse(readFileSync(0, 'utf8')) as { work: string; rules: keeper.Rules; cases: { start: string; events: string[] }[] };
const answers = cases.map((c, n) => {
  const path = join(work, `ts-${n}.json`);
  keeper.init(path);
  const id = keeper.request(path, rules, 'agent:a', 'act', c.start === 'waiting' ? 'money' : 'free');
  return c.events.map((e) => {
    let made = 0;
    try {
      if (e === 'r+') keeper.resolve(path, rules, id, 'person:ops', { done: 'it is there' });
      else if (e === 'r-') keeper.resolve(path, rules, id, 'person:ops', { failed: 'it is not' });
      else if (e[0] === 'x') {
        const q = keeper.find(path, rules, id);
        if (q.status === 'allowed') keeper.update(path, (log) => gate.start(rules, log, id, keeper.now(log)));
      } else {
        const [limit, outs] = e.slice(1).split(':');
        keeper.act(path, rules, id, () => { made++; if (outs[made - 1] !== '+') throw new Error(`attempt ${made} failed`); return made; }, undefined, { attempts: Number(limit) });
      }
    } catch (err) {
      if (!(err instanceof keeper.KeeperError)) throw err;
    }
    return keeper.find(path, rules, id).status + '/' + (e[0] === 'x' ? '?' : String(made));
  });
});
process.stdout.write(JSON.stringify(answers));
