//! middleware: layers around a handler, each before and after the next
//! (specs/level-3/middleware/SPEC.md). Proofs: the `middleware` section of
//! `proofs/lean/Uncode/Level3.lean`. This is the model they are about: a layer is a plan, and a run
//! gives the answer (`None` for an error) and the marks of the layers entered and left.

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Plan {
    Pass(u32, u32),
    Stop(u32),
    FailBefore,
    FailAfter(u32),
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Mark {
    Enter(usize),
    Leave(usize),
}

/// Run the layers from number `k` on input `x`.
pub fn run(ps: &[Plan], k: usize, x: u32) -> (Option<u32>, Vec<Mark>) {
    match ps.first() {
        None => (Some(x), vec![]),
        Some(Plan::Pass(a, b)) => {
            let (r, inner) = run(&ps[1..], k + 1, x + a);
            let mut marks = vec![Mark::Enter(k)];
            marks.extend(inner);
            match r {
                Some(y) => {
                    marks.push(Mark::Leave(k));
                    (Some(y + b), marks)
                }
                None => (None, marks),
            }
        }
        Some(Plan::Stop(v)) => (Some(*v), vec![Mark::Enter(k), Mark::Leave(k)]),
        Some(Plan::FailBefore) => (None, vec![Mark::Enter(k)]),
        Some(Plan::FailAfter(a)) => {
            let mut marks = vec![Mark::Enter(k)];
            marks.extend(run(&ps[1..], k + 1, x + a).1);
            (None, marks)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn plans(code: u32, n: usize) -> Vec<Plan> {
        (0..n as u32)
            .map(|i| match code / 4u32.pow(i) % 4 {
                0 => Plan::Pass(i, i + 1),
                1 => Plan::Stop(40 + i),
                2 => Plan::FailBefore,
                _ => Plan::FailAfter(i),
            })
            .collect()
    }

    #[test]
    fn the_rules_hold_for_every_short_chain() {
        for n in 0..=5usize {
            for code in 0..4u32.pow(n as u32) {
                let ps = plans(code, n);
                let x = 3;
                // middleware_stop_runs_nothing_after, middleware_failure_runs_nothing_after
                for first in [Plan::Stop(9), Plan::FailBefore] {
                    let mut with = vec![first];
                    with.extend(ps.iter().copied());
                    assert_eq!(run(&with, 0, x), run(&[first], 0, x));
                }
                // middleware_error_comes_out
                if run(&ps, 1, x + 2).0.is_none() {
                    let mut outer = vec![Plan::Pass(2, 5)];
                    outer.extend(ps.iter().copied());
                    let (r, marks) = run(&outer, 0, x);
                    assert!(r.is_none() && !marks.contains(&Mark::Leave(0)));
                }
                // middleware_onion
                if ps.iter().all(|p| matches!(p, Plan::Pass(..))) {
                    let (r, marks) = run(&ps, 0, x);
                    let sum: u32 = ps.iter().map(|p| if let Plan::Pass(a, b) = p { a + b } else { 0 }).sum();
                    assert_eq!(r, Some(x + sum));
                    let want: Vec<Mark> = (0..n).map(Mark::Enter).chain((0..n).rev().map(Mark::Leave)).collect();
                    assert_eq!(marks, want);
                }
            }
        }
    }
}
