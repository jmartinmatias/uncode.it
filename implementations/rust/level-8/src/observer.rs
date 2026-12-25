//! observer: a pattern is a pair of two different primitives that at least the threshold of
//! contexts (observed primitives) compose from, its frequency how many do, most frequent first; a
//! merge candidate is a pattern seen in more than twice the threshold whose primitives share a tag;
//! a deprecation candidate is a live primitive used by fewer contexts than its threshold; a score
//! is an outlier past two standard deviations from the mean, computed for three scores or more and
//! possible among six or more (specs/level-8/observer/SPEC.md). Proofs: the `observer` section of
//! `proofs/lean/Uncode/Level8.lean`. This is the model they are about: names and tags are numbers,
//! scores are in hundredths.

#[derive(Clone, Debug, PartialEq)]
pub struct Prim {
    pub eco: u32,
    pub name: u32,
    pub deps: Vec<u32>,
    pub tags: Vec<u32>,
    pub score: Option<i64>,
    pub deprecated: bool,
}

pub fn freq(pool: &[Prim], a: u32, b: u32) -> usize {
    pool.iter().filter(|p| p.deps.contains(&a) && p.deps.contains(&b)).count()
}

/// The patterns, most frequent first, ties in the order of the names.
pub fn patterns(th: usize, pool: &[Prim]) -> Vec<(u32, u32)> {
    let mut names: Vec<u32> = pool.iter().flat_map(|p| p.deps.iter().copied()).collect();
    names.sort();
    names.dedup();
    let mut out = Vec::new();
    for (i, &a) in names.iter().enumerate() {
        for &b in &names[i + 1..] {
            if freq(pool, a, b) >= th {
                out.push((a, b));
            }
        }
    }
    out.sort_by_key(|&(a, b)| std::cmp::Reverse(freq(pool, a, b))); // stable
    out
}

pub fn merge(th: usize, pool: &[Prim]) -> Vec<(u32, u32)> {
    let shares = |a: u32, b: u32| {
        pool.iter().filter(|p| p.name == a).any(|p| pool.iter().filter(|q| q.name == b).any(|q| p.tags.iter().any(|t| q.tags.contains(t))))
    };
    patterns(th, pool).into_iter().filter(|&(a, b)| freq(pool, a, b) > 2 * th && shares(a, b)).collect()
}

pub fn usage(pool: &[Prim], n: u32) -> usize {
    pool.iter().filter(|p| p.deps.contains(&n)).count()
}

pub fn deprecation(th: usize, pool: &[Prim]) -> Vec<u32> {
    let mut live: Vec<u32> = pool.iter().filter(|p| !p.deprecated).map(|p| p.name).collect();
    live.sort();
    live.dedup();
    live.into_iter().filter(|&n| usage(pool, n) < th).collect()
}

/// More than two standard deviations from the mean, in integers: (n x - S)^2 > 4 (n Q - S^2).
/// Three is the fewest scores it computes for. When `x` is one of `xs`, six is the fewest it can be
/// true among: of n scores none is more than sqrt(n - 1) deviations from their mean, which is two at
/// n = 5. For an `x` that is not one of them this does not hold: 1000 against 0, 1, 2 is an outlier.
pub fn outlier(xs: &[i64], x: i64) -> bool {
    let n = xs.len() as i64;
    let s: i64 = xs.iter().sum();
    let q: i64 = xs.iter().map(|v| v * v).sum();
    let spread = n * q - s * s;
    xs.len() >= 3 && spread > 0 && (n * x - s).pow(2) > 4 * spread
}

#[cfg(test)]
mod tests {
    use super::*;

    fn prim(eco: u32, name: u32, deps: Vec<u32>, tags: Vec<u32>, score: Option<i64>, deprecated: bool) -> Prim {
        Prim { eco, name, deps, tags, score, deprecated }
    }

    #[test]
    fn the_case_of_the_lean_runner() {
        let pool = vec![
            prim(1, 1, vec![2, 3], vec![1], Some(100), false),
            prim(1, 2, vec![2, 3, 3], vec![1], Some(400), false),
            prim(1, 5, vec![2, 3], vec![], Some(200), false),
            prim(2, 3, vec![2, 3], vec![1], None, false),
        ];
        assert_eq!(patterns(2, &pool), vec![(2, 3)]);
        assert_eq!(freq(&pool, 2, 3), 4);
        assert!(merge(2, &pool).is_empty());
        assert_eq!(deprecation(1, &pool), vec![1, 5]);
        assert!(!outlier(&[100, 400, 200], 400));
    }

    /// Of n scores none is more than sqrt(n - 1) deviations from their mean: exactly two at n = 5.
    #[test]
    fn five_scores_hold_no_outlier() {
        let xs = [3, 3, 3, 3, 900];
        assert!(xs.iter().all(|&x| !outlier(&xs, x)));
    }

    #[test]
    fn six_scores_can_hold_an_outlier() {
        let xs = [3, 3, 3, 3, 3, 900];
        assert_eq!(xs.map(|x| outlier(&xs, x)), [false, false, false, false, false, true]);
    }

    #[test]
    fn the_rules_hold_on_many_pools() {
        for seed in 0..6000u64 {
            let x = seed.wrapping_mul(2862933555777941757).wrapping_add(3037000493);
            let pool: Vec<Prim> = (0..(x % 12))
                .map(|k| {
                    let y = (x >> (k % 40)).wrapping_add(k * 2654435761);
                    let score = match y % 5 {
                        0 => None,
                        4 => Some([5, 600, 900][(y / 5 % 3) as usize]),
                        _ => Some(290 + (y / 7 % 21) as i64),
                    };
                    prim((y % 3) as u32, (y / 3 % 6) as u32 + 1, (0..y / 11 % 5).map(|j| ((y / 13 + j * 7) % 4) as u32 + 1).collect(),
                        (0..y / 17 % 3).map(|j| ((y / 19 + j) % 2) as u32 + 1).collect(), score, y % 7 == 0)
                })
                .collect();
            let th = (seed % 3 + 1) as usize;
            let ps = patterns(th, &pool);
            for a in 0..7 {
                for b in 0..7 {
                    // observer_pattern_exact, observer_frequency_counts
                    let used = |n: u32| pool.iter().any(|p| p.deps.contains(&n));
                    assert_eq!(ps.contains(&(a, b)), a < b && used(a) && used(b) && freq(&pool, a, b) >= th);
                    // observer_merge_exact
                    let shares = pool.iter().any(|p| p.name == a && pool.iter().any(|q| q.name == b && p.tags.iter().any(|t| q.tags.contains(t))));
                    assert_eq!(merge(th, &pool).contains(&(a, b)), ps.contains(&(a, b)) && freq(&pool, a, b) > 2 * th && shares);
                }
            }
            // observer_patterns_ranked
            assert!(ps.windows(2).all(|w| freq(&pool, w[0].0, w[0].1) >= freq(&pool, w[1].0, w[1].1)));
            // observer_deprecation_exact
            let dth = (seed % 3) as usize;
            for n in 0..8 {
                assert_eq!(deprecation(dth, &pool).contains(&n), pool.iter().any(|p| p.name == n && !p.deprecated) && usage(&pool, n) < dth);
            }
            // observer_outlier_shift and observer_no_outlier_when_equal
            let xs: Vec<i64> = pool.iter().filter_map(|p| p.score).collect();
            // the integer test is the usual one, two standard deviations, away from the edge
            if xs.len() >= 3 {
                let n = xs.len() as f64;
                let mean = xs.iter().sum::<i64>() as f64 / n;
                let sd = (xs.iter().map(|&v| (v as f64 - mean).powi(2)).sum::<f64>() / n).sqrt();
                for &v in &xs {
                    if sd > 0.0 {
                        let z = (v as f64 - mean).abs() / sd;
                        if !(1.999..=2.001).contains(&z) {
                            assert_eq!(outlier(&xs, v), z > 2.0);
                        }
                    }
                }
            }
            for &v in &xs {
                let shifted: Vec<i64> = xs.iter().map(|w| w + 37).collect();
                assert_eq!(outlier(&shifted, v + 37), outlier(&xs, v));
                assert!(!outlier(&vec![v; xs.len()], v + 1000));
            }
        }
    }
}
