//! Rust bug-detector model (`start`, `step`, `ask`, `land`) on the cases of scripts/bug_detector_diff.py, one per
//! line in the Lean driver's form: "<cooldown> <threshold> <reset> <recover> ; <rules> ; <probes>".
//! A rule is a severity (`i`, `w`, `c`) and a mode: `p`, `cN` or `wS.T`. A probe is `<time>:e` (the
//! probe fails) or `<time>:<bits>`. Prints, per probe: `-` when nothing was probed, else
//! `<alerts>/<recoveries>/<health>`, rules by index. Checks that overlap: `<time>:?` asks to probe and
//! the probe stays out (`+` when it may, `-` when refused); `!<k>:e` or `!<k>:<bits>` lands the k-th
//! probe still out, k taken modulo how many are out (`.` when none is).
use std::io::{self, BufRead, Write};
use uncode_level4::bug_detector::{ask, land, start, step, Cfg, Health, Mode, Rule, Sev};

fn csv(xs: &[usize]) -> String {
    xs.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(",")
}

fn rule(s: &str) -> Rule {
    let sev = match &s[..1] {
        "c" => Sev::Critical,
        "w" => Sev::Warn,
        _ => Sev::Info,
    };
    let mode = match &s[1..2] {
        "c" => Mode::Consec(s[2..].parse().expect("a count")),
        "w" => {
            let (size, thr) = s[2..].split_once('.').expect("a window");
            Mode::Window { size: size.parse().expect("a size"), thr: thr.parse().expect("a threshold") }
        }
        _ => Mode::Plain,
    };
    Rule { sev, mode }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let f: Vec<&str> = line.split(';').collect();
        let h: Vec<u64> = f[0].split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let c = Cfg {
            rules: f[1].split_whitespace().map(rule).collect(),
            cooldown: h[0],
            threshold: h[1] as usize,
            reset: h[2],
            recover: h[3] as usize,
        };
        let mut st = start(&c);
        let mut row: Vec<String> = Vec::new();
        let mut out_now: Vec<(u64, bool)> = Vec::new();
        for p in f[2].split_whitespace() {
            let (t, r) = p.split_once(':').expect("a probe");
            if r == "?" {
                let (t, open) = (t.parse().expect("a time"), st.open);
                let may = ask(&mut st, t);
                if may {
                    out_now.push((t, open));
                }
                row.push(if may { "+" } else { "-" }.to_string());
                continue;
            }
            let bits: Option<Vec<bool>> = if r == "e" { None } else { Some(r.chars().map(|x| x == '1').collect()) };
            let o = match t.strip_prefix('!') {
                Some(_) if out_now.is_empty() => {
                    row.push(".".to_string());
                    continue;
                }
                Some(k) => {
                    let (t0, trial) = out_now.remove(k.parse::<usize>().expect("a number") % out_now.len());
                    land(&c, &mut st, trial, t0, bits.as_deref())
                }
                None => step(&c, &mut st, t.parse().expect("a time"), bits.as_deref()),
            };
            let health = match st.health {
                Health::Healthy => "healthy",
                Health::Degraded => "degraded",
                Health::Critical => "critical",
                Health::Dead => "dead",
            };
            row.push(if o.probed { format!("{}/{}/{}", csv(&o.alerts), csv(&o.recovered), health) } else { "-".to_string() });
        }
        writeln!(out, "{}", row.join(" ")).expect("write");
    }
}
