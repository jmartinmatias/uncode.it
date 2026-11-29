//! agent: a tool that is not allowed never runs, the budget and the step limit hold before every
//! call (specs/level-5/agent/SPEC.md). Proofs: the `agent` section of
//! `proofs/lean/Uncode/Level5.lean`. This is the model they are about.

#[derive(Clone, Debug)]
pub struct Tool {
    pub cost: u64,
    pub allowed: bool,
    /// One entry per call of the tool: true when that call fails; past the end, calls succeed.
    pub fails: Vec<bool>,
}

pub struct Cfg {
    pub tools: Vec<Tool>,
    pub max_cost: u64,
    pub max_steps: usize,
    pub tries: usize,
}

#[derive(Clone, Debug, PartialEq)]
pub enum End {
    Ok,
    Denied(usize),
    OverCost,
    OverSteps,
    Failed(usize),
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct State {
    pub calls: Vec<usize>,
    pub spent: u64,
}

fn calls_of(st: &State, t: usize) -> usize {
    st.calls.iter().filter(|&&x| x == t).count()
}

/// The tries of one step: `None` when a call succeeded, else why the run ends.
pub fn try_step(c: &Cfg, st: &mut State, t: usize) -> Option<End> {
    let tool = &c.tools[t];
    for _ in 0..c.tries {
        if c.max_steps < st.calls.len() + 1 {
            return Some(End::OverSteps);
        }
        if c.max_cost < st.spent + tool.cost {
            return Some(End::OverCost);
        }
        let fails = tool.fails.get(calls_of(st, t)).copied().unwrap_or(false);
        st.calls.push(t);
        st.spent += tool.cost;
        if !fails {
            return None;
        }
    }
    Some(End::Failed(t))
}

pub fn run(c: &Cfg, plan: &[usize]) -> (State, End) {
    let mut st = State::default();
    for &t in plan {
        if !c.tools[t].allowed {
            return (st, End::Denied(t));
        }
        if let Some(end) = try_step(c, &mut st, t) {
            return (st, end);
        }
    }
    (st, End::Ok)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_third_paid_call_would_pass_the_limit() {
        let c = Cfg { tools: vec![Tool { cost: 4, allowed: true, fails: vec![] }], max_cost: 10, max_steps: 5, tries: 1 };
        assert_eq!(run(&c, &[0, 0, 0]), (State { calls: vec![0, 0], spent: 8 }, End::OverCost));
    }

    #[test]
    fn the_rules_hold_on_many_runs() {
        for seed in 0..5000u64 {
            let tools: Vec<Tool> = (0..seed % 3 + 1)
                .map(|i| {
                    let x = seed * 3 + i * 11;
                    Tool { cost: x % 5, allowed: x % 7 != 0, fails: (0..x % 4).map(|j| (x + j) % 3 == 0).collect() }
                })
                .collect();
            let n = tools.len() as u64;
            let c = Cfg { tools, max_cost: seed % 20, max_steps: (seed % 9 + 1) as usize, tries: (seed % 3 + 1) as usize };
            let plan: Vec<usize> = (0..seed % 7 + 1).map(|k| ((seed + k * 5) % n) as usize).collect();
            let (st, end) = run(&c, &plan);
            // agent_denied_never_runs
            assert!(st.calls.iter().all(|&t| c.tools[t].allowed));
            // agent_within_budget
            assert!(st.spent <= c.max_cost && st.calls.len() <= c.max_steps);
            // agent_spent_is_the_calls
            assert_eq!(st.spent, st.calls.iter().map(|&t| c.tools[t].cost).sum::<u64>());
            // agent_tries_bounded
            for t in 0..c.tools.len() {
                let mut s = State::default();
                try_step(&c, &mut s, t);
                assert!(s.calls.len() <= c.tries);
            }
            // agent_denied_ends_the_run
            if !c.tools[plan[0]].allowed {
                assert_eq!((st.clone(), end.clone()), (State::default(), End::Denied(plan[0])));
            }
        }
    }
}
