//! Rust auth-system model (`step`, `locked`, `live`, `may`) on the cases of scripts/auth_diff.py,
//! one per line in the Lean driver's form: "<ttl> <max> <lock> <empty> ; <ops>". Ops: `l<u><g|b>@<t>`
//! log in, `r<k>` revoke session k, `f<k>@<t>` refresh it, `a<k><r|w>@<t>` may session k read or
//! write. Prints, per op: `ok`, `locked`, `bad`, `-`, `no`, `1`, `0`.
use std::io::{self, BufRead, Write};
use uncode_level4::auth_system::{live, locked, may, step, Cfg, Op, State};

fn perms(r: u32) -> Vec<&'static str> {
    match r {
        0 => vec!["*"],
        1 => vec!["read"],
        _ => vec![],
    }
}

fn none(_: u32) -> Vec<&'static str> {
    vec![]
}

fn num(s: &str) -> u64 {
    s.parse().expect("a number")
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, ops) = line.split_once(';').expect("a case");
        let f: Vec<u64> = head.split_whitespace().map(num).collect();
        let c = Cfg { ttl: f[0], max: f[1] as u32, lock: f[2], perms: if f[3] == 1 { none } else { perms } };
        let mut st = State::default();
        let mut row: Vec<&str> = Vec::new();
        for w in ops.split_whitespace() {
            let (body, t) = match w.split_once('@') {
                Some((b, t)) => (b, num(t)),
                None => (w, 0),
            };
            match &body[..1] {
                "l" => {
                    let (u, good) = (num(&body[1..2]) as u32, &body[2..3] == "g");
                    row.push(if locked(&st, u, t) {
                        "locked"
                    } else if good {
                        "ok"
                    } else {
                        "bad"
                    });
                    step(&c, &mut st, &Op::Login(u, good, t));
                }
                "r" => {
                    row.push("-");
                    step(&c, &mut st, &Op::Revoke(num(&body[1..]) as usize));
                }
                "f" => {
                    let k = num(&body[1..]) as usize;
                    row.push(if live(&st, k, t) { "ok" } else { "no" });
                    step(&c, &mut st, &Op::Refresh(k, t));
                }
                _ => {
                    let k = num(&body[1..body.len() - 1]) as usize;
                    let act = if body.ends_with('w') { "write" } else { "read" };
                    row.push(if may(&c, &st, k, act, t) { "1" } else { "0" });
                }
            }
        }
        writeln!(out, "{}", row.join(" ")).expect("write");
    }
}
