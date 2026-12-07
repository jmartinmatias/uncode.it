//! Rust record brick on the cases of scripts/record_diff.py, one case per line of value tokens:
//! "<count> <entries> <- or: position entry> <3 times: field value> <the record to add>".
//! A value is in the prefix tokens of the level 0 hash driver: `n`, `t`, `f`, `d<16 hex digits of
//! a double>`, `s<hex of UTF-8>`, `l<count>` then the items, `o<count>` then each key and value.
//! The entries go into a level 1 chain directly; the position, when there, has its entry replaced
//! without resealing. Prints four values per line in the same tokens: check, receipt, the three
//! by answers, and the head after adding the record (or the reason it was refused).
use std::collections::BTreeMap;
use std::io::{self, BufRead, Write};
use uncode_level0::is_type::Value;
use uncode_level1::chain;
use uncode_level2::record::{self, Record};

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
                let Value::Str(key) = read(tokens) else { panic!("a key is text") };
                m.insert(key, read(tokens));
            }
            Value::Object(m)
        }
        _ => panic!("unknown token {t}"),
    }
}

fn write(v: &Value, out: &mut Vec<String>) {
    match v {
        Value::Nothing => out.push("n".into()),
        Value::Bool(b) => out.push(if *b { "t" } else { "f" }.into()),
        Value::Number(x) => out.push(format!("d{:016x}", x.to_bits())),
        Value::Str(s) => out.push(format!("s{}", s.bytes().map(|b| format!("{b:02x}")).collect::<String>())),
        Value::List(xs) => {
            out.push(format!("l{}", xs.len()));
            xs.iter().for_each(|x| write(x, out));
        }
        Value::Object(m) => {
            out.push(format!("o{}", m.len()));
            for (k, x) in m {
                write(&Value::Str(k.clone()), out);
                write(x, out);
            }
        }
        Value::Pair(..) | Value::Function => panic!("not in a case"),
    }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut tokens = line.split_whitespace();
        let count: usize = tokens.next().expect("a count").parse().expect("a count");
        let entries: Vec<Value> = (0..count).map(|_| read(&mut tokens)).collect();
        let built = chain::build(&entries).expect("a chain");
        let mut log = built.clone();
        let at = tokens.next().expect("a position or -");
        if at != "-" {
            log[at.parse::<usize>().expect("a position")].entry = read(&mut tokens);
        }
        let check = record::check(&log);
        let mut answers = vec![
            Value::Object(BTreeMap::from([
                ("ok".to_string(), Value::Bool(check.ok)),
                ("at".to_string(), Value::Number(check.at.map(|a| a as f64).unwrap_or(-1.0))),
                ("reason".to_string(), Value::Str(check.reason.to_string())),
            ])),
            record::receipt(&log).value(),
        ];
        let mut found = Vec::new();
        for _ in 0..3 {
            let Value::Str(field) = read(&mut tokens) else { panic!("a field is text") };
            let value = read(&mut tokens);
            found.push(Value::List(record::by(&log, &field, &value).iter().map(Record::value).collect()));
        }
        answers.push(Value::List(found));
        let added = match Record::from_value(&read(&mut tokens)) {
            None => "record: not a record".to_string(),
            Some(r) => record::add(&built, &r).map(|l| chain::head(&l)).unwrap_or_else(|e| e),
        };
        answers.push(Value::Str(added));
        let mut printed = Vec::new();
        answers.iter().for_each(|a| write(a, &mut printed));
        writeln!(out, "{}", printed.join(" ")).expect("write");
    }
}
