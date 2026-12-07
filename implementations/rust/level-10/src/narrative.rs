//! narrative: the events chronicled are cut into chapters in the order of their time, a shift
//! starting a new chapter when the one before has at least `min` events; an arc has the words of
//! its origin and of its destination and a step for each event put on it, with the words of where
//! it was heading; an active arc drifts when its heading has more words outside its mission than
//! the threshold allows, and the causes are the last unbroken run of steps that are off; a report
//! counts as aligned the events of a period that are on an arc not abandoned
//! (specs/level-10/narrative/SPEC.md). Proofs: the `narrative` section of
//! `proofs/lean/Uncode/Level10.lean`. This is the model they are about: events, arcs and words are
//! numbers, a time is a number, a deviation and a coherence are fractions, and the threshold is
//! `tn / td`.

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Event {
    pub id: u32,
    pub time: u32,
    pub shift: bool,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum ArcStatus {
    Active,
    Completed,
    Abandoned,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Step {
    pub event: u32,
    pub words: Vec<u32>,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Arc {
    pub id: u32,
    pub origin: Vec<u32>,
    pub destination: Vec<u32>,
    pub steps: Vec<Step>,
    pub status: ArcStatus,
}

/// What the narrative holds: the events chronicled, the arcs, and the number of the next arc.
#[derive(Clone, Debug, PartialEq)]
pub struct State {
    pub events: Vec<Event>,
    pub arcs: Vec<Arc>,
    pub next: u32,
}

/// A call that changes the narrative.
#[derive(Clone, Debug, PartialEq)]
pub enum Op {
    Chronicle(Event),
    Track(Vec<u32>, Vec<u32>),
    Advance(u32, u32, Vec<u32>),
    Complete(u32),
    Abandon(u32),
}

/// The events in the order of their time; those of the same time stay in the order given.
pub fn by_time(evs: &[Event]) -> Vec<Event> {
    let mut out = evs.to_vec();
    out.sort_by_key(|e| e.time);
    out
}

/// The events, in the order of their time, cut into chapters.
pub fn split(min: usize, sorted: &[Event]) -> Vec<Vec<Event>> {
    let mut out = Vec::new();
    let mut cur: Vec<Event> = Vec::new();
    for &e in sorted {
        if e.shift && !cur.is_empty() && cur.len() >= min {
            out.push(std::mem::take(&mut cur));
        }
        cur.push(e);
    }
    if !cur.is_empty() {
        out.push(cur);
    }
    out
}

/// The chapters of the events chronicled, the oldest first.
pub fn chapters(min: usize, evs: &[Event]) -> Vec<Vec<Event>> {
    split(min, &by_time(evs))
}

/// A list without its repeats, the first of each kept.
pub fn dedup(xs: &[u32]) -> Vec<u32> {
    let mut out = Vec::new();
    for &x in xs {
        if !out.contains(&x) {
            out.push(x);
        }
    }
    out
}

/// The words of the mission of an arc: those of its origin and of its destination.
pub fn mission(a: &Arc) -> Vec<u32> {
    [a.origin.clone(), a.destination.clone()].concat()
}

/// The words of where the arc is heading: those of its last step, or of its origin.
pub fn heading(a: &Arc) -> Vec<u32> {
    a.steps.last().map_or_else(|| a.origin.clone(), |s| s.words.clone())
}

/// The words of `ws`, each once, that are not words of the mission.
pub fn stray(mission: &[u32], ws: &[u32]) -> Vec<u32> {
    dedup(ws).into_iter().filter(|w| !mission.contains(w)).collect()
}

/// The deviation of `ws` from the mission: the stray words over all the words.
pub fn dev(mission: &[u32], ws: &[u32]) -> (u64, u64) {
    (stray(mission, ws).len() as u64, dedup(ws).len() as u64)
}

/// Whether the fraction `x` is above the threshold `tn / td`.
pub fn over(tn: u64, td: u64, x: (u64, u64)) -> bool {
    tn * x.1 < x.0 * td
}

/// Whether the words `ws` are off the mission of the arc.
pub fn off(tn: u64, td: u64, a: &Arc, ws: &[u32]) -> bool {
    over(tn, td, dev(&mission(a), ws))
}

/// Whether the arc drifts: it is active and its heading is off its mission.
pub fn drifting(tn: u64, td: u64, a: &Arc) -> bool {
    a.status == ArcStatus::Active && off(tn, td, a, &heading(a))
}

/// The arcs that drift, in the order of the arcs.
pub fn drifts(tn: u64, td: u64, arcs: &[Arc]) -> Vec<Arc> {
    arcs.iter().filter(|a| drifting(tn, td, a)).cloned().collect()
}

/// The last unbroken run of steps that are off the mission.
pub fn cause_steps(tn: u64, td: u64, a: &Arc) -> Vec<Step> {
    let mut run: Vec<Step> = a.steps.iter().rev().take_while(|s| off(tn, td, a, &s.words)).cloned().collect();
    run.reverse();
    run
}

/// The events of that run: since when the arc is off its mission.
pub fn causes(tn: u64, td: u64, a: &Arc) -> Vec<u32> {
    cause_steps(tn, td, a).iter().map(|s| s.event).collect()
}

/// The severity of a deviation: 2 (high) above 4/5, 1 (medium) above 3/5, else 0 (low).
pub fn severity(x: (u64, u64)) -> u32 {
    if 4 * x.1 < 5 * x.0 {
        2
    } else if 3 * x.1 < 5 * x.0 {
        1
    } else {
        0
    }
}

/// One call. A call that is refused changes nothing.
pub fn step(mut s: State, op: &Op) -> State {
    let known = |s: &State, id: u32| s.events.iter().any(|e| e.id == id);
    match op {
        Op::Chronicle(e) => {
            if !known(&s, e.id) {
                s.events.push(*e);
            }
        }
        Op::Track(o, d) => {
            s.arcs.push(Arc { id: s.next, origin: o.clone(), destination: d.clone(), steps: Vec::new(), status: ArcStatus::Active });
            s.next += 1;
        }
        Op::Advance(arc, event, words) => {
            if known(&s, *event) {
                for a in s.arcs.iter_mut() {
                    if a.id == *arc && a.status == ArcStatus::Active && !a.steps.iter().any(|st| st.event == *event) {
                        a.steps.push(Step { event: *event, words: words.clone() });
                    }
                }
            }
        }
        Op::Complete(arc) | Op::Abandon(arc) => {
            let to = if matches!(op, Op::Complete(_)) { ArcStatus::Completed } else { ArcStatus::Abandoned };
            for a in s.arcs.iter_mut() {
                if a.id == *arc && a.status == ArcStatus::Active {
                    a.status = to;
                }
            }
        }
    }
    s
}

/// The narrative after the calls, from an empty one.
pub fn run(ops: &[Op]) -> State {
    ops.iter().fold(State { events: Vec::new(), arcs: Vec::new(), next: 1 }, step)
}

/// The events of the period: those from `lo` to `hi`, both counted, in the order chronicled.
pub fn period(lo: u32, hi: u32, evs: &[Event]) -> Vec<Event> {
    evs.iter().copied().filter(|e| lo <= e.time && e.time <= hi).collect()
}

/// Whether the event is on an arc that is not abandoned.
pub fn on_arc(arcs: &[Arc], id: u32) -> bool {
    arcs.iter().any(|a| a.status != ArcStatus::Abandoned && a.steps.iter().any(|s| s.event == id))
}

/// The events that are on an arc.
pub fn aligned(arcs: &[Arc], evs: &[Event]) -> Vec<Event> {
    evs.iter().copied().filter(|e| on_arc(arcs, e.id)).collect()
}

/// The events that are on no arc.
pub fn unaligned(arcs: &[Arc], evs: &[Event]) -> Vec<Event> {
    evs.iter().copied().filter(|e| !on_arc(arcs, e.id)).collect()
}

/// The coherence of the events: those on an arc over all.
pub fn coherence(arcs: &[Arc], evs: &[Event]) -> (u64, u64) {
    (aligned(arcs, evs).len() as u64, evs.len() as u64)
}

/// The value: 0 (unknown) with no event, 3 (high) from 7/10, 2 (moderate) from 4/10, else 1 (low).
pub fn value(x: (u64, u64)) -> u32 {
    if x.1 == 0 {
        0
    } else if 7 * x.1 <= 10 * x.0 {
        3
    } else if 4 * x.1 <= 10 * x.0 {
        2
    } else {
        1
    }
}

/// The chapters that are wholly inside the period.
pub fn within(lo: u32, hi: u32, chapters: &[Vec<Event>]) -> Vec<Vec<Event>> {
    chapters.iter().filter(|c| c.iter().all(|e| lo <= e.time && e.time <= hi)).cloned().collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ev(id: u32, time: u32, shift: bool) -> Event {
        Event { id, time, shift }
    }

    fn ids(cs: &[Vec<Event>]) -> Vec<Vec<u32>> {
        cs.iter().map(|c| c.iter().map(|e| e.id).collect()).collect()
    }

    #[test]
    fn the_chapters_of_a_small_story() {
        let evs = [ev(1, 9, false), ev(2, 5, true), ev(3, 1, false), ev(4, 5, false), ev(5, 1, false)];
        // by time: 3 5 | 2 4 1; the shift 2 comes when the chapter has two events
        assert_eq!(ids(&chapters(1, &evs)), vec![vec![3, 5], vec![2, 4, 1]]);
        assert_eq!(ids(&chapters(2, &evs)), vec![vec![3, 5], vec![2, 4, 1]]);
        assert_eq!(ids(&chapters(3, &evs)), vec![vec![3, 5, 2, 4, 1]]);
        assert!(chapters(1, &[]).is_empty());
        assert_eq!(ids(&chapters(1, &[ev(1, 1, true), ev(2, 2, true)])), vec![vec![1], vec![2]]);
    }

    #[test]
    fn the_drift_of_a_small_arc() {
        // mission 1 2 3; the steps head to 1 2, then 7 8, then 7 8 9 1, then 7 7 1
        let s = run(&[
            Op::Chronicle(ev(1, 1, false)),
            Op::Chronicle(ev(2, 2, false)),
            Op::Chronicle(ev(3, 3, false)),
            Op::Chronicle(ev(4, 4, false)),
            Op::Track(vec![1, 2], vec![2, 3]),
            Op::Advance(1, 1, vec![1, 2]),
            Op::Advance(1, 2, vec![7, 8]),
            Op::Advance(1, 3, vec![7, 8, 9, 1]),
            Op::Advance(1, 3, vec![1]),
            Op::Advance(1, 9, vec![1]),
            Op::Advance(1, 4, vec![7, 7, 1]),
        ]);
        let a = &s.arcs[0];
        assert_eq!(a.steps.len(), 4);
        assert_eq!(dev(&mission(a), &heading(a)), (1, 2));
        assert_eq!(stray(&mission(a), &heading(a)), vec![7]);
        assert!(drifting(3, 10, a) && !drifting(1, 2, a));
        assert_eq!(causes(3, 10, a), vec![2, 3, 4]);
        assert_eq!(causes(1, 2, a), Vec::<u32>::new());
        assert_eq!(causes(7, 10, &Arc { steps: a.steps[..3].to_vec(), ..a.clone() }), vec![2, 3]);
        assert_eq!((severity((5, 5)), severity((4, 5)), severity((3, 5)), severity((2, 3))), (2, 1, 0, 1));
        assert_eq!(coherence(&s.arcs, &period(2, 9, &s.events)), (3, 3));
        let gone = step(s.clone(), &Op::Abandon(1));
        assert_eq!(coherence(&gone.arcs, &gone.events), (0, 4));
        assert!(drifts(3, 10, &gone.arcs).is_empty());
        assert_eq!((value((0, 0)), value((7, 10)), value((69, 100)), value((4, 10)), value((39, 100))), (0, 3, 2, 2, 1));
    }

    fn rng(seed: &mut u64) -> u64 {
        *seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        *seed >> 33
    }

    fn words(s: &mut u64, top: u64) -> Vec<u32> {
        (0..rng(s) % 5).map(|_| (rng(s) % top + 1) as u32).collect()
    }

    #[test]
    fn the_chapter_rules_hold_on_many_stories() {
        let mut several = 0;
        for case in 0..6000u64 {
            let mut s = case + 1;
            let min = (rng(&mut s) % 5) as usize;
            let shifts = rng(&mut s) % 4;
            let evs: Vec<Event> = (0..rng(&mut s) % 14).map(|i| ev(i as u32 + 1, (rng(&mut s) % 8) as u32, rng(&mut s) % 4 < shifts)).collect();
            let cs = chapters(min, &evs);
            let flat: Vec<Event> = cs.iter().flatten().copied().collect();
            // narrative_chapters_keep_every_event, narrative_chapters_hold_the_events
            assert_eq!(flat, by_time(&evs));
            for e in &evs {
                assert_eq!(flat.iter().filter(|x| *x == e).count(), 1);
            }
            assert_eq!(flat.len(), evs.len());
            // narrative_chapters_in_time_order
            assert!(flat.windows(2).all(|w| w[0].time <= w[1].time));
            // equal times stay in the order given (not proved)
            assert!(flat.windows(2).all(|w| w[0].time < w[1].time || w[0].id < w[1].id));
            for (i, c) in cs.iter().enumerate() {
                // narrative_no_empty_chapter
                assert!(!c.is_empty());
                // narrative_later_chapter_starts_with_shift
                assert!(i == 0 || c[0].shift);
                // narrative_closed_chapter_long_enough
                assert!(i == cs.len() - 1 || c.len() >= min);
                // narrative_shift_inside_came_early
                for (k, e) in c.iter().enumerate() {
                    assert!(k == 0 || !e.shift || k < min);
                }
            }
            // narrative_no_shift_one_chapter, narrative_no_event_no_chapter
            if evs.iter().all(|e| !e.shift) {
                assert_eq!(cs, if evs.is_empty() { vec![] } else { vec![by_time(&evs)] });
            }
            several += usize::from(cs.len() > 1);
            // narrative_chapter_within_exact
            let (lo, hi) = ((rng(&mut s) % 6) as u32, (rng(&mut s) % 9) as u32);
            let inside = within(lo, hi, &cs);
            for c in &cs {
                assert_eq!(inside.contains(c), c.iter().all(|e| lo <= e.time && e.time <= hi));
            }
        }
        assert!(several > 1500, "too few stories with several chapters: {several}");
    }

    fn some_ops(s: &mut u64) -> Vec<Op> {
        let mut arcs = 0;
        (0..rng(s) % 30)
            .map(|_| match rng(s) % 10 {
                0..=3 => Op::Chronicle(ev((rng(s) % 9 + 1) as u32, (rng(s) % 8) as u32, rng(s) % 3 < 1)),
                4 => {
                    arcs += 1;
                    Op::Track(words(s, 6), words(s, 6))
                }
                5..=8 => {
                    let top = if rng(s) & 1 == 0 { 6 } else { 10 };
                    Op::Advance((rng(s) % (arcs + 1) + 1) as u32, (rng(s) % 10 + 1) as u32, words(s, top))
                }
                _ if rng(s) & 1 == 0 => Op::Complete((rng(s) % (arcs + 1) + 1) as u32),
                _ => Op::Abandon((rng(s) % (arcs + 1) + 1) as u32),
            })
            .collect()
    }

    fn unique(xs: &[u32]) -> bool {
        dedup(xs).len() == xs.len()
    }

    #[test]
    fn the_arc_rules_hold_after_any_calls() {
        let mut closed_seen = 0;
        for case in 0..6000u64 {
            let mut s = case + 1;
            let ops = some_ops(&mut s);
            let mut st = run(&[]);
            for op in &ops {
                let next = step(st.clone(), op);
                // narrative_events_stay
                assert!(next.events.starts_with(&st.events));
                // narrative_closed_arc_stays
                for a in st.arcs.iter().filter(|a| a.status != ArcStatus::Active) {
                    assert!(next.arcs.contains(a));
                    closed_seen += 1;
                }
                // narrative_unknown_event_changes_nothing
                if let Op::Advance(_, event, _) = op {
                    if !st.events.iter().any(|e| e.id == *event) {
                        assert_eq!(next, st);
                    }
                }
                st = next;
            }
            assert_eq!(st, run(&ops));
            let known: Vec<u32> = st.events.iter().map(|e| e.id).collect();
            // narrative_event_ids_unique, narrative_arc_ids_unique
            assert!(unique(&known));
            assert!(unique(&st.arcs.iter().map(|a| a.id).collect::<Vec<_>>()));
            for a in &st.arcs {
                let on: Vec<u32> = a.steps.iter().map(|x| x.event).collect();
                // narrative_arc_holds_event_once, narrative_arc_events_were_chronicled
                assert!(unique(&on));
                assert!(on.iter().all(|e| known.contains(e)));
            }
        }
        assert!(closed_seen > 5000, "too few closed arcs seen: {closed_seen}");
    }

    #[test]
    fn the_drift_rules_hold_on_many_arcs() {
        let thresholds = [(0, 1), (1, 10), (3, 10), (1, 3), (1, 2), (3, 5), (4, 5), (1, 1), (3, 2)];
        let (mut drifted, mut long_runs) = (0, 0);
        for case in 0..6000u64 {
            let mut s = case + 1;
            let st = run(&some_ops(&mut s));
            let (tn, td) = thresholds[(rng(&mut s) % 9) as usize];
            let found = drifts(tn, td, &st.arcs);
            for a in &st.arcs {
                let (m, h) = (mission(a), heading(a));
                let x = dev(&m, &h);
                let out = stray(&m, &h);
                // narrative_stray_exact, narrative_stray_once
                for w in 0..12 {
                    assert_eq!(out.contains(&w), h.contains(&w) && !m.contains(&w));
                }
                assert!(unique(&out));
                // narrative_deviation_bounded, narrative_no_deviation_exact
                assert!(x.0 <= x.1);
                assert_eq!(x.0 == 0, h.iter().all(|w| m.contains(w)));
                // narrative_drift_exact, narrative_closed_arc_never_drifts
                assert_eq!(found.contains(a), a.status == ArcStatus::Active && tn * x.1 < x.0 * td);
                // narrative_on_mission_never_drifts, narrative_new_arc_does_not_drift
                if x.0 == 0 || a.steps.is_empty() {
                    assert!(!drifting(tn, td, a));
                }
                // narrative_threshold_one_no_drift
                assert!(td > tn || !drifting(tn, td, a));
                // narrative_lower_threshold_keeps_drifts
                if drifting(tn, td, a) && tn > 0 {
                    assert!(drifting(tn - 1, td, a));
                }
                let run_steps = cause_steps(tn, td, a);
                // narrative_causes_are_on_the_arc, narrative_causes_are_all_off
                assert!(causes(tn, td, a).iter().all(|e| a.steps.iter().any(|x| x.event == *e)));
                assert!(run_steps.iter().all(|x| off(tn, td, a, &x.words)));
                // narrative_causes_are_the_whole_run
                let pre = a.steps.len() - run_steps.len();
                assert_eq!(a.steps[pre..], run_steps[..]);
                assert!(pre == 0 || !off(tn, td, a, &a.steps[pre - 1].words));
                // narrative_drift_has_a_cause
                if drifting(tn, td, a) {
                    assert!(!run_steps.is_empty());
                    drifted += 1;
                    long_runs += usize::from(run_steps.len() > 1);
                }
                // narrative_severity_exact
                let sev = severity(x);
                assert!(sev <= 2);
                assert_eq!(sev == 2, 4 * x.1 < 5 * x.0);
                assert_eq!(sev == 0, 5 * x.0 <= 3 * x.1);
            }
        }
        assert!(drifted > 500 && long_runs > 50, "too few drifts: {drifted}, {long_runs} with a run of several");
    }

    #[test]
    fn the_report_rules_hold_on_many_periods() {
        let mut seen = [0usize; 4];
        for case in 0..6000u64 {
            let mut s = case + 1;
            let st = run(&some_ops(&mut s));
            let lo = (rng(&mut s) % 6) as u32;
            let hi = lo + (rng(&mut s) % 6) as u32;
            let p = period(lo, hi, &st.events);
            // narrative_period_exact
            for e in &st.events {
                assert_eq!(p.contains(e), lo <= e.time && e.time <= hi);
            }
            assert!(p.iter().all(|e| st.events.contains(e)));
            let (yes, no) = (aligned(&st.arcs, &p), unaligned(&st.arcs, &p));
            for e in &p {
                // narrative_aligned_exact
                let has = st.arcs.iter().any(|a| a.status != ArcStatus::Abandoned && a.steps.iter().any(|x| x.event == e.id));
                assert_eq!(yes.contains(e), has);
                // narrative_aligned_or_not
                assert!(yes.contains(e) != no.contains(e));
            }
            // narrative_aligned_and_not_count
            assert_eq!(yes.len() + no.len(), p.len());
            let c = coherence(&st.arcs, &p);
            // narrative_coherence_bounded, narrative_fully_coherent_exact
            assert!(c.0 <= c.1);
            assert_eq!(c.0 == c.1, no.is_empty());
            let v = value(c);
            // narrative_value_unknown_exact
            assert_eq!(v == 0, p.is_empty());
            // narrative_all_aligned_is_high, narrative_none_aligned_is_low
            if !p.is_empty() {
                assert!(!no.is_empty() || v == 3);
                assert!(!yes.is_empty() || v == 1);
            }
            seen[v as usize] += 1;
            // narrative_abandoned_arcs_align_nothing
            let gone: Vec<Arc> = st.arcs.iter().map(|a| Arc { status: ArcStatus::Abandoned, ..a.clone() }).collect();
            assert!(aligned(&gone, &p).is_empty());
        }
        assert!(seen.iter().all(|&k| k > 100), "a value is seen too seldom: {seen:?}");
    }
}
