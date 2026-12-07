//! synthesizer: for two domains, each primitive of the first in turn takes the best scoring
//! primitive of the second that is still free, when that score reaches the threshold and is above
//! zero; a primitive left without a partner is a gap; a mapped pair gives a fusion or a bridge by
//! its score and a gap a transposition; of those novel enough the most novel are kept, up to a cap
//! (specs/level-9/synthesizer/SPEC.md). Proofs: the `synthesizer` section of
//! `proofs/lean/Uncode/Level9.lean`. This is the model they are about: names, properties and
//! relationship types are numbers, and scores are whole thousandths.

#[derive(Clone, Debug, PartialEq)]
pub struct Prim {
    pub name: u32,
    pub props: Vec<u32>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Rel {
    pub src: u32,
    pub tgt: u32,
    pub kind: u32,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Dom {
    pub id: u32,
    pub prims: Vec<Prim>,
    pub rels: Vec<Rel>,
}

/// A mapped pair: a primitive of the first domain, one of the second, and their score.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Pair {
    pub a: u32,
    pub b: u32,
    pub sim: u64,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Kind {
    Fusion,
    Bridge,
    Transpose,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Abs {
    pub kind: Kind,
    pub src: u32,
    pub tgt: u32,
    pub a: u32,
    pub b: Option<u32>,
    pub novelty: u64,
    pub utility: u64,
    pub feasibility: u64,
}

pub fn shared(a: &[u32], b: &[u32]) -> u64 {
    a.iter().filter(|x| b.contains(x)).count() as u64
}

pub fn union(a: &[u32], b: &[u32]) -> u64 {
    (a.len() + b.iter().filter(|x| !a.contains(x)).count()) as u64
}

fn out_of(rels: &[Rel], p: u32, k: u32) -> u64 {
    rels.iter().filter(|r| r.src == p && r.kind == k).count() as u64
}

fn into(rels: &[Rel], p: u32, k: u32) -> u64 {
    rels.iter().filter(|r| r.tgt == p && r.kind == k).count() as u64
}

fn kinds(ra: &[Rel], rb: &[Rel]) -> Vec<u32> {
    let mut ks: Vec<u32> = Vec::new();
    for r in ra.iter().chain(rb) {
        if !ks.contains(&r.kind) {
            ks.push(r.kind);
        }
    }
    ks
}

/// The connections two primitives have in common, and those either has.
pub fn conn(ra: &[Rel], rb: &[Rel], pa: u32, pb: u32) -> (u64, u64) {
    kinds(ra, rb).iter().fold((0, 0), |(lo, hi), &k| {
        let (oa, ob, ia, ib) = (out_of(ra, pa, k), out_of(rb, pb, k), into(ra, pa, k), into(rb, pb, k));
        (lo + oa.min(ob) + ia.min(ib), hi + oa.max(ob) + ia.max(ib))
    })
}

/// Six tenths of `s / u` plus four tenths of `m / big_m`, in thousandths, a half going up.
pub fn score(s: u64, u: u64, m: u64, big_m: u64) -> u64 {
    let (u1, m1) = (u.max(1), big_m.max(1));
    (2000 * (6 * s * m1 + 4 * m * u1) + 10 * u1 * m1) / (2 * 10 * u1 * m1)
}

pub fn sim(a: &Dom, b: &Dom, pa: &Prim, pb: &Prim) -> u64 {
    let (m, big_m) = conn(&a.rels, &b.rels, pa.name, pb.name);
    score(shared(&pa.props, &pb.props), union(&pa.props, &pb.props), m, big_m)
}

/// The first of those with the highest score, when that score is at least `th` and above zero.
pub fn pick<'a>(score_of: impl Fn(&Prim) -> u64, th: u64, free: &[&'a Prim]) -> Option<&'a Prim> {
    let mut best: Option<(&Prim, u64)> = None;
    for &b in free {
        let k = score_of(b);
        if k >= th && k > 0 && best.is_none_or(|(_, top)| k > top) {
            best = Some((b, k));
        }
    }
    best.map(|(b, _)| b)
}

/// The mapping: each primitive of the first list in turn takes the best of the second still free.
pub fn map(sim_of: impl Fn(&Prim, &Prim) -> u64, th: u64, first: &[Prim], second: &[Prim]) -> Vec<Pair> {
    let mut free: Vec<&Prim> = second.iter().collect();
    let mut out = Vec::new();
    for a in first {
        if let Some(b) = pick(|x| sim_of(a, x), th, &free) {
            out.push(Pair { a: a.name, b: b.name, sim: sim_of(a, b) });
            free.retain(|x| x.name != b.name);
        }
    }
    out
}

pub fn iso(th: u64, a: &Dom, b: &Dom) -> Vec<Pair> {
    map(|x, y| sim(a, b, x, y), th, &a.prims, &b.prims)
}

pub fn gaps_a(m: &[Pair], prims: &[Prim]) -> Vec<u32> {
    prims.iter().map(|p| p.name).filter(|n| !m.iter().any(|q| q.a == *n)).collect()
}

pub fn gaps_b(m: &[Pair], prims: &[Prim]) -> Vec<u32> {
    prims.iter().map(|p| p.name).filter(|n| !m.iter().any(|q| q.b == *n)).collect()
}

fn img(m: &[Pair], n: u32) -> Option<u32> {
    m.iter().find(|q| q.a == n).map(|q| q.b)
}

fn pre(m: &[Pair], n: u32) -> Option<u32> {
    m.iter().find(|q| q.b == n).map(|q| q.a)
}

pub fn carried(m: &[Pair], rb: &[Rel], r: &Rel) -> bool {
    matches!((img(m, r.src), img(m, r.tgt)), (Some(x), Some(y)) if rb.contains(&Rel { src: x, tgt: y, kind: r.kind }))
}

pub fn back(m: &[Pair], ra: &[Rel], r: &Rel) -> bool {
    matches!((pre(m, r.src), pre(m, r.tgt)), (Some(x), Some(y)) if ra.contains(&Rel { src: x, tgt: y, kind: r.kind }))
}

pub fn preserved(m: &[Pair], a: &Dom, b: &Dom) -> usize {
    a.rels.iter().filter(|r| carried(m, &b.rels, r)).count()
}

/// No gap on either side, and every relationship of each domain is one of the other.
pub fn exact(m: &[Pair], a: &Dom, b: &Dom) -> bool {
    gaps_a(m, &a.prims).is_empty()
        && gaps_b(m, &b.prims).is_empty()
        && a.rels.iter().all(|r| carried(m, &b.rels, r))
        && b.rels.iter().all(|r| back(m, &a.rels, r))
}

pub fn confidence(m: &[Pair]) -> u64 {
    if m.is_empty() {
        return 0;
    }
    let n = m.len() as u64;
    (2 * m.iter().map(|q| q.sim).sum::<u64>() + n) / (2 * n)
}

/// A fusion from a score of 500, a bridge above 200, else nothing.
pub fn of_pair(da: u32, db: u32, p: &Pair) -> Vec<Abs> {
    let k = p.sim;
    if k >= 500 {
        vec![Abs { kind: Kind::Fusion, src: da, tgt: db, a: p.a, b: Some(p.b), novelty: 1000 - k / 2, utility: k, feasibility: (k + 1001) / 2 }]
    } else if k > 200 {
        vec![Abs { kind: Kind::Bridge, src: da, tgt: db, a: p.a, b: Some(p.b), novelty: 1200 - k, utility: 500 + (3 * k + 5) / 10, feasibility: k + 300 }]
    } else {
        vec![]
    }
}

pub fn of_gap(src: u32, tgt: u32, n: u32) -> Abs {
    Abs { kind: Kind::Transpose, src, tgt, a: n, b: None, novelty: 800, utility: 600, feasibility: 500 }
}

/// Every candidate: what the mapped pairs give, then what the gaps give, the domains two by two.
pub fn cands(th: u64, doms: &[Dom]) -> Vec<Abs> {
    let mut from_pairs = Vec::new();
    let mut from_gaps = Vec::new();
    for (i, a) in doms.iter().enumerate() {
        for b in &doms[i + 1..] {
            let m = iso(th, a, b);
            from_pairs.extend(m.iter().flat_map(|p| of_pair(a.id, b.id, p)));
            from_gaps.extend(gaps_a(&m, &a.prims).into_iter().map(|n| of_gap(a.id, b.id, n)));
            from_gaps.extend(gaps_b(&m, &b.prims).into_iter().map(|n| of_gap(b.id, a.id, n)));
        }
    }
    from_pairs.extend(from_gaps);
    from_pairs
}

/// Those of novelty at least `nv`, most novel first, equals in their order, no more than `cap`.
pub fn keep(nv: u64, cap: usize, cands: &[Abs]) -> Vec<Abs> {
    let mut out: Vec<Abs> = cands.iter().filter(|x| x.novelty >= nv).copied().collect();
    out.sort_by_key(|x| std::cmp::Reverse(x.novelty)); // stable
    out.truncate(cap);
    out
}

/// The newest `cap` of the snapshots there were and the new one.
pub fn retain<T: Clone>(cap: usize, xs: &[T], x: T) -> Vec<T> {
    let mut all = xs.to_vec();
    all.push(x);
    let from = all.len().saturating_sub(cap);
    all.split_off(from)
}

/// One of the same id is replaced where it stands, else the domain goes last.
pub fn add(doms: &[Dom], d: Dom) -> Vec<Dom> {
    if doms.iter().any(|x| x.id == d.id) {
        doms.iter().map(|x| if x.id == d.id { d.clone() } else { x.clone() }).collect()
    } else {
        let mut out = doms.to_vec();
        out.push(d);
        out
    }
}

pub fn remove(doms: &[Dom], id: u32) -> Vec<Dom> {
    doms.iter().filter(|x| x.id != id).cloned().collect()
}

/// Whether a domain is taken: no two primitives of one name, and every relationship between two of
/// its primitives.
pub fn valid(d: &Dom) -> bool {
    let has = |n: u32| d.prims.iter().any(|p| p.name == n);
    let once = d.prims.iter().enumerate().all(|(i, p)| !d.prims[..i].iter().any(|q| q.name == p.name));
    once && d.rels.iter().all(|r| has(r.src) && has(r.tgt))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn prim(name: u32, props: &[u32]) -> Prim {
        Prim { name, props: props.to_vec() }
    }

    fn rel(src: u32, tgt: u32, kind: u32) -> Rel {
        Rel { src, tgt, kind }
    }

    #[test]
    fn the_worked_example() {
        // music and cooking of the tests in each language, names as numbers
        let music = Dom { id: 1, prims: vec![prim(1, &[1, 2, 3]), prim(2, &[4, 5, 3]), prim(3, &[1, 6, 7])], rels: vec![rel(1, 2, 1), rel(3, 1, 2)] };
        let cooking = Dom { id: 2, prims: vec![prim(11, &[2, 1, 8]), prim(12, &[5, 4, 9]), prim(13, &[1, 6, 10])], rels: vec![rel(11, 12, 1), rel(13, 11, 2)] };
        let m = iso(300, &music, &cooking);
        assert_eq!(m, vec![Pair { a: 1, b: 11, sim: 700 }, Pair { a: 2, b: 12, sim: 700 }, Pair { a: 3, b: 13, sim: 700 }]);
        assert!(exact(&m, &music, &cooking));
        assert_eq!((confidence(&m), preserved(&m, &music, &cooking)), (700, 2));
        let kept = keep(200, 20, &cands(300, &[music.clone(), cooking.clone()]));
        assert_eq!(kept.len(), 3);
        assert!(kept.iter().all(|q| (q.kind, q.novelty, q.utility, q.feasibility) == (Kind::Fusion, 650, 700, 850)));
        // one relationship turned round: every primitive still mapped, one relationship carried, not exact
        let turned = Dom { rels: vec![rel(12, 11, 1), rel(13, 11, 2)], ..cooking };
        let m2 = iso(300, &music, &turned);
        assert_eq!((m2.len(), preserved(&m2, &music, &turned), exact(&m2, &music, &turned)), (3, 1, false));
        // a fusion, a bridge and a gap
        let left = Dom { id: 3, prims: vec![prim(1, &[1, 2]), prim(2, &[3, 4]), prim(3, &[9])], rels: vec![] };
        let right = Dom { id: 4, prims: vec![prim(4, &[1, 2]), prim(5, &[3, 4, 5])], rels: vec![] };
        let all = keep(200, 20, &cands(300, &[left, right]));
        assert_eq!(all.iter().map(|q| (q.kind, q.novelty)).collect::<Vec<_>>(), vec![(Kind::Bridge, 800), (Kind::Transpose, 800), (Kind::Fusion, 700)]);
    }

    #[test]
    fn a_domain_is_taken_or_not() {
        let d = Dom { id: 1, prims: vec![prim(1, &[1]), prim(2, &[])], rels: vec![rel(1, 2, 1), rel(2, 2, 1)] };
        assert!(valid(&d) && valid(&Dom { id: 2, prims: vec![], rels: vec![] }));
        // two primitives of one name; an end that is no primitive, on either side
        assert!(!valid(&Dom { prims: vec![prim(1, &[1]), prim(2, &[]), prim(1, &[3])], ..d.clone() }));
        assert!(!valid(&Dom { rels: vec![rel(1, 9, 1)], ..d.clone() }));
        assert!(!valid(&Dom { rels: vec![rel(9, 1, 1)], ..d.clone() }));
        assert!(!valid(&Dom { id: 3, prims: vec![], rels: vec![rel(1, 1, 1)] }));
        // every domain the many-domains test builds is one the synthesizer takes
        assert!((0..500).all(|seed| some_doms(seed).iter().all(valid)));
    }

    fn some_doms(seed: u64) -> Vec<Dom> {
        let mut x = seed.wrapping_mul(2862933555777941757).wrapping_add(3037000493);
        let mut nxt = |n: u64| {
            x = x.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            (x >> 33) % n
        };
        (0..2 + nxt(2))
            .map(|d| {
                let n = nxt(5);
                let prims: Vec<Prim> = (0..n)
                    .map(|k| {
                        let mut props: Vec<u32> = Vec::new();
                        for _ in 0..nxt(4) {
                            let p = nxt(4) as u32;
                            if !props.contains(&p) {
                                props.push(p);
                            }
                        }
                        prim(k as u32 + 1, &props)
                    })
                    .collect();
                let mut rels: Vec<Rel> = Vec::new();
                if n > 0 {
                    for _ in 0..nxt(5) {
                        let r = rel(nxt(n) as u32 + 1, nxt(n) as u32 + 1, nxt(2) as u32);
                        if !rels.contains(&r) {
                            rels.push(r);
                        }
                    }
                }
                Dom { id: d as u32 + 1, prims, rels }
            })
            .collect()
    }

    #[test]
    fn the_rules_hold_on_many_domains() {
        let mut exacts = 0;
        for seed in 0..4000u64 {
            let doms = some_doms(seed);
            let th = [0, 100, 300, 500][(seed % 4) as usize];
            let (a, b) = (&doms[0], &doms[1]);
            let score_of = |x: &Prim, y: &Prim| sim(a, b, x, y);
            let m = iso(th, a, b);
            // synthesizer_similarity_in_range
            assert!(a.prims.iter().all(|x| b.prims.iter().all(|y| score_of(x, y) <= 1000)));
            // synthesizer_pick_is_best, synthesizer_pick_none
            if let Some(first) = a.prims.first() {
                let free: Vec<&Prim> = b.prims.iter().collect();
                match pick(|y| score_of(first, y), th, &free) {
                    Some(c) => {
                        let k = score_of(first, c);
                        assert!(k >= th && k > 0 && b.prims.iter().all(|y| score_of(first, y) <= k));
                    }
                    None => assert!(b.prims.iter().all(|y| score_of(first, y) < th || score_of(first, y) == 0)),
                }
            }
            // synthesizer_mapping_within
            for p in &m {
                let x = a.prims.iter().find(|x| x.name == p.a).unwrap();
                let y = b.prims.iter().find(|y| y.name == p.b).unwrap();
                assert!(p.sim == score_of(x, y) && p.sim >= th && p.sim > 0);
            }
            // synthesizer_mapping_one_to_one_left, synthesizer_mapping_one_to_one_right
            for (i, p) in m.iter().enumerate() {
                assert!(m[i + 1..].iter().all(|q| q.a != p.a && q.b != p.b));
            }
            // synthesizer_gap_exact, synthesizer_gap_exact_right, synthesizer_mapped_or_gap
            let (ga, gb) = (gaps_a(&m, &a.prims), gaps_b(&m, &b.prims));
            for x in &a.prims {
                assert!(ga.contains(&x.name) != m.iter().any(|q| q.a == x.name));
            }
            for y in &b.prims {
                assert!(gb.contains(&y.name) != m.iter().any(|q| q.b == y.name));
            }
            // synthesizer_leftovers_cannot_pair
            for x in a.prims.iter().filter(|x| ga.contains(&x.name)) {
                for y in b.prims.iter().filter(|y| gb.contains(&y.name)) {
                    assert!(score_of(x, y) < th || score_of(x, y) == 0);
                }
            }
            // synthesizer_carried_exact, synthesizer_exact_is_isomorphism
            for r in a.rels.iter().filter(|r| carried(&m, &b.rels, r)) {
                let (x, y) = (img(&m, r.src).unwrap(), img(&m, r.tgt).unwrap());
                assert!(b.rels.contains(&rel(x, y, r.kind)));
            }
            if exact(&m, a, b) && !m.is_empty() {
                exacts += 1;
                assert!(ga.is_empty() && gb.is_empty() && m.len() == a.prims.len() && m.len() == b.prims.len());
                assert!(a.rels.iter().all(|r| b.rels.contains(&rel(img(&m, r.src).unwrap(), img(&m, r.tgt).unwrap(), r.kind))));
                assert!(b.rels.iter().all(|r| a.rels.contains(&rel(pre(&m, r.src).unwrap(), pre(&m, r.tgt).unwrap(), r.kind))));
            }
            // synthesizer_kind_by_score, synthesizer_scores_in_range
            for p in &m {
                let made = of_pair(a.id, b.id, p);
                match p.sim {
                    k if k >= 500 => assert!(made.len() == 1 && made[0].kind == Kind::Fusion),
                    k if k > 200 => assert!(made.len() == 1 && made[0].kind == Kind::Bridge),
                    _ => assert!(made.is_empty()),
                }
                assert!(made.iter().all(|q| (500..=1000).contains(&q.novelty) && q.utility <= 1000 && q.feasibility <= 1000));
            }
            // the abstractions kept
            let all = cands(th, &doms);
            let nv = [200, 700, 800, 801][(seed / 4 % 4) as usize];
            let cap = [1, 2, 5, 50][(seed / 16 % 4) as usize];
            let kept = keep(nv, cap, &all);
            // synthesizer_abstractions_ranked, synthesizer_abstractions_capped
            assert!(kept.windows(2).all(|w| w[0].novelty >= w[1].novelty) && kept.len() <= cap);
            // synthesizer_kept_is_novel_candidate
            assert!(kept.iter().all(|q| all.contains(q) && q.novelty >= nv));
            // synthesizer_most_novel_kept, synthesizer_all_kept_when_room
            for q in all.iter().filter(|q| q.novelty >= nv) {
                if !kept.contains(q) {
                    assert!(kept.iter().all(|y| q.novelty <= y.novelty));
                }
                if all.len() <= cap {
                    assert!(kept.contains(q));
                }
            }
            // synthesizer_snapshots_bounded, synthesizer_snapshots_are_newest, synthesizer_newest_snapshot_kept
            let before: Vec<u64> = (0..seed % 7).collect();
            let snaps = retain(cap, &before, 99);
            let mut whole = before.clone();
            whole.push(99);
            assert!(snaps.len() <= cap && whole.ends_with(&snaps) && snaps.last() == Some(&99));
            // synthesizer_add_keeps_order, synthesizer_add_ids_unique, synthesizer_add_overwrites, synthesizer_add_keeps_others
            let new = Dom { id: (seed % 4) as u32 + 1, prims: vec![prim(77, &[])], rels: vec![] };
            let after = add(&doms, new.clone());
            let ids = |ds: &[Dom]| ds.iter().map(|d| d.id).collect::<Vec<_>>();
            if doms.iter().any(|d| d.id == new.id) {
                assert_eq!(ids(&after), ids(&doms));
            } else {
                assert_eq!(after.len(), doms.len() + 1);
            }
            assert!(after.iter().filter(|d| d.id == new.id).all(|d| *d == new) && after.contains(&new));
            assert!(ids(&after).iter().enumerate().all(|(i, id)| !ids(&after)[i + 1..].contains(id)));
            assert!(doms.iter().filter(|d| d.id != new.id).all(|d| after.contains(d)));
            assert!(after.iter().filter(|d| d.id != new.id).all(|d| doms.contains(d)));
            // synthesizer_remove_exact
            let gone = remove(&after, new.id);
            assert!(gone.iter().all(|d| d.id != new.id && after.contains(d)) && gone.len() == after.len() - 1);
        }
        assert!(exacts > 0);
    }
}
