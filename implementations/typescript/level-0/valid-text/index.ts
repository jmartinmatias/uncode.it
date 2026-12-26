/**
 * valid-text — Level 0 Primitive
 *
 * Text that is, or is not, valid Unicode, and the one way such text is repaired
 * (specs/level-0/valid-text/SPEC.md; proofs in proofs/lean/Uncode/Level0.lean, valid_text_*).
 *
 * TypeScript text is a list of 16-bit units. A unit from D800 to DFFF is a surrogate. A high one
 * followed by a low one is a pair, and stands for one character; any other surrogate is a lone
 * one: half of a pair, not a character. A JSON escape such as "\ud800" gives one. Text that holds
 * a lone surrogate is not valid.
 */

const LONE = /[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/;
const EACH_LONE = new RegExp(LONE.source, 'g');

/** True exactly when the text holds no lone surrogate. */
export function valid(text: string): boolean {
  return !LONE.test(text);
}

/**
 * The text with every lone surrogate read as U+FFFD. Valid text comes back as it is.
 * This is what the UTF-8 encoder (Buffer.from(text, 'utf8')) and Go's JSON reader do.
 */
export function repaired(text: string): string {
  return valid(text) ? text : text.replace(EACH_LONE, '\ufffd');
}

/**
 * How many lists and objects may lie one inside the other in a value. A value nested deeper is
 * refused, here and by hash, in every language (7 Dec 2026: until then Go looked 1000 levels down
 * and took what lay deeper as valid, and Python stopped with a RecursionError near 490 levels).
 * 200 is what the hash of every language takes with room to spare: Python's, the narrowest, takes 490.
 */
export const MAX_DEPTH = 200;

/** What a list or an object holds: its items, or its values (its keys are text, and hold nothing). */
const inside = (x: object): unknown[] => (Array.isArray(x) ? x : Object.values(x));

/**
 * True when x holds more than `limit` lists and objects one inside the other. A value that holds
 * itself is too deep: it never ends. The walk keeps its own count and its own list of what is left
 * to look at, so it never overflows the stack, however deep x is.
 */
export function tooDeep(x: unknown, limit: number = MAX_DEPTH): boolean {
  const entered = new Map<object, number>(); // a list or object -> the greatest depth at which it has been entered
  const todo: [unknown, number][] = [[x, 0]];
  for (let next = todo.pop(); next !== undefined; next = todo.pop()) {
    const [v, depth] = next;
    if (typeof v !== 'object' || v === null) continue;
    if (depth >= limit) return true;
    if ((entered.get(v) ?? -1) >= depth) continue; // looked into before, at least as deep down as now
    entered.set(v, depth);
    for (const item of inside(v)) todo.push([item, depth + 1]);
  }
  return false;
}

/**
 * True exactly when x is not too deep (tooDeep, with the same limit) and every text in it (a list
 * item, an object's key or value) is valid. Anything that is not text, a list or an object holds no
 * text. So a value this accepts holds no text that is not valid, at any depth
 * (valid_text_value_checked_cannot_miss). One walk, the same as tooDeep's.
 */
export function validValue(x: unknown, limit: number = MAX_DEPTH): boolean {
  const entered = new Map<object, number>();
  const todo: [unknown, number][] = [[x, 0]];
  for (let next = todo.pop(); next !== undefined; next = todo.pop()) {
    const [v, depth] = next;
    if (typeof v === 'string') {
      if (!valid(v)) return false;
    } else if (typeof v === 'object' && v !== null) {
      if (depth >= limit) return false;
      if ((entered.get(v) ?? -1) >= depth) continue;
      entered.set(v, depth);
      if (!Array.isArray(v) && !Object.keys(v).every(valid)) return false;
      for (const item of inside(v)) {
        if (typeof item !== 'string') todo.push([item, depth + 1]);
        else if (!valid(item)) return false;
      }
    }
  }
  return true;
}

export default valid;
