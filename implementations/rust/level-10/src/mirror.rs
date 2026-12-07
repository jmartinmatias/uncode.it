//! mirror: the decisions are numbered as they are traced; a confirmation bias is a key that the
//! outcomes of at least the threshold of decisions have, an anchoring bias a first step that at
//! least the threshold of chains start with, a recency bias evidence that at least two of the last
//! three decisions rely on; the biases come most frequent first, each once; a blind spot is an
//! untested assumption, an alternative never chosen, or a topic of the first half of the decisions
//! that the second half lacks, most severe first, each once; what is found is told of once; the
//! journal keeps the last entries up to its capacity (specs/level-10/mirror/SPEC.md). Proofs: the
//! `mirror` section of `proofs/lean/Uncode/Level10.lean`. This is the model they are about:
//! outcomes, alternatives, steps and evidence are numbers, a confidence is in hundredths, and the
//! key of an outcome is a function given from outside.

#[derive(Clone, Debug, PartialEq)]
pub struct Step {
    pub desc: u32,
    pub evidence: Vec<u32>,
    pub conf: u32,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Dec {
    pub id: usize,
    pub outcome: u32,
    pub alts: Vec<u32>,
    pub chain: Vec<Step>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Kind {
    Confirmation,
    Recency,
    Anchoring,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Bias {
    pub kind: Kind,
    pub key: u32,
    pub ids: Vec<usize>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum SpotKind {
    Assumed,
    Unexplored,
    Neglected,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Spot {
    pub kind: SpotKind,
    pub text: u32,
}

pub fn severity(k: SpotKind) -> u32 {
    match k {
        SpotKind::Assumed => 3,
        SpotKind::Unexplored => 2,
        SpotKind::Neglected => 1,
    }
}

/// Tracing a decision: it comes after the others, under the next number.
pub fn trace(ds: &[Dec], outcome: u32, alts: Vec<u32>, chain: Vec<Step>) -> Vec<Dec> {
    let mut out = ds.to_vec();
    out.push(Dec { id: ds.len() + 1, outcome, alts, chain });
    out
}

/// Each value once, in the order first seen.
pub fn dedup(xs: &[u32]) -> Vec<u32> {
    let mut out = Vec::new();
    for &x in xs {
        if !out.contains(&x) {
            out.push(x);
        }
    }
    out
}

fn groups(kind: Kind, f: &dyn Fn(&Dec) -> Option<u32>, th: usize, ds: &[Dec]) -> Vec<Bias> {
    let values: Vec<u32> = ds.iter().filter_map(f).collect();
    dedup(&values)
        .into_iter()
        .map(|k| Bias { kind, key: k, ids: ds.iter().filter(|d| f(d) == Some(k)).map(|d| d.id).collect() })
        .filter(|b| b.ids.len() >= th)
        .collect()
}

pub fn evidence(d: &Dec) -> Vec<u32> {
    d.chain.iter().flat_map(|s| s.evidence.iter().copied()).collect()
}

/// The evidence at least two of three decisions rely on, each once, in the order first seen.
pub fn shared(a: &Dec, b: &Dec, c: &Dec) -> Vec<u32> {
    let (ea, eb, ec) = (evidence(a), evidence(b), evidence(c));
    let all: Vec<u32> = ea.iter().chain(&eb).chain(&ec).copied().collect();
    let in_two = |e: &u32| (ea.contains(e) as u8) + (eb.contains(e) as u8) + (ec.contains(e) as u8) >= 2;
    dedup(&all.into_iter().filter(in_two).collect::<Vec<_>>())
}

/// The biases the decisions show, none with fewer than `th` decisions, most frequent first; those
/// of the same frequency: confirmation, recency, anchoring, each in the order first seen.
pub fn biases(th: usize, key: fn(u32) -> u32, ds: &[Dec]) -> Vec<Bias> {
    if ds.len() < th {
        return Vec::new();
    }
    let mut found = groups(Kind::Confirmation, &|d| Some(key(d.outcome)), th, ds);
    if let [a, b, c] = &ds[ds.len().saturating_sub(3)..] {
        if !shared(a, b, c).is_empty() {
            found.push(Bias { kind: Kind::Recency, key: 0, ids: vec![a.id, b.id, c.id] });
        }
    }
    found.extend(groups(Kind::Anchoring, &|d| d.chain.first().map(|s| s.desc), th, ds));
    found.sort_by_key(|b| std::cmp::Reverse(b.ids.len())); // stable
    found
}

pub fn topics(ds: &[Dec]) -> Vec<u32> {
    ds.iter().flat_map(|d| d.chain.iter().map(|s| s.desc)).collect()
}

/// The blind spots, most severe first, each once.
pub fn spots(ds: &[Dec]) -> Vec<Spot> {
    let weak: Vec<u32> =
        ds.iter().flat_map(|d| d.chain.iter().filter(|s| s.conf < 30 && s.evidence.is_empty()).map(|s| s.desc)).collect();
    let alts: Vec<u32> =
        ds.iter().flat_map(|d| d.alts.iter().copied()).filter(|a| !ds.iter().any(|d| d.outcome == *a)).collect();
    let neglected: Vec<u32> = if ds.len() < 4 {
        Vec::new()
    } else {
        let (early, late) = ds.split_at(ds.len() / 2);
        let later = topics(late);
        topics(early).into_iter().filter(|t| !later.contains(t)).collect()
    };
    let of = |kind: SpotKind, xs: &[u32]| dedup(xs).into_iter().map(move |text| Spot { kind, text }).collect::<Vec<_>>();
    [of(SpotKind::Assumed, &weak), of(SpotKind::Unexplored, &alts), of(SpotKind::Neglected, &neglected)].concat()
}

/// The number of the last decision that has a step of description `t`.
pub fn last_seen(ds: &[Dec], t: u32) -> Option<usize> {
    ds.iter().rev().find(|d| d.chain.iter().any(|s| s.desc == t)).map(|d| d.id)
}

/// What is told of: what was found and never found before, `ident` saying what makes two the same.
pub fn fresh<A: Clone, B: PartialEq>(ident: impl Fn(&A) -> B, seen: &[B], found: &[A]) -> Vec<A> {
    found.iter().filter(|x| !seen.contains(&ident(x))).cloned().collect()
}

pub fn bias_id(b: &Bias) -> (Kind, u32) {
    (b.kind, b.key)
}

/// Writing a journal entry: it comes last, and only the last `cap` entries are kept.
pub fn write<A: Clone>(cap: usize, j: &[A], e: A) -> Vec<A> {
    let mut out = j.to_vec();
    out.push(e);
    let over = out.len().saturating_sub(cap);
    out.split_off(over)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn key(n: u32) -> u32 {
        n / 10
    }

    fn step(desc: u32, conf: u32, evidence: &[u32]) -> Step {
        Step { desc, evidence: evidence.to_vec(), conf }
    }

    fn pick(seed: u64, k: u64, n: u64) -> u64 {
        let x = (seed + 1).wrapping_mul(6364136223846793005).wrapping_add(k.wrapping_mul(1442695040888963407));
        ((x ^ (x >> 29)).wrapping_mul(0x9E3779B97F4A7C15) >> 33) % n
    }

    fn some_decisions(seed: u64) -> Vec<Dec> {
        let wide = pick(seed, 1, 2) == 0;
        let (keys, steps, ev) = if wide { (4, 6, 6) } else { (2, 3, 3) };
        let mut ds = Vec::new();
        for i in 0..pick(seed, 2, 12) {
            let b = 100 * (i + 1);
            let outcome = |k: u64| (10 * pick(seed, b + k, keys) + pick(seed, b + k + 1, 3)) as u32;
            let alts = (0..pick(seed, b + 3, 4)).map(|j| outcome(10 + 2 * j)).collect();
            let chain = (0..1 + pick(seed, b + 4, 3))
                .map(|j| {
                    let c = b + 30 + 10 * j;
                    let evidence: Vec<u32> = (0..pick(seed, c, 4)).map(|e| pick(seed, c + 1 + e, ev) as u32).collect();
                    step(pick(seed, c + 6, steps) as u32, [0, 10, 29, 30, 31, 80, 100][pick(seed, c + 7, 7) as usize], &evidence)
                })
                .collect();
            ds = trace(&ds, outcome(0), alts, chain);
        }
        ds
    }

    #[test]
    fn the_case_of_the_lean_runner() {
        let mut ds = Vec::new();
        ds = trace(&ds, 10, vec![11, 20], vec![step(1, 80, &[5]), step(2, 10, &[])]);
        ds = trace(&ds, 12, vec![20], vec![step(1, 80, &[6, 7])]);
        ds = trace(&ds, 11, vec![], vec![step(1, 29, &[7, 6, 7])]);
        ds = trace(&ds, 30, vec![10], vec![step(3, 30, &[])]);
        assert_eq!(ds.iter().map(|d| d.id).collect::<Vec<_>>(), vec![1, 2, 3, 4]);
        assert_eq!(
            biases(3, key, &ds),
            vec![
                Bias { kind: Kind::Confirmation, key: 1, ids: vec![1, 2, 3] },
                Bias { kind: Kind::Recency, key: 0, ids: vec![2, 3, 4] },
                Bias { kind: Kind::Anchoring, key: 1, ids: vec![1, 2, 3] },
            ]
        );
        assert_eq!(shared(&ds[1], &ds[2], &ds[3]), vec![6, 7]);
        assert!(biases(5, key, &ds).is_empty());
        assert_eq!(
            spots(&ds),
            vec![
                Spot { kind: SpotKind::Assumed, text: 2 },
                Spot { kind: SpotKind::Unexplored, text: 20 },
                Spot { kind: SpotKind::Neglected, text: 2 },
            ]
        );
        assert_eq!(last_seen(&ds, 2), Some(1));
        assert_eq!(last_seen(&ds, 1), Some(3));
        assert_eq!(last_seen(&ds, 9), None);
        assert_eq!(write(2, &[1, 2], 3), vec![2, 3]);
        assert_eq!(write(5, &[1, 2], 3), vec![1, 2, 3]);
    }

    #[test]
    fn the_rules_hold_on_many_runs() {
        let (mut seen_biases, mut seen_spots_n) = (0, 0);
        for seed in 0..6000u64 {
            let ds = some_decisions(seed);
            let th = (seed % 3 + 2) as usize;
            let n = ds.len();

            // mirror_trace_keeps, mirror_trace_numbered
            let more = trace(&ds, 7, vec![1], vec![step(1, 50, &[])]);
            assert_eq!(&more[..n], &ds[..]);
            assert_eq!(more.iter().map(|d| d.id).collect::<Vec<_>>(), (1..=n + 1).collect::<Vec<_>>());

            let bs = biases(th, key, &ds);
            // mirror_below_threshold_none
            if n < th {
                assert!(bs.is_empty());
            }
            // mirror_confirmation_exact
            for k in 0..5u32 {
                let ids: Vec<usize> = ds.iter().filter(|d| key(d.outcome) == k).map(|d| d.id).collect();
                let there = bs.iter().filter(|b| b.kind == Kind::Confirmation && b.key == k).collect::<Vec<_>>();
                assert_eq!(there.len(), (ids.len() >= th) as usize);
                assert!(there.iter().all(|b| b.ids == ids));
            }
            // mirror_anchoring_exact
            for k in 0..7u32 {
                let ids: Vec<usize> = ds.iter().filter(|d| d.chain.first().map(|s| s.desc) == Some(k)).map(|d| d.id).collect();
                let there = bs.iter().filter(|b| b.kind == Kind::Anchoring && b.key == k).collect::<Vec<_>>();
                assert_eq!(there.len(), (ids.len() >= th) as usize);
                assert!(there.iter().all(|b| b.ids == ids));
            }
            // mirror_recency_exact, mirror_shared_exact
            let recency: Vec<&Bias> = bs.iter().filter(|b| b.kind == Kind::Recency).collect();
            if n >= 3 {
                let (a, b, c) = (&ds[n - 3], &ds[n - 2], &ds[n - 1]);
                let sh = shared(a, b, c);
                for e in 0..7u32 {
                    let (ia, ib, ic) = (evidence(a).contains(&e), evidence(b).contains(&e), evidence(c).contains(&e));
                    assert_eq!(sh.contains(&e), (ia && ib) || (ia && ic) || (ib && ic));
                }
                assert_eq!(dedup(&sh), sh);
                assert_eq!(recency.len(), (n >= th && !sh.is_empty()) as usize);
                assert!(recency.iter().all(|r| r.key == 0 && r.ids == vec![a.id, b.id, c.id]));
            } else {
                assert!(recency.is_empty());
            }
            // mirror_biases_ranked
            assert!(bs.windows(2).all(|w| w[0].ids.len() >= w[1].ids.len()));
            // mirror_bias_once
            for (i, x) in bs.iter().enumerate() {
                assert!(bs[i + 1..].iter().all(|y| bias_id(x) != bias_id(y)));
            }

            let ss = spots(&ds);
            seen_biases += bs.len();
            seen_spots_n += ss.len();
            for t in 0..45u32 {
                // mirror_assumed_exact
                let assumed = ds.iter().any(|d| d.chain.iter().any(|s| s.desc == t && s.conf < 30 && s.evidence.is_empty()));
                assert_eq!(ss.contains(&Spot { kind: SpotKind::Assumed, text: t }), assumed);
                // mirror_unexplored_exact, mirror_chosen_is_explored
                let listed = ds.iter().any(|d| d.alts.contains(&t));
                let chosen = ds.iter().any(|d| d.outcome == t);
                assert_eq!(ss.contains(&Spot { kind: SpotKind::Unexplored, text: t }), listed && !chosen);
                // mirror_neglected_exact
                let early = topics(&ds[..n / 2]).contains(&t);
                let late = topics(&ds[n / 2..]).contains(&t);
                let neglected = ss.contains(&Spot { kind: SpotKind::Neglected, text: t });
                assert_eq!(neglected, n >= 4 && early && !late);
                // mirror_last_considered
                if let Some(i) = last_seen(&ds, t) {
                    assert!(ds[i - 1].chain.iter().any(|s| s.desc == t));
                    assert!(ds[i..].iter().all(|d| d.chain.iter().all(|s| s.desc != t)));
                    if neglected {
                        assert!(i <= n / 2);
                    }
                } else {
                    assert!(!topics(&ds).contains(&t));
                }
            }
            // mirror_spots_by_severity
            assert!(ss.windows(2).all(|w| severity(w[0].kind) >= severity(w[1].kind)));
            // mirror_spots_once
            for (i, x) in ss.iter().enumerate() {
                assert!(!ss[i + 1..].contains(x));
            }

            // mirror_fresh_exact, mirror_told_once: what was found on the decisions but the last, then on all
            let before = biases(th, key, &ds[..n.saturating_sub(1)]);
            let seen: Vec<(Kind, u32)> = before.iter().map(bias_id).collect();
            let new = fresh(bias_id, &seen, &bs);
            for b in &bs {
                assert_eq!(new.contains(b), !seen.contains(&bias_id(b)));
            }
            assert!(new.iter().all(|b| bs.contains(b)));
            let remembered: Vec<(Kind, u32)> = seen.iter().cloned().chain(new.iter().map(bias_id)).collect();
            assert!(fresh(bias_id, &remembered, &bs).is_empty());
            let seen_spots = spots(&ds[..n.saturating_sub(1)]);
            let new_spots = fresh(|s: &Spot| *s, &seen_spots, &ss);
            assert!(fresh(|s: &Spot| *s, &[seen_spots, new_spots].concat(), &ss).is_empty());

            // mirror_journal_bounded, mirror_journal_keeps_newest, mirror_journal_under_cap
            let cap = (seed % 4 + 1) as usize;
            let mut j: Vec<u64> = Vec::new();
            let mut all: Vec<u64> = Vec::new();
            for e in 0..seed % 7 {
                let under = j.len() < cap;
                let was = j.clone();
                j = write(cap, &j, e);
                all.push(e);
                assert!(j.len() <= cap);
                assert_eq!(j.last(), Some(&e));
                assert!(all.ends_with(&j));
                if under {
                    assert_eq!(j, [was, vec![e]].concat());
                }
            }
        }
        // the runs are not empty ones
        assert!(seen_biases > 3000 && seen_spots_n > 6000, "{seen_biases} biases, {seen_spots_n} blind spots");
    }
}
