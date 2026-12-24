/**
 * kept-machine: a state machine that is where it was after a restart
 * (specs/level-5/kept-machine/SPEC.md).
 *
 * A state machine (level 3) whose every accepted event is recorded in a keeper log (level 4), with
 * the state and the context it led to. Nothing else holds the machine's state: a new process that
 * opens the same log finds the machine where the last one left it. A refused event writes nothing.
 * The log is the same file the Python kept-machine writes.
 *
 *   const m = keptMachine('log.json', rules, 'agent:a', 'run-1', {
 *     initial: 'planning',
 *     states: { planning: { on: { PROPOSE: 'acting' } }, acting: { on: { NEXT: 'planning' } } },
 *     context: { step: 0 },
 *   }, 'free');
 *   m.send('PROPOSE');   // Ok('acting'), and it is on disk
 *
 * The context must be plain data: it is written to the log after every accepted event.
 */
import { hash } from '../../level-0/hash/index';
import { lstatSync } from 'node:fs';
import { Chain, head } from '../../level-1/chain/index';
import { publicKey } from '../../level-1/signature/index';
import { type Result, ok } from '../../level-2/result/index';
import * as gate from '../../level-3/gate/index';
import { stateMachine, type Context, type Machine, type MachineConfig } from '../../level-3/state-machine/state-machine';
import * as keeper from '../../level-4/keeper/index';

export class KeptMachineError extends Error {}
export type Rules = gate.Rules;
export interface KeptEvent {
  id: string; n: number; event: string; payload: unknown; key: string | null; when: string; state: string; context: Context;
}
export interface KeptMachine<C extends Context = Context> {
  /** The state, read from the log. */
  state(): string;
  /** The context, read from the log. */
  context(): C;
  can(event: string, payload?: unknown): boolean;
  /** A check for a toolbox tool's onlyIf: yes (null) while the machine is in one of these states, otherwise the reason. */
  onlyIn(...states: string[]): () => string | null;
  /** Ok(new state) when accepted, and then it is recorded before this returns; Err(reason) when
   *  refused, and then nothing is written. With a key, an event already recorded is not sent again. */
  send(event: string, payload?: unknown, key?: string | null, at?: string): Result<string, Error>;
  /** Send the event that matches how a tool call stands: `events` maps a status of the call to an event. A status with no
   *  event sends nothing and gives null. Keyed by the call and its status, so the same outcome is sent once. */
  sendOutcome(story: { id: string; status: string }, events: Record<string, string>, payload?: unknown, at?: string): Result<string, Error> | null;
  /** Every accepted event, oldest first. */
  events(): KeptEvent[];
}

const guard = <T>(call: () => T): T => {
  try {
    return call();
  } catch (e) {
    if (e instanceof KeptMachineError) throw e;
    throw new KeptMachineError((e as Error).message);
  }
};
type EventData = { machine: string; n: number; event: string; payload: unknown; key: string | null };

// ---- a log in several files (7 Dec 2026; SPEC.md, "A log in several files") ----
// A keeper's log may go on in a new file. The newest file starts with a carry record, and a step
// of a machine is a finished request, of which the carry record holds no result. It holds instead,
// for each asker and machine, the id of its last step, the number of the file that step was done
// in and how many steps there are; and under each asker and key the finished requests asked with
// it, each with the file it ended in. So a machine is read from the newest file, and from at most
// the one older file the carry record names: for where it is, that of its last step; for an event
// under a key, that of the step recorded under the key.
type Step = { machine: string; record: KeptEvent }; // machine: the asker and the name, as `at` writes them
const SEEN = new Map<string, Step | null>(); // the id of a finished request -> the step it is, or null for no step
/** Forget what this process has read of older files: what a new process knows. For tests. */
export const forget = (): void => SEEN.clear();

type Data = Record<string, unknown>;
const isObject = (x: unknown): x is Data => typeof x === 'object' && x !== null && !Array.isArray(x);
const own = (x: unknown, name: string): unknown => (isObject(x) && Object.prototype.hasOwnProperty.call(x, name) ? x[name] : undefined);
/** A machine is who owns it and its name: the two as one text that no other pair gives. */
const at = (who: unknown, name: unknown): string => JSON.stringify([who, name]);
type Held = { last: string; file: number; steps: number };
type Carry = gate.Carried & { file: number; from: string; keys: Record<string, Record<string, [string, number][]>>; machines: Record<string, Record<string, Held>> };
const carried = (log: Chain): Carry | null => gate.carried(log) as Carry | null;
const there = (file: string): boolean => { try { lstatSync(file); return true; } catch { return false; } };
const copy = <T>(x: T): T => (x === undefined ? x : JSON.parse(JSON.stringify(x)));

interface Steps {
  last: Map<string, KeptEvent>; // machine -> the record of its last step done here
  count: Map<string, number>; // machine -> how many steps were done here
  keys: Map<string, [unknown, unknown]>; // machine and key -> [event, payload]: the first step done here under each key
  done: Map<string, Step>; // request id -> every step done here
}
/** What the records of one file say of kept machines. A step counts in the file it was done in.
 *  The steps of a file are taken in the order the gate gives its requests: those carried into it
 *  first, then those asked in it. */
function stepsIn(links: Chain): Steps {
  type Asked = { machine: string; data: Data; when: unknown };
  const asked = new Map<string, Asked>(), over = new Map<string, Asked>();
  for (const row of carried(links)?.open ?? []) {
    if (isObject(row.data) && typeof own(row.data, 'machine') === 'string') over.set(row.id, { machine: at(row.who, row.data.machine), data: row.data, when: row.when });
  }
  const done = new Map<string, unknown>();
  for (const link of links) {
    const entry = own(link, 'entry'), detail = own(entry, 'detail');
    if (!isObject(detail)) continue;
    if (detail.kind === 'request') {
      const data = detail.data;
      if (isObject(data) && typeof own(data, 'machine') === 'string') asked.set(link.seal, { machine: at(own(entry, 'who'), data.machine), data, when: own(entry, 'when') });
    } else if (detail.kind === 'done' && typeof detail.ref === 'string' && (asked.has(detail.ref) || over.has(detail.ref))) {
      done.set(detail.ref, detail.result);
    }
  }
  const out: Steps = { last: new Map(), count: new Map(), keys: new Map(), done: new Map() };
  for (const [id, { machine, data, when }] of [...over, ...asked]) {
    if (!done.has(id)) continue;
    const snap = done.get(id), key = own(data, 'key');
    const record = { id, n: own(data, 'n'), event: own(data, 'event'), payload: own(data, 'payload') ?? null, key: key ?? null, when,
      state: own(snap, 'state'), context: own(snap, 'context') } as KeptEvent;
    out.count.set(machine, (out.count.get(machine) ?? 0) + 1);
    if (typeof key === 'string' && !out.keys.has(at(machine, key))) out.keys.set(at(machine, key), [record.event, record.payload]);
    out.last.set(machine, record);
    out.done.set(id, { machine, record });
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

/** The step a finished request is, or null when it is no step of a machine: read from the older
 *  file the carry record of `log` says it ended in. Read once for each process: a finished
 *  request does not change. */
function seen(path: string, log: Chain, id: string, number: number): Step | null {
  if (!SEEN.has(id)) {
    const before = carried(log)!;
    const part = olderFile(keeper.real(path), number, before.file === number ? before.from : null);
    SEEN.set(id, stepsIn(part).done.get(id) ?? null);
  }
  return copy(SEEN.get(id)!);
}

/** A state machine named `name`, owned by `who`, kept in the keeper log at `path`. `rule` names a
 *  rule that needs no approval; each accepted event is recorded under it.
 *  secret: the owner's secret key (13 Dec 2026). Given, every step's request is signed with it,
 *  inside the same locked update, for the head of the log at that moment: a rule that lists
 *  askers demands it. A secret that is not a signing key is refused here, when the machine is made. */
export function keptMachine<C extends Context = Context>(
  path: string, rules: Rules, who: string, name: string, config: MachineConfig<C>, rule = 'free', secret?: string | null,
): KeptMachine<C> {
  if (typeof who !== 'string' || !who || typeof name !== 'string' || !name) throw new KeptMachineError("kept-machine: who is the owner's name and name is the machine's");
  if (!Object.prototype.hasOwnProperty.call(rules, rule)) throw new KeptMachineError(`kept-machine: the rules do not have the rule '${rule}'`);
  const r = rules[rule] as { approval?: unknown; check?: unknown };
  if (r.approval || r.check) throw new KeptMachineError(`kept-machine: the rule '${rule}' waits for a person; a machine's own steps cannot`);
  if (secret !== undefined && secret !== null) {
    try { publicKey(secret); } catch { throw new KeptMachineError('kept-machine: that is not a signing key'); }
  }
  guard(() => stateMachine(config)); // refuse a bad table now, not at the first event

  const me = at(who, name);
  /** This machine's recorded events, oldest first, from the requests of every file of the log. */
  const records = (files: Chain[]): KeptEvent[] => {
    const rows = new Map<string, gate.RequestInfo>(), results = new Map<string, unknown>();
    for (const log of files) {
      for (const q of gate.requests(rules, log)) rows.set(q.id, q); // a request carried on is told again by each file, as it stood at that file's end
      for (const link of log) {
        const detail = (link.entry as { detail?: { kind?: string; ref?: string; result?: unknown } }).detail;
        if (detail && detail.kind === 'done' && typeof detail.ref === 'string') results.set(detail.ref, detail.result);
      }
    }
    const out: KeptEvent[] = [];
    for (const q of rows.values()) {
      const d = q.data as EventData | null;
      if (q.who === who && typeof d === 'object' && d !== null && !Array.isArray(d) && d.machine === name && q.status === 'done') {
        const snap = (results.get(q.id) ?? {}) as { state?: string; context?: Context };
        out.push({ id: q.id, n: d.n, event: d.event, payload: d.payload ?? null, key: d.key ?? null, when: q.when,
          state: snap.state as string, context: snap.context as Context });
      }
    }
    return out;
  };
  /** What the carry record of the newest file holds of this machine: { last, file, steps }, or null. */
  const held = (log: Chain): Held | null => (own(own(carried(log)?.machines, who), name) as Held | undefined) ?? null;
  /** The last recorded event of this machine, or null: the last step done in the newest file
   *  `log`, or else the one the carry record names, read from the one older file it is in. */
  const last = (log: Chain, steps?: Steps): KeptEvent | null => {
    gate.requests(rules, log); // the file must check out before anything is read from it
    const here = (steps ?? stepsIn(log)).last.get(me);
    if (here) return here;
    const named = held(log);
    if (named === null) return null;
    const step = seen(path, log, named.last, named.file);
    if (step === null || step.machine !== me) {
      throw new keeper.KeeperError(`keeper: ${keeper.real(path)}.${named.file} does not hold the step ${named.last.slice(0, 12)} the carry record names as the last of a machine`);
    }
    return step.record;
  };
  /** The first event of this machine recorded under the key, [event, payload], or null: from the
   *  older files the carry record names under the key, one for each request it names, and then
   *  from the newest file. */
  const under = (log: Chain, steps: Steps, key: string): [unknown, unknown] | null => {
    const pairs = own(own(carried(log)?.keys, who), key);
    for (const [id, number] of (Array.isArray(pairs) ? pairs : []) as [string, number][]) {
      const step = seen(path, log, id, number);
      if (step !== null && step.machine === me) return [step.record.event, step.record.payload];
    }
    return steps.keys.get(at(me, key)) ?? null;
  };
  /** The machine as the log says it is: at the last recorded event, or at the start. */
  const machineAt = (record: KeptEvent | null): Machine<C> => {
    try {
      return record ? stateMachine(config, { state: record.state, context: record.context as C }) : stateMachine(config);
    } catch (e) {
      throw new KeptMachineError(`kept-machine: the log holds a state this table does not have: ${(e as Error).message}`);
    }
  };
  const now = (): Machine<C> => machineAt(guard(() => last(keeper.load(path, true))));

  const self: KeptMachine<C> = {
    state: () => now().state(),
    context: () => now().context(),
    can: (event, payload) => now().can(event, payload),
    onlyIn: (...states) => () => {
      const at = now().state() as string;
      return states.includes(at) ? null : `'${name}' is in '${at}', not in ${states.map((s) => `'${s}'`).join(' or ')}`;
    },
    events: () => guard(() => records(keeper.parts(path))), // every file: this is the whole history
    send(event, payload = null, key = null, at) {
      if (key !== null && (typeof key !== 'string' || !key)) throw new KeptMachineError('kept-machine: a key is a text that is not empty');
      let fingerprint: string;
      try {
        fingerprint = hash(payload ?? null);
      } catch {
        throw new KeptMachineError('kept-machine: the payload and the context must be plain data');
      }
      let answer: Result<string, Error> | undefined;
      guard(() => keeper.update(path, (log: Chain) => {
        const steps = stepsIn(log);
        const machine = machineAt(last(log, steps));
        if (key !== null) {
          const was = under(log, steps, key);
          if (was) {
            if (was[0] !== event || hash(was[1] ?? null) !== fingerprint) throw new KeptMachineError(`kept-machine: the key '${key}' was already used for a different event`);
            answer = ok(machine.state());
            return log;
          }
        }
        const result = machine.send(event, payload ?? undefined);
        if (result.kind !== 'ok') {
          answer = result;
          return log;
        }
        const data: EventData = { machine: name, n: (held(log)?.steps ?? 0) + (steps.count.get(me) ?? 0), event, payload: payload ?? null, key };
        const snapshot = machine.toJSON();
        try {
          hash(snapshot);
        } catch {
          throw new KeptMachineError('kept-machine: the payload and the context must be plain data');
        }
        const when = keeper.now(log, at);
        let next = gate.request(rules, log, who, 'event', rule, when, data, keeper.signRequest(log, who, 'event', rule, when, data, secret, rules));
        const id = head(next);
        next = gate.start(rules, next, id, when);
        next = gate.done(rules, next, id, when, [snapshot]);
        answer = result;
        return next;
      }, undefined, rules));
      return answer!;
    },
    sendOutcome(story, events, payload = null, at) {
      if (!story || typeof story.id !== 'string' || typeof story.status !== 'string') throw new KeptMachineError("kept-machine: an outcome is a call's story: it has an id and a status");
      const event = Object.prototype.hasOwnProperty.call(events, story.status) ? events[story.status] : undefined;
      return event === undefined ? null : self.send(event, payload, `outcome:${story.id}:${story.status}`, at);
    },
  };
  return self;
}

export default { keptMachine, forget, KeptMachineError };
