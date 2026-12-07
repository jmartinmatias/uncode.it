//! What the three Rust runners of scripts/pure_diff.py share (one runner per level crate):
//! the vocabulary of named functions, reading a case line, writing an answer.
//! The forms and the vocabulary are described in proofs/lean/diff/PureDiff.lean.
#![allow(dead_code)]
use std::collections::BTreeMap;
use std::io::{self, BufRead, Write};
use uncode_level0::is_type::Value;

pub type Unary = Box<dyn Fn(i64) -> i64>;
pub type Test = Box<dyn Fn(i64) -> bool>;
pub type Binary = Box<dyn Fn(i64, i64) -> i64>;
pub type Failing = Box<dyn Fn(i64) -> Result<i64, String>>;

pub fn num(s: &str) -> i64 {
    s.parse().unwrap_or_else(|_| panic!("not a number: {s}"))
}

fn name_and_k(s: &str) -> (&str, i64) {
    match s.split_once(':') {
        Some((name, k)) => (name, num(k)),
        None => (s, 0),
    }
}

pub fn unary(s: &str) -> Unary {
    let (name, k) = name_and_k(s);
    match name {
        "id" => Box::new(|x| x),
        "neg" => Box::new(|x| -x),
        "add" => Box::new(move |x| x + k),
        "mul" => Box::new(move |x| x * k),
        "const" => Box::new(move |_| k),
        _ => panic!("no such function {s}"),
    }
}

pub fn test(s: &str) -> Test {
    let (name, k) = name_and_k(s);
    match name {
        "even" => Box::new(|x| x % 2 == 0),
        "lt" => Box::new(move |x| x < k),
        "gt" => Box::new(move |x| x > k),
        "eq" => Box::new(move |x| x == k),
        "always" => Box::new(|_| true),
        "never" => Box::new(|_| false),
        _ => panic!("no such test {s}"),
    }
}

pub fn binary(s: &str) -> Binary {
    match s {
        "add2" => Box::new(|a, b| a + b),
        "sub2" => Box::new(|a, b| a - b),
        "mul2" => Box::new(|a, b| a * b),
        "fst2" => Box::new(|a, _| a),
        "snd2" => Box::new(|_, b| b),
        _ => panic!("no such function {s}"),
    }
}

/// `ok:<f>` never fails, `failon:<k>` fails with the text `e<k>` on k, `fail:<k>` always fails.
pub fn failing(s: &str) -> Failing {
    let (name, rest) = s.split_once(':').unwrap_or((s, ""));
    let text = format!("e{rest}");
    match name {
        "ok" => {
            let f = unary(rest);
            Box::new(move |x| Ok(f(x)))
        }
        "failon" => {
            let k = num(rest);
            Box::new(move |x| if x == k { Err(text.clone()) } else { Ok(x) })
        }
        "fail" => Box::new(move |_| Err(text.clone())),
        _ => panic!("no such function {s}"),
    }
}

/// A list at the head of the words (its length, then its elements) and what is left.
pub fn take_list<'a>(w: &'a [&'a str]) -> (&'a [&'a str], &'a [&'a str]) {
    let n = num(w[0]) as usize;
    (&w[1..1 + n], &w[1 + n..])
}

pub fn nums(w: &[&str]) -> Vec<i64> {
    w.iter().map(|s| num(s)).collect()
}

pub fn list<T: ToString>(xs: &[T]) -> String {
    format!("[{}]", xs.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(" "))
}

pub fn opt<T: ToString>(o: &Option<T>) -> String {
    o.as_ref().map_or("none".to_string(), |x| x.to_string())
}

/// The value at the head of the words, and what is left.
pub fn read_value<'a>(w: &'a [&'a str]) -> (Value, &'a [&'a str]) {
    let (head, mut rest) = (w[0], &w[1..]);
    match head {
        "N" => return (Value::Nothing, rest),
        "nan" => return (Value::Number(f64::NAN), rest),
        "fn" => return (Value::Function, rest),
        "T" => return (Value::Bool(true), rest),
        "F" => return (Value::Bool(false), rest),
        "P" => {
            let (a, r1) = read_value(rest);
            let (b, r2) = read_value(r1);
            return (Value::Pair(Box::new(a), Box::new(b)), r2);
        }
        _ => {}
    }
    let (tag, body) = head.split_at(1);
    match tag {
        "i" => (Value::Number(num(body) as f64), rest),
        "s" => (Value::Str(body.to_string()), rest),
        "L" => {
            let mut items = Vec::new();
            for _ in 0..num(body) {
                let (v, r) = read_value(rest);
                items.push(v);
                rest = r;
            }
            (Value::List(items), rest)
        }
        _ => {
            let mut fields = BTreeMap::new();
            for _ in 0..num(body) {
                let (v, r) = read_value(&rest[1..]);
                fields.insert(rest[0].to_string(), v);
                rest = r;
            }
            (Value::Object(fields), rest)
        }
    }
}

/// A record as `[key:value ...]`, keys rising; a list as `[a b]`; a whole number as it is.
pub fn show_data(v: &Value) -> String {
    match v {
        Value::Object(fields) => format!("[{}]", fields.iter().map(|(k, x)| format!("{k}:{}", show_data(x))).collect::<Vec<_>>().join(" ")),
        Value::List(items) => format!("[{}]", items.iter().map(show_data).collect::<Vec<_>>().join(" ")),
        Value::Number(n) => (*n as i64).to_string(),
        Value::Nothing => "none".to_string(),
        other => format!("{other:?}"),
    }
}

/// `ok:<answer>` or `err:<text>`.
pub fn outcome<T: ToString>(r: Result<T, String>) -> String {
    match r {
        Ok(v) => format!("ok:{}", v.to_string()),
        Err(e) => format!("err:{e}"),
    }
}

/// Pairs at the head of the words (a count, then that many pairs of words) and what is left.
pub fn take_pairs<'a>(w: &'a [&'a str]) -> (Vec<(&'a str, &'a str)>, &'a [&'a str]) {
    let n = num(w[0]) as usize;
    ((0..n).map(|i| (w[1 + 2 * i], w[2 + 2 * i])).collect(), &w[1 + 2 * n..])
}

/// Read every case from standard input, answer each with `answer(brick and form, the other words)`.
/// `None` is a form this runner has no call for: it answers `-`.
pub fn run(answer: impl Fn(&str, &[&str]) -> Option<String>) {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        if line.is_empty() {
            continue;
        }
        let w: Vec<&str> = line.split(' ').collect();
        let key = format!("{} {}", w[0], w[1]);
        writeln!(out, "{}", answer(&key, &w[2..]).unwrap_or_else(|| "-".to_string())).expect("write");
    }
}
