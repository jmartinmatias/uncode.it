//! Rust level 0 valid-text on the cases of scripts/valid_text_diff.py, one case per line:
//! `p <code points in decimal>` for the model of the Lean definitions, `b <hex>` for bytes.
//! Prints for each: valid, the code points of the repair, its UTF-8 bytes.
//! `v <limit> <depth> <shape> <leaf> <side>` is a value (see proofs/lean/diff/ValidTextDiff.lean),
//! for the model of the Lean `vtFits` and `vtValueChecked`. Prints: too deep, accepted.
use std::io::{self, BufRead, Write};
use uncode_level0::valid_text::{encoded, fits, repaired, repaired_bytes, valid, valid_bytes, value_checked, Tree};

fn nums<T: ToString>(xs: impl IntoIterator<Item = T>) -> String {
    xs.into_iter().map(|x| x.to_string()).collect::<Vec<_>>().join(" ")
}

fn built(c: &[usize]) -> Tree {
    let bad = || Tree::Text(vec![0xD800]);
    let mut v = match c[3] {
        0 => Tree::Text(vec![97]),
        1 => bad(),
        2 => Tree::Other,
        3 => Tree::List(vec![]),
        _ => Tree::Object(vec![vec![107, 0xDC00]], vec![Tree::Other]),
    };
    for i in (1..=c[1]).rev() {
        v = if c[2] == 1 || (c[2] == 2 && (i - 1) % 2 == 1) { Tree::Object(vec![vec![107]], vec![v]) } else { Tree::List(vec![v]) };
    }
    match c[4] {
        0 => v,
        1 => Tree::List(vec![bad(), v]),
        2 => Tree::List(vec![v, bad()]),
        _ => Tree::List(vec![Tree::Text(vec![97]), v]),
    }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (kind, rest) = line.split_at(1);
        let row = if kind == "v" {
            let c: Vec<usize> = rest.split_whitespace().map(|w| w.parse().expect("a number")).collect();
            let v = built(&c);
            format!("{} {}", !fits(c[0], &v) as u8, value_checked(c[0], &v) as u8)
        } else if kind == "p" {
            let t: Vec<u32> = rest.split_whitespace().map(|w| w.parse().expect("a number")).collect();
            format!("{} | {} | {}", valid(&t) as u8, nums(repaired(&t)), nums(encoded(&t)))
        } else {
            let hex = rest.trim();
            let b: Vec<u8> = (0..hex.len()).step_by(2).map(|i| u8::from_str_radix(&hex[i..i + 2], 16).expect("hex")).collect();
            let r = repaired_bytes(&b);
            format!("{} | {} | {}", valid_bytes(&b) as u8, nums(r.chars().map(|c| c as u32)), nums(r.bytes()))
        };
        writeln!(out, "{row}").expect("write");
    }
}
