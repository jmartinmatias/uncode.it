// Check a gate log again, with the TypeScript bricks. One line of JSON out. See verify/README.md.
import { readFileSync } from 'node:fs';
import { basename } from 'node:path';
import { carried } from '../implementations/typescript/level-3/gate/index';
import { audit, parse, parts, real, whole } from '../implementations/typescript/level-4/keeper/index';

/** The stamps of a file of stamps kept earlier (see keep.py): the first 64 characters of each line
 *  that is not blank. What follows a space is for people. The line number and the stamp of each. */
function keptStamps(path: string): [number, string][] {
  const stamps: [number, string][] = [];
  readFileSync(path, 'latin1').split('\n').forEach((line, i) => { // latin1: byte by byte, as the other checkers read it
    if (/^[ \t\r]*$/.test(line)) return;
    if (!/^[0-9a-f]{64}(?![^ \t\r])/.test(line)) throw new Error(`line ${i + 1} of the kept stamps does not start with a stamp`);
    stamps.push([i + 1, line.slice(0, 64)]);
  });
  if (stamps.length === 0) throw new Error('the file of kept stamps holds none');
  return stamps;
}

/** Where the last of the kept stamps is in the log, counted in records from the first file on, and
 *  the fault when one of them is not there. The audit has made sure that every stamp of the log is
 *  the right one, so a record that carries a kept stamp has the same history behind it. */
function lastKept(files: ReturnType<typeof parts>, stamps: [number, string][]): [number, string] {
  const places = new Map([['0'.repeat(64), 0]]);
  let count = 0, last = 0;
  for (const links of files) for (const link of links) places.set(link.seal, ++count);
  for (const [number, stamp] of stamps) {
    const place = places.get(stamp);
    if (place === undefined) return [0, `the log does not hold the stamp ${stamp.slice(0, 16)} kept earlier (line ${number}): it was cut or written anew since`];
    last = Math.max(last, place);
  }
  return [last, ''];
}

/** Whether an object in this text, which JSON.parse has read, gives a name twice. JSON.parse keeps the last
 *  of the two and says nothing, so the names are read from the text, sign by sign: a pattern for a whole
 *  text runs out of stack on one of some ten million characters. */
function namesTwice(text: string): boolean {
  const open: Set<string>[] = [];
  for (let at = 0; at < text.length; at++) {
    if (text[at] === '{') open.push(new Set());
    else if (text[at] === '}') open.pop();
    else if (text[at] === '"') {
      const from = at;
      for (at++; text[at] !== '"'; at++) if (text[at] === '\\') at++;
      let next = at + 1;
      while (/\s/.test(text[next] ?? '')) next++;
      if (text[next] !== ':') continue;
      const names = open[open.length - 1], field = JSON.parse(text.slice(from, at + 1)) as string;
      if (names.has(field)) return true;
      names.add(field);
    }
  }
  return false;
}

/** Why the file holds words that no stamp covers, or ''. (25 Dec 2026: a remark put beside a sealed
 *  record, or a second "entry" in front of the real one, was read past, and the log was verified
 *  with its head pinned while the file said something else.) */
function uncovered(path: string): string {
  const name = basename(path), text = readFileSync(path, 'utf8');
  const stored = JSON.parse(text) as Record<string, object[]>;
  if (namesTwice(text)) return `${name} gives a name twice in one object, so two readers can read two logs in it`;
  const other = (x: object, known: string[]): boolean => Object.keys(x).some((field) => !known.includes(field));
  if (other(stored, ['log', 'rolled', 'goes_on', 'head', 'limit'])) return `${name} holds a field beside the log that no stamp covers`;
  const at = (stored.log ?? stored.rolled ?? stored.goes_on).findIndex((link) => other(link, ['entry', 'prev', 'seal']));
  return at < 0 ? '' : `${name}: record ${at} holds a field that no stamp covers`;
}

function check(given: string, rulesPath: string, keptPath?: string): boolean {
  const out: Record<string, unknown> = { checker: 'typescript', ok: false, records: 0, head: '', reason: '' };
  try {
    const rulesText = readFileSync(rulesPath, 'utf8'), rules = JSON.parse(rulesText);
    // (27 Dec 2026) the last one counted, and whoever read the file could see another rule above it
    if (namesTwice(rulesText)) throw new Error(`${basename(rulesPath)} gives a name twice in one object, so two readers can read two rules in it`);
    const logPath = real(given); // (27 Dec 2026) the file behind a link, as in the audit: the older files stand beside that one
    const stored = parse(readFileSync(logPath, 'utf8')) as Record<string, unknown>; // parse: a count written 2.0 is not a count
    // A log may be in several files (7 Dec 2026): the file given is the newest, its records are under
    // "goes_on" (until 26 Dec 2026 "rolled"), its first record says how many records the older files
    // hold, and the older files stand beside it as <log>.1, <log>.2 and so on. The keeper's audit
    // reads them all and computes every carry record again from the file before it.
    const links = [stored.log, stored.rolled, stored.goes_on].find(Array.isArray) ?? [];
    out.records = links.length;
    out.head = String(stored.head ?? '');
    const carry = 'log' in stored ? null : carried(links);
    if (carry !== null) {
      out.records = links.length + (whole(carry, 'records') ? (carry.records as number) : 0);
      out.files = whole(carry, 'file') ? (carry.file as number) + 1 : 0;
    }
    const verdict = audit(logPath, rules);
    out.ok = verdict.ok; out.reason = verdict.reason;
    if (!verdict.ok) out.at = verdict.at;
    else if (keptPath !== undefined) {
      [out.kept, out.reason] = lastKept(parts(logPath), keptStamps(keptPath));
      out.ok = out.reason === '';
    }
    for (let n = 0; out.ok && n < ((out.files as number) ?? 1); n++) {
      out.ok = false; // until the file was seen to hold nothing else: an error on the way is a refusal
      out.reason = uncovered(n === 0 ? logPath : `${logPath}.${n}`);
      out.ok = out.reason === '';
    }
  } catch (e) {
    out.ok = false; out.reason = 'could not check: ' + (e as Error).message;
  }
  console.log(JSON.stringify(Object.fromEntries(Object.entries(out).sort(([a], [b]) => a.localeCompare(b)))));
  return out.ok === true;
}

const [logPath, rulesPath, keptPath] = process.argv.slice(2);
if (logPath === '--each') { // for verify/forge.py, which has many logs: a log and its rules on each line of the input
  for (const line of readFileSync(0, 'utf8').split('\n').filter(Boolean)) check(...(line.split('\t') as [string, string]));
  process.exit(0);
}
if (!logPath || !rulesPath) { console.log('usage: verify.ts <log.json> <rules.json> [<stamps.txt>]'); process.exit(2); }
process.exit(check(logPath, rulesPath, keptPath) ? 0 : 1);
