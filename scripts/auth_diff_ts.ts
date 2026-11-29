// The TypeScript auth system on the cases of scripts/auth_diff.py.
import { readFileSync } from 'node:fs';
import { authSystem, type Session } from '../implementations/typescript/level-4/auth-system/auth-system';

type Op = ['l', number, boolean, number] | ['r', number] | ['f', number, number] | ['a', number, string, number];
type Case = { ttl: number; max: number; lock: number; empty: number; ops: Op[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const ROLES: Record<string, string[]> = { u0: ['admin'], u1: ['user'] };
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    let clock = 0;
    const a = authSystem({
      providers: { jwt: { type: 'jwt', secret: 's', ttlMs: c.ttl * 1000, refreshTtlMs: 1e12,
        validateCredentials: (u, p) => (p === 'pw' && ROLES[u] ? { userId: u, roles: ROLES[u] } : null) } },
      permissions: c.empty ? {} : { admin: ['*'], user: ['read'] },
      maxFailedAttempts: c.max, lockoutMs: c.lock * 1000, now: () => clock * 1000,
    });
    const sessions: Session[] = []; const said: string[] = [];
    for (const op of c.ops) {
      if (op[0] === 'l') {
        clock = op[3];
        const r = await a.authenticate({ provider: 'jwt', username: `u${op[1]}`, password: op[2] ? 'pw' : 'nope' });
        if (r.kind === 'ok') { sessions.push(r.value); said.push('ok'); } else said.push(r.error.code === 'RATE_LIMITED' ? 'locked' : 'bad');
      } else if (op[0] === 'r') {
        if (op[1] < sessions.length) a.revoke(sessions[op[1]].id);
        said.push('-');
      } else if (op[0] === 'f') {
        clock = op[2];
        const r = op[1] < sessions.length ? await a.refresh(sessions[op[1]]) : null;
        if (r && r.kind === 'ok') { sessions.push(r.value); said.push('ok'); } else said.push('no');
      } else {
        clock = op[3];
        said.push(op[1] < sessions.length && a.authorize(sessions[op[1]], op[2]).kind === 'ok' ? '1' : '0');
      }
    }
    out.push(said.join(' '));
  }
  process.stdout.write(JSON.stringify(out));
})();
