//! Rust registry model on the cases of scripts/registry_diff.py, one per line, as the Lean driver
//! (proofs/lean/diff/RegistryDiff.lean) reads them: `<max results> ; <op> ; <op> ...` with the ops
//! `p <name> <lang> <level> <deps> <tags>`, `f <words>`, `r <name> <lang or ->`, `x <name>`,
//! `k <name> <new deps>`, `e <name>`, `l` and `s`. Prints the answer of each op, ` ; ` between them.
use std::io::{self, BufRead, Write};
use uncode_level7::registry::{breaking, dependents, deprecate, find, publish, resolve, valid, Entry};

fn nums(s: &str) -> Vec<u32> {
    if s == "-" {
        Vec::new()
    } else {
        s.split('.').filter_map(|x| x.parse().ok()).collect()
    }
}

/// A search word: a tag `w<k>` is `k`, a name `n<k>` is `1000 + k`, as the Lean driver has it.
fn word(s: &str) -> Option<u32> {
    let k: u32 = s[1..].parse().ok()?;
    match &s[..1] {
        "n" => Some(1000 + k),
        "w" => Some(k),
        _ => None,
    }
}

fn show(e: &Entry) -> String {
    format!("{}/{}", e.name, e.lang)
}

fn show_all<'a>(es: impl Iterator<Item = &'a Entry>) -> String {
    let v: Vec<String> = es.map(show).collect();
    if v.is_empty() { "-".to_string() } else { v.join(",") }
}

fn show_nums(xs: &[u32]) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(",") }
}

fn distinct(xs: &[u32]) -> usize {
    (0..xs.len()).filter(|&i| !xs[..i].contains(&xs[i])).count()
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut parts = line.split(';');
        let max: usize = parts.next().expect("max").trim().parse().expect("max");
        let mut cat: Vec<Entry> = Vec::new();
        let mut said: Vec<String> = Vec::new();
        for op in parts {
            let w: Vec<&str> = op.split_whitespace().collect();
            let n = |i: usize| w[i].parse::<u32>().expect("a number");
            said.push(match w[0] {
                "p" => {
                    let deps = nums(w[4]);
                    let mut words = nums(w[5]);
                    words.push(1000 + n(1));
                    words.extend(deps.iter().map(|d| 1000 + d));
                    let e = Entry { name: n(1), lang: n(2), level: n(3), deps, words, deprecated: false };
                    publish(&mut cat, &e);
                    if valid(&e) { "ok" } else { "bad" }.to_string()
                }
                "f" => {
                    let q: Vec<u32> = w[1..].iter().filter_map(|s| word(s)).collect();
                    show_all(find(max, &q, &cat).iter())
                }
                "r" => resolve(&cat, n(1), if w[2] == "-" { None } else { Some(n(2)) }).map(show).unwrap_or("-".to_string()),
                "x" => deprecate(&mut cat, n(1)).to_string(),
                "k" => show_nums(&breaking(&cat, n(1), &nums(w[2]))),
                "e" => show_nums(&dependents(&cat, n(1))),
                "l" => show_all(cat.iter().filter(|e| !e.deprecated)),
                // status: every entry, the deprecated ones, the distinct dependencies of the live ones
                "s" => {
                    let live: Vec<&Entry> = cat.iter().filter(|e| !e.deprecated).collect();
                    format!("{} {} {}", cat.len(), cat.len() - live.len(), live.iter().map(|e| distinct(&e.deps)).sum::<usize>())
                }
                _ => "?".to_string(),
            });
        }
        writeln!(out, "{}", said.join(" ; ")).expect("write");
    }
}
