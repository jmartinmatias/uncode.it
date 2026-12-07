//! Rust cache model (`cache::Cache`) on the cases of scripts/cache_diff.py, one per line in the
//! Lean driver's form: "<cap> ; <ops>", an op one of `g<k>@<now>`, `h<k>@<now>`, `s<k>=<v>@<now>`
//! (no expiry), `s<k>=<v>+<ttl>@<now>` (good until now + ttl), `d<k>`, `c` (clear: the Lean driver
//! starts from the empty cache, and so does this). Prints, for each op, what it answered
//! (`v<value>`, `miss`, `yes`, `no`, `-`), then `/` and the keys held, least recent first.
use std::io::{self, BufRead, Write};
use uncode_level3::cache::Cache;

fn num(s: &str) -> u32 {
    s.parse().expect("a number")
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, ops) = line.split_once(';').expect("a case");
        let cap: usize = head.trim().parse().expect("a size");
        let mut cache = Cache::new(cap);
        let mut answers = Vec::new();
        for op in ops.split_whitespace() {
            let (body, now) = op[1..].split_once('@').unwrap_or((&op[1..], "0"));
            let said = match &op[..1] {
                "g" => cache.get(num(now), num(body)).map(|v| format!("v{v}")).unwrap_or("miss".to_string()),
                "h" => if cache.has(num(now), num(body)) { "yes" } else { "no" }.to_string(),
                "s" => {
                    let (k, rest) = body.split_once('=').expect("a value");
                    match rest.split_once('+') {
                        Some((v, ttl)) => cache.set(num(k), num(v), Some(num(now) + num(ttl))),
                        None => cache.set(num(k), num(rest), None),
                    }
                    "-".to_string()
                }
                "d" => if cache.delete(num(body)) { "yes" } else { "no" }.to_string(),
                _ => {
                    cache = Cache::new(cap);
                    "-".to_string()
                }
            };
            let keys: Vec<String> = cache.entries.iter().map(|e| e.key.to_string()).collect();
            answers.push(format!("{said}/{}", if keys.is_empty() { "-".to_string() } else { keys.join(",") }));
        }
        writeln!(out, "{}", answers.join(" ")).expect("write");
    }
}
