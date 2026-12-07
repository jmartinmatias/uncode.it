//! genesis: a subsystem names exactly the known primitives among its words, each once, in order; it
//! is a gap exactly when it names none; the covered subsystems and the gaps are all of them; a
//! spawned factory starts with the primitives of the gaps (each gap's first word that is not a
//! common word), each once, or "domain-core" when there is none; a spec with no subsystem, or a
//! spawn past the limit, is refused (specs/level-7/genesis/SPEC.md). Proofs: the `genesis` section
//! of `proofs/lean/Uncode/Level7.lean`. This is the model they are about: words are numbers, and 0 to
//! 3 are the common words.

pub const DEFAULT: u32 = 999;

#[derive(Clone, Debug, PartialEq)]
pub struct Sub {
    pub words: Vec<u32>,
    pub mapped: Vec<u32>,
    pub gap: bool,
}

fn dedup(xs: impl Iterator<Item = u32>) -> Vec<u32> {
    let mut out = Vec::new();
    for x in xs {
        if !out.contains(&x) {
            out.push(x);
        }
    }
    out
}

pub fn analyze(known: &[u32], spec: &[Vec<u32>]) -> Vec<Sub> {
    spec.iter()
        .filter(|ws| !ws.is_empty())
        .map(|ws| {
            let mapped = dedup(ws.iter().copied().filter(|w| known.contains(w)));
            Sub { words: ws.clone(), gap: mapped.is_empty(), mapped }
        })
        .collect()
}

pub fn is_common(w: u32) -> bool {
    w <= 3
}

pub fn initial(subs: &[Sub]) -> Vec<u32> {
    let ps = dedup(subs.iter().filter(|s| s.gap).filter_map(|s| s.words.iter().copied().find(|&w| !is_common(w))));
    if ps.is_empty() {
        vec![DEFAULT]
    } else {
        ps
    }
}

/// The subsystems that name a known primitive, and those that name none: together, all of them.
pub fn covered(subs: &[Sub]) -> usize {
    subs.iter().filter(|s| !s.gap).count()
}

pub fn gaps(subs: &[Sub]) -> usize {
    subs.iter().filter(|s| s.gap).count()
}

/// What the status adds up over everything spawned: the subsystems and the gaps.
pub fn total_subs(spawned: &[Vec<Sub>]) -> usize {
    spawned.iter().map(|a| a.len()).sum()
}

pub fn total_gaps(spawned: &[Vec<Sub>]) -> usize {
    spawned.iter().map(|a| gaps(a)).sum()
}

/// Spawn: false (and nothing changes) when the spec has no subsystem or the limit is reached.
pub fn spawn(known: &[u32], max: usize, spawned: &mut Vec<Vec<Sub>>, spec: &[Vec<u32>]) -> bool {
    let a = analyze(known, spec);
    if a.is_empty() || spawned.len() >= max {
        return false;
    }
    spawned.push(a);
    true
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_case_of_the_lean_runner() {
        let a = analyze(&[4, 5], &[vec![4, 0, 4, 6], vec![0, 3], vec![7]]);
        assert_eq!(a.iter().map(|s| s.mapped.clone()).collect::<Vec<_>>(), vec![vec![4], vec![], vec![]]);
        assert_eq!(initial(&a), vec![7]);
        let mut sp = Vec::new();
        assert!(spawn(&[4, 5], 2, &mut sp, &[vec![4, 6, 5], vec![1, 0, 2]]));
        assert_eq!(initial(&sp[0]), vec![DEFAULT]);
        assert!(!spawn(&[4, 5], 2, &mut sp, &[]));
        assert!(spawn(&[4, 5], 2, &mut sp, &[vec![6, 7]]));
        assert!(!spawn(&[4, 5], 2, &mut sp, &[vec![8]]));
        // the status: 2 spawned, 3 subsystems, 2 of them gaps (`1 0 2` and `6 7`)
        assert_eq!((sp.len(), total_subs(&sp), total_gaps(&sp)), (2, 3, 2));
        assert_eq!((covered(&a), gaps(&a)), (1, 2));
    }

    #[test]
    fn the_rules_hold_on_many_specs() {
        for seed in 0..20000u32 {
            let x = seed.wrapping_mul(2654435761);
            let known: Vec<u32> = (0..x % 5).map(|j| 4 + (x / 7 + j * 3) % 12).collect();
            let spec: Vec<Vec<u32>> = (0..x / 5 % 5).map(|s| (0..(x / 25 + s) % 4).map(|j| (x / 3 + s * 7 + j * 5) % 16).collect()).collect();
            let a = analyze(&known, &spec);
            // genesis_coverage
            assert_eq!(a.iter().map(|s| s.words.clone()).collect::<Vec<_>>(), spec.iter().filter(|w| !w.is_empty()).cloned().collect::<Vec<_>>());
            assert_eq!(covered(&a) + gaps(&a), a.len());
            assert_eq!(gaps(&a), a.iter().filter(|s| s.mapped.is_empty()).count());
            // genesis_full_coverage_iff
            assert_eq!(covered(&a) == a.len(), gaps(&a) == 0);
            for s in &a {
                // genesis_mapped_exact and genesis_gap_iff
                for p in 0..16 {
                    assert_eq!(s.mapped.contains(&p), s.words.contains(&p) && known.contains(&p));
                }
                assert_eq!(dedup(s.mapped.iter().copied()), s.mapped);
                assert_eq!(s.gap, s.words.iter().all(|w| !known.contains(w)));
            }
            // genesis_initial
            let init = initial(&a);
            assert!(!init.is_empty());
            assert_eq!(dedup(init.iter().copied()), init);
            if init != vec![DEFAULT] {
                assert!(init.iter().all(|&p| !is_common(p) && a.iter().any(|s| s.gap && s.words.contains(&p))));
            } else {
                assert!(a.iter().filter(|s| s.gap).all(|s| s.words.iter().all(|&w| is_common(w))));
            }
            // genesis_spawn and genesis_status
            let max = [1, 2, 3][(seed % 3) as usize];
            let mut sp: Vec<Vec<Sub>> = Vec::new();
            for k in 0..4 {
                let before = sp.clone();
                let ok = spawn(&known, max, &mut sp, if k % 2 == 0 { &spec } else { &[] });
                if ok {
                    assert_eq!(sp.len(), before.len() + 1);
                    assert_eq!(total_subs(&sp), total_subs(&before) + a.len());
                    assert_eq!(total_gaps(&sp), total_gaps(&before) + gaps(&a));
                } else {
                    assert_eq!(sp, before);
                }
                assert!(sp.len() <= max);
            }
        }
    }
}
