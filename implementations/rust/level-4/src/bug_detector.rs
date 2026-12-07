//! bug-detector: alerts only on a met rule and never inside the cooldown, health follows the
//! active rules, the circuit opens after the failures and waits
//! (specs/level-4/bug-detector/SPEC.md). Proofs: the `bugdetector` section of
//! `proofs/lean/Uncode/Level4.lean`. This is the model they are about.
//!
//! A check is two moments: it asks to probe (`ask`) and later the result of its probe lands
//! (`land`); other checks may ask in between. On an open circuit the first check to ask once the
//! reset has passed is the trial, and until its result lands every other check is refused. A
//! result that lands on an open circuit and is not the trial's changes nothing. `step` is a check
//! with nothing in between. (7 Dec 2026: `step` was all there was, so the model could not say
//! what a second check does while the trial's probe is out.)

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
    /// The trial's probe is out: it was let through the open circuit and has not landed yet.
    pub trying: bool,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Out {
    pub probed: bool,
    pub alerts: Vec<usize>,
    pub recovered: Vec<usize>,
}

pub fn start(c: &Cfg) -> State {
    State { rs: vec![RuleSt::default(); c.rules.len()], errs: 0, open: false, reopen_at: 0, clean: 0, health: Health::Healthy, trying: false }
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

/// A check asks to probe at `t`: whether it may. On a closed circuit it may. On an open one it
/// may only when the reset has passed and no trial is out, and then it is the trial.
pub fn ask(st: &mut State, t: u64) -> bool {
    if !st.open {
        return true;
    }
    if st.trying || t < st.reopen_at {
        return false;
    }
    st.trying = true;
    true
}

/// The result of a probe lands: `None` when the probe failed, else the anomaly each rule sees.
/// `trial`: the check was the trial. `t`: the time at which it asked.
pub fn land(c: &Cfg, st: &mut State, trial: bool, t: u64, rd: Option<&[bool]>) -> Out {
    if st.open {
        if !trial {
            return Out { probed: true, ..Default::default() };
        }
        st.trying = false;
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

/// The trial ended with no result (its check was cancelled): the next check may be the trial.
pub fn drop_trial(st: &mut State) {
    st.trying = false;
}

/// One whole check at `t` with nothing in between: it asks, and its result lands at once.
pub fn step(c: &Cfg, st: &mut State, t: u64, rd: Option<&[bool]>) -> Out {
    let open = st.open;
    if !ask(st, t) {
        return Out::default();
    }
    land(c, st, open, t, rd)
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

    // 7 Dec 2026: one trial on an open circuit, whoever asks
    #[test]
    fn a_second_check_while_the_trial_is_out_probes_nothing() {
        let c = Cfg { rules: vec![Rule { sev: Sev::Warn, mode: Mode::Plain }], cooldown: 0, threshold: 1, reset: 10, recover: 1 };
        let mut st = start(&c);
        assert!(step(&c, &mut st, 0, None).probed && st.open && st.health == Health::Dead);
        assert!(!ask(&mut st, 9) && !st.trying);
        // bd_trial_needs_the_reset, bd_no_second_trial
        assert!(ask(&mut st, 10) && st.trying);
        let out = st.clone();
        for t in [10, 11, 500] {
            assert!(!ask(&mut st, t));
            assert_eq!(step(&c, &mut st, t, Some(&[true])), Out::default());
            assert_eq!(st, out);
        }
        // bd_trial_decides: a failure keeps the circuit open and the wait starts from the time it asked
        assert_eq!(land(&c, &mut st, true, 10, None), Out { probed: true, ..Default::default() });
        assert!(st.open && !st.trying && st.reopen_at == 20 && st.health == Health::Dead);
        assert!(!ask(&mut st, 19) && ask(&mut st, 20) && !ask(&mut st, 20));
        let o = land(&c, &mut st, true, 20, Some(&[true]));
        assert_eq!((o.alerts, st.open, st.trying, st.health), (vec![0], false, false, Health::Degraded));
    }

    #[test]
    fn a_result_that_lands_after_the_circuit_opened_changes_nothing() {
        let c = Cfg { rules: vec![Rule { sev: Sev::Warn, mode: Mode::Plain }], cooldown: 0, threshold: 1, reset: 10, recover: 1 };
        for late in [None, Some(&[false][..]), Some(&[true][..])] {
            let mut st = start(&c);
            assert!(ask(&mut st, 0) && ask(&mut st, 0));
            land(&c, &mut st, false, 0, None);
            let dead = st.clone();
            assert!(dead.open && dead.health == Health::Dead && dead.reopen_at == 10);
            // bd_late_result_changes_nothing
            assert_eq!(land(&c, &mut st, false, 0, late), Out { probed: true, ..Default::default() });
            assert_eq!(st, dead);
        }
    }

    #[test]
    fn a_dropped_trial_frees_the_next() {
        let c = Cfg { rules: vec![], cooldown: 0, threshold: 1, reset: 10, recover: 1 };
        let mut st = start(&c);
        step(&c, &mut st, 0, None);
        assert!(ask(&mut st, 10) && !ask(&mut st, 30));
        drop_trial(&mut st);
        assert!(st.reopen_at == 10 && ask(&mut st, 30) && st.trying);
    }

    #[test]
    fn checks_that_overlap_keep_the_circuit_rules() {
        for seed in 0..3000u64 {
            let c = cfg(seed);
            let mut st = start(&c);
            let mut out: Vec<(u64, bool)> = vec![];
            let mut x = seed * 2654435761 + 12345;
            let mut next = || {
                x = x.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
                (x >> 33) as usize
            };
            for i in 0..40u64 {
                let t = i * 4;
                let before = st.clone();
                if out.is_empty() || next() % 3 != 0 {
                    let may = ask(&mut st, t);
                    if before.open {
                        assert_eq!(may, !before.trying && before.reopen_at <= t);
                        assert_eq!(st.trying, before.trying || may);
                    } else {
                        assert!(may && st == before);
                    }
                    if may {
                        out.push((t, before.open));
                    }
                } else {
                    let (t0, trial) = out.remove(next() % out.len());
                    let bits = [next() % 2 == 0, next() % 2 == 0, next() % 2 == 0];
                    let rd = if next() % 3 == 0 { None } else { Some(&bits[..]) };
                    let o = land(&c, &mut st, trial, t0, rd);
                    assert!(o.probed);
                    if before.open && !trial {
                        assert_eq!(st, before);
                    }
                    if trial {
                        assert!(before.open && before.trying && !st.trying);
                        assert_eq!(st.open, rd.is_none());
                    }
                }
                // bd_trial_only_while_open; at most one trial is out; dead exactly while open
                assert!(!st.trying || st.open);
                assert_eq!(out.iter().filter(|p| p.1).count(), usize::from(st.trying));
                assert_eq!(st.open, st.health == Health::Dead);
            }
        }
    }
}
