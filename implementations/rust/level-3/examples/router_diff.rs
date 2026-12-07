//! Rust router model (`router::find`) on the cases of scripts/router_diff.py, one per line in the
//! Lean driver's form: "<input>|<fallback>|<route>;<route>;...", the fallback a handler number or
//! `-`. A route is `p <h> <path>` or `m <prefix> <fallback> <h>=<path>,<h>=<path>`; in a path a
//! segment `@x` is a parameter x, `#x` a parameter x that must be digits, anything else literal.
//! Prints `h<n>` and the parameters sorted by name (`h3 x=7,y=a`), or `none`.
use std::io::{self, BufRead, Write};
use uncode_level3::router::{find, Route, Seg};

/// The model's names live as long as the program: a driver may leak the few it reads.
fn keep(s: &str) -> &'static str {
    Box::leak(s.to_string().into_boxed_str())
}

fn segs_of(path: &str) -> Vec<&'static str> {
    path[1..].split('/').map(keep).collect()
}

fn pattern(path: &str) -> Vec<Seg> {
    segs_of(path)
        .into_iter()
        .map(|s| match s.chars().next() {
            Some('@') => Seg::Par(&s[1..], false),
            Some('#') => Seg::Par(&s[1..], true),
            _ => Seg::Lit(s),
        })
        .collect()
}

fn handler(w: &str) -> Option<u32> {
    w.parse().ok()
}

fn route(w: &str) -> Route {
    let f: Vec<&str> = w.split(' ').collect();
    if f[0] == "p" {
        return Route::Path(pattern(f[2]), handler(f[1]).expect("a handler"));
    }
    let subs = f.get(3).copied().unwrap_or("");
    let routes = subs
        .split(',')
        .filter(|r| !r.is_empty())
        .map(|r| {
            let (h, p) = r.split_once('=').expect("a route");
            Route::Path(pattern(p), handler(h).expect("a handler"))
        })
        .collect();
    Route::Mount(segs_of(f[1]), routes, handler(f[2]))
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let f: Vec<&str> = line.split('|').collect();
        let routes: Vec<Route> = f[2].split(';').filter(|r| !r.is_empty()).map(route).collect();
        let xs = segs_of(f[0]);
        match find(&routes, handler(f[1]), &xs) {
            None => writeln!(out, "none").expect("write"),
            Some((h, mut params)) => {
                params.sort_by(|a, b| a.0.cmp(b.0));
                let shown: Vec<String> = params.iter().map(|(n, v)| format!("{n}={v}")).collect();
                writeln!(out, "{}", format!("h{h} {}", shown.join(",")).trim_end()).expect("write");
            }
        }
    }
}
