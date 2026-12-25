/**
 * An agent that wants to pay a bill, in TypeScript. Run it with the folder that holds rules.json:
 *
 *     npx tsx agent.ts <folder>
 *
 * Run it again after a crash, or a hundred times: it asks once and pays once.
 */
import { appendFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import * as keeper from '../../implementations/typescript/level-4/keeper/index';
import { toolbox } from '../../implementations/typescript/level-5/toolbox/index';

const folder = process.argv[2];
const log = join(folder, 'log.json');

function sendMoney(args: unknown): string { // the call to your bank goes here; this one writes a line
  const { to, amount } = args as { to: string; amount: number };
  appendFileSync(join(folder, 'bank.txt'), `${amount} to ${to}\n`);
  return 'sent';
}

// In a function, because tsx takes `await` outside one only in a project whose package.json says "type": "module".
async function main(): Promise<void> {
  const rules = JSON.parse(readFileSync(join(folder, 'rules.json'), 'utf8'));
  keeper.openLog(log); // makes the log on the first run, goes on with it on every later one
  const box = toolbox(log, rules, 'agent:a', { send_money: { fn: sendMoney, rule: 'money' } });
  const call = await box.call('send_money', { to: 'bob', amount: 10 }, 'bill-71');
  console.log(call.status, call.id);
}
main();
