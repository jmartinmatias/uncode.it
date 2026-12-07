//! Rust notification-system model (`send`, `tick`, `cancel`, `held`, `due_at`) on the cases of
//! scripts/notification_diff.py, one per line in the Lean driver's form:
//! "<quiet of users 0 1 2> | <preferred channel of users 0 1 2> ; <ops>". Quiet hours are `-` or
//! `s-e`; a channel is `-` or a number. An op is `S,t,id,user,urgent,channel` (send now),
//! `D,t,id,user,urgent,channel,at,key` (wait until `at` under `key`), `C,t,key` (cancel) or `T,t`
//! (a tick). Prints `h<id>@<time>` for every send held by quiet hours, then every delivery as
//! `id/channel/time`; `none` when there is neither.
use std::io::{self, BufRead, Write};
use uncode_level4::notification_system::{cancel, due_at, held, send, tick, Cfg, Msg, State, Wait};

fn num(s: &str) -> u64 {
    s.parse().expect("a number")
}

fn msg(p: &[&str]) -> Msg {
    Msg { id: num(p[2]) as u32, user: num(p[3]) as u32, urgent: p[4] == "1", channel: p[5].parse().ok() }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, ops) = line.split_once(';').expect("a case");
        let (qs, ps) = head.split_once('|').expect("quiet hours and channels");
        let c = Cfg {
            quiet: qs.split_whitespace().map(|q| q.split_once('-').and_then(|(s, e)| Some((s.parse().ok()?, e.parse().ok()?)))).collect(),
            pref: ps.split_whitespace().map(|p| p.parse().ok()).collect(),
            default: 0,
        };
        let mut st = State::default();
        let mut row: Vec<String> = Vec::new();
        for w in ops.split_whitespace() {
            let p: Vec<&str> = w.split(',').collect();
            let t = num(p[1]);
            match p[0] {
                "S" => {
                    let m = msg(&p);
                    if held(&c, &m, t) {
                        row.push(format!("h{}@{}", m.id, due_at(&c, &m, t)));
                    }
                    send(&c, &mut st, m, t);
                }
                "D" => st.waiting.push(Wait { m: msg(&p), due: num(p[6]), key: Some(num(p[7]) as u32) }),
                "C" => cancel(&mut st, num(p[2]) as u32),
                _ => tick(&c, &mut st, t),
            }
        }
        row.extend(st.sent.iter().map(|(i, ch, t)| format!("{i}/{ch}/{t}")));
        writeln!(out, "{}", if row.is_empty() { "none".to_string() } else { row.join(" ") }).expect("write");
    }
}
