//! valid-text: text that is, or is not, valid Unicode, and the one way such text is repaired
//! (specs/level-0/valid-text/SPEC.md; proofs in proofs/lean/Uncode/Level0.lean, valid_text_*).
//!
//! A Rust `String` is always valid, so the Rust hash and record have nothing to check. What is
//! here is the model the theorems are about, on code points as numbers (`valid`, `repaired`,
//! `encoded`: the Lean `vtValid`, `vtRepaired`, `vtEncoded`), and the rule for bytes that Go
//! follows (`valid_bytes`, `repaired_bytes`), so that Go has a second opinion.

/// A surrogate: a code point from D800 to DFFF, half of a pair and not a character.
pub fn surrogate(c: u32) -> bool {
    (0xD800..=0xDFFF).contains(&c)
}

fn high(c: u32) -> bool {
    (0xD800..=0xDBFF).contains(&c)
}

fn low(c: u32) -> bool {
    (0xDC00..=0xDFFF).contains(&c)
}

/// The character a pair stands for.
pub fn join(h: u32, l: u32) -> u32 {
    0x10000 + (h - 0xD800) * 0x400 + (l - 0xDC00)
}

/// Valid text holds no surrogate.
pub fn valid(points: &[u32]) -> bool {
    points.iter().all(|&c| !surrogate(c))
}

/// The text with every high surrogate that is followed by a low one joined with it into the
/// character the pair stands for, and every other surrogate read as U+FFFD.
pub fn repaired(points: &[u32]) -> Vec<u32> {
    let mut out = Vec::with_capacity(points.len());
    let mut i = 0;
    while i < points.len() {
        let c = points[i];
        if high(c) && i + 1 < points.len() && low(points[i + 1]) {
            out.push(join(c, points[i + 1]));
            i += 2;
        } else {
            out.push(if surrogate(c) { 0xFFFD } else { c });
            i += 1;
        }
    }
    out
}

/// The UTF-8 bytes of one code point, as the Lean `vtUtf8` writes them.
pub fn utf8(c: u32) -> Vec<u8> {
    if c < 0x80 {
        vec![c as u8]
    } else if c < 0x800 {
        vec![(0xC0 + c / 64) as u8, (0x80 + c % 64) as u8]
    } else if c < 0x10000 {
        vec![(0xE0 + c / 4096) as u8, (0x80 + c / 64 % 64) as u8, (0x80 + c % 64) as u8]
    } else {
        vec![(0xF0 + c / 262144) as u8, (0x80 + c / 4096 % 64) as u8, (0x80 + c / 64 % 64) as u8, (0x80 + c % 64) as u8]
    }
}

/// The bytes a text is hashed and stored as: the UTF-8 of the repaired text.
pub fn encoded(points: &[u32]) -> Vec<u8> {
    repaired(points).into_iter().flat_map(utf8).collect()
}

/// Whether the bytes are valid UTF-8.
pub fn valid_bytes(bytes: &[u8]) -> bool {
    std::str::from_utf8(bytes).is_ok()
}

/// The bytes as text, with each byte that is not part of valid UTF-8 read as U+FFFD, one U+FFFD
/// for each such byte. This is Go's rule (`string([]rune(s))`, and its JSON writer). It is not
/// `String::from_utf8_lossy`, which gives one U+FFFD for a whole sequence cut short.
pub fn repaired_bytes(bytes: &[u8]) -> String {
    let mut out = String::with_capacity(bytes.len());
    let mut rest = bytes;
    loop {
        match std::str::from_utf8(rest) {
            Ok(s) => {
                out.push_str(s);
                return out;
            }
            Err(e) => {
                let good = e.valid_up_to();
                out.push_str(std::str::from_utf8(&rest[..good]).expect("valid up to here"));
                out.push('\u{FFFD}');
                rest = &rest[good + 1..];
            }
        }
    }
}

/// How many lists and objects may lie one inside the other in a value. A value nested deeper is
/// refused, by valid-text and by hash, in every language (7 Dec 2026).
pub const MAX_DEPTH: usize = 200;

/// True when the value holds more than `limit` lists, pairs and objects one inside the other.
/// The walk keeps its own count and its own list of what is left to look at. (A Rust value cannot
/// hold itself, and its text is always valid, so this is all of `validValue` that Rust needs.)
pub fn too_deep(v: &crate::is_type::Value, limit: usize) -> bool {
    use crate::is_type::Value;
    let mut todo = vec![(v, 0usize)];
    while let Some((v, depth)) = todo.pop() {
        if !matches!(v, Value::List(_) | Value::Pair(..) | Value::Object(_)) {
            continue;
        }
        if depth >= limit {
            return true;
        }
        match v {
            Value::List(items) => todo.extend(items.iter().map(|item| (item, depth + 1))),
            Value::Pair(a, b) => todo.extend([(&**a, depth + 1), (&**b, depth + 1)]),
            Value::Object(m) => todo.extend(m.values().map(|item| (item, depth + 1))),
            _ => {}
        }
    }
    false
}

/// The Lean `VtValue`: a JSON-like value as far as text goes, with texts as code points so that a
/// text that is not valid can be written down. An object is its keys and its values.
#[derive(Debug, Clone, PartialEq)]
pub enum Tree {
    Text(Vec<u32>),
    Other,
    List(Vec<Tree>),
    Object(Vec<Vec<u32>>, Vec<Tree>),
}

impl Tree {
    fn items(&self) -> &[Tree] {
        match self {
            Tree::List(items) | Tree::Object(_, items) => items,
            _ => &[],
        }
    }
}

/// The Lean `vtDepth`: how many lists and objects lie one inside the other.
pub fn depth(v: &Tree) -> usize {
    let mut deepest = 0;
    let mut todo = vec![(v, 0usize)];
    while let Some((v, above)) = todo.pop() {
        if matches!(v, Tree::List(_) | Tree::Object(..)) {
            deepest = deepest.max(above + 1);
            todo.extend(v.items().iter().map(|item| (item, above + 1)));
        }
    }
    deepest
}

/// The Lean `vtFits`: the walk with the room that is left. A list or an object met when no room
/// is left does not fit.
pub fn fits(limit: usize, v: &Tree) -> bool {
    let mut todo = vec![(v, limit)];
    while let Some((v, room)) = todo.pop() {
        if matches!(v, Tree::List(_) | Tree::Object(..)) {
            if room == 0 {
                return false;
            }
            todo.extend(v.items().iter().map(|item| (item, room - 1)));
        }
    }
    true
}

/// The Lean `vtValueValid`: every text of the value, keys included, is valid.
pub fn value_valid(v: &Tree) -> bool {
    let mut todo = vec![v];
    while let Some(v) = todo.pop() {
        match v {
            Tree::Text(t) if !valid(t) => return false,
            Tree::Object(keys, _) if !keys.iter().all(|k| valid(k)) => return false,
            _ => todo.extend(v.items()),
        }
    }
    true
}

/// The Lean `vtValueChecked`: what `validValue` answers with a limit. The value fits, and every
/// text in it is valid.
pub fn value_checked(limit: usize, v: &Tree) -> bool {
    fits(limit, v) && value_valid(v)
}

/// A tree is freed without recursion, so that one nested very deep does not overflow the stack.
impl Drop for Tree {
    fn drop(&mut self) {
        let mut todo = match self {
            Tree::List(items) | Tree::Object(_, items) => std::mem::take(items),
            _ => return,
        };
        while let Some(mut v) = todo.pop() {
            if let Tree::List(items) | Tree::Object(_, items) = &mut v {
                todo.append(items);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashMap;

    const POOL: [u32; 22] = [
        0x41, 0x7A, 0, 0x7F, 0x80, 0x7FF, 0x800, 0xE9, 0x4E2D, 0xD7FF, 0xD800, 0xD83D, 0xDBFF, 0xDC00, 0xDE00, 0xDFFF, 0xE000, 0xFFFD,
        0xFFFF, 0x10000, 0x1F600, 0x10FFFF,
    ];
    const PIECES: [&[u8]; 34] = [
        b"A", b"z", b"\x00", b"\x7f", "\u{80}".as_bytes(), "\u{7ff}".as_bytes(), "\u{800}".as_bytes(), "é".as_bytes(), "中".as_bytes(),
        "\u{d7ff}".as_bytes(), "\u{e000}".as_bytes(), "\u{fffd}".as_bytes(), "\u{ffff}".as_bytes(), "\u{10000}".as_bytes(),
        "\u{1F600}".as_bytes(), "\u{10ffff}".as_bytes(), b"\x80", b"\xbf", b"\xc0", b"\xc1", b"\xc2", b"\xe0", b"\xe2\x82",
        b"\xf0\x9f\x98", b"\xf0", b"\xf5", b"\xff", b"\xfe", b"\xc0\x80", b"\xe0\x80\x80", b"\xed\xa0\x80", b"\xed\xbf\xbf",
        b"\xf4\x90\x80\x80", b"\xf8\x88\x80\x80\x80",
    ];

    struct Rng(u64);
    impl Rng {
        fn below(&mut self, k: usize) -> usize {
            self.0 = self.0.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            ((self.0 >> 33) as usize) % k
        }
    }

    fn texts(n: usize) -> Vec<Vec<u32>> {
        let mut rng = Rng(20261207);
        (0..n).map(|_| (0..rng.below(9)).map(|_| POOL[rng.below(POOL.len())]).collect()).collect()
    }

    fn byte_texts(n: usize) -> Vec<Vec<u8>> {
        let mut rng = Rng(7);
        (0..n).map(|_| (0..rng.below(9)).flat_map(|_| PIECES[rng.below(PIECES.len())].to_vec()).collect()).collect()
    }

    #[test]
    fn s1_valid() {
        assert!(valid(&[]) && valid(&[0x61]) && valid(&[0xD7FF, 0xE000, 0xFFFD, 0x1F600, 0x10FFFF]));
        assert!(!valid(&[0xD800]) && !valid(&[0x61, 0xDFFF]) && !valid(&[0xD83D, 0xDE00]));
    }

    #[test]
    fn s2_repaired() {
        assert_eq!(repaired(&[0x61, 0xD800]), [0x61, 0xFFFD]);
        assert_eq!(repaired(&[0xD83D, 0xDE00]), [0x1F600]);
        assert_eq!(repaired(&[0xDE00, 0xD83D]), [0xFFFD, 0xFFFD]);
        assert_eq!(repaired(&[0xD800, 0xD83D, 0xDE00, 0xDE00]), [0xFFFD, 0x1F600, 0xFFFD]);
        assert_eq!(repaired(&[0xD800, 0xDC00]), [0x10000]);
        assert_eq!(repaired(&[0xDBFF, 0xDFFF]), [0x10FFFF]);
        assert_eq!(repaired(&[]), Vec::<u32>::new());
    }

    #[test]
    fn the_rules_on_many_texts() {
        let all = texts(6000);
        let mut by_bytes: HashMap<Vec<u8>, Vec<u32>> = HashMap::new();
        let mut invalid = 0;
        for (i, t) in all.iter().enumerate() {
            let r = repaired(t);
            assert!(valid(&r)); // valid_text_repaired_is_valid
            assert_eq!(valid(t), r == *t); // valid_text_valid_iff_unchanged, valid_text_repaired_of_valid
            assert_eq!(repaired(&r), r); // valid_text_repaired_twice
            assert!(r.len() <= t.len()); // valid_text_repaired_not_longer
            assert_eq!(encoded(&r), encoded(t)); // valid_text_encoded_of_repaired
            let text: String = r.iter().map(|&c| char::from_u32(c).expect("a character")).collect();
            assert_eq!(encoded(t), text.as_bytes()); // the model's UTF-8 is Rust's
            if valid(t) {
                // valid_text_same_bytes_same_text, valid_text_valid_never_collide
                assert_eq!(by_bytes.entry(encoded(t)).or_insert_with(|| t.clone()), t);
            } else {
                invalid += 1;
                assert_ne!(r, *t); // valid_text_invalid_has_a_twin
            }
            if i > 0 {
                let both: Vec<u32> = all[i - 1].iter().chain(t).cloned().collect();
                assert_eq!(valid(&both), valid(&all[i - 1]) && valid(t)); // valid_text_valid_append
            }
        }
        assert!(invalid > 1500 && invalid < 5900, "{invalid} of 6000 are not valid: the generator is off");
    }

    #[test]
    fn utf8_is_one_to_one() {
        // valid_text_utf8_one_to_one: every code point has its own bytes, and they are Rust's.
        let mut seen: HashMap<Vec<u8>, u32> = HashMap::new();
        for c in (0..0x110000u32).step_by(7).chain(POOL) {
            if surrogate(c) {
                continue;
            }
            let b = utf8(c);
            assert_eq!(b, char::from_u32(c).expect("a character").to_string().as_bytes());
            assert_eq!(*seen.entry(b).or_insert(c), c);
        }
    }

    #[test]
    fn a_pair_stands_for_one_character() {
        // valid_text_join_range, valid_text_join_one_to_one, on every pair
        let mut next = 0x10000;
        for h in 0xD800..=0xDBFF {
            for l in 0xDC00..=0xDFFF {
                assert_eq!(join(h, l), next);
                next += 1;
            }
        }
        assert_eq!(next, 0x110000);
        let units: Vec<u16> = "\u{1F600}".encode_utf16().collect();
        assert_eq!(join(units[0] as u32, units[1] as u32), 0x1F600);
    }

    #[test]
    fn two_texts_can_repair_alike_and_repair_is_of_the_whole_text() {
        assert_eq!(repaired(&[0xD800]), repaired(&[0xDC00])); // valid_text_repair_collides
        assert_eq!(encoded(&[0xD800]), encoded(&[0xDC00]));
        let pieces: Vec<u32> = repaired(&[0xD83D]).into_iter().chain(repaired(&[0xDE00])).collect();
        assert_ne!(repaired(&[0xD83D, 0xDE00]), pieces); // valid_text_repair_is_not_piecewise
    }

    #[test]
    fn the_model_agrees_with_rusts_own_reading_of_sixteen_bit_units() {
        for t in texts(6000) {
            if t.iter().any(|&c| c > 0xFFFF) {
                continue;
            }
            let units: Vec<u16> = t.iter().map(|&c| c as u16).collect();
            let lossy: Vec<u32> = String::from_utf16_lossy(&units).chars().map(|c| c as u32).collect();
            assert_eq!(repaired(&t), lossy);
        }
    }

    #[test]
    fn bytes_follow_gos_rule() {
        assert!(valid_bytes(b"") && valid_bytes("pay 😀 \u{fffd}".as_bytes()));
        for bad in [&b"\xff"[..], b"a\x80", b"\xc0\x80", b"\xe2\x82", b"\xed\xa0\x80", b"\xf4\x90\x80\x80"] {
            assert!(!valid_bytes(bad));
        }
        assert_eq!(repaired_bytes(b"caf\xe9"), "caf\u{fffd}");
        assert_eq!(repaired_bytes(b"\xe2\x82"), "\u{fffd}\u{fffd}"); // one for each byte
        assert_eq!(repaired_bytes(b"\xed\xa0\x80"), "\u{fffd}\u{fffd}\u{fffd}");
        assert_eq!(repaired_bytes(b"\xf0\x9f\x98\x80\xf0\x9f\x98"), "😀\u{fffd}\u{fffd}\u{fffd}");
        assert_ne!(repaired_bytes(b"\xe2\x82"), String::from_utf8_lossy(b"\xe2\x82"));
        let mut invalid = 0;
        for b in byte_texts(6000) {
            let r = repaired_bytes(&b);
            assert_eq!(valid_bytes(&b), r.as_bytes() == b);
            assert_eq!(repaired_bytes(r.as_bytes()), r);
            if !valid_bytes(&b) {
                invalid += 1;
                assert!(r.contains('\u{FFFD}'));
            }
        }
        assert!(invalid > 1500, "{invalid} of 6000 are not valid: the generator is off");
    }
}

#[cfg(test)]
mod value_tests {
    use super::*;
    use crate::is_type::Value;

    fn nested(depth: usize, leaf: Tree, objects: bool) -> Tree {
        (0..depth).fold(leaf, |v, _| if objects { Tree::Object(vec![vec![0x6B]], vec![v]) } else { Tree::List(vec![v]) })
    }

    fn good() -> Tree {
        Tree::Text(vec![0x61])
    }

    fn bad() -> Tree {
        Tree::Text(vec![0xD800])
    }

    #[test]
    fn a_value_is_valid_when_every_text_in_it_is() {
        // valid_text_value_valid_iff
        assert!(value_valid(&Tree::Other) && value_valid(&good()) && value_valid(&Tree::List(vec![])));
        assert!(value_valid(&Tree::Object(vec![vec![0x6B]], vec![Tree::List(vec![good(), Tree::Other])])));
        assert!(!value_valid(&bad()) && !value_valid(&Tree::List(vec![good(), Tree::List(vec![bad()])])));
        assert!(!value_valid(&Tree::Object(vec![vec![0x6B, 0xDFFF]], vec![Tree::Other])));
    }

    #[test]
    fn the_count_the_walk_keeps_is_the_depth() {
        // valid_text_fits_iff_depth
        assert_eq!((depth(&good()), depth(&Tree::List(vec![])), depth(&nested(7, good(), true))), (0, 1, 7));
        let uneven = Tree::List(vec![nested(2, good(), false), Tree::Other, nested(4, bad(), true)]);
        assert_eq!(depth(&uneven), 5);
        for limit in 0..9 {
            for n in 0..9 {
                for objects in [false, true] {
                    assert_eq!(fits(limit, &nested(n, good(), objects)), n <= limit);
                    assert_eq!(fits(limit, &nested(n, good(), objects)), depth(&nested(n, good(), objects)) <= limit);
                }
            }
            assert_eq!(fits(limit, &uneven), 5 <= limit);
        }
    }

    #[test]
    fn within_the_limit_the_check_is_exact() {
        // valid_text_value_checked_exact_within
        for objects in [false, true] {
            for n in [0, 1, MAX_DEPTH - 1, MAX_DEPTH] {
                assert!(value_checked(MAX_DEPTH, &nested(n, good(), objects)) && value_checked(MAX_DEPTH, &nested(n, Tree::Other, objects)));
                assert!(!value_checked(MAX_DEPTH, &nested(n, bad(), objects)));
            }
        }
    }

    #[test]
    fn beyond_the_limit_the_value_is_refused() {
        // valid_text_value_too_deep_refused, valid_text_value_checked_cannot_miss
        for objects in [false, true] {
            for n in [MAX_DEPTH + 1, MAX_DEPTH + 2, 1001, 100_000] {
                for leaf in [good(), bad(), Tree::Other] {
                    assert!(!value_checked(MAX_DEPTH, &nested(n, leaf, objects)));
                }
            }
        }
        assert!(!value_checked(MAX_DEPTH, &nested(MAX_DEPTH, Tree::List(vec![]), false)));
        // valid_text_value_checked_closes_the_hole: limit 1, a lone surrogate two lists down
        assert!(!value_checked(1, &nested(2, bad(), false)));
    }

    #[test]
    fn a_plain_value_is_too_deep_beyond_the_limit() {
        let nested = |n: usize, leaf: Value| (0..n).fold(leaf, |v, i| match i % 3 {
            0 => Value::List(vec![v]),
            1 => Value::Object([("k".to_string(), v)].into()),
            _ => Value::Pair(Box::new(Value::Nothing), Box::new(v)),
        });
        for n in [0, 1, MAX_DEPTH - 1, MAX_DEPTH] {
            assert!(!too_deep(&nested(n, Value::Str("a".into())), MAX_DEPTH));
        }
        for n in [MAX_DEPTH + 1, MAX_DEPTH + 2, 1001] {
            assert!(too_deep(&nested(n, Value::Nothing), MAX_DEPTH));
        }
        assert!(too_deep(&nested(MAX_DEPTH, Value::List(vec![])), MAX_DEPTH) && !too_deep(&nested(MAX_DEPTH - 1, Value::List(vec![])), MAX_DEPTH));
        assert!(!too_deep(&Value::Nothing, 0) && too_deep(&Value::List(vec![]), 0) && !too_deep(&nested(2, Value::Nothing), 2) && too_deep(&nested(3, Value::Nothing), 2));
    }
}
