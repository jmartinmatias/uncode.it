/**
 * toolbox: an agent's tools, reachable only through the gate (specs/level-5/toolbox/SPEC.md).
 *
 * A toolbox holds a set of tools for one asker on one keeper log. Every use of a tool is a request
 * in that log; the tool runs only inside the keeper's `act`, so only when the gate allows it and,
 * unless the tool asks for more tries or is declared repeatable, once. The log is the same file the Python toolbox writes: a call asked in one language can
 * be read, and its story told, in the other.
 *
 *   const box = toolbox('log.json', rules, 'agent:a', {
 *     write_file: { fn: writeFile, rule: 'free' },
 *     read_rate: { fn: readRate, rule: 'free', attempts: 3, waitMs: 100 },   // reading again harms nothing
 *     send_money: { fn: sendMoney, rule: 'money' },   // one try: a payment that failed may still have gone out
 *   });
 *   await box.call('write_file', { path: 'a.txt', text: 'hi' }, 'step-1');   // { status: 'done', ... }
 *
 * A tool is a function of one argument, the `args` given to `ask`, which must be plain data. It may
 * return a promise.
 */
import { lstatSync } from 'node:fs';
import { hash } from '../../level-0/hash/index';
import { Chain, head } from '../../level-1/chain/index';
import { publicKey } from '../../level-1/signature/index';
import * as gate from '../../level-3/gate/index';
import * as keeper from '../../level-4/keeper/index';

export class ToolboxError extends Error {}
export type Rules = gate.Rules;
/** repeatable: the tool may safely run more than once for one call, even at the same moment. */
/** onlyIf: asked before the tool is run (not before it is asked for); nothing or true is yes, a text (the reason) or false is no. A kept machine's onlyIn(...) is one. */
export interface Tool { fn: (args: unknown) => unknown; rule: string; attempts?: number; waitMs?: number; repeatable?: boolean; onlyIf?: () => string | boolean | null | undefined | void }
export const LEFT_STARTED = 'left started with no outcome; the tool is repeatable, so the call was asked again';
// Requests this process is running right now: alive, not left behind, so never asked again from here.
const running = new Set<string>();
export interface Story {
  id: string; who: string; key: string | null; tool: string; rule: string; args: unknown; status: gate.Status; asked_at: string;
  approved_by: string[]; denied_by: string | null; started_at: string | null; ended_at: string | null;
  result: unknown; reason: string | null; resolved_by: string | null;
}
export interface Toolbox {
  /** Record a request to use a tool and return its id. With a key, asking again gives the request already there. */
  ask(tool: string, args?: unknown, key?: string | null, at?: string): string;
  /** Run one allowed request of this toolbox, through the keeper's act. */
  run(id: string, at?: string): Promise<keeper.Outcome>;
  /** Ask, then run if the gate allows it now. Safe to repeat with the same key. */
  call(tool: string, args?: unknown, key?: string | null, at?: string): Promise<Story>;
  /** Run every allowed request of this toolbox, in the order asked, at most `limit` at a time. */
  runAllowed(limit?: number, at?: string): Promise<Story[]>;
  /** Every call of this toolbox, oldest first. */
  history(): Story[];
  /** Ask once more after a real failure of a repeatable tool: one new request under the same key, run by the next call. */
  retry(key: string, at?: string): Story;
  /** One call's story, without asking or running anything: by its key (the newest request with that key), else by its id or the start of one. */
  story(keyOrId: string): Story;
  /** Calls left started by a process that died: a person has to look. */
  stuck(): Story[];
}

const guard = <T>(call: () => T): T => {
  try {
    return call();
  } catch (e) {
    if (e instanceof ToolboxError) throw e;
    throw new ToolboxError((e as Error).message);
  }
};
const whole = (n: unknown): number => (typeof n === 'number' && Number.isFinite(n) && n >= 1 ? Math.floor(n) : 1);
type CallData = { tool: string; args: unknown; key: string | null };
const callData = (q: gate.RequestInfo): CallData | null => {
  const d = q.data as CallData | null;
  return typeof d === 'object' && d !== null && !Array.isArray(d) && typeof d.tool === 'string' ? d : null;
};

// ---- a log in several files (7 Dec 2026; SPEC.md, "A log in several files") ----
// A keeper's log may go on in a new file. The newest file starts with a carry record that holds
// every open request in full; of a finished one its id, its rule and how it ended; and, under who
// asked and the key, every finished request that was asked with a key, with the number of the
// file it ended in. So, from the newest file alone:
//   the requests of a key   are those the carry record names under it, those it carries open,
//                           and those asked in the newest file;
//   where a request stands  is in the newest file, which the carry record makes enough.
// What the carry record does not hold of a finished call (its args, when it started and ended,
// its result) is read from the one older file the carry record names, and from the files before
// that one only when the call was started in one file and ended in a later one.
const ASKED = new Map<string, unknown>(); // the id of a finished request -> the data it was asked with (an id is a stamp: it names one request)
/** Forget what this process has read of older files: what a new process knows. For tests. */
export const forget = (): void => ASKED.clear();

type Data = Record<string, unknown>;
type Entry = { who?: unknown; when?: unknown; what?: unknown; rule?: unknown; detail?: Data };
const isObject = (x: unknown): x is Data => typeof x === 'object' && x !== null && !Array.isArray(x);
const own = (x: unknown, name: string): unknown => (isObject(x) && Object.prototype.hasOwnProperty.call(x, name) ? x[name] : undefined);
const detailOf = (link: unknown): Data | null => {
  const detail = own(own(link, 'entry'), 'detail');
  return isObject(detail) ? detail : null;
};
/** The key a request was asked with, when its data is an object with a text `key`. */
const keyOf = (data: unknown): string | null => {
  const key = own(data, 'key');
  return typeof key === 'string' ? key : null;
};
type Carry = gate.Carried & { file: number; from: string; keys: Record<string, Record<string, [string, number][]>> };
const carried = (log: Chain): Carry | null => gate.carried(log) as Carry | null;
const there = (file: string): boolean => { try { lstatSync(file); return true; } catch { return false; } };
/** One request of a key: its id, the data it was asked with, and the number of the older file it ended in (null: it is in the newest file). */
type Keyed = [id: string, data: Data, file: number | null];

/** The requests `who` asked with this key in these records: [id, data], oldest first. */
function keyedIn(links: Chain, who: string, key: string): [string, Data][] {
  const out: [string, Data][] = [];
  for (const link of links) {
    const detail = detailOf(link);
    if (!detail || detail.kind !== 'request' || !isObject(detail.data)) continue;
    if (keyOf(detail.data) === key && (link.entry as Entry).who === who) out.push([link.seal, detail.data]);
  }
  return out;
}

/** The older file with this number. When the stamp it must end at is known (the file after it
 *  names it), it is checked. While a roll-over is under way (inside the keeper's update, or after
 *  a kill half way through one) the file before the new one still stands at the name of the log,
 *  and `<log>.<number>` is not there yet or holds an earlier length: then the file at the name of
 *  the log is the one. */
function olderFile(real: string, number: number, stamp: string | null): Chain {
  const name = `${real}.${number}`;
  for (const file of stamp !== null ? [name, real] : [name]) {
    if (!there(file)) continue;
    let part: Chain;
    try {
      part = keeper.load(file, true);
    } catch (e) {
      if (e instanceof keeper.KeeperError && file === name && stamp !== null) continue;
      throw e;
    }
    if (stamp === null || head(part) === stamp) {
      const earlier = carried(part);
      if ((earlier ? earlier.file : 0) !== number - 1) throw new keeper.KeeperError(`keeper: ${file} is not file ${number} of the log`);
      return part;
    }
  }
  if (!there(name)) throw new keeper.KeeperError(`keeper: ${name} is missing: the log goes on from it`);
  throw new keeper.KeeperError(`keeper: ${name} does not end at the stamp the file after it names: it was changed, cut or replaced`);
}

/** The older file with this number, of the log whose newest file is `log`. The file just before
 *  the newest must end at the stamp the carry record names; an older one is read as the keeper's
 *  `find` reads it, by its name and its own head. */
function fileOf(path: string, log: Chain, number: number): Chain {
  const before = carried(log)!;
  return olderFile(keeper.real(path), number, before.file === number ? before.from : null);
}

/** The request with this id as one file holds it: { data }, from its request record or from the
 *  carry record that carried it in; null when the file does not hold it. */
function held(part: Chain, id: string): { data: unknown } | null {
  for (const link of part) {
    const detail = detailOf(link);
    if (link.seal === id && detail && detail.kind === 'request') return { data: detail.data ?? null };
  }
  for (const row of carried(part)?.open ?? []) if (row.id === id) return { data: row.data };
  return null;
}

/** The data a finished request was asked with, read from the file the carry record says it ended
 *  in. Read once for each process: a finished request does not change. */
function asked(path: string, log: Chain, id: string, number: number): unknown {
  if (ASKED.has(id)) return ASKED.get(id);
  const found = held(fileOf(path, log, number), id);
  if (found === null) throw new keeper.KeeperError(`keeper: ${keeper.real(path)}.${number} does not hold the request ${id.slice(0, 12)} the carry record names under a key`);
  ASKED.set(id, found.data);
  return found.data;
}

/** What the carry record of the newest file names under this asker and key: [[id, file], ...]. */
function endedIn(log: Chain, who: string, key: string): [string, number][] {
  const pairs = own(own(carried(log)?.keys, who), key);
  return Array.isArray(pairs) ? [...(pairs as [string, number][])] : [];
}

/** Every request `who` asked with this key in the whole log: [id, data, the number of the older
 *  file it ended in, or null when it is in the newest file]. `log` is the newest file. First
 *  those that ended in older files, in the order they ended; then those carried open; then those
 *  asked in the newest file. That is the order they were asked in whenever a later request of a
 *  key did not end in an earlier file than an earlier one, which the toolbox never writes: it
 *  asks again under a key only when the request before it has ended. */
function withKey(path: string, log: Chain, who: string, key: string): Keyed[] {
  const out: Keyed[] = endedIn(log, who, key).map(([id, number]) => [id, asked(path, log, id, number) as Data, number]);
  for (const row of carried(log)?.open ?? []) if (row.who === who && keyOf(row.data) === key) out.push([row.id, row.data as Data, null]);
  for (const [id, data] of keyedIn(log, who, key)) out.push([id, data, null]);
  return out;
}

/** Where a request stands, read from the newest file alone: the status of one that is in it, how
 *  one that finished in an older file ended (the carry record says), or null. */
function standing(rules: Rules, log: Chain, id: string): gate.Status | null {
  for (const q of gate.requests(rules, log)) if (q.id === id) return q.status;
  for (const by of Object.values(carried(log)?.finished ?? {})) {
    for (const [how, ids] of Object.entries(by)) if (ids.includes(id)) return how as gate.Status;
  }
  return null;
}

/** The stories of the tool calls in these files of one log, oldest first, by request id. A
 *  request carried from one file to the next is told once, as it stands in the last of them. */
function stories(rules: Rules, files: Chain[], who?: string): Map<string, Story> {
  const out = new Map<string, Story>();
  for (const log of files) {
    for (const q of gate.requests(rules, log)) {
      const d = callData(q);
      if (!d || (who !== undefined && q.who !== who)) continue;
      const kept = out.get(q.id);
      out.set(q.id, { id: q.id, who: q.who, key: d.key ?? null, tool: d.tool, rule: q.rule, args: d.args ?? null, status: q.status, asked_at: q.when,
        approved_by: [...q.approvals], denied_by: kept?.denied_by ?? null, started_at: kept?.started_at ?? null, ended_at: kept?.ended_at ?? null,
        result: kept?.result ?? null, reason: kept?.reason ?? null, resolved_by: kept?.resolved_by ?? null });
    }
    tell(out, log);
  }
  return out;
}

/** Add to the stories what the records of one file say of them. */
function tell(out: Map<string, Story>, log: Chain): void {
  for (const link of log) {
    const entry = link.entry as { who: string; when: string; detail?: { kind?: string; ref?: string; result?: unknown; reason?: string } };
    const detail = entry?.detail;
    const story = detail && typeof detail.ref === 'string' ? out.get(detail.ref) : undefined;
    if (!story || !detail) continue;
    if (detail.kind === 'denial') story.denied_by = entry.who;
    else if (detail.kind === 'start') story.started_at = entry.when;
    else if (detail.kind === 'done') {
      story.ended_at = entry.when;
      story.result = detail.result ?? null;
      const r = story.result as { resolved_by?: unknown; found?: unknown } | null;
      if (typeof r === 'object' && r !== null && !Array.isArray(r) && Object.keys(r).sort().join() === 'found,resolved_by') story.resolved_by = String(r.resolved_by);
    } else if (detail.kind === 'failure') {
      story.ended_at = entry.when;
      story.reason = detail.reason ?? null;
      const reason = story.reason ?? '';
      if (reason.startsWith('resolved by ') && reason.includes(': ')) story.resolved_by = reason.slice('resolved by '.length).split(': ')[0];
    }
  }
}

/** The story of every tool call in the log, oldest first, or of one asker's calls. For whoever
 *  reads the log without holding the tools: a reviewer, a report, another program. Every file of
 *  the log is read: this is the whole history. */
export function history(path: string, rules: Rules, who?: string): Story[] {
  const files = guard(() => keeper.parts(path));
  return [...guard(() => stories(rules, files, who)).values()];
}

/** One thing that happened, in the order it was written (see timeline). */
export type TimelineItem = { when: string; who: string; kind: string; id: string; [field: string]: unknown };

/** Everything that happened, in the order it was written: tool calls and the moves of kept machines on
 *  one list. The same items as the Python and Go toolboxes give for the same log (fixture-timeline.json):
 *  asked (tool, key, rule), approved, denied, checked (passed), started, done (result), failed (reason),
 *  resolved (done or failed), moved (machine, event, state), request (what, rule). Added 29 Nov 2026. */
export function timeline(path: string, rules: Rules): TimelineItem[] {
  const log = guard(() => keeper.parts(path)).flat(); // every file; a carry record tells nothing
  const calls = new Map<string, { tool: string; key: string | null }>();
  const moves = new Map<string, { machine: string; event: unknown }>();
  const out: TimelineItem[] = [];
  for (const link of log) {
    const e = link.entry as { who: string; when: string; what: string; rule: string; detail?: Record<string, unknown> };
    const d = e.detail;
    if (!d || typeof d !== 'object') continue;
    const kind = d.kind, rid = link.seal;
    if (kind === 'request') {
      const data = d.data as Record<string, unknown> | null;
      if (data && typeof data === 'object' && typeof data.tool === 'string') {
        calls.set(rid, { tool: data.tool, key: (data.key as string | null) ?? null });
        out.push({ when: e.when, who: e.who, kind: 'asked', id: rid, tool: data.tool, key: (data.key as string | null) ?? null, rule: e.rule });
      } else if (data && typeof data === 'object' && typeof data.machine === 'string') {
        moves.set(rid, { machine: data.machine, event: data.event ?? null });
      } else {
        out.push({ when: e.when, who: e.who, kind: 'request', id: rid, what: e.what, rule: e.rule });
      }
      continue;
    }
    const ref = d.ref as string;
    const move = moves.get(ref);
    if (move) {
      if (kind === 'done') {
        const r = Array.isArray(d.result) ? d.result[0] : d.result;
        const state = r && typeof r === 'object' ? (r as { state?: unknown }).state ?? null : null;
        out.push({ when: e.when, who: e.who, kind: 'moved', id: ref, machine: move.machine, event: move.event, state });
      }
      continue;
    }
    const item: TimelineItem = { when: e.when, who: e.who, kind: '', id: ref, ...(calls.get(ref) ?? {}) };
    if (kind === 'approval' || kind === 'denial') item.kind = kind === 'approval' ? 'approved' : 'denied';
    else if (kind === 'check') { item.kind = 'checked'; item.passed = d.passed; }
    else if (kind === 'start') item.kind = 'started';
    else if (kind === 'done') {
      const result = 'result' in d ? (Array.isArray(d.result) ? d.result[0] : d.result) : null;
      if (result && typeof result === 'object' && !Array.isArray(result) && Object.keys(result).sort().join() === 'found,resolved_by') {
        item.kind = 'resolved'; item.done = (result as { found: unknown }).found;
      } else { item.kind = 'done'; item.result = result ?? null; }
    } else if (kind === 'failure') {
      const reason = String(d.reason ?? '');
      if (reason.startsWith('resolved by ') && reason.includes(': ')) { item.kind = 'resolved'; item.failed = reason.slice(reason.indexOf(': ') + 2); }
      else { item.kind = 'failed'; item.reason = reason; }
    } else continue;
    out.push(item);
  }
  return out;
}

/** A toolbox for `who` on the keeper log at `path` (made with the keeper's init).
 *  secret: the asker's secret key (13 Dec 2026). Given, every request the toolbox files (a call, a
 *  retry, a call left started and asked again) is signed with it, inside the same locked update,
 *  for the head of the log at that moment: a rule that lists askers demands it. A secret that is
 *  not a signing key is refused here, when the toolbox is made. */
export function toolbox(path: string, rules: Rules, who: string, tools: Record<string, Tool>, secret?: string | null): Toolbox {
  if (typeof who !== 'string' || !who) throw new ToolboxError("toolbox: who is the asker's name");
  if (secret !== undefined && secret !== null) {
    try { publicKey(secret); } catch { throw new ToolboxError('toolbox: that is not a signing key'); }
  }
  const kept = new Map<string, Required<Tool>>();
  for (const [name, tool] of Object.entries(tools ?? {})) {
    if (typeof tool !== 'object' || tool === null || typeof tool.fn !== 'function') throw new ToolboxError(`toolbox: tool '${name}' needs a function: { fn, rule }`);
    if (!Object.prototype.hasOwnProperty.call(rules, tool.rule)) throw new ToolboxError(`toolbox: tool '${name}' names the rule '${tool.rule}', which the rules do not have`);
    const unknown = Object.keys(tool).filter((o) => !['fn', 'rule', 'attempts', 'waitMs', 'repeatable', 'onlyIf'].includes(o)).sort();
    if (unknown.length) throw new ToolboxError(`toolbox: tool '${name}' has the unknown option '${unknown[0]}'; the options are fn, rule, attempts, waitMs, repeatable, onlyIf`);
    kept.set(name, { fn: tool.fn, rule: tool.rule, attempts: whole(tool.attempts), waitMs: typeof tool.waitMs === 'number' && tool.waitMs > 0 ? tool.waitMs : 0, repeatable: tool.repeatable === true, onlyIf: tool.onlyIf ?? (() => null) });
    if (typeof kept.get(name)!.onlyIf !== 'function') throw new ToolboxError(`toolbox: tool '${name}': onlyIf is a function that says whether the tool may be used now`);
  }
  // The tool's onlyIf is asked before the tool is run. Asking is the gate's business.
  const refuseUnlessNow = (tool: string): void => {
    const answer = kept.get(tool)!.onlyIf();
    if (answer === null || answer === undefined || answer === true) return;
    throw new ToolboxError(`toolbox: tool '${tool}' is refused now: ${typeof answer === 'string' && answer ? answer : 'its onlyIf says no'}`);
  };
  /** File one request of this toolbox at the end of `log`, signed for that place when there is a secret. */
  const file = (log: Chain, tool: string, when: string, data: unknown): Chain => {
    const rule = kept.get(tool)!.rule;
    return gate.request(rules, log, who, tool, rule, when, data, keeper.signRequest(log, who, tool, rule, when, data, secret, rules));
  };
  const mine = (q: gate.RequestInfo): boolean => { const d = callData(q); return q.who === who && d !== null && kept.has(d.tool); };
  const all = (): Story[] => history(path, rules, who).filter((s) => kept.has(s.tool));
  /** The newest file of the log (the whole log, when it is in one file). */
  const newest = (): Chain => guard(() => keeper.load(path, true));
  /** This toolbox's requests that are waiting, allowed or started, oldest first: every one of them is in the newest file. */
  const open = (): gate.RequestInfo[] => guard(() => keeper.pending(path, rules)).filter(mine);
  /** This toolbox's calls with the key in the whole log, oldest first. */
  const keyedCalls = (log: Chain, key: string): Keyed[] =>
    guard(() => withKey(path, log, who, key)).filter((c) => typeof own(c[1], 'tool') === 'string' && kept.has(c[1].tool as string));
  const statusOf = (id: string): gate.Status => {
    const log = newest();
    const status = guard(() => standing(rules, log, id));
    if (status === null) throw new ToolboxError(`toolbox: no request ${id.slice(0, 12)} in ${path}`);
    return status;
  };
  /** The story of one request of this toolbox. It is read from the files that hold it. One that
   *  is in the newest file and was not started is read from that file alone. One that ended in an
   *  older file is read from that file, which the carry record names under its key; without a
   *  key, by going back from the newest file. Either way the files before are read only as far
   *  back as its start, or its request when it never started. */
  const storyOf = (id: string, key: string | null = null): Story => {
    const files = guard((): Chain[] => {
      const log = keeper.load(path, true);
      const before = carried(log);
      const top = (before ? before.file : 0) + 1;
      if (top === 1) return [log];
      const real = keeper.real(path);
      /** Whether this file says how the request began: its request, its start or its denial. */
      const told = (part: Chain): boolean => part.some((link) => {
        const detail = detailOf(link);
        return detail !== null && ((detail.kind === 'request' && link.seal === id) || ((detail.kind === 'start' || detail.kind === 'denial') && detail.ref === id));
      });
      const rows = new Map(gate.requests(rules, log).map((q) => [q.id, q.status]));
      if (rows.get(id) === 'waiting' || rows.get(id) === 'allowed') return [log]; // nothing was done to it yet, and who approved it is carried with it
      let found = [log], number = top;
      if (!rows.has(id) && key !== null) {
        const ended = endedIn(log, who, key).filter(([one]) => one === id).map(([, n]) => n);
        if (ended.length) { // it ended in an older file, and the carry record says which
          found = [fileOf(path, log, ended[0])];
          number = ended[0];
        }
      }
      while (number > 1 && !told(found[0])) {
        number -= 1;
        found.unshift(olderFile(real, number, carried(found[0])!.from));
      }
      return found;
    });
    const story = guard(() => stories(rules, files, who)).get(id);
    if (!story) throw new ToolboxError(`toolbox: no request ${id.slice(0, 12)} of this toolbox in ${path}`);
    return story;
  };

  const ask = (tool: string, args: unknown = null, key: string | null = null, at?: string): string => {
    if (!kept.has(tool)) throw new ToolboxError(`toolbox: no tool '${tool}'`);
    if (key !== null && (typeof key !== 'string' || !key)) throw new ToolboxError('toolbox: a key is a text that is not empty');
    const data: CallData = { tool, args: args ?? null, key };
    let fingerprint: string;
    try {
      fingerprint = hash(data.args);
    } catch {
      throw new ToolboxError('toolbox: the args of a call must be plain data');
    }
    let id = '';
    guard(() => keeper.update(path, (log: Chain) => {
      if (key !== null) { // asked again inside the lock: another process may have asked meanwhile
        gate.requests(rules, log); // the file must check out before anything is read from it
        for (const [found, was] of withKey(path, log, who, key)) {
          if (own(was, 'tool') !== tool || hash(own(was, 'args') ?? null) !== fingerprint) throw new ToolboxError(`toolbox: the key '${key}' was already used for a different call`);
          id = found; // the newest request with this key: a repeatable call may have been asked again
        }
        if (id) return log;
      }
      const next = file(log, tool, keeper.now(log, at), data);
      id = head(next);
      return next;
    }, undefined, rules));
    return id;
  };

  const run = async (id: string, at?: string): Promise<keeper.Outcome> => {
    const q = guard(() => keeper.find(path, rules, id));
    if (!mine(q)) throw new ToolboxError("toolbox: that request is not one of this toolbox's");
    const tool = kept.get(callData(q)!.tool)!;
    if (q.status === 'allowed') refuseUnlessNow(callData(q)!.tool); // before it starts: the request stays allowed, an approval is not used up
    const mark = path + '\n' + q.id;
    running.add(mark);
    try {
      return await keeper.act(path, rules, q.id, (r) => tool.fn((r.data as CallData).args), at, { attempts: tool.attempts, waitMs: tool.waitMs });
    } catch (e) {
      throw new ToolboxError((e as Error).message);
    } finally {
      running.delete(mark);
    }
  };

  // A call of a repeatable tool was left started: close it as failed and ask once more under the
  // same key, in one write. If someone else got there first, nothing is written.
  const askAgain = (id: string, tool: string, args: unknown, key: string, at?: string): string => {
    guard(() => keeper.update(path, (log: Chain) => {
      const q = gate.requests(rules, log).find((r) => r.id === id);
      // (no such request in this file: it has ended, and an older file holds it)
      if (q === undefined || q.status !== 'started' || running.has(path + '\n' + id) || keeper.running(path, id) === true) return log;
      refuseUnlessNow(tool);
      const when = keeper.now(log, at);
      return file(gate.fail(rules, log, id, when, LEFT_STARTED), tool, when, q.data);
    }, undefined, rules));
    return ask(tool, args, key, at);
  };

  // Run it, unless another process took it between the look and the run: then the keeper refuses,
  // which is right, and the story says what happened. Any other refusal is passed on.
  const runIfStillAllowed = async (id: string, at?: string, skipRefused = false): Promise<void> => {
    try {
      await run(id, at);
    } catch (e) {
      const message = (e as Error).message;
      if (!message.includes('not allowed') && !message.includes('will not be run again') && !(skipRefused && message.includes('is refused now'))) throw e;
    }
  };

  return {
    ask,
    run,
    async call(tool, args = null, key = null, at) {
      let id = ask(tool, args, key, at);
      if (key !== null && kept.get(tool)!.repeatable && statusOf(id) === 'started') id = askAgain(id, tool, args, key, at);
      if (statusOf(id) === 'allowed') await runIfStillAllowed(id, at);
      return storyOf(id, key); // with its key, the file a finished call ended in is known from the carry record
    },
    async runAllowed(limit = 2, at) {
      const ids = open().filter((q) => q.status === 'allowed').map((q) => q.id);
      let next = 0;
      const lane = async (): Promise<void> => {
        while (next < ids.length) await runIfStillAllowed(ids[next++], at, true); // a tool whose onlyIf says no is left allowed, for later
      };
      await Promise.all(Array.from({ length: Math.min(whole(limit), ids.length) }, lane));
      return ids.map((id) => storyOf(id));
    },
    history: all,
    retry(key, at) {
      const calls = typeof key === 'string' && key ? keyedCalls(newest(), key) : [];
      if (!calls.length) throw new ToolboxError(`toolbox: no call of this toolbox has the key '${key}'`);
      const tool = calls[calls.length - 1][1].tool as string;
      if (!kept.get(tool)!.repeatable) throw new ToolboxError(`toolbox: tool '${tool}' is not repeatable: its failure is final`);
      let id = '';
      guard(() => keeper.update(path, (log: Chain) => {
        const [last, data] = withKey(path, log, who, key).slice(-1)[0];
        const status = standing(rules, log, last);
        if (status !== 'failed') throw new ToolboxError(`toolbox: the newest call with the key '${key}' is ${status}, not failed`);
        const next = file(log, tool, keeper.now(log, at), data);
        id = head(next);
        return next;
      }, undefined, rules));
      return storyOf(id);
    },
    story(keyOrId) {
      const keyed = typeof keyOrId === 'string' && keyOrId ? keyedCalls(newest(), keyOrId) : [];
      if (keyed.length) return storyOf(keyed[keyed.length - 1][0], keyOrId);
      const found = all().filter((s) => keyOrId !== '' && s.id.startsWith(keyOrId));
      if (found.length !== 1) throw new ToolboxError(`toolbox: ${found.length ? 'more than one' : 'no'} call of this toolbox has the key or id '${keyOrId}'`);
      return found[0];
    },
    // A call a live process on this machine is running right now is busy, not stuck (keeper.running).
    stuck: () => open().filter((q) => q.status === 'started' && keeper.running(path, q.id) !== true).map((q) => storyOf(q.id)),
  };
}

export default { toolbox, history, timeline, forget, ToolboxError };
