/**
 * toolbox: an agent's tools, reachable only through the gate (specs/level-5/toolbox/SPEC.md).
 *
 * A toolbox holds a set of tools for one asker on one keeper log. Every use of a tool is a request
 * in that log; the tool runs only inside the keeper's `act`, so only when the gate allows it and at
 * most once. The log is the same file the Python toolbox writes: a call asked in one language can
 * be read, and its story told, in the other.
 *
 *   const box = toolbox('log.json', rules, 'agent:a', {
 *     write_file: { fn: writeFile, rule: 'free' },
 *     send_money: { fn: sendMoney, rule: 'money', attempts: 3, waitMs: 100 },
 *   });
 *   await box.call('write_file', { path: 'a.txt', text: 'hi' }, 'step-1');   // { status: 'done', ... }
 *
 * A tool is a function of one argument, the `args` given to `ask`, which must be plain data. It may
 * return a promise.
 */
import { hash } from '../../level-0/hash/index';
import { Chain, head } from '../../level-1/chain/index';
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

/** The story of every tool call in the log, oldest first, or of one asker's calls. For whoever
 *  reads the log without holding the tools: a reviewer, a report, another program. */
export function history(path: string, rules: Rules, who?: string): Story[] {
  const log = guard(() => keeper.load(path));
  const out = new Map<string, Story>();
  for (const q of guard(() => gate.requests(rules, log))) {
    const d = callData(q);
    if (d && (who === undefined || q.who === who)) {
      out.set(q.id, { id: q.id, who: q.who, key: d.key ?? null, tool: d.tool, rule: q.rule, args: d.args ?? null, status: q.status, asked_at: q.when,
        approved_by: [...q.approvals], denied_by: null, started_at: null, ended_at: null, result: null, reason: null, resolved_by: null });
    }
  }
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
  return [...out.values()];
}

/** One thing that happened, in the order it was written (see timeline). */
export type TimelineItem = { when: string; who: string; kind: string; id: string; [field: string]: unknown };

/** Everything that happened, in the order it was written: tool calls and the moves of kept machines on
 *  one list. The same items as the Python and Go toolboxes give for the same log (fixture-timeline.json):
 *  asked (tool, key, rule), approved, denied, checked (passed), started, done (result), failed (reason),
 *  resolved (done or failed), moved (machine, event, state), request (what, rule). Added 29 Nov 2026. */
export function timeline(path: string, rules: Rules): TimelineItem[] {
  const log = guard(() => keeper.load(path));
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

/** A toolbox for `who` on the keeper log at `path` (made with the keeper's init). */
export function toolbox(path: string, rules: Rules, who: string, tools: Record<string, Tool>): Toolbox {
  if (typeof who !== 'string' || !who) throw new ToolboxError("toolbox: who is the asker's name");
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
  const mine = (q: gate.RequestInfo): boolean => { const d = callData(q); return q.who === who && d !== null && kept.has(d.tool); };
  const own = (): Story[] => history(path, rules, who).filter((s) => kept.has(s.tool));
  const storyOf = (id: string): Story => own().find((s) => s.id === id)!;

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
        for (const q of gate.requests(rules, log)) {
          const d = callData(q);
          if (q.who === who && d && d.key === key) {
            if (d.tool !== tool || hash(d.args ?? null) !== fingerprint) throw new ToolboxError(`toolbox: the key '${key}' was already used for a different call`);
            id = q.id; // the newest request with this key: a repeatable call may have been asked again
          }
        }
        if (id) return log;
      }
      const next = gate.request(rules, log, who, tool, kept.get(tool)!.rule, keeper.now(log, at), data);
      id = head(next);
      return next;
    }));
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
      const q = gate.requests(rules, log).find((r) => r.id === id)!;
      if (q.status !== 'started' || running.has(path + '\n' + id) || keeper.running(path, id) === true) return log;
      refuseUnlessNow(tool);
      const when = keeper.now(log, at);
      return gate.request(rules, gate.fail(rules, log, id, when, LEFT_STARTED), who, tool, kept.get(tool)!.rule, when, q.data);
    }));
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
      if (key !== null && kept.get(tool)!.repeatable && storyOf(id).status === 'started') id = askAgain(id, tool, args, key, at);
      if (storyOf(id).status === 'allowed') await runIfStillAllowed(id, at);
      return storyOf(id);
    },
    async runAllowed(limit = 2, at) {
      const ids = own().filter((s) => s.status === 'allowed').map((s) => s.id);
      let next = 0;
      const lane = async (): Promise<void> => {
        while (next < ids.length) await runIfStillAllowed(ids[next++], at, true); // a tool whose onlyIf says no is left allowed, for later
      };
      await Promise.all(Array.from({ length: Math.min(whole(limit), ids.length) }, lane));
      const stories = new Map(own().map((s) => [s.id, s]));
      return ids.map((id) => stories.get(id)!);
    },
    history: own,
    retry(key, at) {
      const stories = typeof key === 'string' && key ? own().filter((s) => s.key === key) : [];
      if (!stories.length) throw new ToolboxError(`toolbox: no call of this toolbox has the key '${key}'`);
      const tool = stories[stories.length - 1].tool;
      if (!kept.get(tool)!.repeatable) throw new ToolboxError(`toolbox: tool '${tool}' is not repeatable: its failure is final`);
      let id = '';
      guard(() => keeper.update(path, (log: Chain) => {
        const mine = gate.requests(rules, log).filter((q) => q.who === who && callData(q)?.key === key);
        const last = mine[mine.length - 1];
        if (last.status !== 'failed') throw new ToolboxError(`toolbox: the newest call with the key '${key}' is ${last.status}, not failed`);
        const next = gate.request(rules, log, who, tool, kept.get(tool)!.rule, keeper.now(log, at), last.data);
        id = head(next);
        return next;
      }));
      return storyOf(id);
    },
    story(keyOrId) {
      const all = own();
      const byKey = all.filter((s) => s.key === keyOrId).slice(-1);
      const found = byKey.length ? byKey : all.filter((s) => keyOrId !== '' && s.id.startsWith(keyOrId));
      if (found.length !== 1) throw new ToolboxError(`toolbox: ${found.length ? 'more than one' : 'no'} call of this toolbox has the key or id '${keyOrId}'`);
      return found[0];
    },
    // A call a live process on this machine is running right now is busy, not stuck (keeper.running).
    stuck: () => own().filter((s) => s.status === 'started' && keeper.running(path, s.id) !== true),
  };
}

export default { toolbox, history, timeline, ToolboxError };
