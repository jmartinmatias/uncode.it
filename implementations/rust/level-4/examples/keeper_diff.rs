//! Rust keeper model (`step_try`) on the cases of scripts/keeper_diff.py, one per line in the Lean
//! driver's form: "<allowed|waiting> ; <events>", an event being `t<limit>:<outs>` (act),
//! `x<limit>:<outs>` (act, and the process dies), or `r+` / `r-` (a person resolves).
//! Prints, per case, "<status>/<attempts made by the event>" for each event.
//! A line that starts with `roll` is a case of a log in several files, for the model of the
//! keeper that rolls (`r_write`): "roll <limit> ; <records>", in the Lean driver's form and
//! answered in its form (proofs/lean/diff/KeeperDiff.lean): the answers, where each request
//! stands (`r_sees`), then the finished requests with the file each ended in (`r_facts` with
//! `r_key_step` over the files before the newest, which is what the walk back gathers), then the
//! requests done by each asker in those files, then the finished requests the newest carry record
//! itself names.
use std::io::{self, BufRead, Write};
use uncode_level4::keeper::{r_began, r_facts, r_key_step, r_over, r_sees, r_told, r_write, step_try, RKeeper, RRec, State, Try};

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
/// and where each request stands at the end; then `|` and `<id>:<file>` for each request the
/// facts of the files before the newest name, by id (`r_facts` with `r_key_step`, the model's own
/// definition, as Lean's `rFacts rKeyStep`); then `|` and, for each asker 1, 2, 3 with a request
/// done in those files, `<who>:<file of the last one done>:<how many are done>`. That last part
/// is not a definition of the model, here or in Lean: the model has no machines. The Lean driver
/// counts it from the records its `rWrite` accepted, file by file, and so does this one from the
/// records this `r_write` accepted, so what is compared there is which records each model
/// accepted and which file each fell in. Then `|` and the requests the newest carry record itself
/// names as finished, by id: those that ended in the file before it.
fn roll(line: &str) -> String {
    let (limit, words) = line[5..].split_once(';').expect("a rolled case");
    let limit: u64 = limit.trim().parse().expect("a limit");
    let mut k = RKeeper::default();
    let mut out = Vec::new();
    let mut asked = 0;
    // the records of each file, as the keeper wrote them: a record that is refused is in none
    let mut files: Vec<Vec<RRec>> = vec![Vec::new()];
    for w in words.split_whitespace() {
        let r = record(w);
        asked += w.starts_with('a') as u64;
        // The names of the reasons and of the statuses are Lean's: notAllowed, started.
        let refused = r_told(limit, &k, &r);
        let answer = refused.map_or("ok".to_string(), |e| {
            let name = format!("{e:?}");
            name[..1].to_lowercase() + &name[1..]
        });
        let next = r_write(limit, &k, &r);
        if refused.is_none() {
            if next.carries.len() > k.carries.len() {
                files.push(Vec::new());
            }
            files.last_mut().expect("a file").push(r);
        }
        k = next;
        out.push(format!("{answer}/{}/{}", k.carries.len(), k.count));
    }
    let seen = r_sees(&k.state, &k.carries);
    out.push("|".to_string());
    out.extend((0..asked).map(|id| seen.get(&id).map_or("none".to_string(), |q| format!("{:?}", q.status).to_lowercase())));
    out.push("|".to_string());
    let before = &files[..files.len() - 1];
    let facts = r_facts(&r_key_step, Vec::new(), 1, before);
    out.extend((0..asked).filter_map(|id| facts.iter().find(|f| f.0 == id).map(|f| format!("{id}:{}", f.1))));
    out.push("|".to_string());
    // who asked a request: read from the records, because the state forgets it once the request is finished
    let asker = |id: u64| {
        files.iter().flatten().find_map(|r| match r {
            RRec::Ask { id: j, who, .. } if *j == id => Some(*who),
            _ => None,
        })
    };
    for who in 1..=3u64 {
        let done: Vec<usize> = before.iter().enumerate().flat_map(|(i, f)| f.iter().filter(|r| matches!(r, RRec::Done { id, .. } if asker(*id) == Some(who))).map(move |_| i + 1)).collect();
        if let Some(last) = done.last() {
            out.push(format!("{who}:{last}:{}", done.len()));
        }
    }
    out.push("|".to_string());
    let began = r_began(&k);
    out.extend((0..asked).filter(|&id| r_over(&began, id)).map(|id| id.to_string()));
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
