//! philosopher: what rests on a primitive (a removal follows the dependents step by step, for at
//! most a given number of steps), what a merge or a move to another level would touch, the
//! heaviest questions first up to a budget, and a proposal as bad as its worst change
//! (specs/level-9/philosopher/SPEC.md). Proofs: the `philosopher` section of
//! `proofs/lean/Uncode/Level9.lean`. This is the model they are about: names are numbers, and an
//! impact is 0 (none) to 4 (critical).

#[derive(Clone, Debug, PartialEq)]
pub struct Prim {
    pub name: u32,
    pub level: u32,
    pub deps: Vec<u32>,
    pub essential: bool,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Rule {
    pub name: u32,
    pub applies: Vec<u32>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Kind {
    Foundation,
    Necessity,
    Redundancy,
    Missing,
    Coherence,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Question {
    pub kind: Kind,
    pub target: u32,
    pub other: u32,
    pub weight: usize,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Recommendation {
    Proceed,
    Defer,
    Reject,
}

/// One step of a cascade: the primitives not met yet that depend on one of the frontier.
pub fn step(sys: &[Prim], seen: &[u32], frontier: &[u32]) -> Vec<u32> {
    sys.iter().filter(|p| !seen.contains(&p.name) && p.deps.iter().any(|d| frontier.contains(d))).map(|p| p.name).collect()
}

/// The cascade of `t` step by step, for at most `d` steps, stopping at the first empty step.
pub fn layers(sys: &[Prim], d: usize, t: u32) -> Vec<Vec<u32>> {
    let mut seen = vec![t];
    let mut frontier = vec![t];
    let mut out = Vec::new();
    for _ in 0..d {
        let next = step(sys, &seen, &frontier);
        if next.is_empty() {
            break;
        }
        seen.extend(&next);
        out.push(next.clone());
        frontier = next;
    }
    out
}

/// What removing `t` affects: what rests on it within `d` steps, nearest first.
pub fn cascade(sys: &[Prim], d: usize, t: u32) -> Vec<u32> {
    layers(sys, d, t).concat()
}

/// How much `a` of `n` primitives is: 0 none, 1 low, 2 medium, 3 high, 4 critical.
pub fn impact(a: usize, n: usize) -> u32 {
    if a == 0 {
        0
    } else if 10 * a < n {
        1
    } else if 10 * a < 3 * n {
        2
    } else if 10 * a < 6 * n {
        3
    } else {
        4
    }
}

fn find(sys: &[Prim], a: u32) -> Option<&Prim> {
    sys.iter().find(|p| p.name == a)
}

/// What the primitive named `a` depends on (nothing when there is none).
pub fn deps_of(sys: &[Prim], a: u32) -> Vec<u32> {
    find(sys, a).map(|p| p.deps.clone()).unwrap_or_default()
}

fn distinct(xs: &[u32]) -> Vec<u32> {
    let mut out = Vec::new();
    for &x in xs {
        if !out.contains(&x) {
            out.push(x);
        }
    }
    out
}

/// What the merge of `a` and `b` would depend on: what either depends on, each once, without the two.
pub fn merge_deps(sys: &[Prim], a: u32, b: u32) -> Vec<u32> {
    let both = [deps_of(sys, a), deps_of(sys, b)].concat();
    distinct(&both).into_iter().filter(|&d| d != a && d != b).collect()
}

/// Who a merge of `a` and `b` touches: the other primitives that depend on one of the two.
pub fn merge_affected(sys: &[Prim], a: u32, b: u32) -> Vec<u32> {
    sys.iter().filter(|p| p.name != a && p.name != b && (p.deps.contains(&a) || p.deps.contains(&b))).map(|p| p.name).collect()
}

/// How many dependencies between the two a merge does away with.
pub fn merge_eliminated(sys: &[Prim], a: u32, b: u32) -> usize {
    usize::from(deps_of(sys, a).contains(&b)) + usize::from(deps_of(sys, b).contains(&a))
}

/// Who a move of `t` to level `lvl` breaks the level order with.
pub fn violations(sys: &[Prim], t: u32, lvl: u32) -> Vec<u32> {
    let mine = deps_of(sys, t);
    sys.iter()
        .filter(|p| p.name != t && ((mine.contains(&p.name) && lvl <= p.level) || (p.deps.contains(&t) && p.level <= lvl)))
        .map(|p| p.name)
        .collect()
}

/// The impact of a move: high when it breaks the level order, low when it only changes the level.
pub fn move_impact(sys: &[Prim], t: u32, lvl: u32) -> u32 {
    if !violations(sys, t, lvl).is_empty() {
        3
    } else if find(sys, t).map(|p| p.level).unwrap_or(0) == lvl {
        0
    } else {
        1
    }
}

fn known(sys: &[Prim], n: u32) -> bool {
    sys.iter().any(|p| p.name == n)
}

/// Every question the system raises, before ranking.
pub fn candidates(sys: &[Prim], rules: &[Rule], d: usize) -> Vec<Question> {
    let reach = |n: u32| cascade(sys, d, n).len();
    let mut out = Vec::new();
    for p in sys {
        if reach(p.name) >= 1 {
            out.push(Question { kind: Kind::Foundation, target: p.name, other: 0, weight: reach(p.name) });
        }
    }
    for p in sys {
        if !p.essential && sys.iter().all(|q| q.name == p.name || !q.deps.contains(&p.name)) {
            out.push(Question { kind: Kind::Necessity, target: p.name, other: 0, weight: 1 });
        }
    }
    for (i, p) in sys.iter().enumerate() {
        for q in &sys[i + 1..] {
            let shared = distinct(&p.deps).iter().filter(|d| q.deps.contains(d)).count();
            if p.level == q.level && shared >= 2 {
                out.push(Question { kind: Kind::Redundancy, target: p.name, other: q.name, weight: shared });
            }
        }
    }
    for p in sys {
        for x in distinct(&p.deps) {
            if !known(sys, x) {
                out.push(Question { kind: Kind::Missing, target: p.name, other: x, weight: 1 + reach(p.name) });
            }
        }
    }
    for r in rules {
        for x in distinct(&r.applies) {
            if !known(sys, x) {
                out.push(Question { kind: Kind::Coherence, target: r.name, other: x, weight: 1 });
            }
        }
    }
    out
}

/// The `budget` heaviest questions, heaviest first, those of one weight in the order they came.
pub fn rank(budget: usize, qs: &[Question]) -> Vec<Question> {
    let mut out = qs.to_vec();
    out.sort_by_key(|q| std::cmp::Reverse(q.weight)); // stable
    out.truncate(budget);
    out
}

/// The worst of some impacts; none when there is none.
pub fn worst(xs: &[u32]) -> u32 {
    xs.iter().copied().max().unwrap_or(0)
}

/// Proceed on none or low, defer on medium, reject on high or critical.
pub fn recommend(w: u32) -> Recommendation {
    match w {
        0 | 1 => Recommendation::Proceed,
        2 => Recommendation::Defer,
        _ => Recommendation::Reject,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn prim(name: u32, level: u32, deps: &[u32]) -> Prim {
        Prim { name, level, deps: deps.to_vec(), essential: false }
    }

    fn sample() -> Vec<Prim> {
        // identity 1 (essential), compose 2, pipe 3, map 4, filter 5, router 6, pipeline 7, orphan 8
        let mut s = vec![prim(1, 0, &[]), prim(2, 0, &[]), prim(3, 1, &[1, 2]), prim(4, 1, &[1, 2]), prim(5, 1, &[1]), prim(6, 2, &[3]), prim(7, 2, &[4]), prim(8, 3, &[])];
        s[0].essential = true;
        s
    }

    #[test]
    fn the_case_of_the_tests_of_every_language() {
        let s = sample();
        assert_eq!(layers(&s, 5, 1), vec![vec![3, 4, 5], vec![6, 7]]);
        assert_eq!(impact(cascade(&s, 5, 1).len(), s.len()), 4);
        assert!(cascade(&s, 5, 8).is_empty());
        assert_eq!((merge_affected(&s, 3, 4), merge_deps(&s, 3, 4), merge_eliminated(&s, 3, 4)), (vec![6, 7], vec![1, 2], 0));
        assert_eq!(violations(&s, 6, 1), vec![3]);
        assert_eq!(violations(&s, 3, 0), vec![1, 2]);
        assert_eq!(violations(&s, 3, 2), vec![6]);
        assert_eq!((move_impact(&s, 8, 0), move_impact(&s, 8, 3), move_impact(&s, 6, 0)), (1, 0, 3));
        let asked = rank(4, &candidates(&s, &[Rule { name: 2, applies: vec![40] }], 5));
        let short: Vec<(Kind, u32, usize)> = asked.iter().map(|q| (q.kind, q.target, q.weight)).collect();
        assert_eq!(short, vec![(Kind::Foundation, 1, 5), (Kind::Foundation, 2, 4), (Kind::Redundancy, 3, 2), (Kind::Foundation, 3, 1)]);
        let chain: Vec<Prim> = (0..9u32).map(|i| prim(i + 1, i, &if i == 0 { vec![] } else { vec![i] })).collect();
        assert_eq!(cascade(&chain, 5, 1), vec![2, 3, 4, 5, 6]);
        assert_eq!(layers(&chain, 50, 1).len(), 8);
    }

    #[test]
    fn the_rules_hold_on_many_systems() {
        for seed in 0..6000u64 {
            let x = seed.wrapping_mul(2862933555777941757).wrapping_add(3037000493);
            let n = x % 9;
            // names 1..=n, each once; dependencies among 1..=n+1 (n+1 is a name that is not there)
            let sys: Vec<Prim> = (0..n)
                .map(|k| {
                    let y = (x >> (k % 40)).wrapping_add(k.wrapping_mul(2654435761));
                    Prim {
                        name: k as u32 + 1,
                        level: (y / 23 % 4) as u32,
                        deps: (0..y / 11 % 4).map(|j| ((y / 13 + j * 7) % (n + 1)) as u32 + 1).collect(),
                        essential: y % 5 == 0,
                    }
                })
                .collect();
            let rules = vec![Rule { name: 1, applies: vec![1, n as u32 + 1, n as u32 + 1] }];
            let d = [1usize, 2, 5][(seed % 3) as usize];
            let total = sys.len();
            let mut impacts = Vec::new();
            for p in &sys {
                let t = p.name;
                let got = cascade(&sys, d, t);
                let depth = layers(&sys, d, t).len();
                let rests = |q: &Prim| q.deps.iter().any(|y| *y == t || got.contains(y));
                // philosopher_cascade_depth_bounded, _without_target
                assert!(depth <= d);
                assert!(!got.contains(&t));
                // philosopher_cascade_sound
                assert!(got.iter().all(|x| sys.iter().any(|q| q.name == *x && rests(q))));
                // philosopher_cascade_direct
                assert!(sys.iter().all(|q| q.name == t || !q.deps.contains(&t) || got.contains(&q.name)));
                // philosopher_cascade_complete
                if depth < d {
                    assert!(sys.iter().all(|q| !rests(q) || q.name == t || got.contains(&q.name)));
                }
                // philosopher_leaf_removal
                if sys.iter().all(|q| q.name == t || !q.deps.contains(&t)) {
                    assert!(got.is_empty());
                }
                // philosopher_impact_none_iff, _monotone, _bounded
                assert_eq!(impact(got.len(), total) == 0, got.is_empty());
                assert!(impact(got.len(), total) <= impact(got.len() + 1, total) && impact(got.len(), total) <= 4);
                impacts.push(impact(got.len(), total));

                let lvl = (seed / 7 % 4) as u32;
                let v = violations(&sys, t, lvl);
                // philosopher_restructure_exact
                for q in &sys {
                    let want = q.name != t && ((p.deps.contains(&q.name) && lvl <= q.level) || (q.deps.contains(&t) && q.level <= lvl));
                    assert_eq!(v.contains(&q.name), want);
                }
                // philosopher_restructure_clean
                let clean = sys.iter().all(|q| q.name == t || ((!p.deps.contains(&q.name) || q.level < lvl) && (!q.deps.contains(&t) || lvl < q.level)));
                assert_eq!(v.is_empty(), clean);
                // philosopher_restructure_impact
                let mi = move_impact(&sys, t, lvl);
                assert_eq!(mi == 3, !v.is_empty());
                assert_eq!(mi == 0, v.is_empty() && p.level == lvl);
                impacts.push(mi);
            }
            for a in 1..=n as u32 {
                for b in 1..=n as u32 {
                    let (da, db) = (deps_of(&sys, a), deps_of(&sys, b));
                    let md = merge_deps(&sys, a, b);
                    let ma = merge_affected(&sys, a, b);
                    // philosopher_merge_deps_exact
                    for x in 1..=n as u32 + 1 {
                        assert_eq!(md.contains(&x), x != a && x != b && (da.contains(&x) || db.contains(&x)));
                    }
                    // philosopher_merge_affected_exact
                    for q in &sys {
                        assert_eq!(ma.contains(&q.name), q.name != a && q.name != b && (q.deps.contains(&a) || q.deps.contains(&b)));
                    }
                    // philosopher_merge_symmetric
                    assert_eq!(ma, merge_affected(&sys, b, a));
                    assert_eq!(merge_eliminated(&sys, a, b), merge_eliminated(&sys, b, a));
                    let mut other = merge_deps(&sys, b, a);
                    let mut mine = md.clone();
                    other.sort();
                    mine.sort();
                    assert_eq!(mine, other);
                }
            }

            let cands = candidates(&sys, &rules, d);
            let budget = [1usize, 3, 10, 40][(seed / 3 % 4) as usize];
            let asked = rank(budget, &cands);
            // philosopher_questions_budget, _count
            assert_eq!(asked.len(), budget.min(cands.len()));
            // philosopher_questions_ranked
            assert!(asked.windows(2).all(|w| w[0].weight >= w[1].weight));
            // philosopher_questions_are_candidates
            assert!(asked.iter().all(|q| cands.contains(q)));
            // philosopher_questions_keep_heaviest
            for c in &cands {
                if !asked.contains(c) {
                    assert!(asked.iter().all(|q| c.weight <= q.weight));
                }
            }
            // philosopher_questions_all_when_room
            if cands.len() <= budget {
                assert!(cands.iter().all(|c| asked.contains(c)));
            }
            // philosopher_candidates_weigh, _foundation_weight
            for q in &cands {
                assert!(q.weight >= 1);
                if q.kind == Kind::Foundation {
                    assert_eq!(q.weight, cascade(&sys, d, q.target).len());
                }
            }
            // philosopher_necessity_exact
            for p in &sys {
                let askedit = cands.iter().any(|q| q.kind == Kind::Necessity && q.target == p.name);
                assert_eq!(askedit, !p.essential && sys.iter().all(|q| q.name == p.name || !q.deps.contains(&p.name)));
            }

            // the proposals: some of the impacts seen, cut in two
            let cut = (seed as usize / 5) % (impacts.len() + 1);
            let (xs, ys) = impacts.split_at(cut);
            let w = worst(xs);
            // philosopher_worst_is_upper, _worst_is_one
            assert!(xs.iter().all(|&i| i <= w));
            assert!(xs.is_empty() || xs.contains(&w));
            // philosopher_proceed_iff, _reject_iff
            assert_eq!(recommend(w) == Recommendation::Proceed, xs.iter().all(|&i| i <= 1));
            assert_eq!(recommend(w) == Recommendation::Reject, xs.iter().any(|&i| i >= 3));
            // philosopher_more_changes_never_better
            assert!(w <= worst(&[xs, ys].concat()));
        }
    }
}
