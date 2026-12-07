//! governor: a change to a primitive reaches exactly what a path along "is composed from by"
//! reaches; the cascade within a depth is each primitive so reached in 1 to depth steps, other than
//! the changed one, with the fewest steps; a deeper look loses nothing
//! (specs/level-8/governor/SPEC.md, cascadeDepth). Proofs: the `governor` section of
//! `proofs/lean/Uncode/Level8.lean`. This is the model they are about: names are numbers.
//!
//! And the life of a rule: a rule is made active, at version 1, with the next id; evolving an
//! active rule supersedes it and makes a new active rule at the next version; a deprecated or
//! superseded rule never changes again and no audit applies it; a conflict between at least two
//! different primitives is registered unresolved and resolving it is final; an audit finds exactly
//! the active rules a primitive breaks and is counted; a refused operation changes nothing and
//! announces nothing. A check is one of three kinds, where the Lean model takes any function.

pub struct Prim {
    pub name: u32,
    pub deps: Vec<u32>,
}

/// Breadth first, a step at a time: each name once, at its fewest steps, by distance then name.
pub fn cascade(g: &[Prim], root: u32, depth: usize) -> Vec<(u32, usize)> {
    let mut seen = vec![root];
    let mut frontier = vec![root];
    let mut out = Vec::new();
    for d in 1..=depth {
        let mut next = Vec::new();
        for &x in &frontier {
            for p in g.iter().filter(|p| p.deps.contains(&x)) {
                if !seen.contains(&p.name) {
                    seen.push(p.name);
                    next.push(p.name);
                    out.push((p.name, d));
                }
            }
        }
        frontier = next;
    }
    out.sort_by_key(|&(n, d)| (d, n));
    out
}

/// Whether a path of exactly `k` steps reaches `m` (GvReach in Lean), by brute force.
pub fn reach(g: &[Prim], root: u32, k: usize, m: u32) -> bool {
    if k == 0 {
        return m == root;
    }
    g.iter().filter(|p| p.name == m).any(|p| p.deps.iter().any(|&x| reach(g, root, k - 1, x)))
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum RuleStatus {
    Active,
    Deprecated,
    Superseded,
}

/// A rule's check, as when a primitive breaks it: under a score, always, or never.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Check {
    Below(u64),
    Always,
    Never,
}

/// A primitive under audit: its name and its score.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Audited {
    pub name: u32,
    pub score: u64,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Rule {
    pub id: usize,
    pub version: u32,
    pub status: RuleStatus,
    pub check: Check,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Conflict {
    pub id: usize,
    pub resolved: bool,
}

/// What a governor keeps: its rules and its conflicts, in the order they were made, and how many
/// audits it has run.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct State {
    pub rules: Vec<Rule>,
    pub conflicts: Vec<Conflict>,
    pub audits: usize,
}

/// What can be asked of a governor. `ok` is whether what came with the request was well formed (a
/// name that is not blank, a check that is a function, a description, words of resolution).
#[derive(Clone, Debug, PartialEq)]
pub enum Op {
    Add { ok: bool, check: Check },
    Evolve { id: usize, ok: bool, check: Check },
    Deprecate { id: usize },
    Register { prims: Vec<u32>, ok: bool },
    Resolve { id: usize, ok: bool },
    Audit { prims: Vec<Audited> },
}

pub fn fails(c: Check, p: &Audited) -> bool {
    match c {
        Check::Below(t) => p.score < t,
        Check::Always => true,
        Check::Never => false,
    }
}

pub fn find(s: &State, id: usize) -> Option<&Rule> {
    s.rules.iter().find(|r| r.id == id)
}

fn mark(rules: &mut [Rule], id: usize, st: RuleStatus) {
    for r in rules.iter_mut().filter(|r| r.id == id && r.status == RuleStatus::Active) {
        r.status = st;
    }
}

/// One operation: the new state, or nothing when it is refused.
pub fn try_op(s: &State, op: &Op) -> Option<State> {
    let mut t = s.clone();
    match op {
        Op::Add { ok, check } => {
            if !*ok {
                return None;
            }
            t.rules.push(Rule { id: s.rules.len() + 1, version: 1, status: RuleStatus::Active, check: *check });
        }
        Op::Evolve { id, ok, check } => {
            let r = find(s, *id)?;
            if r.status != RuleStatus::Active || !*ok {
                return None;
            }
            mark(&mut t.rules, *id, RuleStatus::Superseded);
            t.rules.push(Rule { id: s.rules.len() + 1, version: r.version + 1, status: RuleStatus::Active, check: *check });
        }
        Op::Deprecate { id } => {
            if find(s, *id)?.status != RuleStatus::Active {
                return None;
            }
            mark(&mut t.rules, *id, RuleStatus::Deprecated);
        }
        Op::Register { prims, ok } => {
            let different = (0..prims.len()).filter(|&i| !prims[..i].contains(&prims[i])).count();
            if different < 2 || !*ok {
                return None;
            }
            t.conflicts.push(Conflict { id: s.conflicts.len() + 1, resolved: false });
        }
        Op::Resolve { id, ok } => {
            let c = s.conflicts.iter().find(|c| c.id == *id)?;
            if c.resolved || !*ok {
                return None;
            }
            for c in t.conflicts.iter_mut().filter(|c| c.id == *id) {
                c.resolved = true;
            }
        }
        Op::Audit { .. } => t.audits += 1,
    }
    Some(t)
}

fn active(s: &State) -> impl Iterator<Item = &Rule> {
    s.rules.iter().filter(|r| r.status == RuleStatus::Active)
}

/// What an audit finds: each active rule a primitive breaks, with that primitive; primitive by
/// primitive and, for each, rule by rule.
pub fn findings(s: &State, prims: &[Audited]) -> Vec<(usize, Audited)> {
    prims.iter().flat_map(|p| active(s).filter(|r| fails(r.check, p)).map(|r| (r.id, *p))).collect()
}

/// How many checks of an audit passed.
pub fn passed(s: &State, prims: &[Audited]) -> usize {
    prims.iter().map(|p| active(s).filter(|r| !fails(r.check, p)).count()).sum()
}

/// What an operation announces: nothing when it is refused; an audit announces itself, then each
/// finding.
pub fn heard(s: &State, op: &Op) -> Vec<&'static str> {
    if try_op(s, op).is_none() {
        return Vec::new();
    }
    match op {
        Op::Add { .. } => vec!["rule:added"],
        Op::Evolve { .. } => vec!["rule:evolved"],
        Op::Deprecate { .. } => vec!["rule:deprecated"],
        Op::Register { .. } => vec!["conflict:registered"],
        Op::Resolve { .. } => vec!["conflict:resolved"],
        Op::Audit { prims } => {
            let mut out = vec!["audit:completed"];
            out.extend(findings(s, prims).iter().map(|_| "audit:finding"));
            out
        }
    }
}

pub fn count(s: &State, st: RuleStatus) -> usize {
    s.rules.iter().filter(|r| r.status == st).count()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_case_of_the_lean_runner() {
        let g = vec![
            Prim { name: 1, deps: vec![] },
            Prim { name: 2, deps: vec![1] },
            Prim { name: 3, deps: vec![2, 1] },
            Prim { name: 4, deps: vec![3] },
            Prim { name: 1, deps: vec![4] },
        ];
        assert_eq!(cascade(&g, 1, 2), vec![(2, 1), (3, 1), (4, 2)]);
        assert_eq!(cascade(&g, 4, 2), vec![(1, 1), (2, 2), (3, 2)]);
    }

    #[test]
    fn the_rules_hold_on_many_graphs() {
        for seed in 0..3000u64 {
            let x = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            let g: Vec<Prim> = (0..(x % 9))
                .map(|k| {
                    let y = x >> (k * 5 % 50);
                    Prim { name: (y % 8) as u32, deps: (0..(y / 8 % 4)).map(|j| ((y / 32 + j * 3) % 9) as u32).collect() }
                })
                .collect();
            let root = (x / 7 % 9) as u32;
            let depth = (x / 63 % 5) as usize;
            let c = cascade(&g, root, depth);
            for m in 0..9 {
                // governor_cascade_exact (with governor_root_not_affected: m = root is never in)
                let best = (1..=depth).find(|&d| reach(&g, root, d, m) && m != root && !(0..d).any(|j| reach(&g, root, j, m)));
                let got = c.iter().find(|&&(n, _)| n == m).map(|&(_, d)| d);
                assert_eq!(got, best, "seed {seed}, m {m}");
            }
            // governor_cascade_monotone
            let deeper = cascade(&g, root, depth + 2);
            assert!(c.iter().all(|e| deeper.contains(e)));
        }
    }

    fn a(name: u32, score: u64) -> Audited {
        Audited { name, score }
    }

    #[test]
    fn the_life_of_a_rule() {
        let s0 = State::default();
        assert_eq!(try_op(&s0, &Op::Add { ok: false, check: Check::Always }), None);
        let s1 = try_op(&s0, &Op::Add { ok: true, check: Check::Below(4) }).unwrap();
        assert_eq!(s1.rules, vec![Rule { id: 1, version: 1, status: RuleStatus::Active, check: Check::Below(4) }]);
        let s2 = try_op(&s1, &Op::Evolve { id: 1, ok: true, check: Check::Always }).unwrap();
        assert_eq!(s2.rules.iter().map(|r| (r.id, r.version, r.status)).collect::<Vec<_>>(),
            vec![(1, 1, RuleStatus::Superseded), (2, 2, RuleStatus::Active)]);
        // a superseded rule is not evolved or deprecated again, and a rule never made is refused too
        assert_eq!(try_op(&s2, &Op::Evolve { id: 1, ok: true, check: Check::Never }), None);
        assert_eq!(try_op(&s2, &Op::Deprecate { id: 1 }), None);
        assert_eq!(try_op(&s2, &Op::Deprecate { id: 7 }), None);
        // an audit applies the active rule only: the old check (under 4) no longer finds anything
        let prims = [a(1, 2), a(2, 9)];
        assert_eq!(findings(&s1, &prims), vec![(1, a(1, 2))]);
        assert_eq!(findings(&s2, &prims), vec![(2, a(1, 2)), (2, a(2, 9))]);
        assert_eq!(heard(&s2, &Op::Audit { prims: prims.to_vec() }), vec!["audit:completed", "audit:finding", "audit:finding"]);
        let s3 = try_op(&s2, &Op::Deprecate { id: 2 }).unwrap();
        assert!(findings(&s3, &prims).is_empty() && passed(&s3, &prims) == 0);
        // a conflict needs two different primitives; resolving is final
        assert_eq!(try_op(&s3, &Op::Register { prims: vec![2, 2], ok: true }), None);
        assert_eq!(try_op(&s3, &Op::Register { prims: vec![1, 2], ok: false }), None);
        let s4 = try_op(&s3, &Op::Register { prims: vec![2, 1, 2], ok: true }).unwrap();
        assert_eq!(try_op(&s4, &Op::Resolve { id: 1, ok: false }), None);
        let s5 = try_op(&s4, &Op::Resolve { id: 1, ok: true }).unwrap();
        assert_eq!(s5.conflicts, vec![Conflict { id: 1, resolved: true }]);
        assert_eq!(try_op(&s5, &Op::Resolve { id: 1, ok: true }), None);
        assert!(heard(&s5, &Op::Resolve { id: 1, ok: true }).is_empty());
    }

    #[test]
    fn the_rules_of_a_life_hold_on_many_runs() {
        let checks = [Check::Below(2), Check::Below(5), Check::Always, Check::Never];
        for seed in 0..4000u64 {
            let mut s = State::default();
            let mut audits = 0;
            for k in 0..(seed % 13) {
                let x = seed.wrapping_mul(6364136223846793005).wrapping_add(k * 1442695040888963407) >> 11;
                let check = checks[(x / 7 % 4) as usize];
                let id = (x / 28 % 5) as usize + 1;
                let ok = x / 140 % 5 != 0;
                let prims: Vec<Audited> = (0..x / 700 % 4).map(|j| a((x / 2800 + j) as u32 % 4, (x / 11200 + j * 3) % 8)).collect();
                let op = match x % 7 {
                    0 | 1 => Op::Add { ok, check },
                    2 => Op::Evolve { id, ok, check },
                    3 => Op::Deprecate { id },
                    4 => Op::Register { prims: prims.iter().map(|p| p.name).collect(), ok },
                    5 => Op::Resolve { id, ok },
                    _ => Op::Audit { prims: prims.clone() },
                };
                let said = heard(&s, &op);
                let Some(t) = try_op(&s, &op) else {
                    // governor_refused_changes_nothing, governor_refused_is_silent
                    assert!(said.is_empty());
                    continue;
                };
                // governor_inactive_for_good: a rule that is no longer active is kept as it is
                assert!(s.rules.iter().filter(|r| r.status != RuleStatus::Active).all(|r| t.rules.contains(r)));
                // governor_resolve_final
                assert!(s.conflicts.iter().filter(|c| c.resolved).all(|c| t.conflicts.contains(c)));
                match &op {
                    // governor_add_counts
                    Op::Add { .. } => assert_eq!(count(&t, RuleStatus::Active), count(&s, RuleStatus::Active) + 1),
                    // governor_evolve_next_version, governor_evolve_counts
                    Op::Evolve { id, .. } => {
                        assert_eq!(t.rules.last().unwrap().version, find(&s, *id).unwrap().version + 1);
                        assert_eq!(find(&t, *id).unwrap().status, RuleStatus::Superseded);
                        assert_eq!(count(&t, RuleStatus::Active), count(&s, RuleStatus::Active));
                        assert_eq!(count(&t, RuleStatus::Superseded), count(&s, RuleStatus::Superseded) + 1);
                    }
                    // governor_deprecate_counts
                    Op::Deprecate { .. } => {
                        assert_eq!(count(&t, RuleStatus::Active) + 1, count(&s, RuleStatus::Active));
                        assert_eq!(count(&t, RuleStatus::Deprecated), count(&s, RuleStatus::Deprecated) + 1);
                    }
                    Op::Audit { prims } => {
                        audits += 1;
                        let found = findings(&s, prims);
                        // governor_audit_exact, governor_inactive_never_applied
                        for r in &s.rules {
                            for p in prims {
                                assert_eq!(found.contains(&(r.id, *p)), r.status == RuleStatus::Active && fails(r.check, p));
                            }
                        }
                        // governor_audit_counts, governor_audit_announces
                        assert_eq!(passed(&s, prims) + found.len(), prims.len() * count(&s, RuleStatus::Active));
                        assert_eq!(said.len(), 1 + found.len());
                        assert_eq!((&t.rules, &t.conflicts), (&s.rules, &s.conflicts));
                    }
                    _ => {}
                }
                assert_eq!(said.len() == 1, !matches!(op, Op::Audit { .. }) || findings(&s, &prims).is_empty());
                s = t;
                // governor_ids_in_order
                assert!(s.rules.iter().enumerate().all(|(i, r)| r.id == i + 1));
                assert!(s.conflicts.iter().enumerate().all(|(i, c)| c.id == i + 1));
                // governor_status_rules_add_up, governor_audits_counted
                assert_eq!(count(&s, RuleStatus::Active) + count(&s, RuleStatus::Deprecated) + count(&s, RuleStatus::Superseded), s.rules.len());
                assert_eq!(s.audits, audits);
            }
        }
    }
}
