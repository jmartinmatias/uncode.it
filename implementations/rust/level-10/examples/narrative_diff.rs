//! Rust narrative model on the cases of scripts/narrative_diff.py, one per line, as the Lean driver
//! (proofs/lean/diff/NarrativeDiff.lean) reads them: `<min> <tn> <td> <lo> <hi> ; <calls>`, the
//! calls `/` separated (`-` for none): `c:id:time:shift` (chronicle), `t:origin:destination`
//! (track an arc), `a:arc:event:heading` (advance), `x:arc` (complete), `b:arc` (abandon); origin,
//! destination and heading are `.` separated words. Prints `E` the events, `C` the chapters, `A`
//! the arcs, `D` the drifts and `R` the report, ` ; ` between them.
use std::io::{self, BufRead, Write};
use uncode_level10::narrative::{
    causes, chapters, coherence, dev, drifts, heading, mission, period, run, severity, stray, unaligned, value, within, Arc, ArcStatus, Event, Op,
};

fn nums(s: &str) -> Vec<u32> {
    if s == "-" {
        Vec::new()
    } else {
        s.split('.').filter_map(|x| x.parse().ok()).collect()
    }
}

fn dots(xs: &[u32]) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(".") }
}

fn joined(sep: &str, xs: Vec<String>) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.join(sep) }
}

fn millionths(x: (u64, u64)) -> u64 {
    (2 * x.0 * 1_000_000 + x.1).checked_div(2 * x.1).unwrap_or(0) // as Lean divides by nothing
}

fn ids(evs: &[Event]) -> Vec<u32> {
    evs.iter().map(|e| e.id).collect()
}

fn parse_op(x: &str) -> Option<Op> {
    let p: Vec<&str> = x.split(':').collect();
    match p[..] {
        ["c", i, t, s] => Some(Op::Chronicle(Event { id: i.parse().ok()?, time: t.parse().ok()?, shift: s == "1" })),
        ["t", o, d] => Some(Op::Track(nums(o), nums(d))),
        ["a", a, e, w] => Some(Op::Advance(a.parse().ok()?, e.parse().ok()?, nums(w))),
        ["x", a] => Some(Op::Complete(a.parse().ok()?)),
        ["b", a] => Some(Op::Abandon(a.parse().ok()?)),
        _ => None,
    }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, o) = line.split_once(';').expect("head ; calls");
        let head: Vec<u64> = head.split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let (min, tn, td, lo, hi) = (head[0] as usize, head[1], head[2], head[3] as u32, head[4] as u32);
        let o = o.trim();
        let ops: Vec<Op> = if o == "-" { Vec::new() } else { o.split('/').filter_map(parse_op).collect() };
        let s = run(&ops);
        let chs = chapters(min, &s.events);
        let per = period(lo, hi, &s.events);
        let coh = coherence(&s.arcs, &per);
        let arc_row = |a: &Arc| {
            let d = dev(&mission(a), &heading(a));
            let c = if d.1 == 0 { 1_000_000 } else { millionths((d.1 - d.0, d.1)) };
            let letter = match a.status {
                ArcStatus::Active => "a",
                ArcStatus::Completed => "c",
                ArcStatus::Abandoned => "b",
            };
            format!("{}:{}:{}:{}", a.id, letter, dots(&a.steps.iter().map(|st| st.event).collect::<Vec<_>>()), c)
        };
        let drifting = drifts(tn, td, &s.arcs);
        let drift_row = |a: &Arc| {
            let d = dev(&mission(a), &heading(a));
            format!("{}:{}:{}:{}:{}", a.id, millionths(d), severity(d), dots(&stray(&mission(a), &heading(a))), dots(&causes(tn, td, a)))
        };
        let report = [
            per.len().to_string(),
            (if coh.1 == 0 { 0 } else { millionths(coh) }).to_string(),
            value(coh).to_string(),
            dots(&ids(&unaligned(&s.arcs, &per))),
            within(lo, hi, &chs).len().to_string(),
            s.arcs.iter().filter(|a| a.status != ArcStatus::Abandoned).count().to_string(),
            drifting.len().to_string(),
        ]
        .join(":");
        let rows = [
            format!("E {}", dots(&ids(&s.events))),
            format!("C {}", joined("|", chs.iter().map(|c| dots(&ids(c))).collect())),
            format!("A {}", joined(",", s.arcs.iter().map(arc_row).collect())),
            format!("D {}", joined(",", drifting.iter().map(drift_row).collect())),
            format!("R {report}"),
        ];
        writeln!(out, "{}", rows.join(" ; ")).expect("write");
    }
}
