//! Rust level 0 hash on the values of scripts/hash_diff.py, one value per line in prefix tokens:
//! `n`, `t`, `f`, `d<16 hex digits of a double>`, `s<hex of UTF-8>`, `l<count>` then the items,
//! `o<count>` then each key (an `s` token) and its value. Prints one hash per line.
use std::collections::BTreeMap;
use std::io::{self, BufRead, Write};
use uncode_level0::hash::hash;
use uncode_level0::is_type::Value;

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

fn text(hex: &str) -> String {
    let bytes: Vec<u8> = (0..hex.len()).step_by(2).map(|i| u8::from_str_radix(&hex[i..i + 2], 16).expect("hex")).collect();
    String::from_utf8(bytes).expect("UTF-8")
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let v = read(&mut line.split_whitespace());
        writeln!(out, "{}", hash(&v).unwrap_or_else(|_| "error".to_string())).expect("write");
    }
}
