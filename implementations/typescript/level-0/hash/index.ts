/**
 * hash — a fingerprint of a value
 *
 * 64 hex characters, the same for equal values and the same in every language: SHA-256 over a
 * canonical encoding of the value (specs/level-0/hash/SPEC.md).
 */
import { createHash } from 'node:crypto';

function numberBytes(x: number): Buffer {
  if (Number.isNaN(x)) return Buffer.from('dnan');
  if (x === Infinity) return Buffer.from('dinf');
  if (x === -Infinity) return Buffer.from('d-inf');
  if (Number.isInteger(x)) return Buffer.from('di' + BigInt(x).toString());
  const bits = Buffer.alloc(8);
  bits.writeDoubleBE(x);
  return Buffer.from('dx' + bits.toString('hex'));
}

/**
 * The canonical encoding of a value: equal values give equal bytes.
 *
 * @throws TypeError for a value with no encoding (a function, a symbol, a class instance)
 */
export function canonical(value: unknown): Buffer {
  if (value === null) return Buffer.from('n');
  if (value === undefined) return Buffer.from('u');
  if (typeof value === 'boolean') return Buffer.from(value ? 't' : 'f');
  if (typeof value === 'number') return numberBytes(value);
  if (typeof value === 'bigint') return Buffer.from('di' + value.toString());
  if (typeof value === 'string') {
    const raw = Buffer.from(value, 'utf8');
    return Buffer.concat([Buffer.from(`s${raw.length}:`), raw]);
  }
  if (Array.isArray(value)) {
    return Buffer.concat([Buffer.from(`l${value.length}:`), ...value.map(canonical)]);
  }
  if (typeof value === 'object') {
    const proto = Object.getPrototypeOf(value);
    if (proto !== Object.prototype && proto !== null) {
      throw new TypeError('hash: only plain objects have a canonical encoding');
    }
    const record = value as Record<string, unknown>;
    const keys = Object.keys(record).sort((a, b) => Buffer.compare(Buffer.from(a, 'utf8'), Buffer.from(b, 'utf8')));
    // Two keys that differ only in lone surrogates would be written as the same bytes twice (30 Nov 2026).
    for (let i = 1; i < keys.length; i++) {
      if (Buffer.from(keys[i - 1], 'utf8').equals(Buffer.from(keys[i], 'utf8'))) {
        throw new TypeError('hash: two keys of an object are the same text once a lone surrogate is read as U+FFFD');
      }
    }
    const parts: Buffer[] = [Buffer.from(`o${keys.length}:`)];
    for (const key of keys) parts.push(canonical(key), canonical(record[key]));
    return Buffer.concat(parts);
  }
  throw new TypeError(`hash: a ${typeof value} has no canonical encoding`);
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
