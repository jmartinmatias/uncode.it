/**
 * signature — Level 1 Primitive
 *
 * Sign a value with a secret key; anyone with the matching public key can check it, and cannot
 * forge it. Ed25519 (RFC 8032) over the level 0 hash of the value (specs/level-1/signature/SPEC.md).
 * Node's built-in signs and is asked first when checking; its no is checked here, see `holds`.
 */
import { createHash, createPrivateKey, createPublicKey, sign as edSign, verify as edVerify } from 'node:crypto';
import { hash } from '../../level-0/hash/index';

const HEX = /^[0-9a-f]*$/;
const unhex = (text: unknown, size: number): Buffer | null =>
  typeof text === 'string' && text.length === 2 * size && HEX.test(text) ? Buffer.from(text, 'hex') : null;

// Node takes keys in DER wrapping; these are the fixed prefixes for a raw Ed25519 key.
const secretKey = (seed: Buffer) => createPrivateKey({ key: Buffer.concat([Buffer.from('302e020100300506032b657004220420', 'hex'), seed]), format: 'der', type: 'pkcs8' });
const publicKeyOf = (raw: Buffer) => createPublicKey({ key: Buffer.concat([Buffer.from('302a300506032b6570032100', 'hex'), raw]), format: 'der', type: 'spki' });

function seedOf(secretHex: string): Buffer {
  const seed = unhex(secretHex, 32);
  if (!seed) throw new Error('signature: a secret key is 64 hex characters');
  return seed;
}

/** What is signed: the level 0 hash of the value, as 64 ASCII characters. */
export const messageOf = (value: unknown): Buffer => Buffer.from(hash(value), 'ascii');

export const publicKey = (secretHex: string): string =>
  (createPublicKey(secretKey(seedOf(secretHex))).export({ format: 'der', type: 'spki' }) as Buffer).subarray(12).toString('hex');

export const sign = (value: unknown, secretHex: string): string => edSign(null, messageOf(value), secretKey(seedOf(secretHex))).toString('hex');

// A public key of small order (eight points: y is 0, 1, p - 1 or one of the two below, read mod p,
// with either sign) is refused. With one, a fixed signature (R the neutral point, S = 0) passes for
// any message, or for one message in four: an approver listed with such a key, the all-zero key
// included, could be impersonated by anyone. RFC 8032 does not forbid these keys; libsodium refuses
// them. Added 29 Nov 2026, in Python, TypeScript and Go alike.
const P = (1n << 255n) - 19n;
const SMALL_ORDER_Y = new Set<bigint>([
  0n, 1n, P - 1n,
  0x5fc536d880238b13933c6d305acdfd5f098eff289f4c345b027b2c28f95e826n,
  0x7a03ac9277fdc74ec6cc392cfa53202a0f67100d760b3cba4fd84d3d706a17c7n,
]);

const number = (bytes: Buffer): bigint => BigInt('0x' + Buffer.from(bytes).reverse().toString('hex'));

/** True when the 32-byte public key is a point of small order (or reads as one). */
export function smallOrder(pub: Buffer): boolean {
  return SMALL_ORDER_Y.has((number(pub) & ((1n << 255n) - 1n)) % P);
}

// ---- RFC 8032 section 5.1.7, written out as in the Python brick (25 Dec 2026, BUGS.md row 693) ----
// Node 24 since 24.19 and Node 26 since 26.5 say no to a signature whose first half is the neutral
// point, though the RFC's equation holds and Python, Go, Rust, lunna and Node 16 to 22 say yes. An answer
// must not depend on the machine: so Node's yes is taken, which is quick, and its no is worked out here.
// Only public data goes in, so it need not be constant time.
const L = (1n << 252n) + 27742317777372353535851937790883648493n;
const mod = (n: bigint): bigint => ((n %= P) < 0n ? n + P : n);
function power(base: bigint, exponent: bigint): bigint {
  let out = 1n;
  for (; exponent > 0n; exponent >>= 1n, base = mod(base * base)) if (exponent & 1n) out = mod(out * base);
  return out;
}
const D = mod(-121665n * power(121666n, P - 2n));
const I = power(2n, (P - 1n) / 4n);

type Point = readonly [bigint, bigint, bigint, bigint]; // extended coordinates X, Y, Z, T

const add = (a: Point, b: Point): Point => {
  const A = mod((a[1] - a[0]) * (b[1] - b[0])), B = mod((a[1] + a[0]) * (b[1] + b[0]));
  const C = mod(2n * mod(a[3] * b[3]) * D), Z = mod(2n * a[2] * b[2]);
  const E = B - A, F = Z - C, G = Z + C, H = B + A;
  return [mod(E * F), mod(G * H), mod(F * G), mod(E * H)];
};

function times(n: bigint, p: Point): Point {
  let out: Point = [0n, 1n, 1n, 0n];
  for (; n > 0n; n >>= 1n, p = add(p, p)) if (n & 1n) out = add(out, p);
  return out;
}

const same = (a: Point, b: Point): boolean => mod(a[0] * b[2] - b[0] * a[2]) === 0n && mod(a[1] * b[2] - b[1] * a[2]) === 0n;

/** The point that 32 bytes stand for; null when they stand for none, or are not the one way to write it. */
function point(bytes: Buffer): Point | null {
  const n = number(bytes), sign = n >> 255n, y = n & ((1n << 255n) - 1n);
  if (y >= P) return null;
  const x2 = mod((y * y - 1n) * power(D * y * y + 1n, P - 2n));
  let x = power(x2, (P + 3n) / 8n);
  if (mod(x * x) !== x2) x = mod(x * I);
  if (mod(x * x) !== x2 || (x === 0n && sign === 1n)) return null;
  if ((x & 1n) !== sign) x = P - x;
  return [x, y, 1n, mod(x * y)];
}

const BASE = point(Buffer.from('58' + '66'.repeat(31), 'hex')) as Point;

/** Whether [S]B = R + [k]A holds for the signature R, S over the message under the public key A. */
export function holds(pub: Buffer, message: Buffer, sig: Buffer): boolean {
  const S = number(sig.subarray(32)), A = point(pub), R = point(sig.subarray(0, 32));
  if (!A || !R || S >= L) return false;
  const k = number(createHash('sha512').update(sig.subarray(0, 32)).update(pub).update(message).digest()) % L;
  return same(times(S, BASE), add(R, times(k, A)));
}

function nodeSaysYes(pub: Buffer, message: Buffer, sig: Buffer): boolean {
  try {
    return edVerify(null, message, publicKeyOf(pub), sig);
  } catch {
    return false;
  }
}

/** True only when the signature was made over this value with the secret key of this public key.
 *  Anything malformed is false, never an error. */
export function verify(value: unknown, signatureHex: unknown, publicHex: unknown): boolean {
  const sig = unhex(signatureHex, 64), pub = unhex(publicHex, 32);
  if (!sig || !pub || smallOrder(pub)) return false;
  let message: Buffer;
  try {
    message = messageOf(value);
  } catch {
    return false;
  }
  return nodeSaysYes(pub, message, sig) || holds(pub, message, sig);
}

/** The raw primitive, for the RFC 8032 vectors. */
export const rawSign = (secretHex: string, msg: Buffer): string => edSign(null, msg, secretKey(seedOf(secretHex))).toString('hex');

export default { publicKey, sign, verify, messageOf };
