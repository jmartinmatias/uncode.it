//! api-gateway: refused while stopped, auth first, a sliding window per client, a cache per
//! identity (specs/level-4/api-gateway/SPEC.md). Proofs: the `gateway` section of
//! `proofs/lean/Uncode/Level4.lean`. This is the model they are about.

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Req {
    pub t: u64,
    pub client: u32,
    pub user: Option<u32>,
    pub get: bool,
    pub path: u32,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Out {
    Unavailable,
    Health,
    Unauthorized,
    Limited,
    Cached,
    NotFound,
    Failed,
    Fresh,
}

pub struct Cfg {
    pub max: usize,
    pub window: u64,
    pub ttl: u64,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct State {
    pub running: bool,
    pub admitted: Vec<(u32, u64)>,
    pub cache: Vec<((u32, u32), u64)>,
}

fn routed(p: u32) -> bool {
    (1..=3).contains(&p)
}

pub fn in_window(c: &Cfg, st: &State, client: u32, t: u64) -> usize {
    st.admitted.iter().filter(|(k, at)| *k == client && t < at + c.window).count()
}

pub fn step(c: &Cfg, st: &mut State, r: Req) -> Out {
    if !st.running {
        return Out::Unavailable;
    }
    if r.path == 0 {
        return Out::Health;
    }
    // The window comes before the user is looked at, and a request with no user counts in it
    // (Lean gStep as of 6 Dec 2026: gateway_refused_logins_are_limited).
    if c.max <= in_window(c, st, r.client, r.t) {
        return Out::Limited;
    }
    st.admitted.push((r.client, r.t));
    let Some(u) = r.user else { return Out::Unauthorized };
    let fresh = st.cache.iter().any(|(k, at)| *k == (r.path, u) && r.t < at + c.ttl);
    if r.get && fresh {
        Out::Cached
    } else if !routed(r.path) {
        Out::NotFound
    } else if r.path == 3 {
        Out::Failed
    } else {
        if r.get {
            st.cache.push(((r.path, u), r.t));
        }
        Out::Fresh
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn req(seed: u64, i: u64) -> Req {
        let x = seed * 7 + i * 11;
        Req { t: i * (seed % 4), client: (x % 3) as u32, user: if x.is_multiple_of(6) { None } else { Some((x % 2 + 1) as u32) }, get: !x.is_multiple_of(4), path: (x % 5) as u32 }
    }

    #[test]
    fn the_rules_hold_on_many_runs() {
        for seed in 0..3000u64 {
            let c = Cfg { max: (seed % 3) as usize + 1, window: 5, ttl: 1_000_000 };
            let mut st = State { running: true, ..Default::default() };
            for i in 0..(seed % 12) {
                let before = st.clone();
                let r = req(seed, i);
                let out = step(&c, &mut st, r);
                match out {
                    // gateway_auth_comes_first, gateway_refused_logins_are_limited: no answer is
                    // looked up or stored, and the request counts in the window
                    Out::Unauthorized => {
                        assert_eq!(st.cache, before.cache);
                        assert_eq!(st.admitted.len(), before.admitted.len() + 1);
                        assert!(in_window(&c, &st, r.client, r.t) <= c.max);
                    }
                    // gateway_window_holds
                    Out::Limited => assert_eq!(st, before),
                    // gateway_cache_is_per_identity
                    Out::Cached => {
                        let u = r.user.unwrap();
                        assert!(r.get && before.cache.iter().any(|(k, _)| *k == (r.path, u)));
                    }
                    // gateway_failure_not_cached
                    Out::Failed => assert_eq!(st.cache, before.cache),
                    _ => {}
                }
                if matches!(out, Out::Cached | Out::NotFound | Out::Failed | Out::Fresh) {
                    assert!(in_window(&c, &st, r.client, r.t) <= c.max);
                }
            }
            // gateway_stopped_refuses
            st.running = false;
            let before = st.clone();
            assert_eq!(step(&c, &mut st, req(seed, 99)), Out::Unavailable);
            assert_eq!(st, before);
        }
    }
}
