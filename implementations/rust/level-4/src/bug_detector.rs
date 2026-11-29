//! bug-detector: alerts only on a met rule and never inside the cooldown, health follows the
//! active rules, the circuit opens after the failures and waits
//! (specs/level-4/bug-detector/SPEC.md). Proofs: the `bugdetector` section of
//! `proofs/lean/Uncode/Level4.lean`. This is the model they are about.

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Sev {
    Info,
    Warn,
    Critical,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Mode {
    Plain,
    Consec(usize),
    Window { size: usize, thr: usize },
}

#[derive(Clone, Copy, Debug)]
pub struct Rule {
    pub sev: Sev,
    pub mode: Mode,
}

pub struct Cfg {
    pub rules: Vec<Rule>,
    pub cooldown: u64,
    pub threshold: usize,
    pub reset: u64,
    pub recover: usize,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Health {
    Healthy,
    Degraded,
    Critical,
    Dead,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct RuleSt {
    pub streak: usize,
    pub win: Vec<bool>,
    pub active: bool,
    pub last: Option<u64>,
}

#[derive(Clone, Debug, PartialEq)]
pub struct State {
    pub rs: Vec<RuleSt>,
    pub errs: usize,
    pub open: bool,
    pub reopen_at: u64,
    pub clean: usize,
    pub health: Health,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Out {
    pub probed: bool,
    pub alerts: Vec<usize>,
    pub recovered: Vec<usize>,
}

pub fn start(c: &Cfg) -> State {
    State { rs: vec![RuleSt::default(); c.rules.len()], errs: 0, open: false, reopen_at: 0, clean: 0, health: Health::Healthy }
}

/// One rule on one anomaly: the new state, whether it alerts, whether it recovers.
pub fn rule_next(c: &Cfg, r: &Rule, s: &RuleSt, a: bool, t: u64) -> (RuleSt, bool, bool) {
    let streak = if a { s.streak + 1 } else { 0 };
    let mut win = s.win.clone();
    if let Mode::Window { size, .. } = r.mode {
        win.push(a);
        let cut = win.len().saturating_sub(size);
        win.drain(..cut);
    }
    let triggered = match r.mode {
        Mode::Plain => a,
        Mode::Consec(n) => a && n <= streak,
        Mode::Window { thr, .. } => thr <= win.iter().filter(|x| **x).count(),
    };
    let cool = s.last.is_none_or(|l| l + c.cooldown <= t);
    let alert = triggered && cool;
    (RuleSt { streak, win, active: triggered, last: if alert { Some(t) } else { s.last } }, alert, !triggered && s.active)
}

fn any_active(c: &Cfg, rs: &[RuleSt], sev: Sev) -> bool {
    c.rules.iter().zip(rs).any(|(r, s)| r.sev == sev && s.active)
}

fn eval(c: &Cfg, st: &mut State, bits: &[bool], t: u64) -> Out {
    let mut out = Out { probed: true, ..Default::default() };
    for (i, r) in c.rules.iter().enumerate() {
        let (next, alert, rec) = rule_next(c, r, &st.rs[i], bits.get(i).copied().unwrap_or(false), t);
        st.rs[i] = next;
        if alert {
            out.alerts.push(i);
        }
        if rec {
            out.recovered.push(i);
        }
    }
    let crit = any_active(c, &st.rs, Sev::Critical);
    let warn = any_active(c, &st.rs, Sev::Warn);
    st.clean = if crit || warn { 0 } else { st.clean + 1 };
    st.health = if crit {
        Health::Critical
    } else if warn {
        Health::Degraded
    } else if c.recover <= st.clean {
        Health::Healthy
    } else {
        st.health
    };
    out
}

/// One probe at `t`: `None` when the probe failed, else the anomaly each rule sees.
pub fn step(c: &Cfg, st: &mut State, t: u64, rd: Option<&[bool]>) -> Out {
    if st.open {
        if t < st.reopen_at {
            return Out::default();
        }
        return match rd {
            None => {
                st.reopen_at = t + c.reset;
                Out { probed: true, ..Default::default() }
            }
            Some(bits) => {
                st.open = false;
                st.errs = 0;
                st.health = Health::Healthy;
                st.clean = 0;
                eval(c, st, bits, t)
            }
        };
    }
    match rd {
        None if c.threshold <= st.errs + 1 => {
            st.errs += 1;
            st.open = true;
            st.reopen_at = t + c.reset;
            st.health = Health::Dead;
            Out { probed: true, ..Default::default() }
        }
        None => {
            st.errs += 1;
            eval(c, st, &[], t)
        }
        Some(bits) => {
            st.errs = 0;
            eval(c, st, bits, t)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn cfg(seed: u64) -> Cfg {
        let rule = |x: u64| Rule {
            sev: [Sev::Info, Sev::Warn, Sev::Critical][(x % 3) as usize],
            mode: match x % 3 {
                0 => Mode::Plain,
                1 => Mode::Consec((x % 2 + 2) as usize),
                _ => Mode::Window { size: (x % 3 + 2) as usize, thr: (x % 2 + 1) as usize },
            },
        };
        Cfg {
            rules: (0..seed % 3 + 1).map(|i| rule(seed / 3 + i * 7)).collect(),
            cooldown: seed % 4 * 10,
            threshold: (seed % 3 + 1) as usize,
            reset: 40,
            recover: (seed % 3 + 1) as usize,
        }
    }

    #[test]
    fn the_trace_of_the_lean_runner() {
        let c = Cfg {
            rules: vec![Rule { sev: Sev::Warn, mode: Mode::Plain }, Rule { sev: Sev::Critical, mode: Mode::Consec(2) }, Rule { sev: Sev::Info, mode: Mode::Plain }],
            cooldown: 10,
            threshold: 2,
            reset: 50,
            recover: 1,
        };
        let mut st = start(&c);
        let b = |s: &str| s.chars().map(|x| x == '1').collect::<Vec<_>>();
        let mut seen = vec![];
        for (t, r) in [(0, Some("100")), (5, Some("111")), (10, Some("111")), (20, Some("011")), (21, None), (22, None), (30, Some("000")), (80, Some("000"))] {
            let bits = r.map(b);
            let o = step(&c, &mut st, t, bits.as_deref());
            seen.push((o.probed, o.alerts, o.recovered, st.health));
        }
        assert_eq!(seen[2], (true, vec![0, 1], vec![], Health::Critical));
        assert_eq!(seen[4], (true, vec![], vec![1, 2], Health::Healthy));
        assert_eq!(seen[5].3, Health::Dead);
        assert!(!seen[6].0);
        assert_eq!(seen[7].3, Health::Healthy);
    }

    #[test]
    fn the_rules_hold_on_many_runs() {
        for seed in 0..3000u64 {
            let c = cfg(seed);
            let mut st = start(&c);
            for i in 0..16u64 {
                let x = seed * 11 + i * 17;
                let t = i * 7;
                let bits: Vec<bool> = (0..3).map(|j| (x + j * 3) % 2 == 0).collect();
                let rd = if x % 5 == 0 { None } else { Some(&bits[..]) };
                let before = st.clone();
                let o = step(&c, &mut st, t, rd);
                // bd_open_circuit_waits
                if before.open && t < before.reopen_at {
                    assert_eq!((o.probed, &st), (false, &before));
                }
                for &j in &o.alerts {
                    // bd_alert_needs_the_rule: plain and consecutive rules alert only on an anomaly
                    if !matches!(c.rules[j].mode, Mode::Window { .. }) {
                        assert!(rd.is_some_and(|b| b[j]));
                    }
                    // bd_cooldown_holds
                    assert!(before.rs[j].last.is_none_or(|l| l + c.cooldown <= t));
                    assert_eq!(st.rs[j].last, Some(t));
                }
                // bd_recovery_after_active
                for &j in &o.recovered {
                    assert!(before.rs[j].active && !st.rs[j].active);
                }
                // bd_health_follows_rules
                if st.health != Health::Dead {
                    if any_active(&c, &st.rs, Sev::Critical) {
                        assert_eq!(st.health, Health::Critical);
                    } else if any_active(&c, &st.rs, Sev::Warn) {
                        assert_eq!(st.health, Health::Degraded);
                    }
                }
                // bd_failures_open_the_circuit, bd_dead_only_by_the_circuit
                if !before.open && rd.is_none() && c.threshold <= before.errs + 1 {
                    assert!(st.open && st.health == Health::Dead && o.alerts.is_empty() && st.reopen_at == t + c.reset);
                }
                if !before.open && before.health != Health::Dead && !st.open {
                    assert_ne!(st.health, Health::Dead);
                }
            }
        }
    }
}
