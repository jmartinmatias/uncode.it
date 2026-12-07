//! auth-system: sessions that end for good, refusal by default, a lockout per user
//! (specs/level-4/auth-system/SPEC.md). Proofs: the `auth` section of
//! `proofs/lean/Uncode/Level4.lean`. This is the model they are about: a good login opens a session
//! ending at `t + ttl`; `max` wrong passwords in a row lock that user out until `t + lock`, and the
//! count starts again; a session can be revoked, or refreshed while open; a session may act while
//! open when one of its roles lists the action or `*`.

use std::collections::HashMap;

#[derive(Clone, Debug, PartialEq)]
pub struct Sess {
    pub user: u32,
    pub roles: Vec<u32>,
    pub ends: u64,
    pub open: bool,
}

pub struct Cfg {
    pub ttl: u64,
    pub max: u32,
    pub lock: u64,
    pub perms: fn(u32) -> Vec<&'static str>,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct State {
    pub sess: Vec<Sess>,
    fails: HashMap<u32, u32>,
    locked_until: HashMap<u32, u64>,
    last_fail: HashMap<u32, u64>,
}

/// The wrong passwords still counted against a user at `t`: none once a quiet period as long as
/// the lockout has passed since the last one (Lean `aCount`, decided 30 Nov 2026).
pub fn counted(c: &Cfg, st: &State, u: u32, t: u64) -> u32 {
    if st.last_fail.get(&u).unwrap_or(&0) + c.lock <= t {
        0
    } else {
        *st.fails.get(&u).unwrap_or(&0)
    }
}

pub enum Op {
    Login(u32, bool, u64),
    Revoke(usize),
    Refresh(usize, u64),
}

pub fn live(st: &State, id: usize, t: u64) -> bool {
    st.sess.get(id).is_some_and(|s| s.open && t <= s.ends)
}

/// Is this user locked out at `t`? A login then changes nothing (Lean `t < st.lockedUntil user`).
pub fn locked(st: &State, u: u32, t: u64) -> bool {
    t < *st.locked_until.get(&u).unwrap_or(&0)
}

pub fn step(c: &Cfg, st: &mut State, op: &Op) {
    match *op {
        Op::Login(u, good, t) => {
            if locked(st, u, t) {
                return;
            }
            if good {
                st.sess.push(Sess { user: u, roles: vec![u], ends: t + c.ttl, open: true });
                st.fails.insert(u, 0);
            } else {
                let n = counted(c, st, u, t) + 1;
                st.last_fail.insert(u, t);
                if n >= c.max {
                    st.fails.insert(u, 0);
                    st.locked_until.insert(u, t + c.lock);
                } else {
                    st.fails.insert(u, n);
                }
            }
        }
        Op::Revoke(id) => {
            if let Some(s) = st.sess.get_mut(id) {
                s.open = false;
            }
        }
        Op::Refresh(id, t) => {
            if live(st, id, t) {
                let s = st.sess[id].clone();
                st.sess[id].open = false;
                st.sess.push(Sess { user: s.user, roles: s.roles, ends: t + c.ttl, open: true });
            }
        }
    }
}

pub fn may(c: &Cfg, st: &State, id: usize, act: &str, t: u64) -> bool {
    live(st, id, t) && st.sess[id].roles.iter().any(|r| (c.perms)(*r).iter().any(|p| *p == act || *p == "*"))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn perms(r: u32) -> Vec<&'static str> {
        if r == 0 { vec!["*"] } else { vec!["read"] }
    }
    fn none(_: u32) -> Vec<&'static str> {
        vec![]
    }

    fn ops(seed: u64, n: usize) -> Vec<Op> {
        (0..n as u64)
            .map(|i| match (seed * 7 + i * 13) % 10 {
                x if x < 5 => Op::Login((x % 2) as u32, x < 3, i * 3),
                x if x < 7 => Op::Revoke(((seed + i) % 4) as usize),
                _ => Op::Refresh(((seed + i) % 4) as usize, i * 3),
            })
            .collect()
    }

    #[test]
    fn the_rules_hold_on_many_runs() {
        for seed in 0..2000u64 {
            let c = Cfg { ttl: 10, max: (seed % 3) as u32 + 1, lock: 7, perms };
            let mut st = State::default();
            for o in ops(seed, (seed % 10) as usize) {
                step(&c, &mut st, &o);
            }
            for id in 0..st.sess.len() {
                for t in [0u64, 5, 12, 40] {
                    // auth_expired_never_acts
                    if st.sess[id].ends < t {
                        assert!(!may(&c, &st, id, "read", t));
                    }
                }
                // auth_revoked_never_acts
                let mut after = st.clone();
                step(&c, &mut after, &Op::Revoke(id));
                for o in ops(seed + 1, 6) {
                    step(&c, &mut after, &o);
                }
                assert!(!may(&c, &after, id, "read", 0));
                // auth_refresh_ends_the_old
                if live(&st, id, 1) {
                    let mut r = st.clone();
                    step(&c, &mut r, &Op::Refresh(id, 1));
                    assert!(!r.sess[id].open && r.sess.last().unwrap().open);
                }
            }
            // auth_refuses_by_default
            let empty = Cfg { ttl: 10, max: 3, lock: 7, perms: none };
            assert!((0..st.sess.len()).all(|id| !may(&empty, &st, id, "read", 0)));
            // auth_locked_out_cannot_log_in, auth_lockout_is_per_user
            let until = *st.locked_until.get(&1).unwrap_or(&0);
            if until > 0 {
                let mut l = st.clone();
                step(&c, &mut l, &Op::Login(1, true, until - 1));
                assert_eq!(l, st);
            }
            let one = Cfg { ttl: 10, max: 1, lock: 7, perms };
            let mut p = st.clone();
            step(&one, &mut p, &Op::Login(1, false, 1000));
            assert_eq!(p.locked_until.get(&1), Some(&1007));
            assert_eq!(p.locked_until.get(&0), st.locked_until.get(&0));
            // auth_quiet_period_forgets: after a quiet period as long as the lockout, the next wrong
            // password counts as the first; auth_counts_while_tried: before that, every one is counted
            let three = Cfg { ttl: 10, max: 3, lock: 7, perms };
            let mut q = State::default();
            step(&three, &mut q, &Op::Login(5, false, 100));
            step(&three, &mut q, &Op::Login(5, false, 103));
            assert_eq!(q.fails.get(&5), Some(&2));
            let mut later = q.clone();
            step(&three, &mut later, &Op::Login(5, false, 110));
            assert_eq!((later.fails.get(&5), later.locked_until.get(&5)), (Some(&1), None));
            let mut soon = q.clone();
            step(&three, &mut soon, &Op::Login(5, false, 109));
            assert_eq!(soon.locked_until.get(&5), Some(&116));
            // locked: from the wrong password that reaches `max` until the lockout ends, not after
            assert!(locked(&soon, 5, 109) && locked(&soon, 5, 115) && !locked(&soon, 5, 116) && !locked(&soon, 6, 109));
            assert!(!locked(&q, 5, 103));
        }
    }
}
