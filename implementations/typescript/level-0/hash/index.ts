/**
 * hash — a fingerprint of a value
 *
 * 64 hex characters, the same for equal values and the same in every language: SHA-256 over a
 * canonical encoding of the value (specs/level-0/hash/SPEC.md).
 */
import { createHash } from 'node:crypto';
import { MAX_DEPTH, repaired } from '../valid-text/index';

/** The UTF-8 bytes of a text, with each lone surrogate read as U+FFFD: the repair of the level 0 brick
 *  valid-text (7 Dec 2026; until then the encoder's own replacing was relied on, unnamed). */
const utf8 = (text: string): Buffer => Buffer.from(repaired(text), 'utf8');

function numberText(x: number): string {
  if (Number.isSafeInteger(x)) return 'di' + String(x);
  if (Number.isNaN(x)) return 'dnan';
  if (x === Infinity) return 'dinf';
  if (x === -Infinity) return 'd-inf';
  if (Number.isInteger(x)) return 'di' + BigInt(x).toString();
  const bits = Buffer.alloc(8);
  bits.writeDoubleBE(x);
  return 'dx' + bits.toString('hex');
}

const PLAIN = /^[\x00-\x7f]*$/; // ASCII, which is most of a log: its bytes are its characters

function textText(value: string): string {
  if (PLAIN.test(value)) return `s${value.length}:${value}`;
  const whole = repaired(value);
  return `s${Buffer.byteLength(whole, 'utf8')}:${whole}`;
}

/**
 * The canonical encoding of a value: equal values give equal bytes.
 *
 * @throws TypeError for a value with no encoding (a function, a symbol, a class instance, a value
 *   nested deeper than valid-text's MAX_DEPTH lists and objects)
 */
export function canonical(value: unknown): Buffer {
  const out: Out = { text: '', done: [] };
  write(value, MAX_DEPTH, out);
  return Buffer.concat([...out.done, Buffer.from(out.text, 'utf8')]);
}

/** What is written so far: the bytes of what is done, and the text that follows them. (25 Dec 2026: every
 *  value was a buffer of its own, copied once for each list and object it lies in.) */
interface Out { text: string; done: Buffer[] }
const PIECE = 1 << 16;

export const TOO_DEEP = `hash: a value nested deeper than ${MAX_DEPTH} lists and objects has no canonical encoding`;

/** room: how many more lists and objects may lie inside one another from here down. (7 Dec 2026:
 *  there was no count, so a value nested a few thousand deep, or one that holds itself, overflowed
 *  the stack here, stopped Python with a RecursionError, and killed Go's process.) */
function write(value: unknown, room: number, out: Out): void {
  if (out.text.length > PIECE) {
    out.done.push(Buffer.from(out.text, 'utf8')); // no text here ends in half a pair: each is repaired before it is written
    out.text = '';
  }
  if (typeof value === 'string') out.text += textText(value);
  else if (value === null) out.text += 'n';
  else if (value === undefined) out.text += 'u';
  else if (typeof value === 'boolean') out.text += value ? 't' : 'f';
  else if (typeof value === 'number') out.text += numberText(value);
  else if (typeof value === 'bigint') out.text += 'di' + value.toString();
  else if (typeof value !== 'object') throw new TypeError(`hash: a ${typeof value} has no canonical encoding`);
  else if (room <= 0) throw new TypeError(TOO_DEEP);
  else if (Array.isArray(value)) {
    out.text += `l${value.length}:`;
    let written = 0;
    value.forEach((item) => { write(item, room - 1, out); written++; });
    if (written !== value.length) throw new TypeError('hash: a list with a place left empty has no canonical encoding');
  } else {
    const proto = Object.getPrototypeOf(value);
    if (proto !== Object.prototype && proto !== null) {
      throw new TypeError('hash: only plain objects have a canonical encoding');
    }
    const record = value as Record<string, unknown>;
    const keys = inOrder(Object.keys(record));
    out.text += `o${keys.length}:`;
    for (const key of keys) {
      out.text += textText(key);
      write(record[key], room - 1, out);
    }
  }
}

/** The keys of an object in the order of their bytes. Plain ASCII keys are in that order as text. */
function inOrder(keys: string[]): string[] {
  if (keys.every((key) => PLAIN.test(key))) return keys.sort();
  keys.sort((a, b) => Buffer.compare(utf8(a), utf8(b)));
  // Two keys that differ only in lone surrogates would be written as the same bytes twice (30 Nov 2026).
  for (let i = 1; i < keys.length; i++) {
    if (utf8(keys[i - 1]).equals(utf8(keys[i]))) {
      throw new TypeError('hash: two keys of an object are the same text once a lone surrogate is read as U+FFFD');
    }
  }
  return keys;
}

/**
 * The SHA-256 fingerprint of a value.
 *
 * @param value - Any JSON-like value
 * @returns 64 lowercase hex characters
 */
export function hash(value: unknown): string {
  return createHash('sha256').update(canonical(value)).digest('hex');
}

export default hash;
