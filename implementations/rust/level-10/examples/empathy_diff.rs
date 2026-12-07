//! Rust empathy model on the cases of scripts/empathy_diff.py, one per line, as the Lean driver
//! (proofs/lean/diff/EmpathyDiff.lean) reads them: `<depth> <threshold> <cap> ; <observations>`,
//! the observations `/` separated (`-` for none), each `user.time.kind.value` with kind `q` (a
//! query of complexity value), `n` (a navigation to value), `e` (an error of type value) or `f`
//! (a feedback; value 2 is negative). Prints one part for each user in the order first seen, then
//! `; O` and the users with a profile, seen last first.
use std::io::{self, BufRead, Write};
use uncode_level10::empathy::{
    count, cx_pref, dests, expertise, first, frustrations, goals, last, nav_prefs, needs, of, priority, profiles, queries, recs, users, Int, Kind,
};

fn joined(sep: &str, xs: Vec<String>) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.join(sep) }
}

fn millionths(n: usize, d: usize) -> usize {
    (2 * n * 1_000_000 + d).checked_div(2 * d).unwrap_or(0) // as Lean divides by nothing
}

fn src(s: Option<u32>) -> String {
    s.map_or("fb".to_string(), |t| format!("e{t}"))
}

fn user_part(depth: usize, th: usize, cap: usize, obs: &[(u32, Int)], u: u32) -> String {
    let xs = of(depth, obs, u);
    let head = format!("{} k{}", u, xs.len());
    if xs.len() < th {
        return head;
    }
    let navs = dests(&xs).len();
    let q = queries(&xs);
    let prefs = nav_prefs(&xs).iter().map(|&(d, k)| format!("{}:{}:{}", d, k, millionths(k, navs))).collect();
    let cx = cx_pref(&xs).map_or("-".to_string(), |c| format!("{}:{}:{}", c, count(&q, c), millionths(count(&q, c), q.len())));
    let gs = goals(&xs).iter().map(|g| format!("{}:{}:{}", if g.learn { "l" } else { "e" }, g.progress, g.related)).collect();
    let frs = frustrations(&xs).iter().map(|f| format!("{}:{}:{}:{}", src(f.src), f.n, f.sev, f.last)).collect();
    let ns = needs(&xs)
        .iter()
        .map(|n| match n.fr {
            Some(f) => format!("{}:{}:{}", n.kind, n.conf, src(f.src)),
            None => format!("{}:{}", n.kind, n.conf),
        })
        .collect();
    let rs = recs(cap, &xs).iter().map(|n| priority(n.conf).to_string()).collect();
    [
        head,
        format!("x{}", expertise(&xs)),
        format!("t{}-{}", first(&xs), last(&xs)),
        format!("p{}", joined(",", prefs)),
        format!("c{cx}"),
        format!("g{}", joined(",", gs)),
        format!("f{}", joined(",", frs)),
        format!("n{}", joined(",", ns)),
        format!("r{}", joined(".", rs)),
    ]
    .join(" ")
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, o) = line.split_once(';').expect("head ; observations");
        let head: Vec<usize> = head.split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let (depth, th, cap) = (head[0], head[1], head[2]);
        let o = o.trim();
        let obs: Vec<(u32, Int)> = if o == "-" {
            Vec::new()
        } else {
            o.split('/')
                .map(|x| {
                    let p: Vec<&str> = x.split('.').collect();
                    let v: u32 = p[3].parse().expect("a value");
                    let kind = match p[2] {
                        "q" => Kind::Query(v),
                        "n" => Kind::Nav(v),
                        "e" => Kind::Err(v),
                        _ => Kind::Fb(v == 2),
                    };
                    (p[0].parse().expect("a user"), Int { ts: p[1].parse().expect("a time"), kind })
                })
                .collect()
        };
        let parts = users(&obs).into_iter().map(|u| user_part(depth, th, cap, &obs, u)).collect();
        let order = profiles(depth, th, &obs).iter().map(|u| u.to_string()).collect();
        writeln!(out, "{} ; O {}", joined(" | ", parts), joined(".", order)).expect("write");
    }
}
