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
import { Chain, head } from '../../level-1/chain/index';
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

/** A state machine named `name`, owned by `who`, kept in the keeper log at `path`. `rule` names a
 *  rule that needs no approval; each accepted event is recorded under it. */
export function keptMachine<C extends Context = Context>(
  path: string, rules: Rules, who: string, name: string, config: MachineConfig<C>, rule = 'free',
): KeptMachine<C> {
  if (typeof who !== 'string' || !who || typeof name !== 'string' || !name) throw new KeptMachineError("kept-machine: who is the owner's name and name is the machine's");
  if (!Object.prototype.hasOwnProperty.call(rules, rule)) throw new KeptMachineError(`kept-machine: the rules do not have the rule '${rule}'`);
  const r = rules[rule] as { approval?: unknown; check?: unknown };
  if (r.approval || r.check) throw new KeptMachineError(`kept-machine: the rule '${rule}' waits for a person; a machine's own steps cannot`);
  guard(() => stateMachine(config)); // refuse a bad table now, not at the first event

  const records = (log: Chain): KeptEvent[] => {
    const results = new Map<string, unknown>();
    for (const link of log) {
      const detail = (link.entry as { detail?: { kind?: string; ref?: string; result?: unknown } }).detail;
      if (detail && detail.kind === 'done' && typeof detail.ref === 'string') results.set(detail.ref, detail.result);
    }
    const out: KeptEvent[] = [];
    for (const q of gate.requests(rules, log)) {
      const d = q.data as EventData | null;
      if (q.who === who && typeof d === 'object' && d !== null && !Array.isArray(d) && d.machine === name && q.status === 'done') {
        const snap = (results.get(q.id) ?? {}) as { state?: string; context?: Context };
        out.push({ id: q.id, n: d.n, event: d.event, payload: d.payload ?? null, key: d.key ?? null, when: q.when,
          state: snap.state as string, context: snap.context as Context });
      }
    }
    return out;
  };
  const machineAt = (recs: KeptEvent[]): Machine<C> => {
    const last = recs[recs.length - 1];
    try {
      return last ? stateMachine(config, { state: last.state, context: last.context as C }) : stateMachine(config);
    } catch (e) {
      throw new KeptMachineError(`kept-machine: the log holds a state this table does not have: ${(e as Error).message}`);
    }
  };
  const now = (): Machine<C> => machineAt(records(guard(() => keeper.load(path))));

  const self: KeptMachine<C> = {
    state: () => now().state(),
    context: () => now().context(),
    can: (event, payload) => now().can(event, payload),
    onlyIn: (...states) => () => {
      const at = now().state() as string;
      return states.includes(at) ? null : `'${name}' is in '${at}', not in ${states.map((s) => `'${s}'`).join(' or ')}`;
    },
    events: () => records(guard(() => keeper.load(path))),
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
        const recs = records(log);
        const machine = machineAt(recs);
        if (key !== null) {
          const seen = recs.find((e) => e.key === key);
          if (seen) {
            if (seen.event !== event || hash(seen.payload ?? null) !== fingerprint) throw new KeptMachineError(`kept-machine: the key '${key}' was already used for a different event`);
            answer = ok(machine.state());
            return log;
          }
        }
        const result = machine.send(event, payload ?? undefined);
        if (result.kind !== 'ok') {
          answer = result;
          return log;
        }
        const data: EventData = { machine: name, n: recs.length, event, payload: payload ?? null, key };
        const snapshot = machine.toJSON();
        try {
          hash(snapshot);
        } catch {
          throw new KeptMachineError('kept-machine: the payload and the context must be plain data');
        }
        const when = keeper.now(log, at);
        let next = gate.request(rules, log, who, 'event', rule, when, data);
        const id = head(next);
        next = gate.start(rules, next, id, when);
        next = gate.done(rules, next, id, when, [snapshot]);
        answer = result;
        return next;
      }));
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

export default { keptMachine, KeptMachineError };
