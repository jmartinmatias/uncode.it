//! web-service: parts start in order and a failed start undoes itself, stop reaches every part in
//! reverse, health is degraded while any part is unwell (specs/level-5/web-service/SPEC.md).
//! Proofs: the `webservice` section of `proofs/lean/Uncode/Level5.lean`. This is the model they are
//! about.

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Call {
    Start(usize),
    Stop(usize),
}

pub struct Cfg {
    /// For each part, one entry per start of it: true when that start fails; past the end, it succeeds.
    pub start_fails: Vec<Vec<bool>>,
    pub stop_fails: Vec<Vec<bool>>,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct State {
    pub running: bool,
    pub started: Vec<usize>,
    pub calls: Vec<Call>,
    pub unwell: Vec<usize>,
}

#[derive(Debug, PartialEq)]
pub enum Health {
    Healthy,
    Degraded,
    Stopped,
}

fn count(st: &State, c: Call) -> usize {
    st.calls.iter().filter(|x| **x == c).count()
}

fn fails(word: &[bool], n: usize) -> bool {
    word.get(n).copied().unwrap_or(false)
}

/// Stop the given parts in the order given, whatever fails; true when all stopped.
fn stop_all(c: &Cfg, parts: &[usize], st: &mut State) -> bool {
    let mut ok = true;
    for &i in parts {
        ok &= !fails(&c.stop_fails[i], count(st, Call::Stop(i)));
        st.calls.push(Call::Stop(i));
    }
    ok
}

pub fn start(c: &Cfg, st: &mut State) -> bool {
    if st.running {
        return true;
    }
    st.started.clear();
    for i in 0..c.start_fails.len() {
        let failed = fails(&c.start_fails[i], count(st, Call::Start(i)));
        st.calls.push(Call::Start(i));
        if failed {
            let back: Vec<usize> = st.started.iter().rev().copied().collect();
            stop_all(c, &back, st);
            st.started.clear();
            return false;
        }
        st.started.push(i);
    }
    st.running = true;
    true
}

pub fn stop(c: &Cfg, st: &mut State) -> bool {
    if !st.running {
        return true;
    }
    let back: Vec<usize> = st.started.iter().rev().copied().collect();
    let ok = stop_all(c, &back, st);
    st.started.clear();
    st.running = false;
    ok
}

pub fn health(st: &State) -> Health {
    if !st.running {
        Health::Stopped
    } else if st.started.iter().any(|i| st.unwell.contains(i)) {
        Health::Degraded
    } else {
        Health::Healthy
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_trace_of_the_lean_runner() {
        let c = Cfg { start_fails: vec![vec![false], vec![false, true], vec![false]], stop_fails: vec![vec![false], vec![false], vec![true]] };
        let mut st = State::default();
        assert!(start(&c, &mut st));
        assert!(!stop(&c, &mut st));
        assert!(!start(&c, &mut st));
        use Call::*;
        assert_eq!(st.calls, vec![Start(0), Start(1), Start(2), Stop(2), Stop(1), Stop(0), Start(0), Start(1), Stop(0)]);
        assert_eq!(health(&st), Health::Stopped);
    }

    #[test]
    fn the_rules_hold_on_many_runs() {
        for seed in 0..5000u64 {
            let n = (seed % 4 + 1) as usize;
            let word = |k: u64| (0..k % 4).map(|j| (seed + k * 7 + j * 3).is_multiple_of(4)).collect::<Vec<_>>();
            let c = Cfg { start_fails: (0..n as u64).map(|i| word(i + 1)).collect(), stop_fails: (0..n as u64).map(|i| word(i + 9)).collect() };
            let mut st = State::default();
            for step in 0..8u64 {
                let before = st.clone();
                if (seed + step) % 3 == 0 {
                    let ok = stop(&c, &mut st);
                    if before.running {
                        // ws_stop_reverse_all
                        let mut want = before.calls.clone();
                        want.extend(before.started.iter().rev().map(|&i| Call::Stop(i)));
                        assert_eq!(st.calls, want);
                        assert!(!st.running && st.started.is_empty());
                    } else {
                        // ws_start_stop_idempotent
                        assert!(ok && st == before);
                    }
                } else {
                    let ok = start(&c, &mut st);
                    if before.running {
                        assert!(ok && st == before);
                    } else if ok {
                        // ws_start_in_order_or_undone: all, in order
                        let mut want = before.calls.clone();
                        want.extend((0..n).map(Call::Start));
                        assert_eq!(st.calls, want);
                        assert!(st.running && st.started == (0..n).collect::<Vec<_>>());
                    } else {
                        // ws_start_in_order_or_undone: started up to k, stopped back, last first
                        let k = st.calls.len() - before.calls.len();
                        let k = (k - 1) / 2;
                        let mut want = before.calls.clone();
                        want.extend((0..=k).map(Call::Start));
                        want.extend((0..k).rev().map(Call::Stop));
                        assert_eq!(st.calls, want);
                        assert!(!st.running && st.started.is_empty());
                    }
                }
                // ws_health
                assert_eq!(health(&st) == Health::Stopped, !st.running);
            }
        }
    }
}
