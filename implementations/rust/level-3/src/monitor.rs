//! monitor: readings, thresholds, alerts with a cooldown, recovery, status, a window
//! (specs/level-3/monitor/SPEC.md). Proofs: the `monitor` section of
//! `proofs/lean/Uncode/Level3.lean`. This is the model they are about: a reading is a value or a
//! failure at a time; a threshold alerts on a new breach unless it alerted less than the cooldown
//! ago and recovers when a reading no longer breaches it; a failure changes no threshold and makes
//! the status critical until the next good reading; the history keeps the last `w` readings.

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Threshold {
    pub above: bool,
    pub k: u32,
    pub critical: bool,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Obs {
    Ok(u64, u32),
    Fail(u64),
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Event {
    Reading(u64),
    Alert(usize, u64),
    Recovery(usize),
    Error(u64),
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Status {
    Healthy,
    Degraded,
    Critical,
}

#[derive(Clone, Debug, Default)]
pub struct State {
    active: Vec<bool>,
    last: Vec<Option<u64>>,
    failed: bool,
    pub history: Vec<Obs>,
}

pub fn run(ths: &[Threshold], cooldown: u64, window: usize, os: &[Obs]) -> (State, Vec<Event>) {
    let mut st = State { active: vec![false; ths.len()], last: vec![None; ths.len()], ..Default::default() };
    let mut evs = vec![];
    for o in os {
        st.history.push(*o);
        if st.history.len() > window {
            st.history.drain(..st.history.len() - window);
        }
        match *o {
            Obs::Fail(t) => {
                st.failed = true;
                evs.push(Event::Error(t));
            }
            Obs::Ok(t, v) => {
                st.failed = false;
                evs.push(Event::Reading(t));
                for (i, th) in ths.iter().enumerate() {
                    let b = if th.above { v > th.k } else { v < th.k };
                    if b && !st.active[i] {
                        st.active[i] = true;
                        if st.last[i].map_or(true, |l| t.saturating_sub(l) >= cooldown) {
                            st.last[i] = Some(t);
                            evs.push(Event::Alert(i, t));
                        }
                    } else if !b && st.active[i] {
                        st.active[i] = false;
                        evs.push(Event::Recovery(i));
                    }
                }
            }
        }
    }
    (st, evs)
}

pub fn status(ths: &[Threshold], st: &State) -> Status {
    if st.failed || ths.iter().zip(&st.active).any(|(th, a)| *a && th.critical) {
        Status::Critical
    } else if st.active.iter().any(|a| *a) {
        Status::Degraded
    } else {
        Status::Healthy
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn obs(seed: u64, n: usize) -> Vec<Obs> {
        let mut t = 0;
        (0..n as u64)
            .map(|i| {
                t += [0, 1, 5, 30, 100][((seed + i * 3) % 5) as usize];
                let x = ((seed * 7 + i * 5) % 11) as u32;
                if x == 10 { Obs::Fail(t) } else { Obs::Ok(t, x) }
            })
            .collect()
    }

    #[test]
    fn the_rules_hold_on_many_runs() {
        let ths = [
            Threshold { above: true, k: 5, critical: true },
            Threshold { above: false, k: 3, critical: false },
        ];
        for seed in 0..400u64 {
            for cd in [0u64, 10, 50, 200] {
                let os = obs(seed, (seed % 12) as usize);
                let w = (seed % 5) as usize + 1;
                let (st, evs) = run(&ths, cd, w, &os);
                for i in 0..ths.len() {
                    // monitor_alert_needs_a_new_breach, monitor_recovery_needs_a_breach
                    let mine: Vec<&Event> = evs.iter().filter(|e| matches!(e, Event::Alert(j, _) | Event::Recovery(j) if *j == i)).collect();
                    for (j, e) in mine.iter().enumerate() {
                        match e {
                            Event::Alert(..) => assert!(j == 0 || matches!(mine[j - 1], Event::Recovery(_))),
                            _ => assert!(j > 0),
                        }
                    }
                    // monitor_cooldown
                    let times: Vec<u64> = evs.iter().filter_map(|e| if let Event::Alert(j, t) = e { (*j == i).then_some(*t) } else { None }).collect();
                    assert!(times.windows(2).all(|p| p[1] - p[0] >= cd));
                }
                // monitor_history_window, monitor_history_bounded
                assert_eq!(st.history, os[os.len().saturating_sub(w)..].to_vec());
                // monitor_failure
                if let Some(Obs::Fail(_)) = os.last() {
                    assert_eq!(status(&ths, &st), Status::Critical);
                }
            }
        }
    }
}
