// Check a gate log again, with the TypeScript bricks. One line of JSON out. See verify/README.md.
import { readFileSync } from 'node:fs';
import { audit } from '../implementations/typescript/level-4/keeper/index';

const [logPath, rulesPath] = process.argv.slice(2);
if (!logPath || !rulesPath) { console.log('usage: verify.ts <log.json> <rules.json>'); process.exit(2); }
const out: Record<string, unknown> = { checker: 'typescript', ok: false, records: 0, head: '', reason: '' };
try {
  const rules = JSON.parse(readFileSync(rulesPath, 'utf8'));
  const stored = JSON.parse(readFileSync(logPath, 'utf8'));
  out.records = Array.isArray(stored.log) ? stored.log.length : 0;
  out.head = String(stored.head ?? '');
  const verdict = audit(logPath, rules);
  out.ok = verdict.ok; out.reason = verdict.reason;
  if (!verdict.ok) out.at = verdict.at;
} catch (e) {
  out.reason = 'could not check: ' + (e as Error).message;
}
console.log(JSON.stringify(Object.fromEntries(Object.entries(out).sort(([a], [b]) => a.localeCompare(b)))));
process.exit(out.ok ? 0 : 1);
