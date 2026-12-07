//! Rust api-client model (`api_client::call`, `api_client::join`) on the cases of
//! scripts/api_client_diff.py, one per line in the Lean driver's form:
//! "<k> <retries> <calls> ; <answers> ; <base> <path>". `k` is the breaker's threshold (0: no
//! breaker); the answers, in order, are `o` (200), `c` (404), `s` (503), `n` (network error), `t`
//! (timeout); once they run out the service answers 200. Prints, per call, the result (`ok`,
//! `client`, `s`, `n`, `t` for the last failure, `refused`) and the tries that reached the
//! service, joined by commas, then `|` and the joined URL.
use std::io::{self, BufRead, Write};
use uncode_level3::api_client::{call, join, Out, Outcome};

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let parts: Vec<&str> = line.split(';').collect();
        let head: Vec<u32> = parts[0].split_whitespace().map(|w| w.parse().expect("a number")).collect();
        let mut outs: Vec<Out> = parts[1]
            .trim()
            .chars()
            .map(|c| match c {
                'o' => Out::Ok,
                'c' => Out::C4,
                's' => Out::S5,
                'n' => Out::Net,
                _ => Out::Tmo,
            })
            .collect();
        let urls: Vec<&str> = parts[2].split_whitespace().collect();
        let mut f = 0;
        let mut said = Vec::new();
        for _ in 0..head[2] {
            let (result, after, tries) = call(head[0], head[1], f, &mut outs);
            f = after;
            let word = match result {
                Outcome::Ok => "ok",
                Outcome::Client => "client",
                Outcome::Refused => "refused",
                Outcome::Failed(Out::S5) => "s",
                Outcome::Failed(Out::Net) => "n",
                Outcome::Failed(Out::Tmo) => "t",
                Outcome::Failed(_) => "?",
            };
            said.push(format!("{word}{tries}"));
        }
        writeln!(out, "{}|{}", said.join(","), join(urls[0], urls.get(1).copied().unwrap_or(""))).expect("write");
    }
}
