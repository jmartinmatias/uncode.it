//! The Rust fetcher model on the cases of scripts/fetcher_diff.py, one per line in the Lean driver's form
//! (proofs/lean/diff/FetcherDiff.lean says what a line and an answer are). The attempts shown are the calls
//! the model really made.
use std::cell::{Cell, RefCell};
use std::io::{self, BufRead};
use uncode_level2::fetcher::{chain_time, fetch_run, fetch_whole_limit, fetch_with_fallback, per_attempt, Outcome};

type Out = Result<u64, u64>;

fn out(word: &str) -> Out {
    let n = word[1..].parse().expect("a number");
    if word.starts_with('v') { Ok(n) } else { Err(n) }
}

fn show(e: u64) -> String {
    match e {
        0 => "slow".to_string(),
        1 => "late".to_string(),
        e => format!("e{e}"),
    }
}

fn words(xs: Vec<String>) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.join(" ") }
}

fn nums(text: &str) -> Vec<u64> {
    text.split_whitespace().map(|w| w.parse().expect("a number")).collect()
}

fn fetch(head: &[&str], pauses: &[u64], net: &str) -> String {
    let max: usize = head[0].parse().expect("a limit");
    let (all, stop) = (head[1] == "1", head[2].parse::<usize>().expect("a number"));
    let (per, whole) = (head[3].parse::<u64>().ok(), head[4].parse::<u64>().ok());
    let (outs, durs) = net.split_once('/').expect("a net");
    let (outs, durs): (Vec<Out>, Vec<u64>) = (outs.split_whitespace().map(out).collect(), nums(durs));
    let spent = |k: usize| per.map_or(durs[k - 1], |l| l.min(durs[k - 1]));
    let pause = |k: usize| pauses[k - 1];
    let ends = |k: usize| chain_time(spent, pause, k);

    let (made, retried) = (RefCell::new(Vec::new()), RefCell::new(Vec::new()));
    let should = |e: &u64, k: usize| {
        let yes = (all || !(400..500).contains(e)) && (stop == 0 || k < stop);
        if yes {
            retried.borrow_mut().push((k, *e));
        }
        yes
    };
    let mut limited: Box<dyn FnMut(usize) -> Out> = match per {
        Some(limit) => Box::new(per_attempt(limit, 0, |k| durs[k - 1], |k| outs[k - 1])),
        None => Box::new(|k| outs[k - 1]),
    };
    let attempt = |k: usize| {
        made.borrow_mut().push(k);
        limited(k)
    };
    let used = Cell::new(false);
    let fallback = |e: u64| {
        used.set(true);
        match head[6] {
            "V" => Ok(e + 1000),
            "E" => Err(e + 1000),
            w => out(w),
        }
    };
    let answer = match (whole, head[6]) {
        (None, "-") => fetch_run(max, should, attempt),
        (None, _) => fetch_with_fallback(max, should, attempt, fallback),
        (Some(w), fb) => {
            let chain = match fetch_whole_limit(w, max, should, attempt, spent, pause) {
                Outcome::Value(v) => Ok(v),
                Outcome::Failed(e) => Err(e),
                Outcome::TimedOut => Err(1),
            };
            if fb == "-" { chain } else { fetch_with_fallback(1, |_, _| false, |_| chain, fallback) }
        }
    };
    let made = made.into_inner();
    let in_time = |t: &u64| whole.is_none_or(|w| *t < w);
    let done = ends(*made.last().expect("an attempt"));
    let at = whole.map_or(done, |w| w.min(done));
    let starts = made.iter().map(|&k| ends(k) - spent(k)).filter(in_time).map(|t| t.to_string()).collect();
    let told = if head[5] == "1" { retried.into_inner() } else { Vec::new() };
    let told = told.into_iter().filter(|(k, _)| in_time(&ends(*k))).map(|(k, e)| format!("{k}:{}@{}", show(e), ends(k))).collect();
    let answer = answer.map_or_else(show, |v| format!("v{v}"));
    format!("{answer}@{at} | {} | {} | {}", words(starts), words(told), if used.get() { "fallback" } else { "-" })
}

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut parts = line.split(';');
        let head: Vec<&str> = parts.next().expect("the options").split_whitespace().collect();
        let pauses = nums(parts.next().expect("the pauses"));
        println!("{}", parts.map(|net| fetch(&head, &pauses, net)).collect::<Vec<_>>().join(" ; "));
    }
}
