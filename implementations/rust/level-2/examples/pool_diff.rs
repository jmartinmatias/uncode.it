//! The Rust pool model on the cases of scripts/pool_diff.py, one per line in the Lean driver's form:
//! "<size> <pre> ; <groups>", a group the steps of one instant joined by commas: `a<n>` or `f<n>` asker
//! n asks, `r<k>` holder k gives back, `x` something that is not out is given back, `g<n>` asker n gives
//! up. A name can stand in line more than once. It has no closing, so none is given to it. Prints for
//! each group "<who was served, or gave up (-)>/<who is in line>/<idle>,<out>,<made>,0".
use std::io::{self, BufRead};
use uncode_level2::pool::{Asked, Pool};

const NOT_OUT: u32 = u32::MAX;

fn commas(xs: Vec<String>) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.join(",") }
}

/// The first of that name leaves the line.
fn leaves(line: &mut Vec<u32>, who: u32) {
    let at = line.iter().position(|w| *w == who).expect("one in line");
    line.remove(at);
}

fn one(line: &str) -> String {
    let (head, groups) = line.split_once(';').expect("a case");
    let head: Vec<usize> = head.split_whitespace().map(|w| w.parse().expect("a number")).collect();
    let mut made = 0;
    let mut pool: Pool<u32, u32> = Pool::new(head[0], move || {
        made += 1;
        made
    });
    let first: Vec<Asked<u32>> = (0..head[1]).map(|_| pool.acquire(0)).collect();
    for asked in first {
        let Asked::Got(r) = asked else { panic!("a pool too small") };
        assert_eq!(pool.release(r), Ok(None));
    }
    let (mut held, mut line, mut row) = (Vec::<u32>::new(), Vec::<u32>::new(), Vec::new());
    for group in groups.split_whitespace() {
        let (mut fresh, mut said) = (Vec::<(u32, u32)>::new(), Vec::<(u32, &str)>::new());
        for step in group.split(',') {
            let n: u32 = step[1..].parse().unwrap_or(0);
            match &step[..1] {
                "a" | "f" => match pool.acquire(n) {
                    Asked::Got(r) => {
                        fresh.push((n, r));
                        said.push((n, ""));
                    }
                    Asked::Wait => line.push(n),
                },
                "g" => {
                    let before = pool.counts().2;
                    pool.give_up(&n);
                    if pool.counts().2 != before {
                        leaves(&mut line, n);
                        said.push((n, "-"));
                    }
                }
                "r" if !held.is_empty() => {
                    let r = held.remove(n as usize % held.len());
                    if let Some((who, r)) = pool.release(r).expect("it was out") {
                        leaves(&mut line, who);
                        fresh.push((who, r));
                        said.push((who, ""));
                    }
                }
                // Not out, and others are: this pool counts, and would take it for one of them.
                _ if pool.counts().1 == 0 => assert_eq!(pool.release(NOT_OUT), Err(NOT_OUT)),
                _ => {}
            }
        }
        fresh.sort();
        said.sort_by_key(|(n, _)| *n);
        held.extend(fresh.iter().map(|(_, r)| *r));
        let (idle, out, waiting, made) = pool.counts();
        let shared = held.iter().enumerate().any(|(i, r)| held[..i].contains(r));
        row.push(format!(
            "{}/{}/{idle},{out},{made},0{}{}{}",
            commas(said.iter().map(|(n, how)| format!("{n}{how}")).collect()),
            commas(line.iter().map(|n| n.to_string()).collect()),
            if waiting == line.len() { "" } else { "?counts" },
            if pool.sound() { "" } else { "?unsound" },
            if shared { "?shared" } else { "" }
        ));
    }
    row.join(" ")
}

fn main() {
    for line in io::stdin().lock().lines() {
        println!("{}", one(&line.expect("a line")));
    }
}
