//! discoverer: a gap is a pattern of the observer (two different primitives that at least the
//! threshold of primitives compose from) that no primitive composes from alone and whose joined
//! name is free, most frequent first; the suggested level is one above the highest primitive of
//! either name; a gap gets one proposal, a draft; a council's verdict makes a draft accepted or
//! rejected, and that is final (specs/level-8/discoverer/SPEC.md). Proofs: the `discoverer`
//! section of `proofs/lean/Uncode/Level8.lean`. This is the model they are about: names are
//! numbers, and the joined name of a pair is a function given from outside.

#[derive(Clone, Debug, PartialEq)]
pub struct Prim {
    pub name: u32,
    pub level: u32,
    pub deps: Vec<u32>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Status {
    Draft,
    Accepted,
    Rejected,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Proposal {
    pub pair: (u32, u32),
    pub status: Status,
}

pub fn freq(pool: &[Prim], a: u32, b: u32) -> usize {
    pool.iter().filter(|p| p.deps.contains(&a) && p.deps.contains(&b)).count()
}

pub fn covered(pool: &[Prim], a: u32, b: u32) -> bool {
    pool.iter().any(|p| p.deps.contains(&a) && p.deps.contains(&b) && p.deps.iter().all(|&d| d == a || d == b))
}

pub fn taken(pool: &[Prim], n: u32) -> bool {
    pool.iter().any(|p| p.name == n)
}

/// The gaps, most frequent first, ties in the order of the names.
pub fn gaps(th: usize, join: fn(u32, u32) -> u32, pool: &[Prim]) -> Vec<(u32, u32)> {
    let mut names: Vec<u32> = pool.iter().flat_map(|p| p.deps.iter().copied()).collect();
    names.sort();
    names.dedup();
    let mut out = Vec::new();
    for (i, &a) in names.iter().enumerate() {
        for &b in &names[i + 1..] {
            if freq(pool, a, b) >= th && !covered(pool, a, b) && !taken(pool, join(a, b)) {
                out.push((a, b));
            }
        }
    }
    out.sort_by_key(|&(a, b)| std::cmp::Reverse(freq(pool, a, b))); // stable
    out
}

pub fn level(pool: &[Prim], a: u32, b: u32) -> u32 {
    pool.iter().filter(|p| p.name == a || p.name == b).map(|p| p.level).max().unwrap_or(0) + 1
}

/// A draft for each gap that has no proposal yet, after the proposals there are.
pub fn propose(gaps: &[(u32, u32)], ps: &[Proposal]) -> Vec<Proposal> {
    let mut out = ps.to_vec();
    for &g in gaps {
        if !out.iter().any(|p| p.pair == g) {
            out.push(Proposal { pair: g, status: Status::Draft });
        }
    }
    out
}

/// A draft becomes accepted or rejected; anything else, or no such proposal, changes nothing.
pub fn submit(i: usize, ok: bool, ps: &[Proposal]) -> Vec<Proposal> {
    let mut out = ps.to_vec();
    if let Some(p) = out.get_mut(i) {
        if p.status == Status::Draft {
            p.status = if ok { Status::Accepted } else { Status::Rejected };
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn join(a: u32, b: u32) -> u32 {
        100 * a + b
    }

    fn prim(name: u32, level: u32, deps: Vec<u32>) -> Prim {
        Prim { name, level, deps }
    }

    #[test]
    fn the_case_of_the_lean_runner() {
        let pool = vec![prim(7, 1, vec![1, 2, 3]), prim(8, 1, vec![1, 2, 4]), prim(1, 3, vec![]), prim(2, 5, vec![]), prim(9, 2, vec![3, 4, 3])];
        assert_eq!(gaps(2, join, &pool), vec![(1, 2)]);
        assert_eq!(gaps(1, join, &pool), vec![(1, 2), (1, 3), (1, 4), (2, 3), (2, 4)]); // 3,4 is covered
        assert_eq!(level(&pool, 1, 2), 6);
        assert_eq!(level(&pool, 3, 4), 1);
        let mut with_name = pool.clone();
        with_name.push(prim(102, 0, vec![]));
        assert!(gaps(2, join, &with_name).is_empty());
    }

    #[test]
    fn the_rules_hold_on_many_pools() {
        for seed in 0..6000u64 {
            let x = seed.wrapping_mul(2862933555777941757).wrapping_add(3037000493);
            let pool: Vec<Prim> = (0..(x % 11))
                .map(|k| {
                    let y = (x >> (k % 40)).wrapping_add(k * 2654435761);
                    let name = if y % 9 == 0 { join((y / 3 % 3) as u32 + 1, (y / 5 % 3) as u32 + 3) } else { (y / 3 % 7) as u32 + 1 };
                    prim(name, (y / 23 % 6) as u32, (0..y / 11 % 5).map(|j| ((y / 13 + j * 7) % 5) as u32 + 1).collect())
                })
                .collect();
            let th = (seed % 3 + 1) as usize;
            let gs = gaps(th, join, &pool);
            for a in 0..7 {
                for b in 0..7 {
                    // discoverer_gap_exact, discoverer_covered_is_no_gap, discoverer_taken_name_is_no_gap
                    let used = |n: u32| pool.iter().any(|p| p.deps.contains(&n));
                    let exact = a < b && used(a) && used(b) && freq(&pool, a, b) >= th && !covered(&pool, a, b) && !taken(&pool, join(a, b));
                    assert_eq!(gs.contains(&(a, b)), exact);
                    // discoverer_level_is_above, discoverer_level_of_unknown
                    let l = level(&pool, a, b);
                    assert!(pool.iter().filter(|p| p.name == a || p.name == b).all(|p| p.level < l));
                    if !pool.iter().any(|p| p.name == a || p.name == b) {
                        assert_eq!(l, 1);
                    }
                }
            }
            // discoverer_gaps_ranked
            assert!(gs.windows(2).all(|w| freq(&pool, w[0].0, w[0].1) >= freq(&pool, w[1].0, w[1].1)));

            // proposals: some there already, one of them decided
            let before = submit(0, seed % 2 == 0, &propose(&gaps(3, join, &pool), &[]));
            let after = propose(&gs, &before);
            // discoverer_propose_adds_drafts
            assert_eq!(&after[..before.len()], &before[..]);
            assert!(after[before.len()..].iter().all(|p| p.status == Status::Draft && gs.contains(&p.pair)));
            // discoverer_every_gap_proposed, discoverer_one_proposal_per_gap
            for g in &gs {
                assert_eq!(after.iter().filter(|p| p.pair == *g).count(), 1);
            }
            assert_eq!(propose(&gs, &after), after);
            // the submits
            let i = (seed / 3 % 4) as usize;
            let ok = seed % 5 < 3;
            let done = submit(i, ok, &after);
            // discoverer_submit_keeps_pairs, discoverer_submit_touches_one
            assert_eq!(done.len(), after.len());
            for (j, (p, q)) in after.iter().zip(&done).enumerate() {
                assert_eq!(p.pair, q.pair);
                if j != i {
                    assert_eq!(p, q);
                } else if p.status == Status::Draft {
                    // discoverer_submit_decides
                    assert_eq!(q.status, if ok { Status::Accepted } else { Status::Rejected });
                } else {
                    // discoverer_decided_is_final
                    assert_eq!(p, q);
                }
            }
            assert_eq!(submit(i, !ok, &done), done);
            // discoverer_status_adds_up
            let count = |s: Status| done.iter().filter(|p| p.status == s).count();
            assert_eq!(count(Status::Draft) + count(Status::Accepted) + count(Status::Rejected), done.len());
        }
    }
}
