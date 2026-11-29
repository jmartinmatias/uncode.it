//! event-bus: topics with wildcards, fan-out in order, retries and the dead letter
//! (specs/level-4/event-bus/SPEC.md). Proofs: the `eventbus` section of
//! `proofs/lean/Uncode/Level4.lean`. This is the model they are about: `*` is exactly one part,
//! `**` one part or more, never empty; a subscription gets each matching event in the order
//! published (the first only, when it is for one event); a handler is tried up to
//! `max_retries + 1` times, then the dead letter.

/// Does a pattern match a topic, part by part between dots.
pub fn matches(pattern: &str, topic: &str) -> bool {
    fn go(ps: &[&str], ts: &[&str]) -> bool {
        match (ps.first(), ts.first()) {
            (None, None) => true,
            (None, _) | (_, None) => false,
            (Some(&"**"), Some(x)) => !x.is_empty() && (go(&ps[1..], &ts[1..]) || go(ps, &ts[1..])),
            (Some(&"*"), Some(x)) => !x.is_empty() && go(&ps[1..], &ts[1..]),
            (Some(p), Some(x)) => p == x && go(&ps[1..], &ts[1..]),
        }
    }
    let ps: Vec<&str> = pattern.split('.').collect();
    let ts: Vec<&str> = topic.split('.').collect();
    go(&ps, &ts)
}

/// One handler on one event that fails `k` times: (delivered, tries).
pub fn attempt(max_retries: u32, k: u32) -> (bool, u32) {
    if k <= max_retries { (true, k + 1) } else { (false, max_retries + 1) }
}

/// A delivery: (subscription, event, delivered, tries).
pub type Delivery = (usize, usize, bool, u32);

/// Publish the topics in order to the subscriptions `(pattern, once)`.
pub fn run(max_retries: u32, fails: impl Fn(usize, usize) -> u32, subs: &[(&str, bool)], topics: &[&str]) -> Vec<Delivery> {
    let mut active = vec![true; subs.len()];
    let mut out = vec![];
    for (i, t) in topics.iter().enumerate() {
        for (j, (p, once)) in subs.iter().enumerate() {
            if active[j] && matches(p, t) {
                let (ok, n) = attempt(max_retries, fails(j, i));
                out.push((j, i, ok, n));
                if *once {
                    active[j] = false;
                }
            }
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    const TOPICS: [&str; 8] = ["user.a", "user.a.b", "user.", "user", "user..b", "a.b", "us*r.a", "x"];
    const PATTERNS: [&str; 7] = ["user.*", "user.**", "**", "*", "us*r.a", "*.b", "user.a"];

    #[test]
    fn the_rules_hold() {
        // bus_star_is_one_part, bus_double_star_is_one_part_or_more, bus_exact_matches_only_itself
        for t in TOPICS {
            let parts: Vec<&str> = t.split('.').collect();
            assert_eq!(matches("user.*", t), parts.len() == 2 && parts[0] == "user" && !parts[1].is_empty());
            assert_eq!(matches("user.**", t), parts.len() >= 2 && parts[0] == "user" && parts[1..].iter().all(|x| !x.is_empty()));
            for u in TOPICS {
                if !u.contains('*') {
                    assert_eq!(matches(u, t), u == t);
                }
            }
        }
        // bus_retry_then_dead_letter
        for r in 0..4 {
            for k in 0..6 {
                assert_eq!(attempt(r, k), if k <= r { (true, k + 1) } else { (false, r + 1) });
            }
        }
        // bus_fanout_in_order, bus_once_at_most_one
        for seed in 0..500usize {
            let subs: Vec<(&str, bool)> = (0..(seed % 4) + 1).map(|j| (PATTERNS[(seed + j * 3) % 7], (seed + j) % 5 == 0)).collect();
            let topics: Vec<&str> = (0..seed % 9).map(|i| TOPICS[(seed * 7 + i * 3) % 8]).collect();
            let log = run(1, |j, i| ((7 * j + 3 * i + seed) % 4) as u32, &subs, &topics);
            for (j, (p, once)) in subs.iter().enumerate() {
                let mine: Vec<usize> = log.iter().filter(|d| d.0 == j).map(|d| d.1).collect();
                let mut want: Vec<usize> = (0..topics.len()).filter(|&i| matches(p, topics[i])).collect();
                if *once {
                    want.truncate(1);
                }
                assert_eq!(mine, want);
            }
        }
    }
}
