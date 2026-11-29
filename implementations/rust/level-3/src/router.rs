//! router: the first route that fits the input, a fallback, routers mounted in routers
//! (specs/level-3/router/SPEC.md). Proofs: the `router` section of
//! `proofs/lean/Uncode/Level3.lean`. This is the model they are about: a path is the list of its
//! segments after the first `/`; a pattern is literals and parameters, a parameter fitting one
//! segment that is not empty and passes its check; a route is a pattern with a handler or a router
//! mounted at a prefix.

#[derive(Clone, Debug, PartialEq)]
pub enum Seg {
    Lit(&'static str),
    Par(&'static str, bool),
}

#[derive(Clone, Debug, PartialEq)]
pub enum Route {
    Path(Vec<Seg>, u32),
    Mount(Vec<&'static str>, Vec<Route>, Option<u32>),
}

pub type Params = Vec<(&'static str, String)>;

fn digits(v: &str) -> bool {
    v.bytes().all(|b| b.is_ascii_digit())
}

pub fn segs(ps: &[Seg], xs: &[&str]) -> Option<Params> {
    if ps.len() != xs.len() {
        return None;
    }
    let mut out = vec![];
    for (p, x) in ps.iter().zip(xs) {
        match p {
            Seg::Lit(s) if s == x => {}
            Seg::Par(n, d) if !x.is_empty() && (!d || digits(x)) => out.push((*n, x.to_string())),
            _ => return None,
        }
    }
    Some(out)
}

pub fn find(rs: &[Route], fb: Option<u32>, xs: &[&str]) -> Option<(u32, Params)> {
    for r in rs {
        match r {
            Route::Path(ps, h) => {
                if let Some(p) = segs(ps, xs) {
                    return Some((*h, p));
                }
            }
            Route::Mount(pre, sub, sfb) => {
                if xs.starts_with(pre) {
                    let rest: Vec<&str> = if xs.len() == pre.len() { vec![""] } else { xs[pre.len()..].to_vec() };
                    if let Some(m) = find(sub, *sfb, &rest) {
                        return Some(m);
                    }
                }
            }
        }
    }
    fb.map(|h| (h, vec![]))
}

#[cfg(test)]
mod tests {
    use super::*;

    const VALUES: [&str; 4] = ["a", "7", "", "api"];

    fn pattern(code: u32, n: usize) -> Vec<Seg> {
        (0..n as u32)
            .map(|i| match code / 4u32.pow(i) % 4 {
                0 => Seg::Lit("a"),
                1 => Seg::Lit("api"),
                2 => Seg::Par(["x0", "x1", "x2"][i as usize], false),
                _ => Seg::Par(["x0", "x1", "x2"][i as usize], true),
            })
            .collect()
    }

    fn paths() -> Vec<Vec<&'static str>> {
        let mut all = vec![vec![]];
        for n in 1..=3u32 {
            for code in 0..4u32.pow(n) {
                all.push((0..n).map(|i| VALUES[(code / 4u32.pow(i) % 4) as usize]).collect());
            }
        }
        all
    }

    #[test]
    fn the_rules_hold_for_short_patterns_and_paths() {
        for n in 0..=3usize {
            for code in 0..4u32.pow(n as u32) {
                let p = pattern(code, n);
                let other = vec![Route::Path(vec![Seg::Par("y", false)], 9)];
                for xs in paths() {
                    let m = segs(&p, &xs);
                    let mut rs = vec![Route::Path(p.clone(), 1)];
                    rs.extend(other.iter().cloned());
                    match &m {
                        // router_first_match_wins
                        Some(ps) => assert_eq!(find(&rs, Some(5), &xs), Some((1, ps.clone()))),
                        // router_skips_what_does_not_fit
                        None => assert_eq!(find(&rs, Some(5), &xs), find(&other, Some(5), &xs)),
                    }
                    // router_params_checked
                    if let Some(ps) = &m {
                        assert!(ps.iter().all(|(_, v)| !v.is_empty() && xs.contains(&v.as_str())));
                    }
                    // router_fallback
                    if find(&rs, None, &xs).is_none() {
                        assert_eq!(find(&rs, Some(5), &xs), Some((5, vec![])));
                    }
                    // router_mount_outside, router_mounted_fallback_keeps_its_prefix
                    let mounted = Route::Mount(vec!["api"], rs.clone(), Some(7));
                    if xs.first() != Some(&"api") {
                        assert_eq!(find(std::slice::from_ref(&mounted), Some(5), &xs), Some((5, vec![])));
                    } else {
                        let mut more = vec![mounted.clone()];
                        more.extend(rs.iter().cloned());
                        assert_eq!(find(&more, None, &xs), find(&[mounted], Some(5), &xs));
                    }
                }
                // router_exact
                if p.iter().all(|s| matches!(s, Seg::Lit(_))) {
                    let own: Vec<&str> = p.iter().map(|s| if let Seg::Lit(l) = s { *l } else { "" }).collect();
                    for xs in paths() {
                        assert_eq!(segs(&p, &xs) == Some(vec![]), xs == own);
                    }
                }
            }
        }
    }
}
