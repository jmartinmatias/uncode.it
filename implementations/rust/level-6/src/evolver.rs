//! evolver: the variant wins only by more than the threshold, a regression is a brick that drops by
//! more than it, a strategy is applied only after its last experiment was a win
//! (specs/level-6/evolver/SPEC.md). Proofs: the `evolver` section of
//! `proofs/lean/Uncode/Level6.lean`. This is the model they are about: hundredths, exact.

#[derive(Clone, Copy, Debug)]
pub struct Res {
    pub brick: u32,
    pub ok: bool,
    pub score: Option<i64>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Winner {
    Control,
    Variant,
    Tie,
}

pub fn score(r: &Res) -> i64 {
    r.score.unwrap_or(if r.ok { 100 } else { 0 })
}

fn sum(rs: &[Res]) -> i64 {
    rs.iter().map(score).sum()
}

/// `improvement × scale`, exactly; an empty side counts as 0.
pub fn gap(c: &[Res], v: &[Res]) -> i64 {
    match (c.len(), v.len()) {
        (0, 0) => 0,
        (0, _) => sum(v),
        (_, 0) => -sum(c),
        (nc, nv) => sum(v) * nc as i64 - sum(c) * nv as i64,
    }
}

pub fn scale(c: &[Res], v: &[Res]) -> i64 {
    match (c.len(), v.len()) {
        (0, 0) => 1,
        (0, nv) => nv as i64,
        (nc, 0) => nc as i64,
        (nc, nv) => (nc * nv) as i64,
    }
}

pub fn winner(thr: i64, c: &[Res], v: &[Res]) -> Winner {
    let (g, s) = (gap(c, v), thr * scale(c, v));
    if g > s {
        Winner::Variant
    } else if g < -s {
        Winner::Control
    } else {
        Winner::Tie
    }
}

pub fn regressions(thr: i64, c: &[Res], v: &[Res]) -> Vec<u32> {
    c.iter()
        .filter_map(|r| v.iter().find(|w| w.brick == r.brick).filter(|w| score(r) - score(w) > thr).map(|_| r.brick))
        .collect()
}

/// A strategy is applied only when the last experiment of its hypothesis was a win of the variant.
pub fn apply(history: &[(u32, Winner)], name: u32) -> bool {
    history.iter().rev().find(|(n, _)| *n == name).is_some_and(|(_, w)| *w == Winner::Variant)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn r(brick: u32, ok: bool, score: Option<i64>) -> Res {
        Res { brick, ok, score }
    }

    #[test]
    fn the_line_of_the_lean_runner() {
        let e1 = (vec![r(0, true, Some(70)), r(1, true, None)], vec![r(0, true, Some(80)), r(1, true, None)]);
        assert_eq!((winner(10, &e1.0, &e1.1), gap(&e1.0, &e1.1), scale(&e1.0, &e1.1)), (Winner::Tie, 20, 4));
        let e2 = (vec![r(0, true, Some(80))], vec![r(0, true, Some(70))]);
        assert_eq!((winner(10, &e2.0, &e2.1), gap(&e2.0, &e2.1)), (Winner::Tie, -10));
        assert!(regressions(10, &e2.0, &e2.1).is_empty());
        assert_eq!(winner(10, &[], &[r(0, true, Some(50))]), Winner::Variant);
    }

    #[test]
    fn the_rules_hold_on_many_experiments() {
        for seed in 0..20000u64 {
            let side = |x: u64, n: u64| -> Vec<Res> {
                (0..n).map(|b| r(b as u32, !(x + b).is_multiple_of(3), if (x + b).is_multiple_of(4) { None } else { Some(((x * 7 + b * 31) % 101) as i64) })).collect()
            };
            let (c, v) = (side(seed, seed % 4), side(seed * 3 + 1, (seed + 1) % 4));
            let thr = (seed % 3 * 10) as i64;
            let w = winner(thr, &c, &v);
            let s = thr * scale(&c, &v);
            // evolver_winner_needs_the_threshold
            assert_eq!(w == Winner::Variant, gap(&c, &v) > s);
            if w == Winner::Control {
                assert!(gap(&c, &v) < -s);
            }
            assert_eq!(w == Winner::Tie, -s <= gap(&c, &v) && gap(&c, &v) <= s);
            // evolver_same_is_tie
            assert_eq!(winner(thr, &c, &c), Winner::Tie);
            // evolver_regression_is_a_drop
            for b in regressions(thr, &c, &v) {
                let rr = c.iter().find(|x| x.brick == b).unwrap();
                let ww = v.iter().find(|x| x.brick == b).unwrap();
                assert!(score(rr) - score(ww) > thr);
            }
            // evolver_apply_needs_the_last_win
            let hist = vec![(0, Winner::Variant), (0, w)];
            assert_eq!(apply(&hist, 0), w == Winner::Variant);
        }
    }
}
