//! council: one score per member, kept between 0 and 1, a failed member scores 0, the weighted
//! average decides, weight 0 counts for nothing, the feedback names exactly the failing lenses
//! (specs/level-6/council/SPEC.md). Proofs: the `council` section of
//! `proofs/lean/Uncode/Level6.lean`. This is the model they are about. Scores are in hundredths.

#[derive(Clone, Copy, Debug)]
pub enum Raw {
    Val(i64),
    Fail,
}

#[derive(Clone, Copy, Debug)]
pub struct Member {
    pub raw: Raw,
    pub weight: u64,
    pub threshold: u64,
}

pub fn score(r: Raw) -> u64 {
    match r {
        Raw::Val(x) => x.clamp(0, 100) as u64,
        Raw::Fail => 0,
    }
}

pub fn passes(m: &Member) -> bool {
    m.threshold <= score(m.raw)
}

/// The weighted sum of the scores and the sum of the weights: the aggregate is their quotient.
pub fn num(ms: &[Member]) -> u64 {
    ms.iter().map(|m| m.weight * score(m.raw)).sum()
}

pub fn den(ms: &[Member]) -> u64 {
    ms.iter().map(|m| m.weight).sum()
}

pub fn overall(ms: &[Member], agg_threshold: u64, unanimous: bool) -> bool {
    if unanimous {
        ms.iter().all(passes)
    } else if den(ms) == 0 {
        agg_threshold == 0
    } else {
        agg_threshold * den(ms) <= num(ms)
    }
}

pub fn failing(ms: &[Member]) -> Vec<usize> {
    (0..ms.len()).filter(|&i| !passes(&ms[i])).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn m(raw: Raw, weight: u64, threshold: u64) -> Member {
        Member { raw, weight, threshold }
    }

    #[test]
    fn the_lines_of_the_lean_runner() {
        let a = [m(Raw::Val(60), 1, 60), m(Raw::Val(80), 1, 60)];
        assert!(overall(&a, 70, false) && num(&a) == 140 && den(&a) == 2 && failing(&a).is_empty());
        let b = [m(Raw::Val(170), 1, 60), m(Raw::Fail, 2, 50), m(Raw::Val(-5), 1, 0)];
        assert!(!overall(&b, 70, false) && num(&b) == 100 && den(&b) == 4 && failing(&b) == vec![1]);
        assert!(overall(&[m(Raw::Val(50), 0, 60)], 0, false));
        let d = [m(Raw::Val(50), 1, 50), m(Raw::Val(49), 3, 50)];
        assert!(!overall(&d, 50, true) && num(&d) == 197);
    }

    #[test]
    fn the_rules_hold_on_many_councils() {
        let raws = [Raw::Fail, Raw::Val(-20), Raw::Val(0), Raw::Val(55), Raw::Val(70), Raw::Val(100), Raw::Val(140)];
        for seed in 0..20000u64 {
            let ms: Vec<Member> = (0..seed % 5 + 1)
                .map(|i| {
                    let x = seed * 7 + i * 13;
                    m(raws[(x % 7) as usize], x % 4, (x % 5) * 20)
                })
                .collect();
            let thr = (seed % 6) * 20;
            let un = seed % 4 == 0;
            // council_score_in_range, council_aggregate_in_range
            assert!(ms.iter().all(|x| score(x.raw) <= 100) && num(&ms) <= 100 * den(&ms));
            // council_zero_weight_no_effect
            let mut more = ms.clone();
            more.insert((seed % (ms.len() as u64 + 1)) as usize, m(Raw::Val(90), 0, 0));
            assert!(num(&more) == num(&ms) && den(&more) == den(&ms));
            // council_better_score_keeps_pass
            if overall(&ms, thr, un) {
                let k = (seed % ms.len() as u64) as usize;
                let mut better = ms.clone();
                better[k].raw = Raw::Val(100);
                assert!(overall(&better, thr, un));
            }
            // council_unanimous
            if un {
                assert_eq!(overall(&ms, thr, true), ms.iter().all(passes));
            }
            // council_feedback_names_the_failing
            let f = failing(&ms);
            assert!((0..ms.len()).all(|i| f.contains(&i) == !passes(&ms[i])));
        }
    }
}
