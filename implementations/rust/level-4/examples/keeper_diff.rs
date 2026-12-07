//! Rust keeper model (`step_try`) on the cases of scripts/keeper_diff.py, one per line in the Lean
//! driver's form: "<allowed|waiting> ; <events>", an event being `t<limit>:<outs>` (act),
//! `x<limit>:<outs>` (act, and the process dies), or `r+` / `r-` (a person resolves).
//! Prints, per case, "<status>/<attempts made by the event>" for each event.
//! A line that starts with `roll` is a case of a log in several files, for the model of the
//! keeper that rolls (`r_write`): "roll <limit> ; <records>", in the Lean driver's form and
//! answered in its form (proofs/lean/diff/KeeperDiff.lean).
use std::io::{self, BufRead, Write};
use uncode_level4::keeper::{r_answer, r_rolled, r_write, step_try, RKeeper, RRec, State, Try};

fn name(s: State) -> &'static str {
    match s {
        State::Waiting => "waiting",
        State::Allowed => "allowed",
        State::Started => "started",
        State::Done => "done",
        State::Failed => "failed",
    }
}

/// A record of a rolled case: `a<id>:<who>:<needs>`, or `p` approve, `n` deny, `s` start, `d` done, `f` fail as `<id>:<who>`.
fn record(w: &str) -> RRec {
    let n: Vec<u64> = w[1..].split(':').map(|x| x.parse().expect("a number")).collect();
    let (id, a) = (n[0], n[1]);
    match &w[..1] {
        "a" => RRec::Ask { id, who: a, needs: n[2] },
        "p" => RRec::Approve { id, a },
        "n" => RRec::Deny { id, a },
        "s" => RRec::Start { id, a },
        "d" => RRec::Done { id, a },
        "f" => RRec::Fail { id, a },
        _ => panic!("not a record: {w}"),
    }
}

/// One rolled case: for each record "<answer>/<older files>/<records in the newest file>", then `|`
/// and where each request stands at the end.
fn roll(line: &str) -> String {
    let (limit, words) = line[5..].split_once(';').expect("a rolled case");
    let limit: u64 = limit.trim().parse().expect("a limit");
    let mut k = RKeeper::default();
    let mut out = Vec::new();
    let mut asked = 0;
    for w in words.split_whitespace() {
        let r = record(w);
        asked += w.starts_with('a') as u64;
        // The names of the reasons and of the statuses are Lean's: notAllowed, started.
        let answer = r_answer(&r_rolled(limit, &k).state, &r).map_or("ok".to_string(), |e| {
            let name = format!("{e:?}");
            name[..1].to_lowercase() + &name[1..]
        });
        k = r_write(limit, &k, &r);
        out.push(format!("{answer}/{}/{}", k.older, k.count));
    }
    out.push("|".to_string());
    out.extend((0..asked).map(|id| k.state.get(&id).map_or("none".to_string(), |q| format!("{:?}", q.status).to_lowercase())));
    out.join(" ")
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        if line.starts_with("roll ") {
            writeln!(out, "{}", roll(&line)).expect("write");
            continue;
        }
        let (start, events) = line.split_once(';').expect("a case");
        let mut s = (if start.trim() == "waiting" { State::Waiting } else { State::Allowed }, 0u32);
        let mut answers = Vec::new();
        for w in events.split_whitespace() {
            let e = match w {
                "r+" => Try::Resolve { ok: true },
                "r-" => Try::Resolve { ok: false },
                _ => {
                    let (limit, outs) = w[1..].split_once(':').expect("limit:outs");
                    Try::Act { limit: limit.parse().expect("a limit"), outs: outs.chars().map(|c| c == '+').collect(), dies: w.starts_with('x') }
                }
            };
            let next = step_try(s, &e);
            answers.push(format!("{}/{}", name(next.0), next.1 - s.1));
            s = next;
        }
        writeln!(out, "{}", answers.join(" ")).expect("write");
    }
}
