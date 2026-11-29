//! factory: a locked brick is never built again, a build tries at most `max_retries + 1` times and
//! locks at the first good score, it fails only when every try was used, levels go in order
//! (specs/level-6/factory/SPEC.md). Proofs: the `factory` section of
//! `proofs/lean/Uncode/Level6.lean`. This is the model they are about. Scores in hundredths.

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum State {
    Pending,
    Locked,
    Failed,
}

pub struct Cfg {
    pub retries: usize,
    pub threshold: u64,
    /// Per brick, its tries in order: `None` when the try fails, else its score; past the end, 0.
    pub tries: Vec<Vec<Option<u64>>>,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Factory {
    pub state: Vec<State>,
    pub calls: Vec<usize>,
    pub attempts: Vec<usize>,
}

impl Factory {
    pub fn new(n: usize) -> Self {
        Factory { state: vec![State::Pending; n], calls: vec![0; n], attempts: vec![0; n] }
    }
}

fn good(c: &Cfg, p: usize, k: usize) -> bool {
    let o = c.tries[p].get(k).copied().unwrap_or(Some(0));
    o.is_some_and(|s| c.threshold <= s)
}

pub fn build(c: &Cfg, f: &mut Factory, p: usize) {
    if f.state[p] == State::Locked {
        return;
    }
    for n in 1..=c.retries + 1 {
        let ok = good(c, p, f.calls[p]);
        f.calls[p] += 1;
        if ok {
            f.state[p] = State::Locked;
            f.attempts[p] = n;
            return;
        }
    }
    f.state[p] = State::Failed;
    f.attempts[p] = c.retries + 1;
}

/// Build every brick of each level in turn; stop after a level that is not all locked.
pub fn build_all(c: &Cfg, f: &mut Factory, levels: &[Vec<usize>]) {
    for lv in levels {
        for &p in lv {
            build(c, f, p);
        }
        if lv.iter().any(|&p| f.state[p] != State::Locked) {
            return;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_lines_of_the_lean_runner() {
        let c = Cfg { retries: 1, threshold: 80, tries: vec![vec![Some(90)], vec![Some(50), None, Some(85)], vec![Some(99)]] };
        let levels = vec![vec![0, 1], vec![2]];
        let mut f = Factory::new(3);
        build_all(&c, &mut f, &levels);
        build(&c, &mut f, 1);
        build(&c, &mut f, 0);
        build_all(&c, &mut f, &levels);
        assert_eq!(f.state, vec![State::Locked; 3]);
        assert_eq!((f.attempts.clone(), f.calls.clone()), (vec![1, 1, 1], vec![1, 3, 1]));
    }

    #[test]
    fn the_rules_hold_on_many_factories() {
        for seed in 0..5000u64 {
            let tries: Vec<Vec<Option<u64>>> = (0..4u64)
                .map(|p| (0..(seed + p) % 5).map(|k| if (seed + p + k).is_multiple_of(4) { None } else { Some((seed * 7 + p * 13 + k * 29) % 101) }).collect())
                .collect();
            let c = Cfg { retries: (seed % 4) as usize, threshold: [50, 80, 90][(seed % 3) as usize], tries };
            let levels = vec![vec![0, 1], vec![2], vec![3]];
            let mut f = Factory::new(4);
            for step in 0..4u64 {
                let before = f.clone();
                if (seed + step).is_multiple_of(2) {
                    build_all(&c, &mut f, &levels);
                } else {
                    let p = ((seed + step) % 4) as usize;
                    build(&c, &mut f, p);
                    if before.state[p] == State::Locked {
                        // factory_locked_is_skipped
                        assert_eq!(f, before);
                    } else {
                        // factory_build_bounded
                        assert!(f.calls[p] <= before.calls[p] + c.retries + 1);
                        assert!(f.state[p] != State::Pending);
                        assert!((0..4).all(|q| q == p || f.state[q] == before.state[q]));
                        if f.state[p] == State::Failed {
                            assert!((0..=c.retries).all(|j| !good(&c, p, before.calls[p] + j)));
                        }
                    }
                }
                // factory_locked_stays_locked
                assert!((0..4).all(|q| before.state[q] != State::Locked || f.state[q] == State::Locked));
            }
            // factory_levels_in_order: after build_all from fresh, a later level is built only when
            // the levels below are all locked
            let mut g = Factory::new(4);
            build_all(&c, &mut g, &levels);
            if g.state[0] != State::Locked || g.state[1] != State::Locked {
                assert!(g.calls[2] == 0 && g.calls[3] == 0);
            }
        }
    }
}
