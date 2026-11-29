// The TypeScript notification-system on the cases of scripts/notification_diff.py (run with TZ=UTC).
import { readFileSync } from 'node:fs';
import { notificationSystem } from '../implementations/typescript/level-4/notification-system/notification-system';

type Op = (string | number | null)[];
type Case = { quiet: ([number, number] | null)[]; pref: (number | null)[]; ops: Op[] };
const CHANNELS = ['email', 'sms', 'push', 'webhook'];
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    let clock = 0;
    const sent: string[] = [], held: string[] = [];
    const channel = (i: number) => ({ send: async (_to: string, _s: string, body: string) => { sent.push(`${body}/${i}/${clock}`); return { status: 'sent' as const, messageId: 'm' } } });
    const ns = notificationSystem({
      channels: Object.fromEntries(CHANNELS.map((n, i) => [n, channel(i)])),
      templates: { t: { subject: 's', body: '{{id}}' } },
      defaults: { channel: 'email', priority: 'normal' },
      now: () => clock * 60000,
    } as any);
    for (let u = 0; u < 3; u++) {
      const q = c.quiet[u], p = c.pref[u];
      if (q !== null || p !== null) {
        ns.setPreferences(`u${u}`, { channels: p === null ? {} : { [CHANNELS[p]!]: true }, ...(q === null ? {} : { quietHours: { start: q[0], end: q[1] } }) });
      }
    }
    const keys = new Map<number, string>();
    for (const op of c.ops) {
      clock = op[1] as number;
      if (op[0] === 'S' || op[0] === 'D') {
        const [, , i, u, urg, ch] = op as [string, number, number, number, number, number | null];
        const m = { to: `u${u}`, template: 't', data: { id: i }, priority: (urg ? 'urgent' : 'normal') as any, ...(ch === null ? {} : { channel: CHANNELS[ch] }) };
        if (op[0] === 'S') {
          const r: any = await ns.send(m);
          for (const x of r.kind === 'ok' ? [r.value] : []) if (x.deliverAt !== undefined) held.push(`h${i}@${Math.round(x.deliverAt / 60000)}`);
        }
        else keys.set(op[7] as number, ns.schedule(m, (op[6] as number) * 60000));
      } else if (op[0] === 'C') ns.cancel(keys.get(op[2] as number)!);
      else await ns.runDue();
    }
    out.push([...held, ...sent].join(' ') || 'none');
  }
  // Exit only once the output is written: a pipe takes 64 KB at a time.
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
})();
