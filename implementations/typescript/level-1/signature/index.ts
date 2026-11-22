/**
 * signature — Level 1 Primitive
 *
 * Sign a value with a secret key; anyone with the matching public key can check it, and cannot
 * forge it. Ed25519 (RFC 8032, Node's built-in) over the level 0 hash of the value
 * (specs/level-1/signature/SPEC.md).
 */
import { createPrivateKey, createPublicKey, sign as edSign, verify as edVerify } from 'node:crypto';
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

/** True only when the signature was made over this value with the secret key of this public key.
 *  Anything malformed is false, never an error. */
export function verify(value: unknown, signatureHex: unknown, publicHex: unknown): boolean {
  const sig = unhex(signatureHex, 64), pub = unhex(publicHex, 32);
  if (!sig || !pub) return false;
  try {
    return edVerify(null, messageOf(value), publicKeyOf(pub), sig);
  } catch {
    return false;
  }
}

/** The raw primitive, for the RFC 8032 vectors. */
export const rawSign = (secretHex: string, msg: Buffer): string => edSign(null, msg, secretKey(seedOf(secretHex))).toString('hex');

export default { publicKey, sign, verify, messageOf };
