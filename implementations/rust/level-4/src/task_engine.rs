//! task-engine: a workflow of steps that depend on each other, run in waves
//! (specs/level-4/task-engine/SPEC.md). Proofs: the `taskengine` section of
//! `proofs/lean/Uncode/Level4.lean`. This is the model they are about: each wave runs, in order,
//! every step not yet run whose dependencies have all completed; a step is tried up to
//! `retries + 1` times; once a step has failed no other starts.

#[derive(Clone, Debug, PartialEq)]
pub struct Step {
    pub deps: Vec<usize>,
    pub fails: u32,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum End {
    Pending,
    Done,
    Failed,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Outcome {
    Ok,
    Failed,
    Blocked,
}

/// The run: the result, how each step ended, and the tries in order (by step number).
pub fn run(retries: u32, steps: &[Step]) -> (Outcome, Vec<End>, Vec<usize>) {
    let n = steps.len();
    let mut st = vec![End::Pending; n];
    let mut tries = vec![];
    for _ in 0..n {
        let ready: Vec<usize> = (0..n)
            .filter(|&i| st[i] == End::Pending && steps[i].deps.iter().all(|&d| d < n && st[d] == End::Done))
            .collect();
        if ready.is_empty() {
            break;
        }
        for i in ready {
            let s = &steps[i];
            let ok = s.fails <= retries;
            tries.extend(std::iter::repeat_n(i, (if ok { s.fails } else { retries } + 1) as usize));
            st[i] = if ok { End::Done } else { End::Failed };
            if !ok {
                return (Outcome::Failed, st, tries);
            }
        }
    }
    let outcome = if st.iter().all(|e| *e == End::Done) { Outcome::Ok } else { Outcome::Blocked };
    (outcome, st, tries)
}

/// Accepted: with no failures, the waves run every step.
pub fn accepted(steps: &[Step]) -> bool {
    let zero: Vec<Step> = steps.iter().map(|s| Step { deps: s.deps.clone(), fails: 0 }).collect();
    run(0, &zero).0 == Outcome::Ok
}

#[cfg(test)]
mod tests {
    use super::*;

    fn steps(seed: u64, n: usize) -> Vec<Step> {
        (0..n)
            .map(|i| Step {
                deps: (0..n).filter(|&d| d != i && (seed / (d as u64 + 1) + i as u64 * 7).is_multiple_of(4)).collect(),
                fails: ((seed + i as u64 * 3) % 4) as u32,
            })
            .collect()
    }

    #[test]
    fn the_rules_hold_on_many_workflows() {
        for seed in 0..3000u64 {
            let n = (seed % 6) as usize + 1;
            let ss = steps(seed, n);
            for r in 0..3u32 {
                let (out, st, tries) = run(r, &ss);
                let first = |i: usize| tries.iter().position(|&t| t == i);
                #[allow(clippy::needless_range_loop)] // i is a step's id as well as its place
                for i in 0..n {
                    // task_ready_has_its_dependencies
                    if let Some(p) = first(i) {
                        assert!(ss[i].deps.iter().all(|&d| st[d] == End::Done && first(d).is_some_and(|q| q < p)));
                    }
                    // task_retries
                    assert!(tries.iter().filter(|&&t| t == i).count() as u32 <= r + 1);
                }
                // task_ok_means_every_step_done
                if out == Outcome::Ok {
                    assert!(st.iter().all(|e| *e == End::Done));
                }
                // task_nothing_starts_after_a_failure
                if out == Outcome::Failed {
                    let f = st.iter().position(|e| *e == End::Failed).unwrap();
                    assert_eq!(st.iter().filter(|e| **e == End::Failed).count(), 1);
                    assert_eq!(*tries.last().unwrap(), f);
                }
            }
            // task_unknown_dependency_refused, task_cycle_refused
            let mut unknown = ss.clone();
            unknown.push(Step { deps: vec![n + 1], fails: 0 });
            assert!(!accepted(&unknown));
            let mut cycle = ss.clone();
            cycle.push(Step { deps: vec![n + 1], fails: 0 });
            cycle.push(Step { deps: vec![n], fails: 0 });
            assert!(!accepted(&cycle));
        }
    }
}
