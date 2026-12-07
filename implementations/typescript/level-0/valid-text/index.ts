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
 * False when x is, or holds anywhere inside it (a list item, an object's key or value), text that
 * is not valid. Anything that is not text, a list or an object holds no text. A value that holds
 * itself is looked into once.
 */
export function validValue(x: unknown, seen: Set<object> = new Set()): boolean {
  if (typeof x === 'string') return valid(x);
  if (typeof x !== 'object' || x === null) return true;
  if (seen.has(x)) return true; // a value that holds itself: there is no new text in it
  seen.add(x);
  if (Array.isArray(x)) return x.every((v) => validValue(v, seen));
  return Object.entries(x).every(([k, v]) => valid(k) && validValue(v, seen));
}

export default valid;
