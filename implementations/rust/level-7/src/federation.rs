//! federation: a factory with no name, a name already in the pool, no language or a full pool is
//! refused; a request goes to the first eligible factory (online, speaks the language) with the best
//! score, and nowhere only when none is eligible, whatever the load; the route adds one build to
//! that factory only; a health check makes the factories that fail degraded and the others healthy
//! (specs/level-7/federation/SPEC.md). Proofs: the `federation` section of
//! `proofs/lean/Uncode/Level7.lean`. This is the model they are about: names, languages, levels and
//! domains are numbers, name 0 is the empty name and domain 0 is none.

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Health {
    Healthy,
    Degraded,
    Offline,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Strategy {
    Capability,
    Load,
    Domain,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Fac {
    pub name: u32,
    pub langs: Vec<u32>,
    pub levels: Vec<u32>,
    pub domain: u32,
    pub health: Health,
    pub builds: i64,
}

#[derive(Clone, Copy, Debug)]
pub struct Req {
    pub lang: u32,
    pub level: u32,
    pub domain: u32,
}

pub fn valid(max: usize, pool: &[Fac], f: &Fac) -> bool {
    f.name != 0 && !pool.iter().any(|g| g.name == f.name) && !f.langs.is_empty() && pool.len() < max
}

pub fn add(max: usize, pool: &mut Vec<Fac>, f: &Fac) -> bool {
    let ok = valid(max, pool, f);
    if ok {
        pool.push(Fac { health: Health::Healthy, builds: 0, ..f.clone() });
    }
    ok
}

pub fn remove(pool: &mut Vec<Fac>, n: u32) -> bool {
    let had = pool.iter().any(|f| f.name == n);
    pool.retain(|f| f.name != n);
    had
}

pub fn eligible(r: &Req, f: &Fac) -> bool {
    f.health != Health::Offline && f.langs.contains(&r.lang)
}

pub fn score(s: Strategy, r: &Req, f: &Fac) -> i64 {
    let mut x = 10;
    if f.levels.contains(&r.level) {
        x += 10;
    }
    if r.domain != 0 && f.domain == r.domain {
        x += if s == Strategy::Domain { 40 } else { 20 };
    }
    if f.health == Health::Degraded {
        x -= 5;
    }
    if s == Strategy::Load {
        x -= f.builds;
    }
    x
}

/// The index of the first eligible factory with the best score.
pub fn select(s: Strategy, r: &Req, pool: &[Fac]) -> Option<usize> {
    let mut best: Option<usize> = None;
    for (i, f) in pool.iter().enumerate() {
        if eligible(r, f) && best.is_none_or(|b| score(s, r, f) > score(s, r, &pool[b])) {
            best = Some(i);
        }
    }
    best
}

pub fn route(s: Strategy, r: &Req, pool: &mut [Fac]) -> Option<u32> {
    let i = select(s, r, pool)?;
    pool[i].builds += 1;
    Some(pool[i].name)
}

pub fn health_check(pool: &mut [Fac], fails: &[u32]) {
    for f in pool.iter_mut() {
        f.health = if fails.contains(&f.name) { Health::Degraded } else { Health::Healthy };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fac(name: u32, langs: Vec<u32>, levels: Vec<u32>, domain: u32) -> Fac {
        Fac { name, langs, levels, domain, health: Health::Healthy, builds: 0 }
    }

    #[test]
    fn the_case_of_the_lean_runner() {
        let mut pool = Vec::new();
        assert!(add(2, &mut pool, &fac(1, vec![3, 4], vec![0, 1], 5)));
        assert!(add(2, &mut pool, &fac(2, vec![3], vec![1], 0)));
        assert!(!add(2, &mut pool, &fac(1, vec![3], vec![], 0)));
        assert!(!add(2, &mut pool, &fac(4, vec![3], vec![0], 0)));
        let r = Req { lang: 3, level: 1, domain: 0 };
        let got: Vec<_> = (0..3).map(|_| route(Strategy::Load, &r, &mut pool)).collect();
        assert_eq!(got, vec![Some(1), Some(2), Some(1)]);
        health_check(&mut pool, &[2]);
        assert_eq!(pool[1].health, Health::Degraded);
        assert!(remove(&mut pool, 2) && !remove(&mut pool, 9));
        assert_eq!(route(Strategy::Load, &Req { lang: 7, level: 0, domain: 0 }, &mut pool), None);
    }

    #[test]
    fn the_rules_hold_on_many_pools() {
        let strategies = [Strategy::Capability, Strategy::Load, Strategy::Domain];
        for seed in 0..20000u32 {
            let s = strategies[(seed % 3) as usize];
            let max = [1, 2, 3, 100][(seed / 3 % 4) as usize];
            let mut pool: Vec<Fac> = Vec::new();
            for k in 0..(seed % 17) {
                let x = seed.wrapping_mul(37).wrapping_add(k * 13);
                match x % 6 {
                    0 | 1 => {
                        let f = fac(x / 7 % 6, (0..x % 3).map(|j| (x + j) % 3).collect(), (0..x / 5 % 3).map(|j| (x + j) % 3).collect(), x / 11 % 3);
                        let before = pool.clone();
                        let ok = add(max, &mut pool, &f);
                        // federation_add, federation_add_keeps
                        assert_eq!(ok, valid(max, &before, &f));
                        if !ok {
                            assert_eq!(pool, before);
                        }
                        assert!(pool.len() <= max);
                        let mut names: Vec<_> = pool.iter().map(|f| f.name).collect();
                        names.sort();
                        names.dedup();
                        assert_eq!(names.len(), pool.len());
                    }
                    2 => {
                        let fails: Vec<u32> = (0..x % 3).map(|j| (x + j) % 6).collect();
                        health_check(&mut pool, &fails);
                        // federation_broadcast
                        assert!(pool.iter().all(|f| (f.health == Health::Degraded) == fails.contains(&f.name)));
                        // the model has an offline state that no operation of the spec reaches; set one
                        if x % 4 == 0 {
                            let n = pool.len();
                            if n > 0 {
                                pool[(x as usize / 4) % n].health = Health::Offline;
                            }
                        }
                    }
                    3 => {
                        let n = x % 6;
                        let before = pool.clone();
                        // federation_remove
                        assert_eq!(remove(&mut pool, n), before.iter().any(|f| f.name == n));
                        assert!(pool.iter().all(|f| f.name != n));
                        assert_eq!(pool.len() + before.iter().filter(|f| f.name == n).count(), before.len());
                    }
                    _ => {
                        let r = Req { lang: x % 3, level: x / 3 % 3, domain: x / 9 % 3 };
                        // federation_route_best: an offline factory is never chosen
                        assert!(select(s, &r, &pool).is_none_or(|i| pool[i].health != Health::Offline));
                        let before = pool.clone();
                        let total: i64 = before.iter().map(|f| f.builds).sum();
                        match route(s, &r, &mut pool) {
                            // federation_route_none_iff
                            None => {
                                assert!(before.iter().all(|f| !eligible(&r, f)));
                                assert_eq!(pool, before);
                            }
                            Some(n) => {
                                let i = before.iter().position(|f| f.name == n).unwrap();
                                let c = &before[i];
                                // federation_route_best and federation_route_ties_to_first
                                assert!(eligible(&r, c));
                                assert!(before.iter().all(|g| !eligible(&r, g) || score(s, &r, g) <= score(s, &r, c)));
                                assert!(before[..i].iter().all(|g| !eligible(&r, g) || score(s, &r, g) < score(s, &r, c)));
                                // federation_domain_match_wins
                                if s != Strategy::Load && r.domain != 0 && before.iter().any(|g| eligible(&r, g) && g.domain == r.domain) {
                                    assert_eq!(c.domain, r.domain);
                                }
                                // federation_route_counts
                                assert_eq!(pool.iter().map(|f| f.builds).sum::<i64>(), total + 1);
                                assert_eq!(pool[i].builds, c.builds + 1);
                            }
                        }
                    }
                }
            }
        }
    }
}
