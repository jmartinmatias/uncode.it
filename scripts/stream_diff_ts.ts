// The TypeScript stream on the cases of scripts/stream_diff.py.
import { readFileSync } from 'node:fs';
import { fromGenerator, fromIterable, repeat, stream, take, type Stream } from '../implementations/typescript/level-2/stream/index';

type V = number | [V, V]; // a number, or a pair that zip made
type Case = { streams: string[][]; reads: string[][] };

const total = (v: V): number => (typeof v === 'number' ? v : total(v[0]) + total(v[1]));
const each = (f: (x: number) => number, v: V): V => (typeof v === 'number' ? f(v) : [each(f, v[0]), each(f, v[1])]);
const mod = (x: number, m: number): number => ((x % m) + m) % m;
const show = (v: V): string => (typeof v === 'number' ? String(v) : `(${show(v[0])}:${show(v[1])})`);
const showAll = (vs: V[]): string => vs.map(show).join(',') || '-';
const numbers = (w: string): number[] => w.slice(1).split(',').map(Number);

function fn(w: string): (v: V) => V {
  const [a, b, m] = numbers(w);
  switch (w[0]) {
    case 's': return total;
    case 'a': return (v) => each((x) => x + a, v);
    case 'x': return (v) => each((x) => x * a, v);
    case 'k': return (v) => each((x) => mod(x * a + b, m), v);
    default: return (v) => v;
  }
}

function test(w: string): (v: V) => boolean {
  const [a, b] = numbers(w);
  switch (w[0]) {
    case 'm': return (v) => mod(total(v), a) === b;
    case 'g': return (v) => total(v) > a;
    default: return () => w === 'y';
  }
}

/** What a function of the case raises when it is called once too often. */
class Stop extends Error {}

function* steps(a: V, f: (v: V) => V): Generator<V> {
  for (; ; a = f(a)) yield a;
}

function one(c: Case): string {
  let calls: Record<string, number> = {}; // of this read
  const ever: Record<string, number> = {}; // since the start
  let stop: Record<string, number> = {}; // at which call a function raises
  let started = 0; // generators with a clean-up that have started and not ended
  const counted = <T>(j: number | string, f: (v: V) => T) => (v: V): T => {
    for (const count of [calls, ever]) count[j] = (count[j] ?? 0) + 1;
    if (calls[j] > 5000) { console.error('a read does not end: ' + JSON.stringify(c)); process.exit(1); }
    if (calls[j] >= stop[j]) throw new Stop();
    return f(v);
  };
  function* closing(a: V, f: (v: V) => V): Generator<V> {
    started++;
    try { yield* steps(a, f); } finally { started--; }
  }
  // A plain source is made in one of three ways.
  const source = (way: number, a: V, f: (v: V) => V): Stream<V> => {
    switch (way % 3) {
      case 1: return fromIterable({ [Symbol.iterator]: () => closing(a, f) });
      case 2: return fromGenerator(() => closing(a, f));
      default: return stream<V>(a, f);
    }
  };
  const showCalls = (kinds = 'im', count = calls): string => c.streams.flatMap((s, j) => (kinds.includes(s[0]) ? [count[j] ?? 0] : [])).join('.') || '-';
  const made: Stream<V>[] = [];
  c.streams.forEach(([kind, a, b], j) => {
    switch (kind) {
      case 'r': made.push(repeat<V>(Number(a))); break;
      case 'g': made.push(fromIterable(steps(Number(a), counted(j, fn(b))))); break;
      case 'i': made.push(source(j + Number(a) + 3, Number(a), counted(j, fn(b)))); break;
      case 'm': made.push(made[Number(a)].map(counted(j, fn(b)))); break;
      case 's': made.push(made[Number(a)].skip(Number(b))); break;
      default: made.push(made[Number(a)].zip(made[Number(b)]) as Stream<V>);
    }
  });

  const reader = (kind: string, from: Stream<V>, n: number, stops: Record<string, number>, after = ''): (() => string) => {
    const got: V[] = [];
    const s = kind === 't' ? from : from.map((v) => { got.push(v); return v; }); // writes down what came out, also when the read is stopped
    return () => {
      got.length = 0;
      stop = stops;
      let stopped = false;
      let xs = got;
      try { xs = n % 2 ? take(s, n) : s.take(n); } catch (e) { if (!(e instanceof Stop)) throw e; stopped = true; }
      const text = [showAll(xs) + (stopped ? '!' : '')];
      if (kind !== 'b' || !stopped) text.push(showCalls());
      if (kind === 'f') text.push(String(calls.test ?? 0), ...('mq'.includes(after[0]) ? [String(calls.after ?? 0)] : []));
      return text.join(';') + (started ? ` and ${started} not cleaned up` : '');
    };
  };

  const filtered = (s: Stream<V>, p: string, after: string): Stream<V> => {
    const some = s.filter(counted('test', test(p))), arg = after.slice(1);
    switch (after[0]) {
      case 's': return some.skip(Number(arg));
      case 'm': return some.map(counted('after', fn(arg)));
      case 'q': return some.filter(counted('after', test(arg)));
      case 'z': return some.zip(made[Number(arg)]) as Stream<V>;
      default: return some;
    }
  };

  const out = [showCalls()];
  let read = (): string => 'nothing to read again';
  for (const [kind, j, ...w] of c.reads) {
    calls = {};
    stop = {};
    if (kind === 't') read = reader(kind, made[Number(j)], Number(w[0]), {});
    if (kind === 'b') read = reader(kind, made[Number(j)], Number(w[0]), { [w[1]]: Number(w[2]) });
    if (kind === 'f') read = reader(kind, filtered(made[Number(j)], w[0], w[3]), Number(w[2]), { test: Number(w[1]) + 1 }, w[3]);
    out.push(read());
  }
  return [...out, showCalls('g', ever)].join(' | ');
}

process.stdout.write(JSON.stringify((JSON.parse(readFileSync(0, 'utf8')) as Case[]).map(one)));
