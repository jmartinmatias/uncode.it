//! empathy: a user is read from the newest interactions kept of that user and from nothing else;
//! the expertise follows the complex and simple queries and the share of errors; a destination
//! gone to twice, an error type met twice and any negative feedback are read as such, each once;
//! the needs come most certain first and the recommendations are the most certain of them; the
//! profiles come the user seen last first (specs/level-10/empathy/SPEC.md). Proofs: the `empathy`
//! section of `proofs/lean/Uncode/Level10.lean`. This is the model they are about: users,
//! destinations and error types are numbers; a query has a complexity (0 simple, 1 moderate,
//! 2 complex); the expertise is 0 novice, 1 intermediate, 2 advanced, 3 expert; a severity is
//! 1 low, 2 medium, 3 high; a confidence is in tenths.

/// What a user was seen to do.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    Query(u32),
    Nav(u32),
    Err(u32),
    Fb(bool),
}

/// An interaction: when, and what.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Int {
    pub ts: u64,
    pub kind: Kind,
}

/// A goal: learning or exploring, how far it is out of 5, how many interactions are behind it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Goal {
    pub learn: bool,
    pub progress: usize,
    pub related: usize,
}

/// A frustration: its source (an error type, or `None` for negative feedback), how often, how
/// severe, and when last.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Fr {
    pub src: Option<u32>,
    pub n: usize,
    pub sev: u32,
    pub last: u64,
}

/// A need: its kind (0 guidance, 1 recovery, 2 advanced, 3 simplification), its confidence in
/// tenths, and the frustration it answers when it is a recovery.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Need {
    pub kind: u32,
    pub conf: u32,
    pub fr: Option<Fr>,
}

/// The newest `depth` of a list whose last is the newest.
pub fn keep<T: Clone>(depth: usize, xs: &[T]) -> Vec<T> {
    xs[xs.len().saturating_sub(depth)..].to_vec()
}

/// The interactions kept of user `u`, oldest first, after the observations `obs`.
pub fn of(depth: usize, obs: &[(u32, Int)], u: u32) -> Vec<Int> {
    let all: Vec<Int> = obs.iter().filter(|o| o.0 == u).map(|o| o.1).collect();
    keep(depth, &all)
}

pub fn queries(xs: &[Int]) -> Vec<u32> {
    xs.iter().filter_map(|i| if let Kind::Query(c) = i.kind { Some(c) } else { None }).collect()
}

pub fn dests(xs: &[Int]) -> Vec<u32> {
    xs.iter().filter_map(|i| if let Kind::Nav(d) = i.kind { Some(d) } else { None }).collect()
}

pub fn errs(xs: &[Int]) -> Vec<u32> {
    xs.iter().filter_map(|i| if let Kind::Err(t) = i.kind { Some(t) } else { None }).collect()
}

pub fn err_times(xs: &[Int], t: u32) -> Vec<u64> {
    xs.iter().filter(|i| i.kind == Kind::Err(t)).map(|i| i.ts).collect()
}

pub fn neg_times(xs: &[Int]) -> Vec<u64> {
    xs.iter().filter(|i| i.kind == Kind::Fb(true)).map(|i| i.ts).collect()
}

pub fn count(xs: &[u32], x: u32) -> usize {
    xs.iter().filter(|&&y| y == x).count()
}

/// The different numbers of a list, in the order they first come.
pub fn dedup(xs: &[u32]) -> Vec<u32> {
    let mut out = Vec::new();
    for &x in xs {
        if !out.contains(&x) {
            out.push(x);
        }
    }
    out
}

/// The expertise of a user with `c` complex queries, `s` simple ones and `e` errors among `n`.
pub fn level(c: usize, s: usize, e: usize, n: usize) -> u32 {
    if s < c && e * 10 < n {
        3
    } else if s <= c && 0 < c && e * 5 < n {
        2
    } else if n * 2 < e * 5 {
        0
    } else {
        1
    }
}

pub fn expertise(xs: &[Int]) -> u32 {
    let q = queries(xs);
    level(count(&q, 2), count(&q, 0), errs(xs).len(), xs.len())
}

/// Each destination gone to at least twice, with how often.
pub fn nav_prefs(xs: &[Int]) -> Vec<(u32, usize)> {
    let d = dests(xs);
    dedup(&d).into_iter().filter(|&x| count(&d, x) >= 2).map(|x| (x, count(&d, x))).collect()
}

/// The first of a list with the greatest score.
pub fn best(score: impl Fn(u32) -> usize, xs: &[u32]) -> Option<u32> {
    let mut found: Option<u32> = None;
    for &x in xs {
        if found.is_none_or(|y| score(x) > score(y)) {
            found = Some(x);
        }
    }
    found
}

/// The complexity asked most often, the first seen among equals.
pub fn cx_pref(xs: &[Int]) -> Option<u32> {
    let q = queries(xs);
    best(|c| count(&q, c), &dedup(&q))
}

pub fn goals(xs: &[Int]) -> Vec<Goal> {
    let d = dests(xs);
    let different = dedup(&d).len();
    let complex = count(&queries(xs), 2);
    let mut out = Vec::new();
    if different >= 3 {
        out.push(Goal { learn: false, progress: different.min(5), related: d.len() });
    }
    if complex >= 2 {
        out.push(Goal { learn: true, progress: complex.min(5), related: complex });
    }
    out
}

pub fn err_sev(n: usize) -> u32 {
    if n >= 4 {
        3
    } else if n >= 3 {
        2
    } else {
        1
    }
}

pub fn fb_sev(n: usize) -> u32 {
    if n >= 3 {
        3
    } else if n >= 2 {
        2
    } else {
        1
    }
}

/// Each error type met at least twice, then the negative feedback when there is any.
pub fn frustrations(xs: &[Int]) -> Vec<Fr> {
    let e = errs(xs);
    let mut out: Vec<Fr> = dedup(&e)
        .into_iter()
        .filter(|&t| count(&e, t) >= 2)
        .map(|t| Fr { src: Some(t), n: count(&e, t), sev: err_sev(count(&e, t)), last: err_times(xs, t).into_iter().max().unwrap_or(0) })
        .collect();
    let neg = neg_times(xs);
    if !neg.is_empty() {
        out.push(Fr { src: None, n: neg.len(), sev: fb_sev(neg.len()), last: neg.iter().copied().max().unwrap_or(0) });
    }
    out
}

/// The needs in the order they are found.
pub fn raw(xs: &[Int]) -> Vec<Need> {
    let x = expertise(xs);
    let q = queries(xs);
    let mut out = Vec::new();
    if x == 0 {
        out.push(Need { kind: 0, conf: 9, fr: None });
    }
    for f in frustrations(xs) {
        if f.sev >= 2 {
            out.push(Need { kind: 1, conf: if f.sev >= 3 { 9 } else { 7 }, fr: Some(f) });
        }
    }
    if x >= 2 && count(&q, 2) >= 2 {
        out.push(Need { kind: 2, conf: 8, fr: None });
    }
    if x == 1 && count(&q, 0) >= 3 {
        out.push(Need { kind: 3, conf: 6, fr: None });
    }
    out
}

/// The greatest key first, those of one key in the order they came.
pub fn sort_by_key_desc<T: Clone>(key: impl Fn(&T) -> u64, xs: &[T]) -> Vec<T> {
    let mut out: Vec<T> = Vec::new();
    for x in xs {
        let at = out.iter().position(|y| key(x) > key(y)).unwrap_or(out.len());
        out.insert(at, x.clone());
    }
    out
}

/// The needs, most certain first.
pub fn needs(xs: &[Int]) -> Vec<Need> {
    sort_by_key_desc(|n: &Need| n.conf as u64, &raw(xs))
}

/// The needs a recommendation is made for: the `cap` most certain.
pub fn recs(cap: usize, xs: &[Int]) -> Vec<Need> {
    needs(xs).into_iter().take(cap).collect()
}

/// The priority of a confidence: 0 low, 1 medium, 2 high, 3 critical.
pub fn priority(conf: u32) -> u32 {
    if conf >= 9 {
        3
    } else if conf >= 7 {
        2
    } else if conf >= 5 {
        1
    } else {
        0
    }
}

pub fn first(xs: &[Int]) -> u64 {
    xs.iter().map(|i| i.ts).min().unwrap_or(0)
}

pub fn last(xs: &[Int]) -> u64 {
    xs.iter().map(|i| i.ts).max().unwrap_or(0)
}

/// The users, in the order they were first seen.
pub fn users(obs: &[(u32, Int)]) -> Vec<u32> {
    dedup(&obs.iter().map(|o| o.0).collect::<Vec<_>>())
}

/// The profiles, the user seen last first; equals in the order they were first seen.
pub fn profiles(depth: usize, th: usize, obs: &[(u32, Int)]) -> Vec<u32> {
    let with: Vec<u32> = users(obs).into_iter().filter(|&u| of(depth, obs, u).len() >= th).collect();
    sort_by_key_desc(|&u: &u32| last(&of(depth, obs, u)), &with)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn q(ts: u64, c: u32) -> Int {
        Int { ts, kind: Kind::Query(c) }
    }
    fn nav(ts: u64, d: u32) -> Int {
        Int { ts, kind: Kind::Nav(d) }
    }
    fn err(ts: u64, t: u32) -> Int {
        Int { ts, kind: Kind::Err(t) }
    }
    fn fb(ts: u64, neg: bool) -> Int {
        Int { ts, kind: Kind::Fb(neg) }
    }

    #[test]
    fn a_troubled_user() {
        // three crashes (medium) and three negative feedbacks (high), all errors or feedback: a novice
        let xs = [err(7, 1), err(3, 1), err(5, 1), fb(9, true), fb(2, true), fb(4, true)];
        assert_eq!(expertise(&xs), 0);
        assert_eq!(
            frustrations(&xs),
            vec![Fr { src: Some(1), n: 3, sev: 2, last: 7 }, Fr { src: None, n: 3, sev: 3, last: 9 }]
        );
        let ns = needs(&xs);
        assert_eq!(ns.iter().map(|n| (n.kind, n.conf, n.fr.map(|f| f.src))).collect::<Vec<_>>(), vec![(0, 9, None), (1, 9, Some(None)), (1, 7, Some(Some(1)))]);
        assert_eq!(recs(1, &xs), vec![ns[0]]);
        assert_eq!((first(&xs), last(&xs)), (2, 9));
    }

    #[test]
    fn a_user_who_goes_around_and_asks() {
        let xs = [nav(1, 7), nav(2, 8), nav(3, 7), nav(4, 9), q(5, 1), q(6, 2), q(7, 2), q(8, 1)];
        assert_eq!(nav_prefs(&xs), vec![(7, 2)]);
        assert_eq!(cx_pref(&xs), Some(1)); // moderate and complex twice each: the first seen
        assert_eq!(goals(&xs), vec![Goal { learn: false, progress: 3, related: 4 }, Goal { learn: true, progress: 2, related: 2 }]);
        assert_eq!(expertise(&xs), 3);
        assert_eq!(needs(&xs), vec![Need { kind: 2, conf: 8, fr: None }]);
        assert_eq!(expertise(&[nav(1, 1), nav(2, 2), nav(3, 3)]), 1); // no query: nothing shows more
    }

    #[test]
    fn profiles_of_three_users() {
        let obs = [(1, q(100, 0)), (2, q(300, 0)), (3, q(200, 0)), (4, q(300, 0)), (5, q(1, 0)), (1, q(50, 0)), (2, q(10, 0)), (3, q(20, 0)), (4, q(30, 0))];
        assert_eq!(users(&obs), vec![1, 2, 3, 4, 5]);
        assert_eq!(profiles(200, 2, &obs), vec![2, 4, 3, 1]);
        assert_eq!(profiles(1, 1, &obs), vec![1, 4, 3, 2, 5]); // only the newest of each is kept
        assert_eq!(of(1, &obs, 1), vec![q(50, 0)]);
    }

    fn rng(seed: &mut u64) -> u64 {
        *seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        *seed >> 33
    }

    fn some(s: &mut u64) -> Int {
        let ts = rng(s) % 40;
        match rng(s) % 8 {
            0..=2 => q(ts, (rng(s) % 3) as u32),
            3 | 4 => nav(ts, (rng(s) % 5) as u32),
            5 | 6 => err(ts, (rng(s) % 3) as u32),
            _ => fb(ts, rng(s) % 3 == 1),
        }
    }

    /// Many runs of observations: (depth, threshold, cap, observations).
    fn runs() -> impl Iterator<Item = (usize, usize, usize, Vec<(u32, Int)>)> {
        (0..6000u64).map(|case| {
            let mut s = case + 1;
            let depth = [1, 2, 3, 5, 8, 200][(rng(&mut s) % 6) as usize];
            let th = 1 + (rng(&mut s) % 4) as usize;
            let cap = [1, 2, 10][(rng(&mut s) % 3) as usize];
            let nu = 1 + rng(&mut s) % 3;
            let obs = (0..rng(&mut s) % 40).map(|_| ((rng(&mut s) % nu) as u32, some(&mut s))).collect();
            (depth, th, cap, obs)
        })
    }

    #[test]
    fn the_rules_of_what_is_kept_hold_on_many_runs() {
        for (depth, _, _, obs) in runs() {
            for u in 0..4u32 {
                let all: Vec<Int> = obs.iter().filter(|o| o.0 == u).map(|o| o.1).collect();
                let kept = of(depth, &obs, u);
                // empathy_kept_bounded, empathy_kept_are_newest, empathy_kept_all_when_room
                assert!(kept.len() <= depth);
                assert!(all.ends_with(&kept));
                assert!(all.len() > depth || kept == all);
                // empathy_observed_is_newest, empathy_users_apart
                let x = Int { ts: 77, kind: Kind::Fb(false) };
                let mut more = obs.clone();
                more.push((u, x));
                assert_eq!(of(depth, &more, u).last(), Some(&x));
                for v in 0..4u32 {
                    assert!(v == u || of(depth, &more, v) == of(depth, &obs, v));
                }
            }
        }
    }

    #[test]
    fn the_rules_of_the_profile_hold_on_many_runs() {
        let mut seen = [0usize; 4];
        for (depth, _, _, obs) in runs() {
            for u in users(&obs) {
                let xs = of(depth, &obs, u);
                let (qs, ds, es) = (queries(&xs), dests(&xs), errs(&xs));
                let (c, s, e, n) = (count(&qs, 2), count(&qs, 0), es.len(), xs.len());
                let x = expertise(&xs);
                seen[x as usize] += 1;
                // empathy_expert_iff, empathy_advanced_iff, empathy_novice_iff, empathy_expertise_bounded,
                // empathy_no_complex_query_not_advanced
                let expert = s < c && e * 10 < n;
                assert_eq!(x == 3, expert);
                assert_eq!(x == 2, !expert && s <= c && 0 < c && e * 5 < n);
                assert_eq!(x == 0, n * 2 < e * 5);
                assert!(x <= 3 && (c > 0 || x <= 1));
                // empathy_navigation_preference_exact, _once, _confidence_bounded
                let prefs = nav_prefs(&xs);
                for d in 0..6u32 {
                    assert_eq!(prefs.iter().filter(|p| p.0 == d).count(), usize::from(count(&ds, d) >= 2));
                }
                assert!(prefs.iter().all(|&(d, k)| k == count(&ds, d) && k >= 2 && k <= ds.len()));
                // empathy_complexity_is_most_asked, empathy_complexity_none_iff
                match cx_pref(&xs) {
                    None => assert!(qs.is_empty()),
                    Some(best) => {
                        assert!(qs.contains(&best) && (0..3).all(|k| count(&qs, k) <= count(&qs, best)));
                        // the first seen among equals
                        assert_eq!(qs.iter().find(|&&k| count(&qs, k) == count(&qs, best)), Some(&best));
                    }
                }
                // empathy_explore_goal_iff, empathy_learn_goal_iff, empathy_goal_progress_in_range
                let gs = goals(&xs);
                assert_eq!(gs.iter().any(|g| !g.learn), dedup(&ds).len() >= 3);
                assert_eq!(gs.iter().any(|g| g.learn), c >= 2);
                assert!(gs.iter().all(|g| 2 <= g.progress && g.progress <= 5 && g.progress <= g.related));
                // empathy_error_frustration_iff, _counts, empathy_feedback_frustration_iff, _counts,
                // empathy_severity_in_range, empathy_one_frustration_per_source, empathy_frustration_seen_before_user
                let fs = frustrations(&xs);
                let negs = neg_times(&xs).len();
                for t in 0..4u32 {
                    assert_eq!(fs.iter().filter(|f| f.src == Some(t)).count(), usize::from(count(&es, t) >= 2));
                }
                assert_eq!(fs.iter().filter(|f| f.src.is_none()).count(), usize::from(negs >= 1));
                for f in &fs {
                    match f.src {
                        Some(t) => assert!(f.n == count(&es, t) && f.sev == err_sev(f.n) && f.n >= 2),
                        None => assert!(f.n == negs && f.sev == fb_sev(f.n) && f.n >= 1),
                    }
                    assert!((1..=3).contains(&f.sev) && f.last <= last(&xs));
                }
                // empathy_last_seen_is_upper, empathy_last_seen_is_one, empathy_first_seen_is_lower
                assert!(xs.iter().all(|i| first(&xs) <= i.ts && i.ts <= last(&xs)));
                assert!(xs.iter().any(|i| i.ts == last(&xs)) && xs.iter().any(|i| i.ts == first(&xs)));
            }
        }
        assert!(seen.iter().all(|&k| k > 200), "every expertise is met: {seen:?}");
    }

    #[test]
    fn severity_and_priority_never_go_down() {
        // empathy_severity_monotone, empathy_priority_monotone
        for a in 0..12usize {
            for b in a..12 {
                assert!(err_sev(a) <= err_sev(b) && fb_sev(a) <= fb_sev(b));
                assert!(priority(a as u32) <= priority(b as u32));
            }
        }
    }

    #[test]
    fn the_rules_of_needs_and_recommendations_hold_on_many_runs() {
        let (mut cut, mut kinds) = (0, [0usize; 4]);
        for (depth, _, cap, obs) in runs() {
            for u in users(&obs) {
                let xs = of(depth, &obs, u);
                let (qs, x, fs, ns) = (queries(&xs), expertise(&xs), frustrations(&xs), needs(&xs));
                // empathy_needs_ranked, empathy_confidence_in_range, empathy_priority_never_low
                assert!(ns.windows(2).all(|w| w[0].conf >= w[1].conf));
                assert!(ns.iter().all(|n| (6..=9).contains(&n.conf) && priority(n.conf) >= 1));
                // empathy_guidance_iff_novice, empathy_advanced_need_iff, empathy_simplification_need_iff,
                // empathy_one_need_from_expertise
                assert_eq!(ns.iter().any(|n| n.kind == 0), x == 0);
                assert_eq!(ns.iter().any(|n| n.kind == 2), x >= 2 && count(&qs, 2) >= 2);
                assert_eq!(ns.iter().any(|n| n.kind == 3), x == 1 && count(&qs, 0) >= 3);
                assert!(ns.iter().filter(|n| n.kind != 1).count() <= 1);
                // empathy_recovery_exact, empathy_recovery_confidence
                for f in &fs {
                    assert_eq!(ns.iter().filter(|n| n.fr == Some(*f)).count(), usize::from(f.sev >= 2));
                }
                for n in &ns {
                    kinds[n.kind as usize] += 1;
                    match n.fr {
                        Some(f) => assert!(n.kind == 1 && fs.contains(&f) && n.conf == if f.sev >= 3 { 9 } else { 7 }),
                        None => assert!(n.kind != 1),
                    }
                }
                // equals in the order found: the needs are the raw ones, moved only past less certain ones
                let raw_needs = raw(&xs);
                for conf in 6..=9 {
                    let a: Vec<_> = ns.iter().filter(|n| n.conf == conf).collect();
                    let b: Vec<_> = raw_needs.iter().filter(|n| n.conf == conf).collect();
                    assert_eq!(a, b);
                }
                // empathy_recommendations_capped, _ranked, _are_needs, _keep_most_certain, _all_when_room
                let rs = recs(cap, &xs);
                assert!(rs.len() <= cap && rs[..] == ns[..rs.len()]);
                assert!(ns.len() > cap || rs == ns);
                assert!(ns[rs.len()..].iter().all(|c| rs.iter().all(|r| c.conf <= r.conf)));
                cut += usize::from(ns.len() > cap);
            }
        }
        assert!(cut > 50 && kinds.iter().all(|&k| k > 100), "needs are cut {cut} times, kinds {kinds:?}");
    }

    #[test]
    fn the_rules_of_the_profiles_hold_on_many_runs() {
        let mut ties = 0;
        for (depth, th, _, obs) in runs() {
            let ps = profiles(depth, th, &obs);
            let seen_last = |u: u32| last(&of(depth, &obs, u));
            // empathy_profiles_exact, empathy_unseen_has_no_profile
            for u in 0..5u32 {
                let known = obs.iter().any(|o| o.0 == u);
                assert_eq!(ps.contains(&u), known && of(depth, &obs, u).len() >= th);
                assert!(known || of(depth, &obs, u).is_empty());
            }
            // empathy_one_profile_per_user, empathy_profiles_ranked
            assert_eq!(dedup(&ps), ps);
            assert!(ps.windows(2).all(|w| seen_last(w[0]) >= seen_last(w[1])));
            // equals in the order they were first seen
            let order = users(&obs);
            let place = |u: u32| order.iter().position(|&v| v == u);
            for w in ps.windows(2) {
                if seen_last(w[0]) == seen_last(w[1]) {
                    ties += 1;
                    assert!(place(w[0]) < place(w[1]));
                }
            }
        }
        assert!(ties > 50, "users seen last at the same time are met: {ties}");
    }
}
