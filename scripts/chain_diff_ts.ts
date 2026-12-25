// The TypeScript chain on the cases of scripts/chain_diff.py, each a line `values ; entries ; edits ; harm`:
// the values as tokens, an edit as in proofs/lean/diff/ChainDiff.lean, which says what each letter does.
import { readFileSync } from 'node:fs';
import { hash } from '../implementations/typescript/level-0/hash/index';
import { type Chain, type Link, GENESIS, append, build, entries, firstBroken, head, sealOf, verify } from '../implementations/typescript/level-1/chain/index';

const words = (s: string): string[] => s.split(' ').filter((w) => w !== '');
const attempt = (f: () => string): string => { try { return f(); } catch { return 'none'; } };

function read(ts: string[]): unknown {
  const t = ts.shift() as string;
  const rest = t.slice(1);
  switch (t[0]) {
    case 'n': return null;
    case 't': return true;
    case 'f': return false;
    case 'F': return () => 1;
    case 'i': return Number(rest);
    case 'd': return Buffer.from(rest, 'hex').readDoubleBE(0);
    case 's': return Buffer.from(rest, 'hex').toString('utf8');
    case 'l': return Array.from({ length: Number(rest) }, () => read(ts));
    case 'o': return Object.fromEntries(Array.from({ length: Number(rest) }, () => [read(ts), read(ts)]));
  }
  let v = read(ts);
  for (let k = 0; k < Number(rest); k++) v = [v];
  return v;
}

function change(c: Chain, v: unknown[], kind: string, i: number, j: number): Chain {
  if (kind === 'a') return append(c, v[j]);
  if (i >= c.length) return c;
  const link = c[i];
  // The seal of link j or, counting on past the last link, five texts more (`other` in ChainDiff.lean).
  const other = (old: string): string =>
    [...c.map((l) => l.seal), GENESIS, '', old.toUpperCase(), old.slice(0, -1)][j] ?? old.slice(0, -1) + 'x';
  const put = (l: Partial<Link>): Chain => c.map((x, k) => (k === i ? { ...x, ...l } : x));
  switch (kind) {
    case 'e': return put({ entry: v[j] });
    case 'f': return put({ entry: v[j], seal: sealOf(link.prev, v[j]) });
    case 'r': return [v[j], ...entries(c.slice(i + 1))].reduce<Chain>(append, c.slice(0, i));
    case 'p': return put({ prev: other(link.prev), seal: sealOf(other(link.prev), link.entry) });
    case 'q': return put({ prev: other(link.prev) });
    case 's': return put({ seal: other(link.seal) });
    case 'x': return [...c.slice(0, i), ...c.slice(i + j)];
    case 'w': return c.map((x, k) => (k === i ? c[j] : k === j ? link : x));
  }
  return [...c.slice(0, i), c[j], ...c.slice(i)];
}

// A chain with one link hurt in a way the types forbid and a file read back can hold; `harmed` in chain_diff.py says how.
function harmed(c: Chain, i: number, j: number): unknown {
  if (i >= c.length) return c;
  const { entry, prev, seal } = c[i];
  if (j > 5) return [c[i], '', {}, null, 0][j - 6];
  const link = [{ prev, seal: sealOf(prev, null) }, { prev, seal: sealOf(prev, undefined) }, { entry, seal },
    { entry, seal: attempt(() => hash([undefined, entry])) }, { entry, prev }, null][j];
  return [...c.slice(0, i), link, ...c.slice(i + 1)];
}

function shown(mark: string, c: Chain): string {
  const es = entries(c);
  return [mark + firstBroken(c), verify(c) ? 'valid' : 'broken', head(c), attempt(() => head(build(es))),
    es.map((e) => attempt(() => hash(e)).slice(0, 8)).join(',') || '-',
    c.map((l) => l.prev.slice(0, 8) + '/' + l.seal.slice(0, 8)).join(',') || '-'].join(' ');
}

const rows = (JSON.parse(readFileSync(0, 'utf8')) as string[]).map((line) => {
  const [values, xs, edits, harm] = line.split(';');
  const v = values.split(',').map((t) => read(words(t)));
  const chains: [string, Chain][] = [['', build(words(xs).map((x) => v[Number(x)]))]];
  for (const e of words(edits)) {
    const [at, i, j] = e.slice(1).split(':').map(Number);
    const c = chains[at][1];
    try { chains.push(['', change(c, v, e[0], i, j)]); } catch { chains.push(['!', c]); }
  }
  const [at, i, j] = harm.split(':').map(Number);
  const last = harmed(chains[at][1], i, j);
  return [...chains.map(([mark, c]) => shown(mark, c)), `${firstBroken(last)} ${verify(last) ? 'valid' : 'broken'}`].join(' | ');
});
process.stdout.write(JSON.stringify(rows));
