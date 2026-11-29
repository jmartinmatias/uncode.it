// One writer of scripts/mixed_writers.py, in TypeScript: npx tsx writer.ts <log> <who> <count>.
// Files <count> requests on the shared log and prints `ACK <id>` after each one is written.
import { writeSync } from 'node:fs';
import * as keeper from '../../implementations/typescript/level-4/keeper/index';

const [log, who, count] = [process.argv[2], process.argv[3], Number(process.argv[4])];
const rules = { free: { approval: false } } as keeper.Rules;
keeper.openLog(log);
for (let done = 0; done < count;) {
  try {
    const id = keeper.request(log, rules, who, `write ${done}`, 'free');
    writeSync(1, `ACK ${id}\n`);
    done++;
  } catch (e) {
    if (!(e instanceof keeper.KeeperError)) throw e;
    if (e.message.includes('no longer running') && keeper.clearDeadLock(log)) writeSync(1, 'CLEARED\n'); // left by a writer that was killed
  }
}
