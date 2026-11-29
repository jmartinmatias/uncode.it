//! data-pipeline: stages in order, every record accounted for, stop is final, no record twice
//! (specs/level-4/data-pipeline/SPEC.md). Proofs: the `datapipeline` section of
//! `proofs/lean/Uncode/Level4.lean`. This is the model they are about.

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Stage {
    Add(u64),
    /// Drops multiples of the number (a filter).
    Keep(u64),
    /// Fails on multiples of the number.
    Fail(u64),
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Res {
    Ok(u64),
    Drop,
    Fail,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Policy {
    Stop,
    Skip,
    Dead,
}

pub struct Cfg {
    pub stages: Vec<Stage>,
    /// The load fails on multiples of this number.
    pub load_mod: u64,
    pub policy: Policy,
    pub dedup: bool,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct State {
    pub seen: Vec<u64>,
    pub loaded: Vec<u64>,
    pub dead: Vec<u64>,
    pub stopped: bool,
    pub processed: usize,
    pub failed: usize,
    pub skipped: usize,
}

impl State {
    pub fn total(&self) -> usize {
        self.processed + self.failed + self.skipped
    }
}

pub fn stage(s: Stage, v: u64) -> Res {
    match s {
        Stage::Add(k) => Res::Ok(v + k),
        Stage::Keep(m) if v.is_multiple_of(m) => Res::Drop,
        Stage::Fail(m) if v.is_multiple_of(m) => Res::Fail,
        _ => Res::Ok(v),
    }
}

pub fn run_stages(ss: &[Stage], v: u64) -> Res {
    ss.iter().try_fold(v, |v, &s| match stage(s, v) {
        Res::Ok(w) => Ok(w),
        other => Err(other),
    })
    .map_or_else(|e| e, Res::Ok)
}

fn fail(c: &Cfg, st: &mut State, r: u64) {
    st.failed += 1;
    st.stopped |= c.policy == Policy::Stop;
    if c.policy == Policy::Dead {
        st.dead.push(r);
    }
}

pub fn step(c: &Cfg, st: &mut State, r: u64) {
    if st.stopped {
        return;
    }
    if c.dedup && st.seen.contains(&r) {
        st.skipped += 1;
        return;
    }
    st.seen.push(r);
    match run_stages(&c.stages, r) {
        Res::Drop => st.skipped += 1,
        Res::Ok(v) if !v.is_multiple_of(c.load_mod) => {
            st.loaded.push(v);
            st.processed += 1;
        }
        _ => fail(c, st, r),
    }
}

pub fn run(c: &Cfg, rs: &[u64]) -> State {
    let mut st = State::default();
    for &r in rs {
        step(c, &mut st, r);
    }
    st
}

#[cfg(test)]
mod tests {
    use super::*;

    fn cfg(seed: u64, policy: Policy) -> Cfg {
        let stages = (0..seed % 4)
            .map(|i| {
                let x = seed * 7 + i * 5;
                match x % 3 {
                    0 => Stage::Add(x % 4),
                    1 => Stage::Keep(x % 5 + 2),
                    _ => Stage::Fail(x % 5 + 2),
                }
            })
            .collect();
        Cfg { stages, load_mod: seed % 9 + 2, policy, dedup: seed.is_multiple_of(2) }
    }

    fn records(seed: u64) -> Vec<u64> {
        (0..seed % 11).map(|i| (seed * 13 + i * 7) % 17).collect()
    }

    #[test]
    fn a_filter_and_a_failure() {
        let c = Cfg { stages: vec![Stage::Add(1), Stage::Keep(3), Stage::Fail(5)], load_mod: 7, policy: Policy::Skip, dedup: true };
        let st = run(&c, &[1, 2, 2, 4, 6, 13]);
        assert_eq!((st.loaded, st.processed, st.failed, st.skipped), (vec![2], 1, 3, 2));
    }

    #[test]
    fn the_rules_hold_on_many_runs() {
        for seed in 0..3000u64 {
            for policy in [Policy::Stop, Policy::Skip, Policy::Dead] {
                let c = cfg(seed, policy);
                let rs = records(seed);
                let st = run(&c, &rs);
                // dp_stages_in_order
                let k = (seed as usize) % (c.stages.len() + 1);
                for &v in &rs {
                    let whole = run_stages(&c.stages, v);
                    let split = match run_stages(&c.stages[..k], v) {
                        Res::Ok(w) => run_stages(&c.stages[k..], w),
                        other => other,
                    };
                    assert_eq!(whole, split);
                }
                // dp_every_record_counted, dp_skip_counts_all
                if !st.stopped {
                    assert_eq!(st.total(), rs.len());
                }
                if policy != Policy::Stop {
                    assert!(!st.stopped);
                }
                // dp_stop_fails_once
                if policy == Policy::Stop {
                    assert!(st.failed <= 1);
                }
                // dp_dead_letter_is_the_failures
                if policy == Policy::Dead {
                    assert_eq!(st.dead.len(), st.failed);
                } else {
                    assert!(st.dead.is_empty());
                }
                // dp_no_record_twice
                if c.dedup {
                    let mut s = st.seen.clone();
                    s.sort();
                    s.dedup();
                    assert_eq!(s.len(), st.seen.len());
                }
                // dp_loaded_came_through
                for v in &st.loaded {
                    assert!(rs.iter().any(|&r| run_stages(&c.stages, r) == Res::Ok(*v) && !v.is_multiple_of(c.load_mod)));
                }
                // dp_dropped_not_loaded
                for r in 0..17 {
                    if run_stages(&c.stages, r) == Res::Drop {
                        let mut after = st.clone();
                        step(&c, &mut after, r);
                        assert_eq!((after.loaded, after.failed), (st.loaded.clone(), st.failed));
                    }
                }
            }
        }
    }
}
