//! Rust api-gateway model (`step`) on the cases of scripts/gateway_diff.py, one per line in the
//! Lean driver's form: "<max> <window> ; <ops>". An op is `stop`, or a request
//! `<t>,<client>,<user or ->,<G|P>,<path>`. The cache never expires here. Prints, per op: `-` for
//! stop, else `503`, `health`, `401`, `429`, `404`, `500`, `hit:<path>:<user>` or `miss:<path>:<user>`.
use std::io::{self, BufRead, Write};
use uncode_level4::api_gateway::{step, Cfg, Out, Req, State};

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, ops) = line.split_once(';').expect("a case");
        let f: Vec<u64> = head.split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let c = Cfg { max: f[0] as usize, window: f[1], ttl: 1_000_000_000 };
        let mut st = State { running: true, ..Default::default() };
        let mut row: Vec<String> = Vec::new();
        for w in ops.split_whitespace() {
            if w == "stop" {
                st.running = false;
                row.push("-".to_string());
                continue;
            }
            let p: Vec<&str> = w.split(',').collect();
            let r = Req {
                t: p[0].parse().expect("a time"),
                client: p[1].parse().expect("a client"),
                user: p[2].parse().ok(),
                get: p[3] == "G",
                path: p[4].parse().expect("a path"),
            };
            row.push(match step(&c, &mut st, r) {
                Out::Unavailable => "503".to_string(),
                Out::Health => "health".to_string(),
                Out::Unauthorized => "401".to_string(),
                Out::Limited => "429".to_string(),
                Out::NotFound => "404".to_string(),
                Out::Failed => "500".to_string(),
                Out::Cached => format!("hit:{}:{}", r.path, r.user.unwrap_or(0)),
                Out::Fresh => format!("miss:{}:{}", r.path, r.user.unwrap_or(0)),
            });
        }
        writeln!(out, "{}", row.join(" ")).expect("write");
    }
}
