//! Rust level 0 valid-text on the cases of scripts/valid_text_diff.py, one case per line:
//! `p <code points in decimal>` for the model of the Lean definitions, `b <hex>` for bytes.
//! Prints for each: valid, the code points of the repair, its UTF-8 bytes.
use std::io::{self, BufRead, Write};
use uncode_level0::valid_text::{encoded, repaired, repaired_bytes, valid, valid_bytes};

fn nums<T: ToString>(xs: impl IntoIterator<Item = T>) -> String {
    xs.into_iter().map(|x| x.to_string()).collect::<Vec<_>>().join(" ")
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (kind, rest) = line.split_at(1);
        let row = if kind == "p" {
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
