//! Rust level 1 signature `verify` on the cases of scripts/signature_diff.py, one per line:
//! "<signature text as hex of its UTF-8> <public key text as hex of its UTF-8> <value tokens>".
//! The signature and key travel as hex of their text so that a malformed one (uppercase, a space,
//! a newline, the wrong length) reaches Rust's own check as it is. The value is in the prefix
//! tokens of the level 0 hash driver: `n`, `t`, `f`, `d<16 hex digits of a double>`,
//! `s<hex of UTF-8>`, `l<count>` then the items, `o<count>` then each key and value.
//! Prints true or false per line.
use std::collections::BTreeMap;
use std::io::{self, BufRead, Write};
use uncode_level0::is_type::Value;
use uncode_level1::signature::verify;

fn text(hex: &str) -> String {
    let bytes: Vec<u8> = (0..hex.len()).step_by(2).map(|i| u8::from_str_radix(&hex[i..i + 2], 16).expect("hex")).collect();
    String::from_utf8(bytes).expect("UTF-8")
}

fn read(tokens: &mut std::str::SplitWhitespace) -> Value {
    let t = tokens.next().expect("a token");
    let (tag, rest) = t.split_at(1);
    match tag {
        "n" => Value::Nothing,
        "t" => Value::Bool(true),
        "f" => Value::Bool(false),
        "d" => Value::Number(f64::from_bits(u64::from_str_radix(rest, 16).expect("hex"))),
        "s" => Value::Str(text(rest)),
        "l" => Value::List((0..rest.parse::<usize>().expect("count")).map(|_| read(tokens)).collect()),
        "o" => {
            let mut m = BTreeMap::new();
            for _ in 0..rest.parse::<usize>().expect("count") {
                let key = match read(tokens) {
                    Value::Str(s) => s,
                    _ => panic!("a key is text"),
                };
                m.insert(key, read(tokens));
            }
            Value::Object(m)
        }
        _ => panic!("unknown token {t}"),
    }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut tokens = line.split_whitespace();
        let sig = text(tokens.next().expect("a signature"));
        let public = text(tokens.next().expect("a key"));
        let value = read(&mut tokens);
        writeln!(out, "{}", verify(&value, &sig, &public)).expect("write");
    }
}
