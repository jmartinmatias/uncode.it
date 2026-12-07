// The TypeScript empathy on the cases of scripts/empathy_diff.py.
import { readFileSync } from 'node:fs';
import { createEmpathy, type Interaction } from '../implementations/typescript/level-10/empathy/empathy';

type Case = { depth: number; th: number; cap: number; obs: [number, number, string, number][] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const CX = ['simple', 'moderate', 'complex'] as const;
const SENT = ['positive', 'neutral', 'negative'] as const;
const LEVELS = ['novice', 'intermediate', 'advanced', 'expert'];
const NEEDS = ['guidance', 'recovery', 'advanced', 'simplification'];
const PRIORITIES = ['low', 'medium', 'high', 'critical'];
const SEVERITIES = ['low', 'medium', 'high'];
const millionths = (x: number) => Math.floor(x * 1e6 + 0.5);

// an interaction that must be refused
const bad = (userId: string, timestamp: number, v: number): unknown => [
  { kind: 'query', userId: ' \t', timestamp, content: 'q', complexity: 'simple' },
  { kind: 'search', userId, timestamp, content: 'q', complexity: 'simple' },
  { kind: 'query', userId, timestamp, content: 'q', complexity: 'hard' },
  { kind: 'feedback', userId, timestamp, sentiment: 'angry', content: 'f' },
  { kind: 'error', userId, timestamp: NaN, errorType: 't1', context: 'ctx', recovered: false },
  null,
][v];

const out: string[] = [];
for (const c of cases) {
  const e = createEmpathy({ profileThreshold: c.th, maxRecommendations: c.cap, profileDepth: c.depth });
  const users: string[] = [];
  let ok = true;
  for (const [u, timestamp, k, v] of c.obs) {
    const userId = `u${u}`;
    if (k === 'x') {
      try { e.observe(bad(userId, timestamp, v) as Interaction); ok = false; } catch { /* refused, as it must be */ }
      continue;
    }
    if (k === 'q') e.observe({ kind: 'query', userId, timestamp, content: 'q', complexity: CX[v] });
    else if (k === 'n') e.observe({ kind: 'navigation', userId, timestamp, from: 'home', to: `d${v}`, duration: 5 });
    else if (k === 'e') e.observe({ kind: 'error', userId, timestamp, errorType: `t${v}`, context: 'ctx', recovered: v % 2 === 0 });
    else e.observe({ kind: 'feedback', userId, timestamp, sentiment: SENT[v], content: 'said' });
    if (!users.includes(userId)) users.push(userId);
  }
  const parts: string[] = [];
  for (const userId of users) {
    const head = `${userId.slice(1)} k${e.interactions(userId).length}`;
    const p = e.profile(userId);
    if (p === null) { parts.push(head); continue; }
    const src = new Map(p.frustrations.map((f) => [f.description,
      f.id === 'frustration:feedback' ? 'fb' : 'e' + f.id.slice('frustration:error:t'.length)]));
    const needs = e.anticipateNeeds(userId);
    const recs = e.generateRecommendations(userId);
    const cx = p.preferences.filter((x) => x.category === 'query-complexity');
    parts.push([
      head,
      `x${LEVELS.indexOf(p.expertise)}`,
      `t${p.firstSeen}-${p.lastSeen}`,
      'p' + (p.preferences.filter((x) => x.category === 'navigation')
        .map((x) => `${x.value.slice(1)}:${x.observedCount}:${millionths(x.confidence)}`).join(',') || '-'),
      'c' + (cx.length ? `${CX.indexOf(cx[0].value as typeof CX[number])}:${cx[0].observedCount}:${millionths(cx[0].confidence)}` : '-'),
      'g' + (p.goals.map((g) => `${g.id === 'goal:explore' ? 'e' : 'l'}:${Math.round(g.progress * 5)}:${g.relatedInteractions}`).join(',') || '-'),
      'f' + (p.frustrations.map((f) => `${src.get(f.description)}:${f.occurrences}:${SEVERITIES.indexOf(f.severity) + 1}:${f.lastSeen}`).join(',') || '-'),
      'n' + (needs.map((n) => `${NEEDS.indexOf(n.kind)}:${Math.round(n.confidence * 10)}${n.kind === 'recovery' ? ':' + src.get(n.area) : ''}`).join(',') || '-'),
      'r' + (recs.map((r) => String(PRIORITIES.indexOf(r.priority))).join('.') || '-'),
    ].join(' '));
  }
  const row = (parts.join(' | ') || '-') + ' ; O ' + (e.profiles().map((p) => p.userId.slice(1)).join('.') || '-');
  out.push(ok ? row : 'NOT REFUSED ' + row);
}
process.stdout.write(JSON.stringify(out), () => process.exit(0));
