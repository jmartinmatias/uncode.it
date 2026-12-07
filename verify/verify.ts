// Check a gate log again, with the TypeScript bricks. One line of JSON out. See verify/README.md.
import { readFileSync } from 'node:fs';
import { carried } from '../implementations/typescript/level-3/gate/index';
import { audit, parse, whole } from '../implementations/typescript/level-4/keeper/index';

const [logPath, rulesPath] = process.argv.slice(2);
if (!logPath || !rulesPath) { console.log('usage: verify.ts <log.json> <rules.json>'); process.exit(2); }
const out: Record<string, unknown> = { checker: 'typescript', ok: false, records: 0, head: '', reason: '' };
try {
  const rules = JSON.parse(readFileSync(rulesPath, 'utf8'));
  const stored = parse(readFileSync(logPath, 'utf8')) as Record<string, unknown>; // parse: a count written 2.0 is not a count
  // A log may be in several files (7 Dec 2026): the file given is the newest, its records are under
  // "rolled", its first record says how many records the older files hold, and the older files
  // stand beside it as <log>.1, <log>.2 and so on. The keeper's audit reads them all and computes
  // every carry record again from the file before it.
  const links = Array.isArray(stored.log) ? stored.log : Array.isArray(stored.rolled) ? stored.rolled : [];
  out.records = links.length;
  out.head = String(stored.head ?? '');
  const carry = 'rolled' in stored ? carried(links) : null;
  if (carry !== null) {
    out.records = links.length + (whole(carry, 'records') ? (carry.records as number) : 0);
    out.files = whole(carry, 'file') ? (carry.file as number) + 1 : 0;
  }
  const verdict = audit(logPath, rules);
  out.ok = verdict.ok; out.reason = verdict.reason;
  if (!verdict.ok) out.at = verdict.at;
} catch (e) {
  out.reason = 'could not check: ' + (e as Error).message;
}
console.log(JSON.stringify(Object.fromEntries(Object.entries(out).sort(([a], [b]) => a.localeCompare(b)))));
process.exit(out.ok ? 0 : 1);
