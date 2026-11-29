//! pipeline: stages in order, retries, validation, rollback of what was done
//! (specs/level-3/pipeline/SPEC.md). Proofs: the `pipeline` section of
//! `proofs/lean/Uncode/Level3.lean`. This is the model they are about: a stage's function fails
//! `fails` times before it adds `add`, it may be retried `retry` times, its validation passes or
//! not, it has a rollback or not; a run gives the result and the marks of what happened.

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Stage {
    pub fails: u32,
    pub add: u32,
    pub retry: u32,
    pub valid: bool,
    pub rb: bool,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Mark {
    Start(usize),
    Try(usize),
    Done(usize),
    Undo(usize),
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Outcome {
    Ok(u32),
    Err { stage: usize, input: u32 },
}

/// Run the stages on input `x`.
pub fn run(ps: &[Stage], x: u32) -> (Outcome, Vec<Mark>) {
    let mut marks = vec![];
    let mut done: Vec<(usize, bool)> = vec![];
    let mut x = x;
    for (i, s) in ps.iter().enumerate() {
        marks.push(Mark::Start(i));
        let ok = s.valid && s.fails <= s.retry;
        if s.valid {
            let tries = if ok { s.fails + 1 } else { s.retry + 1 };
            marks.extend((0..tries).map(|_| Mark::Try(i)));
        }
        if !ok {
            marks.extend(done.iter().rev().filter(|d| d.1).map(|d| Mark::Undo(d.0)));
            return (Outcome::Err { stage: i, input: x }, marks);
        }
        marks.push(Mark::Done(i));
        done.push((i, s.rb));
        x += s.add;
    }
    (Outcome::Ok(x), marks)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn stages(code: u32, n: usize) -> Vec<Stage> {
        (0..n as u32)
            .map(|i| {
                let c = code / 6u32.pow(i) % 6;
                Stage { fails: c % 3, add: i + 1, retry: c / 3, valid: c != 5, rb: (code + i).is_multiple_of(2) }
            })
            .collect()
    }

    fn good(s: &Stage) -> bool {
        s.valid && s.fails <= s.retry
    }

    #[test]
    fn the_rules_hold_for_every_short_pipeline() {
        for n in 0..=4usize {
            for code in 0..6u32.pow(n as u32) {
                let ps = stages(code, n);
                let x = 3;
                let (r, marks) = run(&ps, x);
                let first_bad = ps.iter().position(|s| !good(s));
                match first_bad {
                    // pipeline_all_pass
                    None => {
                        assert_eq!(r, Outcome::Ok(x + ps.iter().map(|s| s.add).sum::<u32>()));
                        assert!(!marks.iter().any(|m| matches!(m, Mark::Undo(_))));
                    }
                    // pipeline_failure, pipeline_rollback_reverse
                    Some(k) => {
                        let before: u32 = ps[..k].iter().map(|s| s.add).sum();
                        assert_eq!(r, Outcome::Err { stage: k, input: x + before });
                        assert!(!marks.iter().any(|m| matches!(m, Mark::Start(j) if *j > k)));
                        let undone: Vec<Mark> = marks.iter().copied().filter(|m| matches!(m, Mark::Undo(_))).collect();
                        let want: Vec<Mark> = (0..k).rev().filter(|&j| ps[j].rb).map(Mark::Undo).collect();
                        assert_eq!(undone, want);
                        let tries = marks.iter().filter(|m| **m == Mark::Try(k)).count() as u32;
                        // pipeline_invalid_never_runs, pipeline_retry_bounded
                        assert_eq!(tries, if ps[k].valid { ps[k].retry + 1 } else { 0 });
                    }
                }
            }
        }
    }
}
