/**
 * chain — Level 1 Primitive
 *
 * A log you can only add to. Each link stores its entry, the seal of the link before it, and its
 * own seal: the level 0 hash of those two. Change any past entry and its seal no longer matches
 * (specs/level-1/chain/SPEC.md; proofs in proofs/lean/Uncode/Level1.lean).
 */
import { hash } from '../../level-0/hash/index';

export interface Link {
  readonly entry: unknown;
  readonly prev: string;
  readonly seal: string;
}
export type Chain = readonly Link[];

export const GENESIS = '0'.repeat(64);

export const sealOf = (prev: string, entry: unknown): string => hash([prev, entry]);

export const empty = (): Chain => [];

/** The seal of the last link, or GENESIS for the empty chain. Keep it somewhere else:
 *  it is the only thing that shows a chain was cut short. */
export const head = (chain: Chain): string => (chain.length ? chain[chain.length - 1].seal : GENESIS);

/** A new chain with one more link. The chain passed in is not changed. */
export function append(chain: Chain, entry: unknown): Chain {
  const prev = head(chain);
  return [...chain, Object.freeze({ entry, prev, seal: sealOf(prev, entry) })];
}

export const build = (items: readonly unknown[]): Chain => items.reduce<Chain>(append, empty());

export const entries = (chain: Chain): unknown[] => chain.map((link) => link.entry);

/** The position of the first link that does not check out, or -1 when every link does.
 *  known: how many links at the start the caller has checked already; they are not hashed again. */
export function firstBroken(chain: unknown, known = 0): number {
  if (!Array.isArray(chain)) return 0;
  let prev = known > 0 ? (chain[known - 1] as Link).seal : GENESIS;
  for (let i = known; i < chain.length; i++) {
    const link = chain[i] as Link | null;
    let ok = false;
    try {
      ok = typeof link === 'object' && link !== null && link.prev === prev &&
        typeof link.seal === 'string' && 'entry' in link && link.seal === sealOf(link.prev, link.entry);
    } catch {
      ok = false;
    }
    if (!ok) return i;
    prev = (link as Link).seal;
  }
  return -1;
}

export const verify = (chain: unknown): boolean => firstBroken(chain) === -1;

export default { GENESIS, empty, append, build, head, entries, firstBroken, verify };
